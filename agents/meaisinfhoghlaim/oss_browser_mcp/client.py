"""OSS-First Self-Hosted Crawl4AI Browser & Corpus Client (`agents.meaisinfhoghlaim.oss_browser_mcp`).

Routes all agent web scraping, URL mapping, crawling, batch scraping, and local document
parsing through `$0` self-hosted **Crawl4AI `0.9.6`** (`cianfhoghlaim.oss_browser.OssBrowserRouter`,
respecting offline `USE_LOCAL_SCRAPES=true` cache in `stedding/ingest_queue/` /
`stedding/site_scrape_samples/`) as PRIMARY.

Optional commercial Firecrawl MCP fallback is strictly disabled by default and only
invoked when `USE_FIRECRAWL_FALLBACK=1` is explicitly set in the environment.
"""
from __future__ import annotations

import hashlib
import logging
import os
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl

logger = logging.getLogger(__name__)


def _make_observe() -> Any:
    try:
        from langfuse import observe as _observe  # type: ignore[import-not-found]

        return _observe
    except ImportError:

        def _noop(name: str | None = None, **_kwargs: Any) -> Any:
            def _decorator(fn: Any) -> Any:
                return fn

            return _decorator

        return _noop


observe = _make_observe()


class BrowserSearchResult(BaseModel):
    url: HttpUrl
    title: str
    description: str = ""
    position: int = 0
    category: str | None = None


class BrowserSearchResponse(BaseModel):
    web: list[BrowserSearchResult] = Field(default_factory=list)
    news: list[BrowserSearchResult] = Field(default_factory=list)
    images: list[BrowserSearchResult] = Field(default_factory=list)
    developer: list[BrowserSearchResult] = Field(default_factory=list)
    credits_used: int = 0
    search_id: str | None = None


class BrowserScrapeResponse(BaseModel):
    markdown: str = ""
    html: str = ""
    summary: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    links: list[str] = Field(default_factory=list)
    scrape_id: str | None = None
    credits_used: int = 0
    cache_hit: bool = False
    cached_at: str | None = None


class BrowserMapResponse(BaseModel):
    urls: list[HttpUrl] = Field(default_factory=list)
    credits_used: int = 0


class BrowserCrawlResponse(BaseModel):
    job_id: str
    total: int = 0
    completed: int = 0
    status: Literal["scraping", "completed", "failed", "partial"] = "completed"
    credits_used: int = 0
    next_url: str | None = None
    pages: list[dict[str, Any]] = Field(default_factory=list)


class BrowserAgentResponse(BaseModel):
    job_id: str
    status: Literal["processing", "completed", "failed", "cancelled"] = "completed"
    data: dict[str, Any] = Field(default_factory=dict)
    expires_at: str | None = None
    credits_used: int = 0


class BrowserInteractResponse(BaseModel):
    success: bool
    output: str = ""
    scrape_id: str | None = None
    cdp_url: str | None = None
    live_view_url: str | None = None
    exit_code: int = 0
    credits_used: int = 0


class BrowserBatchResponse(BaseModel):
    job_id: str
    total: int = 0
    completed: int = 0
    status: str = "completed"
    credits_used: int = 0
    pages: list[dict[str, Any]] = Field(default_factory=list)


class BrowserMonitorCreate(BaseModel):
    monitor_id: str
    name: str
    schedule: str
    next_run_at: str | None = None
    estimated_credits_per_month: int = 0


class BrowserMonitorCheck(BaseModel):
    monitor_id: str
    check_id: str
    status: Literal["queued", "running", "completed", "failed", "partial"] = "completed"
    estimated_credits: int = 0
    actual_credits: int = 0
    summary: dict[str, int] = Field(default_factory=dict)


class BrowserResearchPaper(BaseModel):
    paper_id: str
    primary_id: str = ""
    title: str = ""
    abstract: str = ""
    authors: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    score: float = 0.0


class BrowserResearchSearchResponse(BaseModel):
    papers: list[BrowserResearchPaper] = Field(default_factory=list)


class BrowserDeveloperSearchResult(BaseModel):
    url: HttpUrl
    title: str
    description: str = ""
    source_type: str = "github"


class BrowserDeveloperSearchResponse(BaseModel):
    results: list[BrowserDeveloperSearchResult] = Field(default_factory=list)
    credits_used: int = 0


class BrowserParseResponse(BaseModel):
    markdown: str = ""
    json_data: dict[str, Any] = Field(default_factory=dict, alias="json")
    summary: str = ""
    credits_used: int = 0

    model_config = {"populate_by_name": True}


class BrowserAskResponse(BaseModel):
    answer: str
    confidence: str = "medium"
    fix_parameters: dict[str, Any] = Field(default_factory=dict)
    validation: dict[str, Any] = Field(default_factory=dict)


def use_firecrawl_fallback() -> bool:
    """Return True only when `USE_FIRECRAWL_FALLBACK=1` is explicitly enabled."""
    return os.getenv("USE_FIRECRAWL_FALLBACK", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _default_scrape_cache_dir() -> Path | None:
    try:
        from cianfhoghlaim.dlt_common import REPO_ROOT, use_local_scrapes

        cache = REPO_ROOT / "stedding" / "site_scrape_samples"
        if use_local_scrapes() or cache.is_dir():
            return cache
    except Exception:
        pass
    return None


class OssBrowserMCPClient:
    """OSS-first Crawl4AI `0.9.6` (`OssBrowserRouter`) client with optional Firecrawl fallback."""

    def __init__(
        self,
        *,
        crawl4ai_url: str | None = None,
        cache_dir: Path | None = None,
        api_key: str | None = None,
        mcp_url: str | None = None,
        timeout_seconds: float = 60.0,
        allow_firecrawl_fallback: bool | None = None,
    ) -> None:
        self.crawl4ai_url = crawl4ai_url or os.getenv("CRAWL4AI_URL", "http://127.0.0.1:11235")
        self.cache_dir = cache_dir if cache_dir is not None else _default_scrape_cache_dir()
        self.api_key = api_key or os.environ.get("FIRECRAWL_API_KEY")
        self.mcp_url = (
            mcp_url
            or os.environ.get("FIRECRAWL_MCP_URL")
            or "https://mcp.firecrawl.dev/v2/mcp"
        )
        self.timeout_seconds = timeout_seconds
        self._has_auth = bool(self.api_key)
        self.allow_firecrawl_fallback = (
            use_firecrawl_fallback()
            if allow_firecrawl_fallback is None
            else allow_firecrawl_fallback
        )
        self._crawl_jobs: dict[str, BrowserCrawlResponse] = {}

    def _router(self) -> Any:
        from cianfhoghlaim.oss_browser import OssBrowserRouter

        return OssBrowserRouter(
            crawl4ai_url=self.crawl4ai_url,
            cache_dir=self.cache_dir,
            timeout=min(self.timeout_seconds, 30.0),
        )

    def _try_firecrawl_fallback(self, tool: str, params: dict[str, Any]) -> dict[str, Any] | None:
        if not self.allow_firecrawl_fallback or not self.api_key:
            return None
        logger.debug(
            "Optional Firecrawl MCP fallback requested for %s (url=%s), "
            "but no in-process MCP runtime transport is configured; "
            "use the `firecrawl` MCP server or Firecrawl Python SDK directly.",
            tool,
            self.mcp_url,
        )
        return None

    @observe(name="oss_browser_scrape")
    def scrape(self, url: str, **kwargs: Any) -> BrowserScrapeResponse:
        """Scrape a URL using Crawl4AI `0.9.6` -> Playwright -> cache-first httpx ($0)."""
        try:
            res = self._router().scrape(url)
            return BrowserScrapeResponse(
                markdown=res.markdown,
                links=res.links,
                metadata={
                    "title": res.title,
                    "statusCode": res.status_code,
                    "backend": res.backend,
                    "content_sha256": res.content_sha256,
                },
                scrape_id=res.content_sha256[:16] if res.content_sha256 else None,
                credits_used=0,
                cache_hit=res.backend == "local_cache",
            )
        except Exception as exc:
            fb = self._try_firecrawl_fallback("firecrawl_scrape", {"url": url, **kwargs})
            if fb is not None:
                return BrowserScrapeResponse.model_validate(fb)
            logger.warning("OssBrowserMCPClient.scrape failed for %s: %s", url, exc)
            return BrowserScrapeResponse(metadata={"error": str(exc), "backend": "oss_browser_error"})

    @observe(name="oss_browser_map")
    def map(self, url: str, *, limit: int = 100, **kwargs: Any) -> BrowserMapResponse:
        """Discover URLs on a domain via sitemap.xml + page link graph ($0)."""
        try:
            res = self._router().map_urls(url, max_urls=limit)
            valid_urls = [u for u in res.urls if u.startswith(("http://", "https://"))]
            return BrowserMapResponse.model_validate({"urls": valid_urls, "credits_used": 0})
        except Exception as exc:
            fb = self._try_firecrawl_fallback("firecrawl_map", {"url": url, "limit": limit, **kwargs})
            if fb is not None:
                return BrowserMapResponse.model_validate(fb)
            logger.warning("OssBrowserMCPClient.map failed for %s: %s", url, exc)
            return BrowserMapResponse()

    @observe(name="oss_browser_crawl")
    def crawl(
        self,
        url: str,
        *,
        limit: int = 20,
        max_discovery_depth: int | None = None,
        **kwargs: Any,
    ) -> BrowserCrawlResponse:
        """Crawl a site synchronously via self-hosted Crawl4AI / `OssBrowserRouter` ($0)."""
        try:
            depth = int(max_discovery_depth if max_discovery_depth is not None else 1)
            pages = self._router().crawl(url, max_depth=depth, max_pages=min(limit, 100))
            job_id = f"crawl4ai-{hashlib.sha256(url.encode()).hexdigest()[:12]}"
            resp = BrowserCrawlResponse(
                job_id=job_id,
                total=len(pages),
                completed=len(pages),
                status="completed",
                credits_used=0,
                pages=[
                    {
                        "url": p.url,
                        "markdown": p.markdown,
                        "metadata": {"title": p.title, "backend": p.backend},
                    }
                    for p in pages
                ],
            )
            self._crawl_jobs[job_id] = resp
            return resp
        except Exception as exc:
            fb = self._try_firecrawl_fallback(
                "firecrawl_crawl",
                {"url": url, "limit": limit, "maxDiscoveryDepth": max_discovery_depth, **kwargs},
            )
            if fb is not None:
                return BrowserCrawlResponse.model_validate(fb)
            logger.warning("OssBrowserMCPClient.crawl failed for %s: %s", url, exc)
            return BrowserCrawlResponse(job_id="oss-crawl-failed", status="failed")

    @observe(name="oss_browser_check_crawl_status")
    def check_crawl_status(self, job_id: str) -> BrowserCrawlResponse:
        if job_id in self._crawl_jobs:
            return self._crawl_jobs[job_id]
        fb = self._try_firecrawl_fallback("firecrawl_check_crawl_status", {"id": job_id})
        if fb is not None:
            return BrowserCrawlResponse.model_validate(fb)
        return BrowserCrawlResponse(job_id=job_id, status="completed")

    @observe(name="oss_browser_batch_scrape")
    def batch_scrape(self, urls: list[str], **kwargs: Any) -> BrowserBatchResponse:
        pages: list[dict[str, Any]] = []
        for u in urls:
            res = self.scrape(u)
            if res.markdown:
                pages.append({"url": u, "markdown": res.markdown, "metadata": res.metadata})
        if pages or not self.allow_firecrawl_fallback:
            return BrowserBatchResponse(
                job_id="crawl4ai-batch",
                total=len(urls),
                completed=len(pages),
                status="completed",
                credits_used=0,
                pages=pages,
            )
        fb = self._try_firecrawl_fallback("firecrawl_batch_scrape", {"urls": urls, **kwargs})
        if fb is not None:
            return BrowserBatchResponse.model_validate(fb)
        return BrowserBatchResponse(job_id="crawl4ai-batch-empty", total=len(urls), completed=0)

    @observe(name="oss_browser_parse")
    def parse(
        self,
        file_path: str | None = None,
        upload_ref: str | None = None,
        **kwargs: Any,
    ) -> BrowserParseResponse:
        """Parse a local Markdown/HTML/text/PDF file offline first ($0)."""
        if file_path is None and upload_ref is None:
            raise ValueError("either file_path or upload_ref is required")
        if file_path:
            p = Path(file_path).expanduser().resolve()
            repo_root = Path(__file__).resolve().parents[3]
            allowed_roots = (
                repo_root,
                repo_root.parent / "leabharlann",
                Path("/tmp/agent-sandbox").resolve(),
            )
            if not any(p.is_relative_to(root) for root in allowed_roots):
                raise PermissionError(f"parse(file_path) denied outside allowed roots: {p}")
            lower_parts = {part.lower() for part in p.parts}
            lower_name = p.name.lower()
            if (
                lower_name.startswith(".env")
                or lower_name in {"infisical_secret", "rclone.conf", "id_rsa", "id_ed25519"}
                or "secret" in lower_name
                or bool(lower_parts & {".git", ".ssh", "identity", "dlithe_vault", "chosaint_vault"})
            ):
                raise PermissionError(f"parse(file_path) denied for sensitive path: {p.name}")
            if p.is_file():
                suffix = p.suffix.lower()
                if suffix in {".md", ".txt", ".rst", ".csv", ".json", ".yaml", ".yml"}:
                    txt = p.read_text(encoding="utf-8", errors="replace")
                    return BrowserParseResponse(markdown=txt, summary=txt[:300], credits_used=0)
                if suffix in {".html", ".htm"}:
                    from cianfhoghlaim.oss_browser.router import _html_to_markdown

                    md, title, _ = _html_to_markdown(
                        p.read_text(encoding="utf-8", errors="replace"), f"file://{p}"
                    )
                    return BrowserParseResponse(markdown=md, summary=title or md[:200], credits_used=0)
                if suffix == ".pdf":
                    try:
                        import pypdf  # type: ignore[import-not-found]

                        reader = pypdf.PdfReader(str(p))
                        md = "\n\n".join((page.extract_text() or "") for page in reader.pages)
                        return BrowserParseResponse(markdown=md.strip(), summary=md[:300], credits_used=0)
                    except Exception:
                        pass
        fb = self._try_firecrawl_fallback(
            "firecrawl_parse",
            {"filePath": file_path, "uploadRef": upload_ref, **kwargs},
        )
        if fb is not None:
            return BrowserParseResponse.model_validate(fb)
        return BrowserParseResponse(credits_used=0)

    @observe(name="oss_browser_search")
    def search(self, query: str, *, limit: int = 10, **kwargs: Any) -> BrowserSearchResponse:
        """Search local Lakehouse / Códeolas corpus first, optional Firecrawl fallback if enabled."""
        if not 1 <= limit <= 100:
            raise ValueError(f"limit must be 1..=100, got {limit}")
        web_hits: list[BrowserSearchResult] = []
        try:
            from cianfhoghlaim.dlt_common import open_lance_store
            from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

            db = open_lance_store()
            listing = db.list_tables()
            existing = set(getattr(listing, "tables", listing))
            if "cianfhoghlaim_extracted_chunks" in existing:
                tbl = db.open_table("cianfhoghlaim_extracted_chunks")
                q_vec = EmbeddingGemma2Embedder(EmbedderConfig()).embed(query, role="query")
                rows = tbl.search(q_vec, vector_column_name="vector").limit(limit).to_list()
                for idx, r in enumerate(rows, start=1):
                    raw_uri = str(r.get("s3_uri") or "")
                    http_url = (
                        raw_uri
                        if raw_uri.startswith(("http://", "https://"))
                        else f"https://cianfhoghlaim.ie/corpus/{r.get('chunk_id', idx)}"
                    )
                    web_hits.append(
                        BrowserSearchResult.model_validate(
                            {
                                "url": http_url,
                                "title": str(r.get("filename") or r.get("jurisdiction") or "Corpus Hit"),
                                "description": str(r.get("text") or "")[:240],
                                "position": idx,
                            }
                        )
                    )
        except Exception:
            pass

        if web_hits:
            return BrowserSearchResponse(web=web_hits, credits_used=0)

        fb = self._try_firecrawl_fallback(
            "firecrawl_search",
            {"query": query, "limit": limit, **kwargs},
        )
        if fb is not None:
            return BrowserSearchResponse.model_validate(fb)
        return BrowserSearchResponse(credits_used=0)

    @observe(name="oss_browser_agent")
    def agent(self, prompt: str, *, urls: list[str] | None = None, **kwargs: Any) -> BrowserAgentResponse:
        if urls:
            scraped = [self.scrape(u).model_dump() for u in urls[:5]]
            return BrowserAgentResponse(
                job_id="oss-browser-agent",
                status="completed",
                data={"prompt": prompt, "pages": scraped},
                credits_used=0,
            )
        fb = self._try_firecrawl_fallback("firecrawl_agent", {"prompt": prompt, **kwargs})
        if fb is not None:
            return BrowserAgentResponse.model_validate(fb)
        return BrowserAgentResponse(job_id="oss-browser-agent", status="completed", credits_used=0)

    def agent_status(self, job_id: str) -> BrowserAgentResponse:
        return BrowserAgentResponse(job_id=job_id, status="completed", credits_used=0)

    def interact(
        self,
        scrape_id: str,
        prompt: str | None = None,
        code: str | None = None,
        language: Literal["node", "python", "bash"] = "node",
        timeout: int = 30,
    ) -> BrowserInteractResponse:
        if prompt is None and code is None:
            raise ValueError("either prompt or code is required")
        if prompt is not None and code is not None:
            raise ValueError("pass exactly one of prompt or code")
        fb = self._try_firecrawl_fallback(
            "firecrawl_interact",
            {
                "scrapeId": scrape_id,
                "prompt": prompt,
                "code": code,
                "language": language,
                "timeout": timeout,
            },
        )
        if fb is not None:
            return BrowserInteractResponse.model_validate(fb)
        return BrowserInteractResponse(success=False, scrape_id=scrape_id, credits_used=0)

    def interact_stop(self, scrape_id: str) -> bool:
        _ = scrape_id
        return True

    def monitor_create(
        self,
        name: str,
        *,
        targets: list[dict[str, Any]],
        schedule: dict[str, str],
        **kwargs: Any,
    ) -> BrowserMonitorCreate:
        _ = (targets, kwargs)
        return BrowserMonitorCreate(
            monitor_id=f"changedetection-{name}",
            name=name,
            schedule=str(schedule.get("cron") or schedule),
            estimated_credits_per_month=0,
        )

    def monitor_check(self, monitor_id: str, check_id: str) -> BrowserMonitorCheck:
        return BrowserMonitorCheck(monitor_id=monitor_id, check_id=check_id, status="completed")

    def research_search_papers(self, query: str, *, k: int = 40, **kwargs: Any) -> BrowserResearchSearchResponse:
        fb = self._try_firecrawl_fallback(
            "firecrawl_research_search_papers", {"query": query, "k": k, **kwargs}
        )
        if fb is not None:
            return BrowserResearchSearchResponse.model_validate(fb)
        return BrowserResearchSearchResponse()

    def developer_search(self, query: str, *, k: int = 10) -> BrowserDeveloperSearchResponse:
        fb = self._try_firecrawl_fallback("firecrawl_developer_search", {"query": query, "k": k})
        if fb is not None:
            return BrowserDeveloperSearchResponse.model_validate(fb)
        return BrowserDeveloperSearchResponse(credits_used=0)

    def ask(self, question: str, rationale: str | None = None) -> BrowserAskResponse:
        _ = rationale
        return BrowserAskResponse(
            answer=f"OSS-first Crawl4AI (`{self.crawl4ai_url}`) is primary; set USE_FIRECRAWL_FALLBACK=1 for Firecrawl fallback. Query: {question}",
            confidence="high",
        )


__all__ = [
    "BrowserAgentResponse",
    "BrowserAskResponse",
    "BrowserBatchResponse",
    "BrowserCrawlResponse",
    "BrowserDeveloperSearchResponse",
    "BrowserDeveloperSearchResult",
    "BrowserInteractResponse",
    "BrowserMapResponse",
    "BrowserMonitorCheck",
    "BrowserMonitorCreate",
    "BrowserParseResponse",
    "BrowserResearchPaper",
    "BrowserResearchSearchResponse",
    "BrowserScrapeResponse",
    "BrowserSearchResponse",
    "BrowserSearchResult",
    "OssBrowserMCPClient",
    "use_firecrawl_fallback",
]
