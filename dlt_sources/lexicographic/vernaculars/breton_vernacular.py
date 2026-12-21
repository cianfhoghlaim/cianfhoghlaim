"""Breton (Brezhoneg) education & corpus DLT source (`lexicographic/vernaculars/`).

Covers Diwan immersion schools, Ofis Publik ar Brezhoneg (TermOfis), and
Académie de Rennes Breton curriculum specifications. Honours
`USE_LOCAL_SCRAPES=true` via `dlt_sources.common.site_crawler`.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt

from ...common.site_crawler import crawl_site

BRETON_VERNACULAR_URLS: dict[str, str] = {
    "diwan": "https://www.diwan.bzh/",
    "ofis_publik_ar_brezhoneg": "https://www.brezhoneg.bzh/",
    "academie_de_rennes_breton": "https://www.ac-rennes.fr/langues-et-cultures-regionales-121549",
    "termofis": "https://www.fr.brezhoneg.bzh/36-termofis.htm",
}


def _crawl_breton_vernacular(max_pages: int = 100) -> Iterator[dict[str, Any]]:
    """Crawl Breton-medium education and TermOfis corpus pages."""
    for page in crawl_site(
        base_url=BRETON_VERNACULAR_URLS["ofis_publik_ar_brezhoneg"],
        include_paths=[
            "/36-termofis*",
            "/pedagogie*",
            "/kelenn*",
            "/brezhoneg*",
        ],
        max_pages=max_pages,
        max_depth=3,
    ):
        row = page.to_dict()
        row["language"] = "br"
        row["jurisdiction"] = "brittany"
        row["vernacular"] = True
        row["nation"] = "france"
        row["source"] = "ofis_publik_ar_brezhoneg"
        row["curriculum_framework"] = "diwan_brezhoneg_medium"
        row["indexed_at"] = datetime.now(UTC).isoformat()
        yield row


@dlt.source(name="breton_vernacular")
def breton_vernacular_source(
    max_pages: int = 100,
    include_pdf_specs: bool = True,
):
    """DLT source for Breton (Brezhoneg) education & corpora."""

    @dlt.resource(
        name="breton_vernacular_pages",
        write_disposition="merge",
        primary_key=["url"],
    )
    def pages(
        indexed_at: dlt.sources.incremental[str] = dlt.sources.incremental(  # noqa: B008
            "indexed_at", initial_value="1970-01-01T00:00:00+00:00"
        ),
    ) -> Iterator[dict[str, Any]]:
        """Crawled Breton-medium education and TermOfis pages."""
        _ = indexed_at
        yield from _crawl_breton_vernacular(max_pages)

    @dlt.resource(
        name="breton_vernacular_specs",
        write_disposition="merge",
        primary_key=["source_url"],
    )
    def specs() -> Iterator[dict[str, Any]]:
        """Breton curriculum & terminology specification metadata."""
        if not include_pdf_specs:
            return
        now = datetime.now(UTC).isoformat()
        yield from (
            {
                "source_url": BRETON_VERNACULAR_URLS["diwan"],
                "subject_slug": "brezhoneg_immersion",
                "stage": "baccalaureat",
                "language": "br",
                "jurisdiction": "brittany",
                "source": "diwan",
                "year": 2026,
                "indexed_at": now,
            },
            {
                "source_url": BRETON_VERNACULAR_URLS["academie_de_rennes_breton"],
                "subject_slug": "langues_cultures_regionales",
                "stage": "lycee",
                "language": "br",
                "jurisdiction": "brittany",
                "source": "academie_de_rennes",
                "year": 2026,
                "indexed_at": now,
            },
            {
                "source_url": BRETON_VERNACULAR_URLS["termofis"],
                "subject_slug": "terminology_corpus",
                "stage": "all",
                "language": "br",
                "jurisdiction": "brittany",
                "source": "ofis_publik_ar_brezhoneg",
                "year": 2026,
                "indexed_at": now,
            },
        )

    return pages, specs


__all__ = ["BRETON_VERNACULAR_URLS", "breton_vernacular_source"]
