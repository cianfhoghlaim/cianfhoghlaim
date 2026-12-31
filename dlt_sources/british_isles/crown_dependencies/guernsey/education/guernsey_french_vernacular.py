"""guernsey_french_vernacular_source — Guernsey French (Guernésiais) DLT 1.30 DuckLake source.

Ingests Guernsey French (Guernésiais) education pages (States of Guernsey /
La Société Guernesiaise / Les Piaiches) and curriculum specifications
(`fr-gg` / `nrf`) with `USE_LOCAL_SCRAPES=true` offline cache support,
self-hosted Crawl4AI `0.9.6` primary crawling (`site_crawler`), and
`load_guernsey_subjects()` specs.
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
from dlt_sources.british_isles._cross.registry_loader import load_guernsey_subjects
from dlt_sources.common.firecrawl_source import crawl_website
from dlt_sources.common.site_crawler import crawl_site

GUERNSEY_FRENCH_VERNACULAR_URLS = {
    "states_of_guernsey": "https://www.gov.gg/education/Pages/default.aspx",
    "guernesiaise_society": "https://www.guernseysociety.org.gg/",
    "les_piaiches": "https://www.lespiaiches.org.gg/",
}


def _cache_dir() -> Path:
    root = Path(
        os.getenv(
            "STEDDING_INGEST_QUEUE",
            str(Path(__file__).resolve().parents[4] / "stedding" / "ingest_queue"),
        )
    )
    return root / "vernaculars" / "guernsey_french"


def _crawl_guernsey_french_vernacular(max_pages: int = 100) -> Iterator[dict[str, Any]]:
    """Crawl Guernsey French (Guernésiais) education pages via cache, Crawl4AI, or Firecrawl."""
    now = datetime.now(UTC).isoformat()
    for m_row in read_manifest_rows(subnation_slug="ggy", language="nrf"):
        yield {
            "url": f"file://{m_row['file_path']}",
            "title": m_row["file_name"],
            "language": "fr-gg",
            "jurisdiction": "guernsey",
            "subnation_slug": "ggy",
            "vernacular": True,
            "nation": "guernsey",
            "education_phase": m_row.get("education_phase", "primary"),
            "source": "local_parquet_manifest",
            "curriculum_framework": "guernesiaise_medium",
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
                            item.setdefault("language", "fr-gg")
                            item.setdefault("jurisdiction", "guernsey")
                            item.setdefault("vernacular", True)
                            item.setdefault("nation", "guernsey")
                            item.setdefault("source", "local_cache")
                            item.setdefault("curriculum_framework", "guernesiaise_medium")
                            item.setdefault("indexed_at", now)
                            yield item
                except (OSError, ValueError):
                    continue
        return

    pages = crawl_site(
        base_url=GUERNSEY_FRENCH_VERNACULAR_URLS["states_of_guernsey"],
        max_pages=max_pages,
        max_depth=3,
    )
    if not pages:
        pages = list(
            crawl_website(
                base_url=GUERNSEY_FRENCH_VERNACULAR_URLS["states_of_guernsey"],
                include_paths=["/education/*"],
                max_pages=max_pages,
                max_depth=3,
            )
        )
    for page in pages:
        page["language"] = "fr-gg"
        page["jurisdiction"] = "guernsey"
        page["vernacular"] = True
        page["nation"] = "guernsey"
        page["source"] = "gov_gg"
        page["curriculum_framework"] = "guernesiaise_medium"
        page["indexed_at"] = now
        yield page


@dlt.source(name="guernsey_french_vernacular", schema_contract=STANDARD_BI_SCHEMA_CONTRACT)
def guernsey_french_vernacular_source(
    max_pages: int = 100,
    include_pdf_specs: bool = True,
):
    """DLT source for Guernsey French (Guernésiais) education and curriculum specifications."""

    @dlt.resource(
        name="guernsey_french_vernacular_pages",
        write_disposition="merge",
        primary_key=["url"],
    )
    def pages(
        indexed_at: dlt.sources.incremental[str] = dlt.sources.incremental(  # noqa: B008
            "indexed_at", initial_value="1970-01-01T00:00:00+00:00"
        ),
    ) -> Iterator[dict[str, Any]]:
        """Crawled Guernsey French-medium education pages with incremental cursor."""
        _ = indexed_at
        yield from _crawl_guernsey_french_vernacular(max_pages)

    @dlt.resource(
        name="guernsey_french_vernacular_specs",
        write_disposition="merge",
        primary_key=["source_url", "subject_slug", "stage"],
    )
    def specs() -> Iterator[dict[str, Any]]:
        """Canonical Guernésiais curriculum specification records."""
        if not include_pdf_specs:
            return
        now = datetime.now(UTC).isoformat()
        for row in load_guernsey_subjects():
            if row.language in {"nrf", "fr-gg"}:
                yield {
                    "source_url": row.source_url,
                    "subject_slug": row.subject_slug,
                    "stage": row.stage,
                    "display_name_en": row.display_name_en,
                    "structured_function": "b.ExtractGuernseyFrenchSubjectSpec",
                    "language": "fr-gg",
                    "jurisdiction": "guernsey",
                    "subnation_slug": "ggy",
                    "year": 2026,
                    "indexed_at": now,
                }

    return pages, specs


__all__ = ["GUERNSEY_FRENCH_VERNACULAR_URLS", "guernsey_french_vernacular_source"]
