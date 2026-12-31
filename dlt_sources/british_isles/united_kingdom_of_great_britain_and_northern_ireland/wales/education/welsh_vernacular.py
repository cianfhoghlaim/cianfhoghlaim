"""welsh_vernacular_source — Welsh-medium (Cymraeg) DLT 1.30 DuckLake source.

Ingests Welsh-medium education pages and Curriculum for Wales / WJEC / CBAC
specifications (`cy`) with `USE_LOCAL_SCRAPES=true` offline cache support,
self-hosted Crawl4AI `0.9.6` primary crawling (`site_crawler`), incremental
`indexed_at` cursor, and `load_wales_subjects()` registry synchronization.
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
from dlt_sources.british_isles._cross.registry_loader import load_wales_subjects
from dlt_sources.common.firecrawl_source import crawl_website
from dlt_sources.common.site_crawler import crawl_site

WELSH_VERNACULAR_URLS = {
    "wjec_cy": "https://www.wjec.co.cymru/qualifications/",
    "cbac": "https://www.cbac.co.uk/qualifications/",
    "welsh_medium_education": "https://www.gov.wales/education-and-learning",
    "hwb_cfw": "https://hwb.gov.wales/curriculum-for-wales/",
    "cymraeg_iaith": "https://www.cymraeg.gov.wales/",
}


def _cache_dir() -> Path:
    root = Path(
        os.getenv(
            "STEDDING_INGEST_QUEUE",
            str(Path(__file__).resolve().parents[4] / "stedding" / "ingest_queue"),
        )
    )
    return root / "vernaculars" / "welsh"


def _crawl_welsh_vernacular(max_pages: int = 100) -> Iterator[dict[str, Any]]:
    """Crawl Welsh-medium education pages via local cache, Crawl4AI, or Firecrawl fallback."""
    now = datetime.now(UTC).isoformat()
    for m_row in read_manifest_rows(subnation_slug="wls", language="cy"):
        yield {
            "url": f"file://{m_row['file_path']}",
            "title": m_row["file_name"],
            "language": "cy",
            "jurisdiction": "wales",
            "subnation_slug": "wls",
            "vernacular": True,
            "nation": "wales",
            "education_phase": m_row.get("education_phase", "secondary"),
            "source": "local_parquet_manifest",
            "curriculum_framework": "curriculum_for_wales_cy",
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
                            item.setdefault("language", "cy")
                            item.setdefault("jurisdiction", "wales")
                            item.setdefault("vernacular", True)
                            item.setdefault("nation", "wales")
                            item.setdefault("source", "local_cache")
                            item.setdefault("curriculum_framework", "curriculum_for_wales_cy")
                            item.setdefault("indexed_at", now)
                            yield item
                except (OSError, ValueError):
                    continue
        return

    pages = crawl_site(
        base_url=WELSH_VERNACULAR_URLS["welsh_medium_education"],
        max_pages=max_pages,
        max_depth=3,
    )
    if not pages:
        pages = list(
            crawl_website(
                base_url=WELSH_VERNACULAR_URLS["welsh_medium_education"],
                include_paths=["/education-and-learning/*", "/cy/education-and-learning/*"],
                max_pages=max_pages,
                max_depth=3,
            )
        )
    for page in pages:
        page["language"] = "cy"
        page["jurisdiction"] = "wales"
        page["vernacular"] = True
        page["nation"] = "wales"
        page["source"] = "gov_wales"
        page["curriculum_framework"] = "curriculum_for_wales_cy"
        page["indexed_at"] = now
        yield page


@dlt.source(name="welsh_vernacular", schema_contract=STANDARD_BI_SCHEMA_CONTRACT)
def welsh_vernacular_source(
    max_pages: int = 100,
    include_pdf_specs: bool = True,
):
    """DLT source for Welsh-medium (Cymraeg) education and Curriculum for Wales specs."""

    @dlt.resource(
        name="welsh_vernacular_pages",
        write_disposition="merge",
        primary_key=["url"],
    )
    def pages(
        indexed_at: dlt.sources.incremental[str] = dlt.sources.incremental(  # noqa: B008
            "indexed_at", initial_value="1970-01-01T00:00:00+00:00"
        ),
    ) -> Iterator[dict[str, Any]]:
        """Crawled Welsh-medium education pages with incremental cursor."""
        _ = indexed_at
        yield from _crawl_welsh_vernacular(max_pages)

    @dlt.resource(
        name="welsh_vernacular_specs",
        write_disposition="merge",
        primary_key=["source_url", "subject_slug", "stage"],
    )
    def specs() -> Iterator[dict[str, Any]]:
        """Canonical Welsh-medium Curriculum for Wales & WJEC specifications."""
        if not include_pdf_specs:
            return
        now = datetime.now(UTC).isoformat()
        for row in load_wales_subjects():
            if row.language == "cy":
                yield {
                    "source_url": row.source_url,
                    "subject_slug": row.subject_slug,
                    "stage": row.stage,
                    "display_name_en": row.display_name_en,
                    "display_name_cy": row.display_name_local,
                    "structured_function": "b.ExtractWelshSubjectSpec",
                    "language": "cy",
                    "jurisdiction": "wales",
                    "subnation_slug": "wls",
                    "year": 2026,
                    "indexed_at": now,
                }

    return pages, specs


__all__ = ["WELSH_VERNACULAR_URLS", "welsh_vernacular_source"]
