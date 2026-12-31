"""Self-hosted Open-Source Browser Router (`cianfhoghlaim.oss_browser`).

Replaces commercial Firecrawl across `dlt_sources/` and `agents/` using our
$0 self-hosted stack:
  1. Offline cache (`stedding/site_scrape_samples/`) when `USE_LOCAL_SCRAPES=1`
  2. Crawl4AI v0.9.x REST (`http://localhost:11235/crawl`, native MCP `/mcp/sse`)
  3. Playwright CDP (`ws://localhost:9222`) for JS-heavy / interactive pages
  4. Cache-first `httpx` + BeautifulSoup Markdown conversion fallback
"""

from __future__ import annotations

import hashlib
import ipaddress
import os
import re
import socket
from collections import deque
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field

DEFAULT_CRAWL4AI_URL = os.getenv("CRAWL4AI_URL", "http://127.0.0.1:11235")
# Reserved for the Patchright/Playwright CDP tier (`browser-grid` :9222); not yet wired into `scrape()`.
DEFAULT_PLAYWRIGHT_CDP_URL = os.getenv("PLAYWRIGHT_CDP_URL", "http://127.0.0.1:9222")
LOCAL_SYSTEM1_URL = os.getenv("LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892/v1/systemone")
USER_AGENT = "cianfhoghlaim-oss-browser/0.4 (+https://github.com/cianfhoghlaim/cianfhoghlaim)"


def _is_zone_b_cache_dir(cache_dir: Path | None) -> bool:
    if cache_dir is None:
        return False
    parts = {p.lower() for p in cache_dir.expanduser().resolve().parts}
    return any(m in parts for m in ("stedding", "dlithe_vault", "chosaint_vault", "identity"))


class ScrapeResult(BaseModel):
    url: str
    markdown: str
    title: str = ""
    backend: str = "httpx"
    links: list[str] = Field(default_factory=list)
    status_code: int = 200
    content_sha256: str = ""
    system1_decision: dict[str, Any] | None = None


class MapResult(BaseModel):
    seed_url: str
    urls: list[str] = Field(default_factory=list)
    backend: str = "sitemap+links"


def _html_to_markdown(html: str, base_url: str) -> tuple[str, str, list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
    links: list[str] = []
    seen: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, str(a["href"])).split("#", 1)[0]
        if href.startswith(("http://", "https://")) and href not in seen:
            seen.add(href)
            links.append(href)
    lines: list[str] = []
    for el in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "pre", "code", "td", "th"]):
        txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
        if not txt:
            continue
        if el.name in ("h1", "h2", "h3", "h4"):
            lines.append(f"{'#' * int(el.name[1])} {txt}")
        elif el.name == "li":
            lines.append(f"- {txt}")
        else:
            lines.append(txt)
    md = "\n\n".join(lines) if lines else re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    return md.strip(), title, links


_CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")


def _assert_safe_egress_url(url: str) -> None:
    """Reject non-HTTP(S) schemes and SSRF targets (loopback, RFC1918, metadata, CGNAT)."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise PermissionError(f"Blocked non-HTTP(S) scheme: {parsed.scheme!r}")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise PermissionError(f"Blocked empty host in URL: {url!r}")
    if os.getenv("ALLOW_INTERNAL_SCRAPE_TARGETS", "false").lower() == "true":
        return
    if host in {"localhost", "localhost.localdomain", "metadata.google.internal"}:
        raise PermissionError(f"Blocked internal/metadata host: {host!r}")
    try:
        ip_objs = [ipaddress.ip_address(host)]
    except ValueError:
        try:
            infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
            ip_objs = [ipaddress.ip_address(info[4][0]) for info in infos]
        except OSError:
            return
    for ip_obj in ip_objs:
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
            or (isinstance(ip_obj, ipaddress.IPv4Address) and ip_obj in _CGNAT_NET)
        ):
            raise PermissionError(f"Blocked SSRF target IP {ip_obj} resolved from {host!r}")


class OssBrowserRouter:
    """Zero-cost self-hosted browser/scraping router with allowlist & local cache."""

    def __init__(
        self,
        *,
        crawl4ai_url: str | None = None,
        cache_dir: Path | None = None,
        allow_domains: set[str] | None = None,
        timeout: float = 25.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.crawl4ai_url = (crawl4ai_url or DEFAULT_CRAWL4AI_URL).rstrip("/")
        self.cache_dir = cache_dir
        self.allow_domains = {d.lower() for d in allow_domains} if allow_domains else None
        self.timeout = timeout
        self._client = client

    def _check_domain(self, url: str) -> None:
        _assert_safe_egress_url(url)
        if not self.allow_domains:
            return
        host = (urlparse(url).hostname or "").lower()
        if not any(host == d or host.endswith(f".{d}") for d in self.allow_domains):
            raise PermissionError(f"URL host {host!r} is outside allow_domains {sorted(self.allow_domains)}")

    def _cache_file(self, url: str) -> Path | None:
        if self.cache_dir is None:
            return None
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        return self.cache_dir / f"{key}.md"

    def _http(self) -> httpx.Client:
        if self._client is not None:
            return self._client

        def _redirect_guard(request: httpx.Request) -> None:
            _assert_safe_egress_url(str(request.url))

        return httpx.Client(
            timeout=self.timeout,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
            event_hooks={"request": [_redirect_guard]},
        )

    def _try_crawl4ai(self, url: str, *, css_selector: str | None = None) -> ScrapeResult | None:
        token = os.getenv("CRAWL4AI_API_TOKEN", "")
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        payload: dict[str, Any] = {"urls": [url], "priority": 5}
        if css_selector:
            payload["crawler_config"] = {"css_selector": css_selector}
        try:
            with self._http() as c:
                r = c.post(f"{self.crawl4ai_url}/crawl", json=payload, headers=headers, timeout=15.0)
                if r.status_code != 200:
                    return None
                data = r.json()
                results = data.get("results") or ([data] if "markdown" in data else [])
                if not results:
                    return None
                first = results[0]
                md = first.get("markdown")
                if isinstance(md, dict):
                    md = md.get("raw_markdown") or md.get("fit_markdown") or ""
                md_str = str(md or "").strip()
                if not md_str:
                    return None
                links_raw = first.get("links") or {}
                links = [
                    item["href"]
                    for bucket in (links_raw.get("internal", []), links_raw.get("external", []))
                    for item in bucket
                    if isinstance(item, dict) and item.get("href")
                ]
                return ScrapeResult(
                    url=str(first.get("url") or url),
                    markdown=md_str,
                    title=str((first.get("metadata") or {}).get("title") or ""),
                    backend="crawl4ai",
                    links=links[:200],
                    status_code=int(first.get("status_code") or 200),
                    content_sha256=hashlib.sha256(md_str.encode("utf-8")).hexdigest(),
                )
        except Exception:
            return None

    def _apply_system1_gate(
        self,
        res: ScrapeResult,
        system1_gate: Any,
    ) -> ScrapeResult:
        """Optionally invoke ``system1_gate`` keyed by ``res.content_sha256``."""
        if system1_gate is None:
            return res
        zone_b = _is_zone_b_cache_dir(self.cache_dir)
        decision = system1_gate(
            content_sha256=res.content_sha256,
            url=res.url,
            markdown=res.markdown,
            zone_b_only=zone_b,
            local_system1_url=LOCAL_SYSTEM1_URL if zone_b else None,
        )
        if isinstance(decision, dict):
            res.system1_decision = decision
        return res

    def scrape(
        self,
        url: str,
        *,
        css_selector: str | None = None,
        prefer_crawl4ai: bool = True,
        use_cache: bool = True,
        system1_gate: Any = None,
    ) -> ScrapeResult:
        self._check_domain(url)
        cfile = self._cache_file(url)
        if use_cache and cfile and cfile.is_file():
            md = cfile.read_text(encoding="utf-8")
            return self._apply_system1_gate(
                ScrapeResult(
                    url=url,
                    markdown=md,
                    backend="local_cache",
                    content_sha256=hashlib.sha256(md.encode("utf-8")).hexdigest(),
                ),
                system1_gate,
            )
        if prefer_crawl4ai and self._client is None:
            c4 = self._try_crawl4ai(url, css_selector=css_selector)
            if c4 is not None:
                if cfile:
                    cfile.parent.mkdir(parents=True, exist_ok=True)
                    cfile.write_text(c4.markdown, encoding="utf-8")
                return self._apply_system1_gate(c4, system1_gate)

        client = self._http()
        own = self._client is None
        try:
            resp = client.get(url)
            resp.raise_for_status()
            ctype = resp.headers.get("content-type", "").lower()
            if "html" in ctype or resp.text.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
                md, title, links = _html_to_markdown(resp.text, str(resp.url))
            else:
                md, title, links = resp.text.strip(), "", []
            if cfile:
                cfile.parent.mkdir(parents=True, exist_ok=True)
                cfile.write_text(md, encoding="utf-8")
            return self._apply_system1_gate(
                ScrapeResult(
                    url=str(resp.url),
                    markdown=md,
                    title=title,
                    backend="httpx",
                    links=links[:200],
                    status_code=resp.status_code,
                    content_sha256=hashlib.sha256(md.encode("utf-8")).hexdigest(),
                ),
                system1_gate,
            )
        finally:
            if own:
                client.close()

    def map_urls(self, seed_url: str, *, max_urls: int = 100) -> MapResult:
        """Discover URLs via sitemap.xml + page links (replaces Firecrawl /map)."""
        self._check_domain(seed_url)
        parsed = urlparse(seed_url)
        host = (parsed.hostname or "").lower()
        found: list[str] = []
        seen: set[str] = set()

        def _add(u: str) -> None:
            if u not in seen and len(found) < max_urls:
                h = (urlparse(u).hostname or "").lower()
                if h == host or h.endswith(f".{host}"):
                    seen.add(u)
                    found.append(u)

        # 1. Try sitemap.xml
        sitemap_url = f"{parsed.scheme}://{parsed.netloc}/sitemap.xml"
        client = self._http()
        own = self._client is None
        try:
            r = client.get(sitemap_url)
            if r.status_code == 200 and "<loc>" in r.text:
                for loc in re.findall(r"<loc>\s*(https?://[^<\s]+)\s*</loc>", r.text):
                    _add(loc)
        except Exception:
            pass
        finally:
            if own:
                client.close()

        # 2. Fall back / supplement with page links
        if len(found) < max_urls:
            page = self.scrape(seed_url, prefer_crawl4ai=False)
            _add(page.url)
            for ln in page.links:
                _add(ln)
        return MapResult(seed_url=seed_url, urls=found)

    def crawl(
        self,
        seed_url: str,
        *,
        max_depth: int = 1,
        max_pages: int = 20,
        system1_gate: Any = None,
    ) -> list[ScrapeResult]:
        """BFS crawl bounded by depth, page cap, and host allowlist."""
        self._check_domain(seed_url)
        seed_host = (urlparse(seed_url).hostname or "").lower()
        queue: deque[tuple[str, int]] = deque([(seed_url, 0)])
        visited: set[str] = set()
        results: list[ScrapeResult] = []
        while queue and len(results) < max_pages:
            url, depth = queue.popleft()
            if url in visited:
                continue
            visited.add(url)
            try:
                res = self.scrape(url, system1_gate=system1_gate)
            except Exception:
                continue
            results.append(res)
            if depth < max_depth:
                for ln in res.links:
                    h = (urlparse(ln).hostname or "").lower()
                    if ln not in visited and (h == seed_host or h.endswith(f".{seed_host}")):
                        queue.append((ln, depth + 1))
        return results
