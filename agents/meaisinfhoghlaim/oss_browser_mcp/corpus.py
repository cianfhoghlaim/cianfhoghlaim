"""OSS-first Crawl4AI corpus builder (`agents.meaisinfhoghlaim.oss_browser_mcp.corpus`)."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from .client import OssBrowserMCPClient

logger = logging.getLogger(__name__)


def _get_con() -> Any:
    try:
        # Return an open DuckDB connection with DuckLake attached when available
        import duckdb

        from cianfhoghlaim.dlt_common import lakehouse_connection

        con = duckdb.connect(":memory:")
        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=False) as _:
            pass
        return con
    except Exception:
        import duckdb

        return duckdb.connect(":memory:")


@dataclass(frozen=True)
class BuildResult:
    """Outcome of a Crawl4AI / OSS-browser corpus build."""

    package: str
    pages_fetched: int
    docs_inserted: int
    chunks_inserted: int
    credits_used: int = 0
    status: str = "completed"
    error_message: str | None = None


def build_package_corpus(
    package: str,
    *,
    scrape_options: dict[str, Any] | None = None,
    crawl4ai_url: str | None = None,
    mcp_url: str | None = None,
    max_credits: int = 0,
) -> BuildResult:
    """Build or refresh a software package documentation corpus via Crawl4AI (`$0`)."""
    _ = (scrape_options, max_credits)
    from notebooks._shared.firecrawl_corpus_loader import (
        PACKAGE_WHITELIST,
        init_schemas,
        load_crawl_result,
    )

    if package not in PACKAGE_WHITELIST:
        raise ValueError(f"package {package!r} is not in PACKAGE_WHITELIST")

    cfg = PACKAGE_WHITELIST[package]
    client = OssBrowserMCPClient(crawl4ai_url=crawl4ai_url, mcp_url=mcp_url)
    con = _get_con()
    init_schemas(con)

    crawl = client.crawl(cfg["mcp_url"], limit=int(cfg.get("limit", 25)))
    if crawl.status != "completed":
        return BuildResult(
            package=package,
            pages_fetched=0,
            docs_inserted=0,
            chunks_inserted=0,
            credits_used=crawl.credits_used,
            status="failed",
            error_message=f"crawl status: {crawl.status}",
        )

    load = load_crawl_result(
        con,
        package=package,
        crawl_result={"data": crawl.pages, "creditsUsed": 0},
        pipeline=f"corpus:build:{package}",
        scraped_via="crawl4ai_oss_browser",
    )
    return BuildResult(
        package=package,
        pages_fetched=len(crawl.pages),
        docs_inserted=load.docs_inserted,
        chunks_inserted=load.chunks_inserted,
        credits_used=0,
    )


def build_education_corpus(
    education_key: str,
    *,
    scrape_options: dict[str, Any] | None = None,
) -> BuildResult:
    """Build or refresh an education domain corpus via Crawl4AI (`$0`)."""
    _ = scrape_options
    from notebooks._shared.firecrawl_corpus_loader import (
        EDUCATION_WHITELIST,
        init_schemas,
        load_crawl_result,
    )

    if education_key not in EDUCATION_WHITELIST:
        raise ValueError(f"education_key {education_key!r} is not in EDUCATION_WHITELIST")

    cfg = EDUCATION_WHITELIST[education_key]
    client = OssBrowserMCPClient()
    con = _get_con()
    init_schemas(con)

    crawl = client.crawl(cfg["mcp_url"], limit=50)
    if crawl.status != "completed":
        return BuildResult(
            package=education_key,
            pages_fetched=0,
            docs_inserted=0,
            chunks_inserted=0,
            credits_used=crawl.credits_used,
            status="failed",
            error_message=f"crawl status: {crawl.status}",
        )

    load = load_crawl_result(
        con,
        package=education_key,
        crawl_result={"data": crawl.pages, "creditsUsed": 0},
        pipeline=f"corpus:build:education:{education_key}",
        scraped_via="crawl4ai_oss_browser",
    )
    return BuildResult(
        package=education_key,
        pages_fetched=len(crawl.pages),
        docs_inserted=load.docs_inserted,
        chunks_inserted=load.chunks_inserted,
        credits_used=0,
    )


__all__ = ["BuildResult", "build_education_corpus", "build_package_corpus"]
