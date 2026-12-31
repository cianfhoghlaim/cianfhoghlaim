"""manx_vernacular_source — Manx (Gaelg) DLT 1.30 DuckLake source.

Ingests Manx-medium education pages (Isle of Man DESC / Bunscoill Ghaelgagh /
Mooinjer Veggey / Culture Vannin) and curriculum specifications (`gv`) with
`USE_LOCAL_SCRAPES=true` offline cache support, self-hosted Crawl4AI `0.9.6`
primary crawling (`site_crawler`), and `load_isle_of_man_subjects()` specs.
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
from dlt_sources.british_isles._cross.registry_loader import load_isle_of_man_subjects
from dlt_sources.common.firecrawl_source import crawl_website
from dlt_sources.common.site_crawler import crawl_site

MANX_VERNACULAR_URLS = {
    "iom_gov_im": "https://www.gov.im/education-training-and-careers/",
    "mooinjer_vaggey": "https://www.manxnationalheritage.im/",
    "culture_vannin": "https://www.learnmanx.com/",
}


def _cache_dir() -> Path:
    root = Path(
        os.getenv(
            "STEDDING_INGEST_QUEUE",
            str(Path(__file__).resolve().parents[4] / "stedding" / "ingest_queue"),
        )
    )
    return root / "vernaculars" / "manx"


def _crawl_manx_vernacular(max_pages: int = 100) -> Iterator[dict[str, Any]]:
    """Crawl Manx-medium education pages via local cache, Crawl4AI, or Firecrawl fallback."""
    now = datetime.now(UTC).isoformat()
    for m_row in read_manifest_rows(subnation_slug="iom", language="gv"):
        yield {
            "url": f"file://{m_row['file_path']}",
            "title": m_row["file_name"],
            "language": "gv",
            "jurisdiction": "isle_of_man",
            "subnation_slug": "iom",
            "vernacular": True,
            "nation": "isle_of_man",
            "education_phase": m_row.get("education_phase", "primary"),
            "source": "local_parquet_manifest",
            "curriculum_framework": "gaelg_medium",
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
                            item.setdefault("language", "gv")
                            item.setdefault("jurisdiction", "isle_of_man")
                            item.setdefault("vernacular", True)
                            item.setdefault("nation", "isle_of_man")
                            item.setdefault("source", "local_cache")
                            item.setdefault("curriculum_framework", "gaelg_medium")
                            item.setdefault("indexed_at", now)
                            yield item
                except (OSError, ValueError):
                    continue
        return

    pages = crawl_site(
        base_url=MANX_VERNACULAR_URLS["iom_gov_im"],
        max_pages=max_pages,
        max_depth=3,
    )
    if not pages:
        pages = list(
            crawl_website(
                base_url=MANX_VERNACULAR_URLS["iom_gov_im"],
                include_paths=[
                    "/education-training-and-careers/*",
                    "/about-the-government/departments/education-sport-and-culture/*",
                ],
                max_pages=max_pages,
                max_depth=3,
            )
        )
    for page in pages:
        page["language"] = "gv"
        page["jurisdiction"] = "isle_of_man"
        page["vernacular"] = True
        page["nation"] = "isle_of_man"
        page["source"] = "gov_im"
        page["curriculum_framework"] = "gaelg_medium"
        page["indexed_at"] = now
        yield page


@dlt.source(name="manx_vernacular", schema_contract=STANDARD_BI_SCHEMA_CONTRACT)
def manx_vernacular_source(
    max_pages: int = 100,
    include_pdf_specs: bool = True,
):
    """DLT source for Manx (Gaelg) education and curriculum specifications."""

    @dlt.resource(
        name="manx_vernacular_pages",
        write_disposition="merge",
        primary_key=["url"],
    )
    def pages(
        indexed_at: dlt.sources.incremental[str] = dlt.sources.incremental(  # noqa: B008
            "indexed_at", initial_value="1970-01-01T00:00:00+00:00"
        ),
    ) -> Iterator[dict[str, Any]]:
        """Crawled Manx-medium education pages with incremental cursor."""
        _ = indexed_at
        yield from _crawl_manx_vernacular(max_pages)

    @dlt.resource(
        name="manx_vernacular_specs",
        write_disposition="merge",
        primary_key=["source_url", "subject_slug", "stage"],
    )
    def specs() -> Iterator[dict[str, Any]]:
        """Canonical Manx (Gaelg) DESC curriculum specification records."""
        if not include_pdf_specs:
            return
        now = datetime.now(UTC).isoformat()
        for row in load_isle_of_man_subjects():
            if row.language == "gv":
                yield {
                    "source_url": row.source_url,
                    "subject_slug": row.subject_slug,
                    "stage": row.stage,
                    "display_name_en": row.display_name_en,
                    "structured_function": "b.ExtractManxSubjectSpec",
                    "language": "gv",
                    "jurisdiction": "isle_of_man",
                    "subnation_slug": "iom",
                    "year": 2026,
                    "indexed_at": now,
                }

    return pages, specs


__all__ = ["MANX_VERNACULAR_URLS", "manx_vernacular_source"]
