"""Cornish (Kernewek) education & corpus DLT source (`british_isles/england/education/`).

Canonical British Isles home for Cornish-medium curriculum & lexicographic
resources (Cornwall Council GoCornish / Kernewek education, Akademi Kernewek,
and Golden Tree Productions). Honours `USE_LOCAL_SCRAPES=true` via
`dlt_sources.common.site_crawler` (Crawl4AI `0.9.6` primary when live).
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt

from ....common.site_crawler import crawl_site

CORNISH_VERNACULAR_URLS: dict[str, str] = {
    "cornwall_council_kernewek": "https://www.cornwall.gov.uk/education-and-learning/",
    "golden_tree": "https://goldentree.org.uk/",
    "akademi_kernewek": "https://www.akademikernewek.org.uk/",
    "kesson_lyther": "https://www.cornishdictionary.net/",
}


def _crawl_cornish_vernacular(max_pages: int = 100) -> Iterator[dict[str, Any]]:
    """Crawl Cornish-medium education pages via canonical `site_crawler`."""
    for page in crawl_site(
        base_url=CORNISH_VERNACULAR_URLS["cornwall_council_kernewek"],
        include_paths=[
            "/education-and-learning/*",
            "/community-and-living/kernewek/*",
        ],
        max_pages=max_pages,
        max_depth=3,
    ):
        row = page.to_dict()
        row["language"] = "kw"
        row["jurisdiction"] = "cornwall"
        row["vernacular"] = True
        row["nation"] = "england"
        row["source"] = "cornwall_council"
        row["curriculum_framework"] = "kernewek_medium"
        row["indexed_at"] = datetime.now(UTC).isoformat()
        yield row


@dlt.source(name="cornish_vernacular")
def cornish_vernacular_source(
    max_pages: int = 100,
    include_pdf_specs: bool = True,
):
    """DLT source for Cornish (Kernewek) education & curriculum specifications."""

    @dlt.resource(
        name="cornish_vernacular_pages",
        write_disposition="merge",
        primary_key=["url"],
    )
    def pages(
        indexed_at: dlt.sources.incremental[str] = dlt.sources.incremental(  # noqa: B008
            "indexed_at", initial_value="1970-01-01T00:00:00+00:00"
        ),
    ) -> Iterator[dict[str, Any]]:
        """Crawled Cornish-medium education pages with incremental cursor."""
        _ = indexed_at
        yield from _crawl_cornish_vernacular(max_pages)

    @dlt.resource(
        name="cornish_vernacular_specs",
        write_disposition="merge",
        primary_key=["source_url"],
    )
    def specs() -> Iterator[dict[str, Any]]:
        """Canonical Cornish curriculum & corpus specification metadata."""
        if not include_pdf_specs:
            return
        now = datetime.now(UTC).isoformat()
        yield from (
            {
                "source_url": "https://www.cornwall.gov.uk/education-and-learning/school-resources/kernewek/",
                "subject_slug": "kernewek_language",
                "stage": "ks2_gcse",
                "language": "kw",
                "jurisdiction": "cornwall",
                "source": "cornwall_council",
                "year": 2026,
                "indexed_at": now,
            },
            {
                "source_url": CORNISH_VERNACULAR_URLS["akademi_kernewek"],
                "subject_slug": "standard_written_form",
                "stage": "all",
                "language": "kw",
                "jurisdiction": "cornwall",
                "source": "akademi_kernewek",
                "year": 2026,
                "indexed_at": now,
            },
            {
                "source_url": CORNISH_VERNACULAR_URLS["golden_tree"],
                "subject_slug": "gocornish_primary",
                "stage": "primary",
                "language": "kw",
                "jurisdiction": "cornwall",
                "source": "golden_tree",
                "year": 2026,
                "indexed_at": now,
            },
        )

    return pages, specs


__all__ = ["CORNISH_VERNACULAR_URLS", "cornish_vernacular_source"]
