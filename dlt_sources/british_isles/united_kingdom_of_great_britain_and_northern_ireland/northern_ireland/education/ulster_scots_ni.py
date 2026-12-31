"""Northern Ireland Ulster-Scots (`uls` / Ullans) Primary & KS3 Curriculum DLT 1.30 source."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import dlt

from cianfhoghlaim.dlt_common import STANDARD_BI_SCHEMA_CONTRACT, read_manifest_rows
from dlt_sources.british_isles._cross.registry_loader import load_northern_ireland_subjects
from dlt_sources.common.firecrawl_source import crawl_website

ULSTER_SCOTS_NI_URLS = {
    "ulster_scots_agency_education": "https://www.ulsterscotsagency.com/education/",
    "ccea_ulster_scots": "https://ccea.org.uk/learning-resources",
}


@dlt.source(name="ni_ulster_scots_curriculum", schema_contract=STANDARD_BI_SCHEMA_CONTRACT)
def ulster_scots_ni_source(max_pages: int = 100):
    @dlt.resource(name="ulster_scots_ni_specs", write_disposition="merge", primary_key=["source_url", "subject_slug", "stage"])
    def specs() -> Iterator[dict]:
        for row in load_northern_ireland_subjects():
            if row.language == "uls":
                yield {
                    "source_url": row.source_url,
                    "subject_slug": row.subject_slug,
                    "stage": row.stage,
                    "display_name_en": row.display_name_en,
                    "display_name_uls": row.display_name_local,
                    "structured_function": row.structured_function,
                    "language": "uls",
                    "jurisdiction": "northern_ireland",
                    "subnation_slug": "ni",
                    "indexed_at": datetime.now(UTC).isoformat(),
                }

    @dlt.resource(name="ulster_scots_ni_pages", write_disposition="merge", primary_key=["url"])
    def pages() -> Iterator[dict]:
        for m_row in read_manifest_rows(subnation_slug="ni", language="uls"):
            yield {
                "url": f"file://{m_row['file_path']}",
                "title": m_row["file_name"],
                "language": "uls",
                "jurisdiction": "northern_ireland",
                "subnation_slug": "ni",
                "indexed_at": datetime.now(UTC).isoformat(),
            }
        for page in crawl_website(
            base_url=ULSTER_SCOTS_NI_URLS["ulster_scots_agency_education"],
            include_paths=["/education*"],
            max_pages=max_pages,
            max_depth=2,
        ):
            page["language"] = "uls"
            page["jurisdiction"] = "northern_ireland"
            page["subnation_slug"] = "ni"
            page["indexed_at"] = datetime.now(UTC).isoformat()
            yield page

    return specs, pages


__all__ = ["ULSTER_SCOTS_NI_URLS", "ulster_scots_ni_source"]
