"""Multi-article blog, news & official publication feed fetcher (``blog_feed``).

Supports four discovery formats automatically:
  1. **RSS 2.0** (``<rss><channel><item>``)
  2. **Atom 1.0** (``<feed><entry>`` — e.g. ``gov.uk`` `.atom` feeds)
  3. **XML Sitemap** (``<urlset><url>`` filtered by ``source.url_prefix``)
  4. **HTML Blog / News Index** (auto-discovers ``<link rel="alternate" type="application/rss+xml|atom+xml">``
     when available, otherwise extracts article links matching ``source.url_prefix``)

For each discovered post (up to ``source.max_posts``), fetches the article body
when the feed only provides a short excerpt, strips nav/script/style chrome, and
emits :class:`Article` records for ``codeolas.articles`` + per-article Markdown
mirrors for CocoIndex 1.4 ``codeolas_chunks`` indexing.
"""

from __future__ import annotations

import hashlib
import html
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import httpx

from ..models import Article, Snapshot, Source
from . import FetchError, now

MAX_ARTICLE_CHARS = 80_000
MAX_DIGEST_CHARS = 160_000

_CHROME_RE = re.compile(
    r"<(script|style|noscript|svg|nav|footer|aside|iframe)\b[^>]*>.*?</\1>",
    re.S | re.I,
)
_HEADING_RE = re.compile(r"<h([1-4])\b[^>]*>(.*?)</h\1>", re.S | re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"[ \t\r\f\v]+")
_BLANKS_RE = re.compile(r"\n\s*\n+")
_ALT_FEED_RE = re.compile(
    r"""<link\b[^>]*rel=["'][^"']*alternate[^"']*["'][^>]*type=["']application/(?:rss|atom)\+xml["'][^>]*href=["']([^"']+)["']""",
    re.I,
)
_HREF_RE = re.compile(r"""<a\b[^>]*href=["']([^"'#]+)["'][^>]*>(.*?)</a>""", re.S | re.I)
_TITLE_TAG_RE = re.compile(r"<title\b[^>]*>(.*?)</title>", re.S | re.I)


@dataclass
class _FeedItem:
    title: str
    url: str
    published_at: str | None = None
    author: str | None = None
    summary: str | None = None
    body_html: str | None = None


def clean_html_to_markdown(raw_html: str) -> str:
    """Convert raw HTML to compact Markdown-friendly plain text."""
    text = _CHROME_RE.sub("\n", raw_html)
    text = _HEADING_RE.sub(
        lambda m: f"\n{'#' * int(m.group(1))} {_TAG_RE.sub('', m.group(2)).strip()}\n",
        text,
    )
    text = re.sub(r"<(p|div|li|br|tr|section|article)\b[^>]*>", "\n", text, flags=re.I)
    text = _TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = _WS_RE.sub(" ", text)
    lines = [ln.strip() for ln in text.splitlines()]
    joined = "\n".join(lines)
    return _BLANKS_RE.sub("\n\n", joined).strip()


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(elem: ET.Element, *names: str) -> str | None:
    wanted = {n.lower() for n in names}
    for child in elem:
        if _strip_ns(child.tag) in wanted:
            txt = "".join(child.itertext()).strip()
            if txt:
                return txt
    return None


def parse_xml_feed(xml_text: str, *, base_url: str, url_prefix: str | None = None) -> list[_FeedItem]:
    """Parse RSS 2.0, Atom 1.0, or XML Sitemap into normalized feed items."""
    try:
        root = ET.fromstring(xml_text.lstrip("\ufeff").strip())
    except ET.ParseError:
        return []

    root_tag = _strip_ns(root.tag)
    items: list[_FeedItem] = []

    if root_tag == "rss" or root_tag == "rdf":
        for item in root.iter():
            if _strip_ns(item.tag) != "item":
                continue
            link = _child_text(item, "link", "guid")
            title = _child_text(item, "title") or link or "Untitled"
            if not link or not link.startswith("http"):
                continue
            if url_prefix and url_prefix not in link:
                continue
            items.append(
                _FeedItem(
                    title=html.unescape(title).strip(),
                    url=link.strip(),
                    published_at=_child_text(item, "pubDate", "date", "published", "updated"),
                    author=_child_text(item, "creator", "author"),
                    summary=_child_text(item, "description"),
                    body_html=_child_text(item, "encoded", "content"),
                )
            )
        return items

    if root_tag == "feed":
        for entry in root:
            if _strip_ns(entry.tag) != "entry":
                continue
            link: str | None = None
            for child in entry:
                if _strip_ns(child.tag) == "link":
                    href = child.attrib.get("href")
                    rel = child.attrib.get("rel", "alternate")
                    if href and rel in {"alternate", ""}:
                        link = urljoin(base_url, href)
                        break
                    if href and link is None:
                        link = urljoin(base_url, href)
            if not link:
                continue
            if url_prefix and url_prefix not in link:
                continue
            title = _child_text(entry, "title") or link
            author_name = None
            for child in entry:
                if _strip_ns(child.tag) == "author":
                    author_name = _child_text(child, "name") or "".join(child.itertext()).strip()
                    break
            items.append(
                _FeedItem(
                    title=html.unescape(title).strip(),
                    url=link.strip(),
                    published_at=_child_text(entry, "published", "updated"),
                    author=author_name,
                    summary=_child_text(entry, "summary"),
                    body_html=_child_text(entry, "content"),
                )
            )
        return items

    if root_tag == "urlset":
        for url_el in root:
            if _strip_ns(url_el.tag) != "url":
                continue
            loc = _child_text(url_el, "loc")
            if not loc:
                continue
            if url_prefix and url_prefix not in loc:
                continue
            slug = urlparse(loc).path.rstrip("/").rsplit("/", 1)[-1].replace("-", " ").title() or loc
            items.append(
                _FeedItem(
                    title=slug,
                    url=loc.strip(),
                    published_at=_child_text(url_el, "lastmod"),
                )
            )
        items.sort(key=lambda i: i.published_at or "", reverse=True)
        return items

    return []


def extract_html_index_links(
    html_text: str, *, base_url: str, url_prefix: str | None = None
) -> tuple[str | None, list[_FeedItem]]:
    """Return `(discovered_rss_or_atom_url, html_article_links)` from an HTML blog/news index."""
    feed_match = _ALT_FEED_RE.search(html_text)
    alt_feed = urljoin(base_url, feed_match.group(1)) if feed_match else None

    base_parsed = urlparse(base_url)
    base_host = base_parsed.netloc.lower()
    base_path = base_parsed.path.rstrip("/")

    seen: set[str] = set()
    items: list[_FeedItem] = []
    for href, raw_label in _HREF_RE.findall(html_text):
        full_url = urljoin(base_url, html.unescape(href).strip())
        parsed = urlparse(full_url)
        if parsed.scheme not in {"http", "https"}:
            continue
        if parsed.netloc.lower() != base_host:
            continue
        norm_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")
        if norm_url == f"{base_parsed.scheme}://{base_parsed.netloc}{base_path}".rstrip("/"):
            continue
        if any(
            norm_url.lower().endswith(ext)
            for ext in (".png", ".jpg", ".jpeg", ".svg", ".css", ".js", ".ico", ".xml", ".json")
        ):
            continue
        if url_prefix:
            if url_prefix not in parsed.path and url_prefix not in full_url:
                continue
        elif base_path and not parsed.path.startswith(base_path + "/"):
            continue

        if norm_url in seen:
            continue
        label = _WS_RE.sub(" ", html.unescape(_TAG_RE.sub(" ", raw_label))).strip()
        if len(label) < 8:
            continue
        seen.add(norm_url)
        items.append(_FeedItem(title=label[:220], url=norm_url))
    return alt_feed, items


def _fetch_article_body(item: _FeedItem, client: httpx.Client) -> tuple[str, str]:
    """Return `(resolved_title, markdown_body)` for one feed item."""
    if item.body_html and len(item.body_html) >= 600:
        return item.title, clean_html_to_markdown(item.body_html)[:MAX_ARTICLE_CHARS]

    try:
        resp = client.get(item.url)
        if resp.status_code < 400 and resp.text:
            resolved_title = item.title
            if resolved_title == item.url or len(resolved_title) < 6:
                tm = _TITLE_TAG_RE.search(resp.text)
                if tm:
                    resolved_title = _WS_RE.sub(" ", html.unescape(_TAG_RE.sub("", tm.group(1)))).strip()
            body = clean_html_to_markdown(resp.text)[:MAX_ARTICLE_CHARS]
            if len(body) >= 120:
                return resolved_title, body
    except httpx.HTTPError:
        pass

    fallback = clean_html_to_markdown(item.body_html or item.summary or item.title)
    return item.title, fallback[:MAX_ARTICLE_CHARS]


def fetch(source: Source, client: httpx.Client) -> Snapshot:
    """Fetch a multi-article blog, news, or official publication feed."""
    resp = client.get(source.locator)
    if resp.status_code >= 400:
        raise FetchError(f"HTTP {resp.status_code} for {source.locator}")

    raw_text = resp.text
    ctype = (resp.headers.get("content-type") or "").lower()
    base_url = str(resp.url)
    feed_items: list[_FeedItem] = []

    if "xml" in ctype or "rss" in ctype or "atom" in ctype or raw_text.lstrip().startswith("<?xml"):
        feed_items = parse_xml_feed(raw_text, base_url=base_url, url_prefix=source.url_prefix)
    else:
        alt_feed, html_items = extract_html_index_links(
            raw_text, base_url=base_url, url_prefix=source.url_prefix
        )
        if alt_feed:
            try:
                alt_resp = client.get(alt_feed)
                if alt_resp.status_code < 400:
                    feed_items = parse_xml_feed(
                        alt_resp.text, base_url=str(alt_resp.url), url_prefix=source.url_prefix
                    )
            except httpx.HTTPError:
                pass
        if not feed_items:
            feed_items = html_items

    selected = feed_items[: max(1, source.max_posts)]
    taken = now()
    articles: list[Article] = []
    digest_lines: list[str] = [f"# {source.title}", f"Source URL: {base_url}", ""]

    for item in selected:
        title, body = _fetch_article_body(item, client)
        summary_text = clean_html_to_markdown(item.summary or "")[:500] if item.summary else body[:360]
        aid = hashlib.sha256(f"{source.id}\x00{item.url}".encode()).hexdigest()[:24]
        body_sha = hashlib.sha256(body.encode("utf-8", errors="replace")).hexdigest()[:24]
        art = Article(
            article_id=aid,
            source_id=source.id,
            domain=source.domain,
            sruth_vertical=source.sruth_vertical,
            title=title[:280],
            url=item.url,
            published_at=item.published_at,
            author=item.author,
            summary=summary_text,
            content=body,
            content_sha256=body_sha,
            fetched_at=taken,
        )
        articles.append(art)
        date_tag = f" ({art.published_at})" if art.published_at else ""
        digest_lines.append(f"## {art.title}{date_tag}")
        digest_lines.append(f"- URL: {art.url}")
        if art.summary:
            digest_lines.append(f"- Summary: {art.summary[:260]}")
        digest_lines.append("")

    if not articles:
        # Still record a clean page snapshot so temporary empty-link pages don't lose tracking
        fallback_text = clean_html_to_markdown(raw_text)[:MAX_DIGEST_CHARS]
        digest_text = fallback_text or f"# {source.title}\n\nNo articles matched."
        fp_src = digest_text
    else:
        digest_text = "\n".join(digest_lines).strip()[:MAX_DIGEST_CHARS]
        fp_src = "\n".join(f"{a.url}|{a.content_sha256}" for a in articles)

    fp = f"sha256:{hashlib.sha256(fp_src.encode('utf-8')).hexdigest()[:24]}"
    latest_label = articles[0].published_at or articles[0].title[:64] if articles else None

    return Snapshot(
        source_id=source.id,
        taken_at=taken,
        fingerprint=fp,
        version_label=latest_label,
        url=base_url,
        summary={
            "article_count": len(articles),
            "sruth_vertical": source.sruth_vertical,
            "latest_titles": [a.title for a in articles[:5]],
            "latest_urls": [a.url for a in articles[:5]],
        },
        content=digest_text,
        full_text=digest_text,
        articles=articles,
    )
