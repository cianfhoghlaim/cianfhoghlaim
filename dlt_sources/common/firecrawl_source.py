import dlt

"""
Shared Firecrawl utilities for web scraping across nations.

Provides a consistent interface for crawling and scraping
educational websites using Firecrawl or self-hosted browser stack.

The adapter pattern allows seamless fallback:
1. Self-hosted browser stack (via sruth-browser client when BROWSER_API_URL is set) - $0 cost
2. Open-source browser router (`cianfhoghlaim.oss_browser.OssBrowserRouter`: Crawl4AI v0.9.x -> Playwright CDP -> httpx) - $0 cost
3. Firecrawl API - opt-in paid fallback (only when FIRECRAWL_API_KEY is set AND USE_FIRECRAWL_FALLBACK=1, or oss-browser is unavailable)

Set BROWSER_API_URL to use the legacy sruth-browser server, or leave unset to use
`OssBrowserRouter` (default).
"""

import asyncio
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt_sources
import structlog

logger = structlog.get_logger(__name__)


# Client type flag for determining which backend is active
_active_client_type: str | None = None


def get_browser_client():
    """Get BrowserClient if sruth-browser is available and BROWSER_API_URL is set."""
    browser_url = os.getenv("BROWSER_API_URL")
    if not browser_url:
        return None

    try:
        from bonneagar.stacks.browser.sruth_browser import BrowserClient

        return BrowserClient(base_url=browser_url)
    except ImportError:
        logger.debug("sruth_browser_not_installed")
        return None


def get_oss_browser_router():
    """Get `OssBrowserRouter` from `cianfhoghlaim.oss_browser` if importable."""
    try:
        from cianfhoghlaim.oss_browser import OssBrowserRouter

        return OssBrowserRouter()
    except ImportError:
        logger.debug("oss_browser_not_installed")
        return None


def _firecrawl_fallback_enabled() -> bool:
    """True when the user explicitly opts into paid Firecrawl fallback."""
    return os.getenv("USE_FIRECRAWL_FALLBACK", "").lower().strip() in {"1", "true", "yes", "on"}


def get_firecrawl_client():
    """Get Firecrawl client, handling import gracefully."""
    try:
        from firecrawl import FirecrawlApp

        api_key = os.getenv("FIRECRAWL_API_KEY")
        if not api_key:
            return None
        return FirecrawlApp(api_key=api_key)
    except ImportError:
        return None


def get_scraper_client():
    """Get the best available scraper client.

    Priority:
    1. BrowserClient (sruth-browser, when BROWSER_API_URL is set, $0)
    2. OssBrowserRouter (Crawl4AI v0.9.x -> Playwright CDP -> httpx, $0)
    3. FirecrawlApp (paid API, opt-in via USE_FIRECRAWL_FALLBACK=1 or when oss-browser is unavailable)

    Returns:
        Tuple of (client, client_type) where client_type is 'browser', 'oss_browser', or 'firecrawl'
    """
    global _active_client_type

    # Try sruth-browser client first if explicitly configured
    browser = get_browser_client()
    if browser:
        _active_client_type = "browser"
        return browser, "browser"

    # Prefer $0 self-hosted OssBrowserRouter by default
    if not _firecrawl_fallback_enabled():
        oss_router = get_oss_browser_router()
        if oss_router is not None:
            _active_client_type = "oss_browser"
            return oss_router, "oss_browser"

    # Opt-in paid Firecrawl fallback
    firecrawl = get_firecrawl_client()
    if firecrawl:
        _active_client_type = "firecrawl"
        return firecrawl, "firecrawl"

    # Final fallback: OssBrowserRouter even if USE_FIRECRAWL_FALLBACK=1 without a key
    oss_router = get_oss_browser_router()
    if oss_router is not None:
        _active_client_type = "oss_browser"
        return oss_router, "oss_browser"

    _active_client_type = None
    return None, None


def scrape_page(url: str, formats: list[str] | None = None) -> dict[str, Any]:
    """
    Scrape a single page using BrowserClient (preferred) or Firecrawl (fallback).

    Args:
        url: URL to scrape
        formats: Output formats (default: ["markdown", "links"])

    Returns:
        Scraped page data with metadata
    """
    formats = formats or ["markdown", "links"]
    client, client_type = get_scraper_client()

    if not client:
        return {
            "url": url,
            "status": "client_unavailable",
            "scraped_at": datetime.now(UTC).isoformat(),
        }

    try:
        if client_type == "browser":
            # Use BrowserClient (async)
            from bonneagar.stacks.browser.sruth_browser import ExtractionFormat

            format_map = {
                "markdown": ExtractionFormat.MARKDOWN,
                "html": ExtractionFormat.HTML,
                "links": ExtractionFormat.LINKS,
                "json": ExtractionFormat.JSON,
            }
            extraction_formats = [format_map.get(f, ExtractionFormat.MARKDOWN) for f in formats]

            async def _scrape():
                async with client:
                    return await client.scrape(url, formats=extraction_formats)

            result = asyncio.run(_scrape())

            return {
                "url": result.url,
                "title": result.metadata.get("title") if result.metadata else None,
                "description": result.metadata.get("description") if result.metadata else None,
                "markdown": result.content.get("markdown"),
                "html": result.content.get("html"),
                "links": result.content.get("links", []),
                "language": result.metadata.get("language") if result.metadata else None,
                "status": "success",
                "backend": client_type,
                "scraped_at": datetime.now(UTC).isoformat(),
            }
        elif client_type == "oss_browser":
            res = client.scrape(url)
            return {
                "url": res.url,
                "title": res.title or None,
                "description": None,
                "markdown": res.markdown,
                "html": None,
                "links": res.links,
                "language": None,
                "status": "success",
                "backend": res.backend,
                "scraped_at": datetime.now(UTC).isoformat(),
            }
        else:
            # Use Firecrawl (sync). Same v1->v2 SDK shift as crawl_website()
            # below: scrape() (not scrape_url(params=...)) takes flat
            # kwargs and returns a pydantic Document, not a raw dict.
            doc = client.scrape(url, formats=formats)
            metadata = doc.metadata

            return {
                "url": metadata.url if metadata else url,
                "title": metadata.title if metadata else None,
                "description": metadata.description if metadata else None,
                "markdown": doc.markdown,
                "html": doc.html,
                "links": doc.links or [],
                "language": metadata.language if metadata else None,
                "status": "success",
                "backend": client_type,
                "scraped_at": datetime.now(UTC).isoformat(),
            }
    except (RuntimeError, ConnectionError, TimeoutError, ValueError) as e:
        logger.warning("scrape_failed", url=url, backend=client_type, error=str(e))
        return {
            "url": url,
            "error": str(e),
            "status": "error",
            "backend": client_type,
            "scraped_at": datetime.now(UTC).isoformat(),
        }


def crawl_website(
    base_url: str,
    include_paths: list[str] | None = None,
    exclude_paths: list[str] | None = None,
    max_pages: int = 100,
    max_depth: int = 3,
    formats: list[str] | None = None,
) -> Iterator[dict[str, Any]]:
    """
    Crawl a website using BrowserClient (preferred) or Firecrawl (fallback).

    Args:
        base_url: Starting URL for crawl
        include_paths: URL paths to include (glob patterns)
        exclude_paths: URL paths to exclude (glob patterns)
        max_pages: Maximum pages to crawl
        max_depth: Maximum crawl depth
        formats: Output formats (default: ["markdown", "links"])

    Yields:
        Crawled page data
    """
    formats = formats or ["markdown", "links"]
    client, client_type = get_scraper_client()

    if not client:
        yield {
            "url": base_url,
            "status": "client_unavailable",
            "crawled_at": datetime.now(UTC).isoformat(),
        }
        return

    try:
        if client_type == "browser":
            # Use BrowserClient: discover URLs then batch scrape
            from bonneagar.stacks.browser.sruth_browser import ExtractionFormat

            format_map = {
                "markdown": ExtractionFormat.MARKDOWN,
                "html": ExtractionFormat.HTML,
                "links": ExtractionFormat.LINKS,
                "json": ExtractionFormat.JSON,
            }
            extraction_formats = [format_map.get(f, ExtractionFormat.MARKDOWN) for f in formats]

            async def _crawl():
                async with client:
                    # Discover URLs first
                    urls = await client.discover_site(base_url, max_urls=max_pages)

                    # Filter URLs by include/exclude paths
                    filtered_urls = []
                    for url in urls:
                        # Check include paths
                        if include_paths:
                            matches_include = any(p in url for p in include_paths)
                            if not matches_include:
                                continue

                        # Check exclude paths
                        if exclude_paths:
                            matches_exclude = any(p in url for p in exclude_paths)
                            if matches_exclude:
                                continue

                        filtered_urls.append(url)

                    # Batch scrape filtered URLs
                    results = await client.batch_scrape(
                        filtered_urls[:max_pages],
                        formats=extraction_formats,
                    )
                    return results

            results = asyncio.run(_crawl())

            for result in results:
                yield {
                    "url": result.url,
                    "title": result.metadata.get("title") if result.metadata else None,
                    "description": result.metadata.get("description") if result.metadata else None,
                    "markdown": result.content.get("markdown"),
                    "links": result.content.get("links", []),
                    "language": result.metadata.get("language") if result.metadata else None,
                    "status": "success",
                    "backend": client_type,
                    "crawled_at": datetime.now(UTC).isoformat(),
                }
        elif client_type == "oss_browser":
            pages = client.crawl(base_url, max_depth=max_depth, max_pages=max_pages)
            for page in pages:
                if include_paths and not any(p in page.url for p in include_paths):
                    continue
                if exclude_paths and any(p in page.url for p in exclude_paths):
                    continue
                yield {
                    "url": page.url,
                    "title": page.title or None,
                    "description": None,
                    "markdown": page.markdown,
                    "links": page.links,
                    "language": None,
                    "status": "success",
                    "backend": page.backend,
                    "crawled_at": datetime.now(UTC).isoformat(),
                }
        else:
            # Use Firecrawl (sync). The installed SDK (firecrawl>=4.31) is the
            # v2 client: crawl() takes flat kwargs (limit/max_discovery_depth/
            # include_paths/exclude_paths), not the old crawl_url(url,
            # params={...}) dict + camelCase-key shape, and returns a
            # pydantic CrawlJob (data: list[Document]) rather than a raw
            # dict with dict pages — client.crawl_url(params=...) raised
            # `TypeError: unexpected keyword argument 'params'` before this
            # fix, which was silently masked whenever the client itself was
            # unavailable (client_unavailable path never reaches this code).
            crawl_job = client.crawl(
                base_url,
                limit=max_pages,
                max_discovery_depth=max_depth,
                include_paths=include_paths,
                exclude_paths=exclude_paths,
                formats=formats,
            )

            for doc in crawl_job.data:
                metadata = doc.metadata
                yield {
                    "url": metadata.url if metadata else None,
                    "title": metadata.title if metadata else None,
                    "description": metadata.description if metadata else None,
                    "markdown": doc.markdown,
                    "links": doc.links or [],
                    "language": metadata.language if metadata else None,
                    "status": "success",
                    "backend": client_type,
                    "crawled_at": datetime.now(UTC).isoformat(),
                }
    except (RuntimeError, ConnectionError, TimeoutError, ValueError) as e:
        logger.warning("crawl_failed", url=base_url, backend=client_type, error=str(e))
        yield {
            "url": base_url,
            "error": str(e),
            "status": "error",
            "backend": client_type,
            "crawled_at": datetime.now(UTC).isoformat(),
        }


def map_urls(
    base_url: str,
    search: str | None = None,
    max_urls: int = 1000,
) -> Iterator[str]:
    """
    Map all URLs on a website using BrowserClient (preferred) or Firecrawl (fallback).

    Args:
        base_url: Website to map
        search: Optional search filter
        max_urls: Maximum URLs to return

    Yields:
        Discovered URLs
    """
    client, client_type = get_scraper_client()

    if not client:
        return

    try:
        if client_type == "browser":
            # Use BrowserClient (async)
            async def _map():
                async with client:
                    urls = await client.discover_site(base_url, max_urls=max_urls)
                    # Filter by search term if provided
                    if search:
                        urls = [u for u in urls if search.lower() in u.lower()]
                    return urls

            urls = asyncio.run(_map())
            yield from urls
        elif client_type == "oss_browser":
            res = client.map_urls(base_url, max_urls=max_urls)
            urls = res.urls
            if search:
                urls = [u for u in urls if search.lower() in u.lower()]
            yield from urls
        else:
            # Use Firecrawl (sync). Prefer v2 `map(url, limit=..., search=...)`
            # over legacy v1 `map_url(url, params=...)` which fails on firecrawl>=4.31.
            if hasattr(client, "map"):
                kwargs: dict[str, Any] = {"limit": max_urls}
                if search:
                    kwargs["search"] = search
                result = client.map(base_url, **kwargs)
                links = getattr(result, "links", None)
                if links is None and isinstance(result, dict):
                    links = result.get("links", [])
                for item in links or []:
                    yield item.url if hasattr(item, "url") else str(item)
            else:
                params: dict[str, Any] = {"limit": max_urls}
                if search:
                    params["search"] = search
                result = client.map_url(base_url, params=params)
                yield from result.get("links", [])
    except (RuntimeError, ConnectionError, TimeoutError, ValueError) as e:
        logger.warning("map_failed", url=base_url, backend=client_type, error=str(e))
        return


def create_firecrawl_source(
    source_name: str,
    base_url: str,
    include_paths: list[str] | None = None,
    exclude_paths: list[str] | None = None,
    max_pages: int = 100,
    max_depth: int = 3,
    resource_name: str = "pages",
):
    """
    Create a DLT source from Firecrawl configuration.

    Args:
        source_name: Name for the DLT source
        base_url: Starting URL for crawl
        include_paths: URL paths to include
        exclude_paths: URL paths to exclude
        max_pages: Maximum pages to crawl
        max_depth: Maximum crawl depth
        resource_name: Name for the pages resource

    Returns:
        DLT source function
    """

    @dlt.source(name=source_name)
    def firecrawl_source():
        @dlt.resource(
            name=resource_name,
            write_disposition="merge",
            primary_key=["url"],
        )
        def pages():
            yield from crawl_website(
                base_url=base_url,
                include_paths=include_paths,
                exclude_paths=exclude_paths,
                max_pages=max_pages,
                max_depth=max_depth,
            )

        return pages

    return firecrawl_source
