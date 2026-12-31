"""Upstream Open-Source Package Blog & Changelog Monitor DLT Source (`dlt_sources.api_sources.upstream_blog`).

Ingests upstream package release & blog updates (dltHub, Dagster, CocoIndex,
DuckDB/DuckLake, Pydantic v2, Google ADK, Pangolin) from `stedding/ingest_queue/upstream_blog/`
when `USE_LOCAL_SCRAPES=true` or live Crawl4AI `0.9.6` (`site_crawler.scrape_url`) when online.
"""
from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt

from ..common.paths import get_repo_root
from ..common.site_crawler import scrape_url

UPSTREAM_BLOG_FEEDS: tuple[dict[str, str], ...] = (
    {"package": "dlt", "url": "https://dlthub.com/blog"},
    {"package": "dagster", "url": "https://dagster.io/blog"},
    {"package": "cocoindex", "url": "https://cocoindex.io/blogs"},
    {"package": "duckdb", "url": "https://duckdb.org/news/"},
    {"package": "structured", "url": "https://huggingface.co/blog"},
)


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").lower().strip() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _cache_dir() -> Path:
    return get_repo_root() / "stedding" / "ingest_queue" / "upstream_blog"


@dlt.resource(
    name="upstream_blog_posts",
    write_disposition="merge",
    primary_key="post_id",
)
def upstream_blog_posts(
    feeds: Sequence[dict[str, str]] = UPSTREAM_BLOG_FEEDS,
    ingested_at: dlt.sources.incremental[str] = dlt.sources.incremental(  # noqa: B008
        "ingested_at", initial_value="1970-01-01T00:00:00+00:00"
    ),
) -> Iterator[dict[str, Any]]:
    """Yield upstream package blog/changelog entries with incremental tracking."""
    _ = ingested_at
    now = datetime.now(UTC).isoformat()

    if _use_local_scrapes():
        cdir = _cache_dir()
        if cdir.is_dir():
            yielded = False
            for path in sorted(cdir.glob("*.json*")):
                try:
                    raw = path.read_text(encoding="utf-8")
                    rows = (
                        [json.loads(line) for line in raw.splitlines() if line.strip()]
                        if path.suffix == ".jsonl"
                        else [json.loads(raw)]
                    )
                except (OSError, json.JSONDecodeError):
                    continue
                for rec in rows:
                    if not isinstance(rec, dict):
                        continue
                    url = str(rec.get("url") or "")
                    pkg = str(rec.get("package") or path.stem)
                    pid = str(
                        rec.get("post_id")
                        or hashlib.sha256(f"{pkg}:{url}".encode()).hexdigest()[:16]
                    )
                    yielded = True
                    yield {
                        "post_id": pid,
                        "package": pkg,
                        "url": url,
                        "title": rec.get("title") or pkg,
                        "markdown": rec.get("markdown") or "",
                        "backend": "local_cache",
                        "ingested_at": rec.get("ingested_at") or now,
                    }
            if yielded:
                return

        for feed in feeds:
            pid = hashlib.sha256(f"{feed['package']}:{feed['url']}".encode()).hexdigest()[:16]
            yield {
                "post_id": pid,
                "package": feed["package"],
                "url": feed["url"],
                "title": f"{feed['package']} upstream feed",
                "markdown": "",
                "backend": "local_manifest",
                "ingested_at": now,
            }
        return

    for feed in feeds:
        page = scrape_url(feed["url"])
        pid = hashlib.sha256(f"{feed['package']}:{page.url}".encode()).hexdigest()[:16]
        yield {
            "post_id": pid,
            "package": feed["package"],
            "url": page.url or feed["url"],
            "title": page.title or feed["package"],
            "markdown": page.markdown or "",
            "backend": page.backend,
            "ingested_at": page.scraped_at or now,
        }


@dlt.source(name="upstream_blog")
def upstream_blog_source(
    feeds: Sequence[dict[str, str]] = UPSTREAM_BLOG_FEEDS,
):
    """Canonical `@dlt.source` for upstream package blog/changelog monitoring."""
    return upstream_blog_posts(feeds=feeds)


__all__ = ["UPSTREAM_BLOG_FEEDS", "upstream_blog_posts", "upstream_blog_source"]
