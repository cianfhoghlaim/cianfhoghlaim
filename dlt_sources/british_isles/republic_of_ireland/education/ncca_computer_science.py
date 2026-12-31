"""
DLT source for the Computer Science NCCA syllabus — BIEP v1 per-subject ingestion.

Per the british-isles-education-pipeline (BIEP) v1 spec, the 6
LC priority subjects (Mathematics, Chemistry, Geography,
Gaeilge, English, Computer Science) each have a per-subject
NCCA syllabus crawl source. This file is the Computer Science
variant.

Computer Science is a relatively new LC subject (introduced
2020), so the NCCA syllabus corpus is smaller than the other 5
LC subjects.

The canonical BIEP v1 pattern (per `9e97ca0ca`):
- `@dlt.resource(name="computer_science_syllabus", write_disposition="merge", primary_key=["url"])`
- Uses the `named_destinations` factory (the `ducklake_cianfhoghlaim` named
  destination)
- Honours `USE_LOCAL_SCRAPES=true` to read from
  `stedding/ingest_queue/ncca/computer_science/`
- Uses the canonical 3-tier Pydantic v2 client (`ExtractEn` / `BIEPV3Extract` -> Gemini 4 Neon -> Vertex -> Unsloth Gemma 4)

Usage:

    from dlt_sources.british_isles.republic_of_ireland.education.ncca_computer_science import (
        ncca_computer_science_source,
    )

    os.environ["USE_LOCAL_SCRAPES"] = "true"
    pipeline.run(ncca_computer_science_source(language="en"))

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
INGEST_QUEUE = REPO_ROOT / "stedding" / "ingest_queue" / "ncca" / "computer_science"
LC_LANGUAGES: list[str] = ["en", "ga"]


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _iter_local_cache(language: str) -> Iterator[dict[str, Any]]:
    """Yield cached Computer Science pages from the local ingest queue."""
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
            "subject": "computer_science",
            "source": "ncca",
            "crawled_at": payload.get("crawled_at", _now_iso()),
            "status": "cached",
        }


def _iter_live_crawl(language: str, max_pages: int) -> Iterator[dict[str, Any]]:
    """Crawl ncca.ie for the Computer Science LC syllabus via OssBrowserRouter (Crawl4AI primary)."""
    from dlt_sources.common.firecrawl_source import crawl_website

    base = "https://ncca.ie/ga" if language == "ga" else "https://ncca.ie/en"
    keyword = "ríomheolaíocht" if language == "ga" else "computer-science"
    include_paths = [f"{base}/senior-cycle/{keyword}/"]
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
                "title": f"Computer Science (NCCA — {status})",
                "language": language,
                "subject": "computer_science",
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
            "subject": "computer_science",
            "source": "ncca",
            "crawled_at": page.get("crawled_at", _now_iso()),
            "status": "success",
        }


@dlt.resource(
    name="computer_science_syllabus",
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
def computer_science_syllabus_resource(language: str = "en") -> Iterator[dict[str, Any]]:
    """Yield one row per Computer Science NCCA page (EN or GA)."""
    if language not in LC_LANGUAGES:
        raise ValueError(f"language must be one of {LC_LANGUAGES}, got {language!r}")
    use_local = os.getenv("USE_LOCAL_SCRAPES", "false").lower() in {"1", "true", "yes"}
    if use_local:
        yield from _iter_local_cache(language)
    else:
        yield from _iter_live_crawl(language, max_pages=100)


@dlt.source(name="ncca_computer_science_lc6")
def ncca_computer_science_source(language: str = "en") -> Any:
    """The canonical BIEP v1 Computer Science NCCA source."""
    return computer_science_syllabus_resource(language=language)


def ncca_computer_science_partitions() -> Any:
    """Return the canonical Dagster MultiPartitionsDefinition for the
    Computer Science NCCA crawl: (computer_science) x (en + ga) = 2 partitions.

    Lazy import to avoid hard-binding DLT to Dagster at module-load time.
    """
    from dagster import MultiPartitionsDefinition, StaticPartitionsDefinition

    return MultiPartitionsDefinition({
        "subject": StaticPartitionsDefinition(["computer_science"]),
        "language": StaticPartitionsDefinition(LC_LANGUAGES),
    })


__all__ = [
    "INGEST_QUEUE",
    "LC_LANGUAGES",
    "computer_science_syllabus_resource",
    "ncca_computer_science_partitions",
    "ncca_computer_science_source",
]


def create_ncca_computer_science_pipeline(
    pipeline_name: str = "ncca_computer_science_lc6",
    dataset_name: str = "cianfhoghlaim.leaving_cert.computer_science",
) -> Any:
    """Return a configured dlt pipeline for the BIEP v1 computer_science NCCA crawl.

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
    "computer_science_syllabus_resource",
    "create_ncca_computer_science_pipeline",
    "ncca_computer_science_partitions",
    "ncca_computer_science_source",
]
