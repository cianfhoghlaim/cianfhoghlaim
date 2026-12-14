"""Offline unit tests for `cianfhoghlaim.oss_browser` (Crawl4AI/Playwright/httpx router)."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from cianfhoghlaim.oss_browser import FirecrawlCompatClient, OssBrowserRouter


def _mock_client() -> httpx.Client:
    pages = {
        "https://example.edu/sitemap.xml": (
            200,
            "application/xml",
            "<urlset><url><loc>https://example.edu/courses/cs4423</loc></url></urlset>",
        ),
        "https://example.edu/": (
            200,
            "text/html",
            "<html><head><title>UoG</title></head><body><h1>Courses</h1>"
            "<a href='/courses/mp491'>MP491</a><script>evil()</script></body></html>",
        ),
        "https://example.edu/courses/mp491": (
            200,
            "text/html",
            "<html><head><title>MP491</title></head><body><p>Non-Linear Systems</p></body></html>",
        ),
    }

    def handler(req: httpx.Request) -> httpx.Response:
        code, ctype, body = pages.get(str(req.url), (404, "text/plain", "not found"))
        return httpx.Response(code, text=body, headers={"content-type": ctype})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_scrape_cache_and_allowlist(tmp_path: Path) -> None:
    router = OssBrowserRouter(
        cache_dir=tmp_path / "cache",
        allow_domains={"example.edu"},
        client=_mock_client(),
    )
    r1 = router.scrape("https://example.edu/", prefer_crawl4ai=False)
    assert r1.title == "UoG"
    assert "evil()" not in r1.markdown
    assert "# Courses" in r1.markdown
    assert "https://example.edu/courses/mp491" in r1.links

    # Second call hits local cache.
    r2 = router.scrape("https://example.edu/", prefer_crawl4ai=False)
    assert r2.backend == "local_cache"

    # Domain outside allowlist is rejected.
    with pytest.raises(PermissionError):
        router.scrape("https://blocked.example.com/", prefer_crawl4ai=False)


def test_map_crawl_and_firecrawl_compat() -> None:
    router = OssBrowserRouter(allow_domains={"example.edu"}, client=_mock_client())
    mapped = router.map_urls("https://example.edu/")
    assert "https://example.edu/courses/cs4423" in mapped.urls
    assert "https://example.edu/courses/mp491" in mapped.urls

    compat = FirecrawlCompatClient(router=router)
    crawled = compat.crawl_url("https://example.edu/", {"maxDepth": 1, "limit": 5})
    assert crawled["total"] == 2
    assert any("Non-Linear Systems" in d["markdown"] for d in crawled["data"])
