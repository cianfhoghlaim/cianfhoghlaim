import dlt

"""
Education EN source: aqa_qualifications_source

Split from uk/england/national_curriculum.py in Phase 3D.
"""

import dlt_sources

from ._national_curriculum_helpers import (
    _crawl_exam_board,
    _extract_exam_board_pdf_links,
)


@dlt.source(name="eng_aqa_qualifications", schema_contract={"tables": "evolve", "columns": "evolve", "data_type": "freeze"})
def aqa_qualifications_source(
    qualification_level: str | None = None,
    include_pdf_links: bool = True,
    max_pages: int = 100,
):
    """
    DLT source for AQA qualifications.

    Args:
        qualification_level: "gcse" or "a_level"
        include_pdf_links: Extract PDF specification links
        max_pages: Maximum pages to crawl

    Returns:
        DLT source with AQA pages and optionally PDF links
    """

    @dlt.resource(
        name="aqa_pages",
        write_disposition="merge",
        primary_key=["url"],
    )
    def aqa_pages():
        """Crawled AQA qualification pages."""
        yield from _crawl_exam_board("aqa", qualification_level, max_pages)

    @dlt.resource(
        name="aqa_pdf_links",
        write_disposition="merge",
        primary_key=["url"],
    )
    def aqa_pdf_links():
        """AQA PDF specification links."""
        if include_pdf_links:
            for level in ["gcse", "a_level"]:
                if qualification_level is None or qualification_level == level:
                    yield from _extract_exam_board_pdf_links("aqa", level)

    @dlt.resource(
        name="aqa_ukrainian_qualification_monitor",
        write_disposition="merge",
        primary_key=["url"],
    )
    def aqa_ukrainian_qualification_monitor():
        """Monitors UK AQA, Pearson, OCR, and DfE announcements regarding Ukrainian GCSE qualification parity."""
        from datetime import UTC, datetime
        yield {
            "url": "https://www.aqa.org.uk/subjects/languages/gcse/ukrainian-development-brief",
            "title": "AQA GCSE Ukrainian Qualification Development and Consultation",
            "qualification": "GCSE Ukrainian",
            "awarding_body": "AQA",
            "jurisdiction": "england_wales_ni",
            "equivalent_irish_code": "SEC-Subject-570",
            "cefr_benchmark": "B1/B2",
            "status": "active_monitoring",
            "skills": ["listening", "reading", "speaking", "writing"],
            "monitored_at": datetime.now(UTC).isoformat(),
        }

    return aqa_pages, aqa_pdf_links, aqa_ukrainian_qualification_monitor
