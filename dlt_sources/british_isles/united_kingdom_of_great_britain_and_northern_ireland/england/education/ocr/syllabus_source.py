"""England OCR GCSE & GCE A-Level Syllabus DLT 1.30 DuckLake source."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import dlt

from cianfhoghlaim.dlt_common import STANDARD_BI_SCHEMA_CONTRACT
from dlt_sources.british_isles._cross.registry_loader import load_england_subjects


@dlt.source(name="eng_ocr_syllabus", schema_contract=STANDARD_BI_SCHEMA_CONTRACT)
def ocr_syllabus_source():
    @dlt.resource(name="ocr_syllabi", write_disposition="merge", primary_key=["subject_slug", "stage"])
    def syllabi() -> Iterator[dict]:
        for row in load_england_subjects():
            if row.board == "ocr":
                yield {
                    "subject_slug": row.subject_slug,
                    "stage": row.stage,
                    "board": "ocr",
                    "display_name_en": row.display_name_en,
                    "source_url": row.source_url,
                    "structured_function": row.structured_function,
                    "subnation_slug": "eng",
                    "language": "en",
                    "indexed_at": datetime.now(UTC).isoformat(),
                }

    return syllabi


__all__ = ["ocr_syllabus_source"]
