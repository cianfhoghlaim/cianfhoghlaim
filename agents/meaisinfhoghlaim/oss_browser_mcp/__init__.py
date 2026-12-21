"""OSS-First Crawl4AI `0.9.6` Browser & Corpus Surface (`agents.meaisinfhoghlaim.oss_browser_mcp`)."""
from __future__ import annotations

from .client import (
    BrowserAgentResponse,
    BrowserAskResponse,
    BrowserBatchResponse,
    BrowserCrawlResponse,
    BrowserDeveloperSearchResponse,
    BrowserDeveloperSearchResult,
    BrowserInteractResponse,
    BrowserMapResponse,
    BrowserMonitorCheck,
    BrowserMonitorCreate,
    BrowserParseResponse,
    BrowserResearchPaper,
    BrowserResearchSearchResponse,
    BrowserScrapeResponse,
    BrowserSearchResponse,
    BrowserSearchResult,
    OssBrowserMCPClient,
    use_firecrawl_fallback,
)
from .corpus import BuildResult, build_education_corpus, build_package_corpus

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
    "BuildResult",
    "OssBrowserMCPClient",
    "build_education_corpus",
    "build_package_corpus",
    "use_firecrawl_fallback",
]
