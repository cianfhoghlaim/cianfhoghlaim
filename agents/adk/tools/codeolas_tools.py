"""Google ADK 2.16+ tools exposing Códeolas + CocoIndex 1.4 search & freshness.

Plain typed Python functions are accepted directly by Google ADK ``Agent(tools=...)``.
Import ``CODEOLAS_ADK_TOOLS`` into any specialist agent (research, education_research,
bunchloch_research, tuatha curriculum/history agents).
"""

from __future__ import annotations

from typing import Any

from cianfhoghlaim.codeolas.mcp_server import (
    codeolas_clipping_freshness,
    codeolas_context_brief,
    codeolas_recent_articles,
    codeolas_search,
    codeolas_sync,
    codeolas_whats_new,
    leabharlann_brief,
    leabharlann_search,
)


def get_recent_codeolas_articles(
    days: float = 14.0,
    domain: str | None = None,
    limit: int = 12,
) -> list[dict[str, Any]]:
    """Return recent articles, blog posts, or YouTube feed entries tracked by Códeolas."""
    try:
        return codeolas_recent_articles(days=days, domain=domain, limit=limit)
    except Exception:
        return []


def get_codeolas_context_brief(
    topic: str,
    domain: str | None = None,
    limit: int = 6,
) -> str:
    """Return a concise grounded context brief from Códeolas docs, feeds, and YouTube sources."""
    try:
        return codeolas_context_brief(topic=topic, domain=domain, limit=limit)
    except Exception:
        return ""


def search_upstream_and_heritage(
    query: str,
    domain: str | None = None,
    search_upstream_code: bool = False,
    limit: int = 6,
) -> list[dict[str, Any]]:
    """Search Códeolas mirrored docs, Wikipedia lineage/history pages, or cloned upstream repos."""
    return codeolas_search(
        query=query,
        scope="code" if search_upstream_code else "docs",
        domain=domain,
        limit=limit,
        mode="hybrid",
    )


def get_upstream_whats_new(days: float = 7.0, domain: str | None = None) -> list[dict[str, Any]]:
    """Return upstream releases, commits, and doc changes detected by Códeolas in the last N days."""
    return codeolas_whats_new(days=days, domain=domain)


def check_lineage_clippings() -> list[dict[str, Any]]:
    """Check whether Déisi, Uí Liatháin, Dyfed, or other lineage Wikipedia clippings were edited upstream."""
    return codeolas_clipping_freshness()


def sync_codeolas_domain(domain: str = "software_stack") -> dict[str, Any]:
    """Trigger an incremental Códeolas sync + targeted CocoIndex 1.4 re-index for one domain."""
    return codeolas_sync(domain=domain, index=True)


CODEOLAS_ADK_TOOLS = [
    search_upstream_and_heritage,
    get_upstream_whats_new,
    check_lineage_clippings,
    sync_codeolas_domain,
    get_recent_codeolas_articles,
    get_codeolas_context_brief,
    leabharlann_search,
    leabharlann_brief,
]

__all__ = [
    "CODEOLAS_ADK_TOOLS",
    "check_lineage_clippings",
    "get_codeolas_context_brief",
    "get_recent_codeolas_articles",
    "get_upstream_whats_new",
    "search_upstream_and_heritage",
    "sync_codeolas_domain",
]
