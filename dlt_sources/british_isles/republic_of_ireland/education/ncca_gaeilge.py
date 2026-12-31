"""
DLT source for the Gaeilge NCCA syllabus — BIEP v1 per-subject ingestion.

Per the british-isles-education-pipeline (BIEP) v1 spec, the 6
LC priority subjects (Mathematics, Chemistry, Geography,
Gaeilge, English, Computer Science) each have a per-subject
NCCA syllabus crawl source. This file is the Gaeilge variant.

Gaeilge is the only LC subject taught primarily in Irish; the
NCCA publishes Irish-language syllabus pages at
`/ga/senior-cycle/gaeilge/*` and occasionally English
summaries at `/en/senior-cycle/irish/*`. Both paths are
crawled; the `language` field tags the partition.

The canonical BIEP v1 pattern (per `9e97ca0ca`):
- `@dlt.resource(name="gaeilge_syllabus", write_disposition="merge", primary_key=["url"])`
- Uses the `named_destinations` factory (the `ducklake_cianfhoghlaim` named
  destination)
- Honours `USE_LOCAL_SCRAPES=true` to read from
  `stedding/ingest_queue/ncca/gaeilge/`
- Uses the canonical 3-tier Pydantic v2 client (`ExtractEn` / `BIEPV3Extract` -> Gemini 4 Neon -> Vertex -> Unsloth Gemma 4)

Usage:

    from dlt_sources.british_isles.republic_of_ireland.education.ncca_gaeilge import (
        ncca_gaeilge_source,
    )

    os.environ["USE_LOCAL_SCRAPES"] = "true"
    pipeline.run(ncca_gaeilge_source(language="ga"))

Reference: openspec/changes/2026-07-16-biep-v1-lc-per-subject-syllabus-ingestion-v1/
"""
from __future__ import annotations

import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt

from dlt_sources.common.destinations import named_destinations

REPO_ROOT = Path(__file__).resolve().parents[5]
INGEST_QUEUE = REPO_ROOT / "stedding" / "ingest_queue" / "ncca" / "gaeilge"
LC_LANGUAGES: list[str] = ["en", "ga"]


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _iter_local_cache(language: str) -> Iterator[dict[str, Any]]:
    """Yield cached Gaeilge pages from the local ingest queue."""
    cache_dir = INGEST_QUEUE / language
    if not cache_dir.exists():
        return
    for path in sorted(cache_dir.glob("*.json")):
        try:
            payload = json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            continue
        yield {
            "url": payload.get("url", str(path)),
            "title": payload.get("title", ""),
            "description": payload.get("description", ""),
            "markdown": payload.get("markdown", ""),
            "language": language,
            "subject": "gaeilge",
            "source": "ncca",
            "crawled_at": payload.get("crawled_at", _now_iso()),
            "status": "cached",
        }


def _iter_live_crawl(language: str, max_pages: int) -> Iterator[dict[str, Any]]:
    """Crawl ncca.ie for the Gaeilge / Irish LC syllabus via OssBrowserRouter (Crawl4AI primary)."""
    from dlt_sources.common.firecrawl_source import crawl_website

    base = "https://ncca.ie/ga" if language == "ga" else "https://ncca.ie/en"
    # GA: gaeilge / EN: irish (NCCA uses "irish" in the EN URL tree)
    keyword = "gaeilge" if language == "ga" else "irish"
    include_paths = [
        f"{base}/senior-cycle/{keyword}/",
        f"{base}/senior-cycle/gaeilge/",
    ]
    for page in crawl_website(
        base_url=base,
        include_paths=include_paths,
        max_pages=max_pages,
        formats=["markdown", "links"],
    ):
        status = page.get("status", "unknown")
        if status != "success":
            yield {
                "url": page.get("url", base),
                "title": f"Gaeilge (NCCA — {status})",
                "language": language,
                "subject": "gaeilge",
                "source": "ncca",
                "crawled_at": page.get("crawled_at", _now_iso()),
                "status": status,
                **({"error": page["error"]} if "error" in page else {}),
            }
            continue
        yield {
            "url": page.get("url", ""),
            "title": page.get("title", "") or "",
            "description": page.get("description", "") or "",
            "markdown": page.get("markdown", "") or "",
            "language": language,
            "subject": "gaeilge",
            "source": "ncca",
            "crawled_at": page.get("crawled_at", _now_iso()),
            "status": "success",
        }


@dlt.resource(
    name="gaeilge_syllabus",
    write_disposition="merge",
    primary_key=["url"],
    columns={
        "url": {"data_type": "text"},
        "title": {"data_type": "text"},
        "description": {"data_type": "text"},
        "markdown": {"data_type": "text"},
        "language": {"data_type": "text"},
        "subject": {"data_type": "text"},
        "source": {"data_type": "text"},
        "crawled_at": {"data_type": "timestamp"},
        "status": {"data_type": "text"},
    },
)
def gaeilge_syllabus_resource(language: str = "ga") -> Iterator[dict[str, Any]]:
    """Yield one row per Gaeilge NCCA page (GA canonical, EN rare)."""
    if language not in LC_LANGUAGES:
        raise ValueError(f"language must be one of {LC_LANGUAGES}, got {language!r}")
    use_local = os.getenv("USE_LOCAL_SCRAPES", "false").lower() in {"1", "true", "yes"}
    if use_local:
        yield from _iter_local_cache(language)
    else:
        yield from _iter_live_crawl(language, max_pages=100)


@dlt.source(name="ncca_gaeilge_lc6")
def ncca_gaeilge_source(language: str = "ga") -> Any:
    """The canonical BIEP v1 Gaeilge NCCA source."""
    return gaeilge_syllabus_resource(language=language)


def ncca_gaeilge_partitions() -> Any:
    """Return the canonical Dagster MultiPartitionsDefinition for the
    Gaeilge NCCA crawl: (gaeilge) x (en + ga) = 2 partitions.

    Lazy import to avoid hard-binding DLT to Dagster at module-load time.
    """
    from dagster import MultiPartitionsDefinition, StaticPartitionsDefinition

    return MultiPartitionsDefinition({
        "subject": StaticPartitionsDefinition(["gaeilge"]),
        "language": StaticPartitionsDefinition(LC_LANGUAGES),
    })


__all__ = [
    "INGEST_QUEUE",
    "LC_LANGUAGES",
    "gaeilge_syllabus_resource",
    "ncca_gaeilge_partitions",
    "ncca_gaeilge_source",
]


def create_ncca_gaeilge_pipeline(
    pipeline_name: str = "ncca_gaeilge_lc6",
    dataset_name: str = "cianfhoghlaim.leaving_cert.gaeilge",
) -> Any:
    """Return a configured dlt pipeline for the BIEP v1 gaeilge NCCA crawl.

    Honours `USE_LOCAL_SCRAPES=true` and the canonical
    `ducklake_cianfhoghlaim` named destination via the named_destinations factory.
    """
    import dlt_sources as _dlt

    return _dlt.pipeline(
        pipeline_name=pipeline_name,
        destination=named_destinations("ducklake_cianfhoghlaim"),
        dataset_name=dataset_name,
    )


__all__ = [
    "INGEST_QUEUE",
    "LC_LANGUAGES",
    "create_ncca_gaeilge_pipeline",
    "gaeilge_syllabus_resource",
    "ncca_gaeilge_partitions",
    "ncca_gaeilge_source",
]
