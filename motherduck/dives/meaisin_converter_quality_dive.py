"""meaisinfhoghlaim Converter Quality Dive — BIEP v3 MotherDuck Dive.

Per the meaisinfhoghlaim v5 umbrella spec.

The BIEP v3 Converter Quality Dive. Surfaces conversion quality
(text accuracy, table detection rate, OCR confidence) per converter.

Dive name: ``meaisin_converter_quality_dive``
DuckLake tables read:
  - ``md:cianfhoghlaim.education.meaisin.converter.<name>.rows``
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

CONVERTERS = (
    "docling",
    "marker",
    "unstructured",
    "deepseekocr",
    "pymupdf4llm",
    "curriculum_document",
    "pdf_factory",
)


@dataclass
class DiveSpec:
    name: str
    description: str
    sql: str
    charts: list[dict[str, Any]] = field(default_factory=list)
    filters: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "sql": self.sql,
            "charts": self.charts,
            "filters": self.filters,
        }


DIVE_SQL = f"""
WITH converter_quality AS (
    {' UNION ALL BY NAME '.join(
        f"SELECT '{c}' AS converter, "
        f"AVG(text_accuracy) AS avg_text_accuracy, "
        f"AVG(table_detection_rate) AS avg_table_detection_rate, "
        f"AVG(ocr_confidence) AS avg_ocr_confidence, "
        f"COUNT(*) AS sample_count "
        f"FROM cianfhoghlaim.education.meaisin.converter.{c}.rows"
        for c in CONVERTERS
    )}
)
SELECT * FROM converter_quality
ORDER BY avg_text_accuracy DESC
"""


MEASIN_CONVERTER_QUALITY_DIVE = DiveSpec(
    name="meaisin_converter_quality_dive",
    description=(
        "BIEP v3 — meaisinfhoghlaim 7-converter quality overview. "
        "Surfaces per-converter text accuracy, table detection rate, "
        "and OCR confidence."
    ),
    sql=DIVE_SQL,
    charts=[
        {
            "type": "bar",
            "title": "Text accuracy per converter (bar chart)",
            "x": "converter",
            "y": "avg_text_accuracy",
        },
        {
            "type": "bar",
            "title": "Table detection rate per converter (bar chart)",
            "x": "converter",
            "y": "avg_table_detection_rate",
        },
        {
            "type": "bar",
            "title": "OCR confidence per converter (bar chart)",
            "x": "converter",
            "y": "avg_ocr_confidence",
        },
    ],
    filters=[
        {"column": "converter", "type": "multi_select", "options": list(CONVERTERS)},
    ],
)


CONVERTER_MOJIBAKE_JEV_SQL = """
-- Materialize atomic mojibake / dropped Irish-Gaelic fada Noul checks per content hash.
CREATE OR REPLACE TABLE md:cianfhoghlaim.education.meaisin.converter_mojibake_jev_audit AS
WITH converter_chunks AS (
    SELECT
        sha256(trim(markdown_text)) AS content_sha256,
        converter,
        markdown_text,
        text_accuracy,
        table_detection_rate,
        ocr_confidence
    FROM cianfhoghlaim.education.meaisin.converter_markdown_chunks
    WHERE markdown_text IS NOT NULL
      AND length(trim(markdown_text)) >= 25
),
judged AS (
    SELECT
        *,
        prompt_jev(
            markdown_text,
            questions := {
                has_ocr_mojibake_or_dropped_fada: {
                    type: 'noul',
                    instructions: 'Does this converted Markdown text show OCR mojibake, garbled non-ASCII characters, replacement glyphs, or corrupted/dropped Irish or Scottish Gaelic diacritics (fadas/graves)?'
                }
            }
        ) AS jev_out
    FROM converter_chunks
)
SELECT
    converter,
    content_sha256,
    text_accuracy,
    table_detection_rate,
    ocr_confidence,
    jev_out.has_ocr_mojibake_or_dropped_fada AS p_mojibake_or_dropped_fada,
    (jev_out.has_ocr_mojibake_or_dropped_fada >= 0.70) AS flagged_mojibake,
    (jev_out.has_ocr_mojibake_or_dropped_fada BETWEEN 0.30 AND 0.70) AS needs_human_fada_review
FROM judged;
""".strip()


def save_dive_definition() -> dict[str, Any]:
    return MEASIN_CONVERTER_QUALITY_DIVE.to_dict()


if __name__ == "__main__":
    import json
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--json":
        print(json.dumps(save_dive_definition(), indent=2))
    else:
        print(f"Dive: {MEASIN_CONVERTER_QUALITY_DIVE.name}")
        print(f"Description: {MEASIN_CONVERTER_QUALITY_DIVE.description}")
        print(f"Charts: {len(MEASIN_CONVERTER_QUALITY_DIVE.charts)}")
        print(f"Filters: {len(MEASIN_CONVERTER_QUALITY_DIVE.filters)}")
