"""Drop-in compatibility shim retiring commercial FirecrawlApp calls.

Existing `dlt_sources/` and `agents/` modules that called
`FirecrawlApp().scrape_url(...)` / `.map_url(...)` / `.crawl_url(...)` can
instantiate `FirecrawlCompatClient` (backed by `OssBrowserRouter`: Crawl4AI
v0.9.x -> Playwright CDP -> cache-first httpx) with $0 cost and zero
`FIRECRAWL_API_KEY` dependency.
"""

from __future__ import annotations

from typing import Any

from .router import OssBrowserRouter


class FirecrawlCompatClient:
    """Drop-in replacement for `firecrawl.FirecrawlApp` backed by `OssBrowserRouter`."""

    def __init__(self, router: OssBrowserRouter | None = None, **_ignored: Any) -> None:
        self.router = router or OssBrowserRouter()

    def scrape_url(self, url: str, params: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
        res = self.router.scrape(url)
        return {
            "url": res.url,
            "markdown": res.markdown,
            "metadata": {"title": res.title, "statusCode": res.status_code, "backend": res.backend},
            "links": res.links,
        }

    def map_url(self, url: str, params: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
        limit = int((params or {}).get("limit") or kwargs.get("limit") or 100)
        res = self.router.map_urls(url, max_urls=limit)
        return {"status": "success", "links": res.urls, "backend": res.backend}

    def crawl_url(self, url: str, params: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
        limit = int((params or {}).get("limit") or kwargs.get("limit") or 15)
        depth = int((params or {}).get("maxDepth") or kwargs.get("max_depth") or 1)
        pages = self.router.crawl(url, max_depth=depth, max_pages=limit)
        return {
            "status": "completed",
            "total": len(pages),
            "data": [
                {"url": p.url, "markdown": p.markdown, "metadata": {"title": p.title, "backend": p.backend}}
                for p in pages
            ],
        }
