"""breton_vernacular_source — Breton (Brezhoneg) DLT source.

Per the 2026-09-01-cianfhoghlaim-nua-v7-vernaculars-pipelines-v1
change (Phase 14) and `epic-09`. Adds the DLT ingestion layer for
the Breton vernacular (BR) sister-repo lift pattern, covering
Diwan immersion schools, Ofis Publik ar Brezhoneg (TermOfis /
terminology & corpora), and Académie de Rennes Breton curriculum
specifications.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Iterator

import dlt

from dlt_sources.common.firecrawl_source import crawl_website


BRETON_VERNACULAR_URLS = {
    "diwan": "https://www.diwan.bzh/",
    "ofis_publik_ar_brezhoneg": "https://www.brezhoneg.bzh/",
    "academie_de_rennes_breton": "https://www.ac-rennes.fr/langues-et-cultures-regionales-121549",
    "termofis": "https://www.fr.brezhoneg.bzh/36-termofis.htm",
}


def _crawl_breton_vernacular(max_pages: int = 100) -> Iterator[dict]:
    """Crawl Breton-medium education and corpus pages."""
    for page in crawl_website(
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
        page["language"] = "br"
        page["jurisdiction"] = "brittany"  # Breizh
        page["vernacular"] = True
        page["nation"] = "france"
        page["source"] = "ofis_publik_ar_brezhoneg"
        page["curriculum_framework"] = "diwan_brezhoneg_medium"
        page["indexed_at"] = datetime.now(UTC).isoformat()
        yield page


@dlt.source(name="breton_vernacular")
def breton_vernacular_source(
    max_pages: int = 100,
    include_pdf_specs: bool = True,
):
    """DLT source for Breton (Brezhoneg) education & corpora.

    Args:
        max_pages: Maximum number of pages to crawl.
        include_pdf_specs: Whether to emit curriculum/corpus spec metadata.

    Returns:
        Two DLT resources: ``breton_vernacular_pages`` +
        ``breton_vernacular_specs`` (when ``include_pdf_specs``).
    """

    @dlt.resource(
        name="breton_vernacular_pages",
        write_disposition="merge",
        primary_key=["url"],
    )
    def pages() -> Iterator[dict]:
        """Crawled Breton-medium education and TermOfis pages."""
        yield from _crawl_breton_vernacular(max_pages)

    @dlt.resource(
        name="breton_vernacular_specs",
        write_disposition="merge",
        primary_key=["source_url"],
    )
    def specs() -> Iterator[dict]:
        """Breton curriculum & terminology specification metadata."""
        if not include_pdf_specs:
            return
        now = datetime.now(UTC).isoformat()
        yield {
            "source_url": BRETON_VERNACULAR_URLS["diwan"],
            "subject_slug": "brezhoneg_immersion",
            "stage": "baccalaureat",
            "language": "br",
            "jurisdiction": "brittany",
            "source": "diwan",
            "year": 2026,
            "indexed_at": now,
        }
        yield {
            "source_url": BRETON_VERNACULAR_URLS["academie_de_rennes_breton"],
            "subject_slug": "langues_cultures_regionales",
            "stage": "lycee",
            "language": "br",
            "jurisdiction": "brittany",
            "source": "academie_de_rennes",
            "year": 2026,
            "indexed_at": now,
        }
        yield {
            "source_url": BRETON_VERNACULAR_URLS["termofis"],
            "subject_slug": "terminology_corpus",
            "stage": "all",
            "language": "br",
            "jurisdiction": "brittany",
            "source": "ofis_publik_ar_brezhoneg",
            "year": 2026,
            "indexed_at": now,
        }

    return pages, specs


__all__ = ["BRETON_VERNACULAR_URLS", "breton_vernacular_source"]
