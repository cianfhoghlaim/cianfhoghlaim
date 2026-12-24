"""Backward-compatible Crawl4AI-first browser client (`agents.meaisinfhoghlaim.firecrawl_mcp.client`).

Refactored to OSS-first self-hosted **Crawl4AI `0.9.6`** (`cianfhoghlaim.oss_browser.OssBrowserRouter`)
via `agents.meaisinfhoghlaim.oss_browser_mcp.OssBrowserMCPClient`. Commercial Firecrawl MCP
is strictly optional and only used when `USE_FIRECRAWL_FALLBACK=1` is set.
"""
from __future__ import annotations

import os

from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserAgentResponse as FirecrawlAgentResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserAskResponse as FirecrawlAskResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserBatchResponse as FirecrawlBatchResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserCrawlResponse as FirecrawlCrawlResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserDeveloperSearchResponse as FirecrawlDeveloperSearchResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserDeveloperSearchResult as FirecrawlDeveloperSearchResult,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserInteractResponse as FirecrawlInteractResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserMapResponse as FirecrawlMapResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserMonitorCheck as FirecrawlMonitorCheck,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserMonitorCreate as FirecrawlMonitorCreate,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserParseResponse as FirecrawlParseResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserResearchPaper as FirecrawlResearchPaper,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserResearchSearchResponse as FirecrawlResearchSearchResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserScrapeResponse as FirecrawlScrapeResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserSearchResponse as FirecrawlSearchResponse,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    BrowserSearchResult as FirecrawlSearchResult,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    OssBrowserMCPClient as FirecrawlMCPClient,
)
from agents.meaisinfhoghlaim.oss_browser_mcp.client import (
    use_firecrawl_fallback,
)

KEYLESS_TOOLS: frozenset[str] = frozenset(
    {"firecrawl_search", "firecrawl_scrape", "firecrawl_parse"}
)

AUTHENTICATED_TOOLS: frozenset[str] = frozenset(
    {
        "firecrawl_map",
        "firecrawl_crawl",
        "firecrawl_check_crawl_status",
        "firecrawl_agent",
        "firecrawl_agent_status",
        "firecrawl_interact",
        "firecrawl_interact_stop",
        "firecrawl_batch_scrape",
        "firecrawl_check_batch_status",
        "firecrawl_monitor_create",
        "firecrawl_monitor_list",
        "firecrawl_monitor_get",
        "firecrawl_monitor_update",
        "firecrawl_monitor_delete",
        "firecrawl_monitor_run",
        "firecrawl_monitor_checks_list",
        "firecrawl_monitor_check",
        "firecrawl_research_search_papers",
        "firecrawl_research_inspect_paper",
        "firecrawl_research_read_paper",
        "firecrawl_research_related_papers",
        "firecrawl_research_search_github",
        "firecrawl_developer_search",
        "firecrawl_ask",
        "firecrawl_search_feedback",
        "firecrawl_feedback",
    }
)


def tools_available(api_key: str | None = None) -> dict[str, frozenset[str]]:
    """Return tool availability surface (Crawl4AI provides scrape/map/crawl/parse keyless)."""
    key = api_key or os.environ.get("FIRECRAWL_API_KEY")
    oss_tools = KEYLESS_TOOLS | {
        "firecrawl_map",
        "firecrawl_crawl",
        "firecrawl_check_crawl_status",
        "firecrawl_batch_scrape",
    }
    return {
        "keyless": oss_tools,
        "authenticated": (KEYLESS_TOOLS | AUTHENTICATED_TOOLS) if (key and use_firecrawl_fallback()) else oss_tools,
        "all": KEYLESS_TOOLS | AUTHENTICATED_TOOLS,
    }


__all__ = [
    "AUTHENTICATED_TOOLS",
    "KEYLESS_TOOLS",
    "FirecrawlAgentResponse",
    "FirecrawlAskResponse",
    "FirecrawlBatchResponse",
    "FirecrawlCrawlResponse",
    "FirecrawlDeveloperSearchResponse",
    "FirecrawlDeveloperSearchResult",
    "FirecrawlInteractResponse",
    "FirecrawlMCPClient",
    "FirecrawlMapResponse",
    "FirecrawlMonitorCheck",
    "FirecrawlMonitorCreate",
    "FirecrawlParseResponse",
    "FirecrawlResearchPaper",
    "FirecrawlResearchSearchResponse",
    "FirecrawlScrapeResponse",
    "FirecrawlSearchResponse",
    "FirecrawlSearchResult",
    "tools_available",
    "use_firecrawl_fallback",
]
