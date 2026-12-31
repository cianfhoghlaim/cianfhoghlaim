"""ulster_scots_vernacular_source — Ulster Scots (Ullans) DLT 1.30 DuckLake source.

Ingests Ulster-Scots Agency / DENI / CCEA education pages and curriculum
specifications (`uls` / `sco`) with `USE_LOCAL_SCRAPES=true` offline cache
support, self-hosted Crawl4AI `0.9.6` primary crawling (`site_crawler`),
incremental `indexed_at` cursor, and `load_northern_ireland_subjects()` specs.
"""
from __future__ import annotations

import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt

from cianfhoghlaim.dlt_common import STANDARD_BI_SCHEMA_CONTRACT, read_manifest_rows
from dlt_sources.british_isles._cross.registry_loader import (
    load_northern_ireland_subjects,
)
from dlt_sources.common.firecrawl_source import crawl_website
from dlt_sources.common.site_crawler import crawl_site

ULSTER_SCOTS_VERNACULAR_URLS = {
    "ulster_scots_agency": "https://www.ulsterscotsagency.com/education/",
    "discover_ulster_scots": "https://discoverulsterscots.com/education",
    "ccea_ni": "https://ccea.org.uk/learning-resources",
}


def _cache_dir() -> Path:
    root = Path(
        os.getenv(
            "STEDDING_INGEST_QUEUE",
            str(Path(__file__).resolve().parents[4] / "stedding" / "ingest_queue"),
        )
    )
    return root / "vernaculars" / "ulster_scots"


def _crawl_ulster_scots_vernacular(max_pages: int = 100) -> Iterator[dict[str, Any]]:
    """Crawl Ulster-Scots education pages via cache, Crawl4AI, or Firecrawl."""
    now = datetime.now(UTC).isoformat()
    for m_row in read_manifest_rows(subnation_slug="ni", language="uls"):
        yield {
            "url": f"file://{m_row['file_path']}",
            "title": m_row["file_name"],
            "language": "uls",
            "jurisdiction": "northern_ireland",
            "subnation_slug": "ni",
            "vernacular": True,
            "nation": "northern_ireland",
            "education_phase": m_row.get("education_phase", "primary"),
            "source": "local_parquet_manifest",
            "curriculum_framework": "ulster_scots_education",
            "indexed_at": now,
        }

    use_local = os.getenv("USE_LOCAL_SCRAPES", "").lower() in {"1", "true", "yes"}
    cdir = _cache_dir()
    if use_local:
        if cdir.is_dir():
            for p in sorted(cdir.glob("*.json*")):
                try:
                    payload = json.loads(p.read_text(encoding="utf-8"))
                    items = payload if isinstance(payload, list) else [payload]
                    for item in items[:max_pages]:
                        if isinstance(item, dict) and item.get("url"):
                            item.setdefault("language", "uls")
                            item.setdefault("jurisdiction", "northern_ireland")
                            item.setdefault("vernacular", True)
                            item.setdefault("nation", "northern_ireland")
                            item.setdefault("source", "local_cache")
                            item.setdefault("curriculum_framework", "ulster_scots_education")
                            item.setdefault("indexed_at", now)
                            yield item
                except (OSError, ValueError):
                    continue
        return

    pages = crawl_site(
        base_url=ULSTER_SCOTS_VERNACULAR_URLS["ulster_scots_agency"],
        max_pages=max_pages,
        max_depth=3,
    )
    if not pages:
        pages = list(
            crawl_website(
                base_url=ULSTER_SCOTS_VERNACULAR_URLS["ulster_scots_agency"],
                include_paths=["/education/*"],
                max_pages=max_pages,
                max_depth=3,
            )
        )
    for page in pages:
        page["language"] = "uls"
        page["jurisdiction"] = "northern_ireland"
        page["vernacular"] = True
        page["nation"] = "northern_ireland"
        page["source"] = "ulster_scots_agency"
        page["curriculum_framework"] = "ulster_scots_education"
        page["indexed_at"] = now
        yield page


@dlt.source(name="ulster_scots_vernacular", schema_contract=STANDARD_BI_SCHEMA_CONTRACT)
def ulster_scots_vernacular_source(
    max_pages: int = 100,
    include_pdf_specs: bool = True,
):
    """DLT source for Ulster Scots (Ullans) education and curriculum specifications."""

    @dlt.resource(
        name="ulster_scots_vernacular_pages",
        write_disposition="merge",
        primary_key=["url"],
    )
    def pages(
        indexed_at: dlt.sources.incremental[str] = dlt.sources.incremental(  # noqa: B008
            "indexed_at", initial_value="1970-01-01T00:00:00+00:00"
        ),
    ) -> Iterator[dict[str, Any]]:
        """Crawled Ulster-Scots education pages with incremental cursor."""
        _ = indexed_at
        yield from _crawl_ulster_scots_vernacular(max_pages)

    @dlt.resource(
        name="ulster_scots_vernacular_specs",
        write_disposition="merge",
        primary_key=["source_url", "subject_slug", "stage"],
    )
    def specs() -> Iterator[dict[str, Any]]:
        """Canonical Ulster-Scots Agency / DENI curriculum specification records."""
        if not include_pdf_specs:
            return
        now = datetime.now(UTC).isoformat()
        for row in load_northern_ireland_subjects():
            if row.language in {"uls", "sco"}:
                yield {
                    "source_url": row.source_url,
                    "subject_slug": row.subject_slug,
                    "stage": row.stage,
                    "display_name_en": row.display_name_en,
                    "display_name_uls": row.display_name_local,
                    "structured_function": "b.ExtractUlsterScotsSubjectSpec",
                    "language": "uls",
                    "jurisdiction": "northern_ireland",
                    "subnation_slug": "ni",
                    "year": 2026,
                    "indexed_at": now,
                }

    return pages, specs


__all__ = ["ULSTER_SCOTS_VERNACULAR_URLS", "ulster_scots_vernacular_source"]
