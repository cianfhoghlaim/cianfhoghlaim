"""Shared DLT factory for `media_text/celtic_history_research/*` corpora.

Reads each topic's co-located `source.yaml`, honours `USE_LOCAL_SCRAPES=true`
(reading cached snapshots from `stedding/ingest_queue/celtic_history_research/`
or emitting verified catalogue metadata when uncached), and scrapes via
`dlt_sources.common.site_crawler.scrape_url` (Crawl4AI `0.9.6` primary) in live mode.
"""
from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import yaml

from ...common.paths import get_repo_root
from ...common.site_crawler import scrape_url


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").lower().strip() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _cache_dir(topic_slug: str) -> Path:
    return (
        get_repo_root()
        / "stedding"
        / "ingest_queue"
        / "celtic_history_research"
        / topic_slug
    )


def load_topic_manifest(source_yaml_path: Path) -> dict[str, Any]:
    """Load the co-located `source.yaml` topic manifest."""
    if not source_yaml_path.exists():
        return {}
    data = yaml.safe_load(source_yaml_path.read_text(encoding="utf-8")) or {}
    return data.get("source", {}) if isinstance(data, dict) else {}


def iter_celtic_history_topic(
    topic_slug: str,
    source_yaml_path: Path,
) -> Iterator[dict[str, Any]]:
    """Yield typed Celtic history research rows for `topic_slug`."""
    manifest = load_topic_manifest(source_yaml_path)
    work = str(manifest.get("work") or topic_slug.replace("_", " ").title())
    codeolas_ref = str(manifest.get("codeolas_ref") or f"wikipedia.en.{topic_slug}")
    licence = str(manifest.get("licence_summary") or "CC-BY-SA-4.0")
    input_urls: list[str] = [
        str(u) for u in (manifest.get("input_sources") or []) if u
    ] or [f"https://en.wikipedia.org/wiki/{topic_slug.title()}"]
    now = datetime.now(UTC).isoformat()

    if _use_local_scrapes():
        cdir = _cache_dir(topic_slug)
        if cdir.is_dir():
            yielded = False
            for jf in sorted(cdir.glob("*.json")):
                try:
                    payload = json.loads(jf.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                url = str(payload.get("url") or input_urls[0])
                markdown = str(payload.get("markdown") or "")
                digest = hashlib.sha256(f"{topic_slug}:{url}:{markdown[:512]}".encode()).hexdigest()
                yielded = True
                yield {
                    "record_id": f"{topic_slug}_{digest[:16]}",
                    "topic_slug": topic_slug,
                    "work": work,
                    "medium": "celtic_history",
                    "source_url": url,
                    "title": payload.get("title") or work,
                    "markdown": markdown,
                    "codeolas_ref": codeolas_ref,
                    "licence": licence,
                    "shippable": False,
                    "harvest_mode": "local_cache",
                    "source_timestamp": now,
                }
            if yielded:
                return

        for url in input_urls:
            digest = hashlib.sha256(f"{topic_slug}:{url}".encode()).hexdigest()
            yield {
                "record_id": f"{topic_slug}_{digest[:16]}",
                "topic_slug": topic_slug,
                "work": work,
                "medium": "celtic_history",
                "source_url": url,
                "title": work,
                "markdown": "",
                "codeolas_ref": codeolas_ref,
                "licence": licence,
                "shippable": False,
                "harvest_mode": "local_manifest",
                "source_timestamp": now,
            }
        return

    for url in input_urls:
        page = scrape_url(url)
        markdown = page.markdown or ""
        digest = hashlib.sha256(f"{topic_slug}:{page.url}:{markdown[:512]}".encode()).hexdigest()
        yield {
            "record_id": f"{topic_slug}_{digest[:16]}",
            "topic_slug": topic_slug,
            "work": work,
            "medium": "celtic_history",
            "source_url": page.url or url,
            "title": page.title or work,
            "markdown": markdown,
            "codeolas_ref": codeolas_ref,
            "licence": licence,
            "shippable": False,
            "harvest_mode": page.backend,
            "source_timestamp": page.scraped_at or now,
        }


def make_celtic_history_resource(
    topic_slug: str,
    module_file: str,
) -> tuple[Callable[..., Any], Callable[..., Any]]:
    """Create `(resource_fn, source_fn)` for a Celtic history topic."""
    yaml_path = Path(module_file).resolve().parent / "source.yaml"

    @dlt.resource(
        name=f"celtic_history_{topic_slug}",
        write_disposition="merge",
        primary_key=["record_id"],
    )
    def _resource(
        source_timestamp: dlt.sources.incremental[str] = dlt.sources.incremental(  # noqa: B008
            "source_timestamp", initial_value="1970-01-01T00:00:00+00:00"
        ),
    ) -> Iterator[dict[str, Any]]:
        _ = source_timestamp
        yield from iter_celtic_history_topic(topic_slug, yaml_path)

    @dlt.source(name=f"celtic_history_{topic_slug}")
    def _source():
        return _resource

    return _resource, _source


__all__ = [
    "iter_celtic_history_topic",
    "load_topic_manifest",
    "make_celtic_history_resource",
]
