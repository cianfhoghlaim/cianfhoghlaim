"""Scotland Scots Language (`sco` / Lallans / Doric) CfE & SQA Scots Language Award DLT 1.30 source."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import dlt

from cianfhoghlaim.dlt_common import STANDARD_BI_SCHEMA_CONTRACT, read_manifest_rows
from dlt_sources.british_isles._cross.registry_loader import load_scotland_subjects
from dlt_sources.common.firecrawl_source import crawl_website

SCOTS_CURRICULUM_URLS = {
    "sqa_scots_language_award": "https://www.sqa.org.uk/sqa/70056.html",
    "scots_language_centre": "https://www.scotslanguage.com/learning",
    "education_scotland_scots": "https://education.gov.scot/curriculum-for-excellence/curriculum-areas/languages/",
}


@dlt.source(name="scotland_scots_curriculum", schema_contract=STANDARD_BI_SCHEMA_CONTRACT)
def scots_curriculum_source(max_pages: int = 100):
    @dlt.resource(name="scots_curriculum_specs", write_disposition="merge", primary_key=["source_url", "subject_slug", "stage"])
    def specs() -> Iterator[dict]:
        for row in load_scotland_subjects():
            if row.language == "sco":
                yield {
                    "source_url": row.source_url,
                    "subject_slug": row.subject_slug,
                    "stage": row.stage,
                    "display_name_en": row.display_name_en,
                    "display_name_sco": row.display_name_local,
                    "structured_function": row.structured_function,
                    "language": "sco",
                    "jurisdiction": "scotland",
                    "subnation_slug": "sct",
                    "indexed_at": datetime.now(UTC).isoformat(),
                }

    @dlt.resource(name="scots_curriculum_pages", write_disposition="merge", primary_key=["url"])
    def pages() -> Iterator[dict]:
        for m_row in read_manifest_rows(subnation_slug="sct", language="sco"):
            yield {
                "url": f"file://{m_row['file_path']}",
                "title": m_row["file_name"],
                "language": "sco",
                "jurisdiction": "scotland",
                "subnation_slug": "sct",
                "indexed_at": datetime.now(UTC).isoformat(),
            }
        for page in crawl_website(
            base_url=SCOTS_CURRICULUM_URLS["scots_language_centre"],
            include_paths=["/learning*", "/articles*"],
            max_pages=max_pages,
            max_depth=2,
        ):
            page["language"] = "sco"
            page["jurisdiction"] = "scotland"
            page["subnation_slug"] = "sct"
            page["indexed_at"] = datetime.now(UTC).isoformat()
            yield page

    return specs, pages


__all__ = ["SCOTS_CURRICULUM_URLS", "scots_curriculum_source"]
