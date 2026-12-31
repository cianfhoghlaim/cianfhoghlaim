"""Scottish Gaelic (Gàidhlig / Foghlam tro Mheadhan na Gàidhlig) DLT 1.30 DuckLake source."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import dlt

from cianfhoghlaim.dlt_common import STANDARD_BI_SCHEMA_CONTRACT, read_manifest_rows
from dlt_sources.british_isles._cross.registry_loader import load_scotland_subjects
from dlt_sources.common.firecrawl_source import crawl_website

SCOTTISH_GAELIC_VERNACULAR_URLS = {
    "sqa_gaidhlig": "https://www.sqa.org.uk/sqa/45620.html",
    "education_scotland_gme": "https://education.gov.scot/parentzone/learning-at-home/gaelic-medium-education/",
    "storlann": "https://www.storlann.co.uk/feumalachdan-sgoile/",
    "bord_na_gaidhlig": "https://www.gaidhlig.org.uk/",
}


@dlt.source(name="scottish_gaelic_vernacular", schema_contract=STANDARD_BI_SCHEMA_CONTRACT)
def scottish_gaelic_vernacular_source(max_pages: int = 100, include_pdf_specs: bool = True):
    @dlt.resource(name="scottish_gaelic_vernacular_pages", write_disposition="merge", primary_key=["url"])
    def pages() -> Iterator[dict]:
        for m_row in read_manifest_rows(subnation_slug="sct", language="gd"):
            yield {
                "url": f"file://{m_row['file_path']}",
                "title": m_row["file_name"],
                "language": "gd",
                "jurisdiction": "scotland",
                "subnation_slug": "sct",
                "education_phase": m_row["education_phase"],
                "source": "local_parquet_manifest",
                "indexed_at": datetime.now(UTC).isoformat(),
            }
        for page in crawl_website(
            base_url=SCOTTISH_GAELIC_VERNACULAR_URLS["education_scotland_gme"],
            include_paths=["/parentzone/*", "/learning-in-scotland/*"],
            max_pages=max_pages,
            max_depth=3,
        ):
            page["language"] = "gd"
            page["jurisdiction"] = "scotland"
            page["subnation_slug"] = "sct"
            page["curriculum_framework"] = "foghlam_tro_mheadhan_na_gaidhlig"
            page["indexed_at"] = datetime.now(UTC).isoformat()
            yield page

    @dlt.resource(name="scottish_gaelic_vernacular_specs", write_disposition="merge", primary_key=["source_url", "subject_slug", "stage"])
    def specs() -> Iterator[dict]:
        if not include_pdf_specs:
            return
        for row in load_scotland_subjects():
            if row.language == "gd":
                yield {
                    "source_url": row.source_url,
                    "subject_slug": row.subject_slug,
                    "stage": row.stage,
                    "display_name_en": row.display_name_en,
                    "display_name_gd": row.display_name_local,
                    "structured_function": row.structured_function,
                    "language": "gd",
                    "jurisdiction": "scotland",
                    "subnation_slug": "sct",
                    "indexed_at": datetime.now(UTC).isoformat(),
                }

    return pages, specs


__all__ = ["SCOTTISH_GAELIC_VERNACULAR_URLS", "scottish_gaelic_vernacular_source"]
