"""100% open-source self-hosted browser stack router (Crawl4AI + Playwright + cache-first HTTP)."""

from .compat import FirecrawlCompatClient
from .router import MapResult, OssBrowserRouter, ScrapeResult

__all__ = ["FirecrawlCompatClient", "MapResult", "OssBrowserRouter", "ScrapeResult"]
