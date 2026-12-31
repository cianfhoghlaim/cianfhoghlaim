"""
Exam Paper Difficulty Dive — BIEP v1 MotherDuck Dive (definition + dashboard).

A live MotherDuck dashboard for per-subject per-year per-paper
difficulty score (computed from Pydantic v2 mark weight x part complexity).

Drill-down: click a paper → view the questions + the matching
marking scheme descriptors.

Dive name: ``lc_exam_difficulty``
DuckLake tables read:
  - ``md:cianfhoghlaim.leaving_cert.<subject>_papers``
  - ``md:cianfhoghlaim.leaving_cert.<subject>_marking``

Reference: openspec/changes/2026-07-06-british-isles-education-pipeline-v1/
openspec/specs/british-isles-education-pipeline/spec.md
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .lc_syllabus_topics import BIEP_SUBJECTS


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


# The canonical SQL query.
DIVE_SQL = """
WITH paper_difficulty AS (
    SELECT
        subject, year, paper_code, level, language,
        total_marks,
        total_questions,
        CASE
            WHEN total_questions = 0 THEN 0
            ELSE ROUND(total_marks * 1.0 / total_questions, 2)
        END AS avg_marks_per_question,
        has_formula_sheet,
        has_data_booklet,
        duration_minutes
    FROM cianfhoghlaim.leaving_cert.mathematics_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language,
           total_marks, total_questions,
           CASE WHEN total_questions = 0 THEN 0
                ELSE ROUND(total_marks * 1.0 / total_questions, 2) END,
           has_formula_sheet, has_data_booklet, duration_minutes
    FROM cianfhoghlaim.leaving_cert.chemistry_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language,
           total_marks, total_questions,
           CASE WHEN total_questions = 0 THEN 0
                ELSE ROUND(total_marks * 1.0 / total_questions, 2) END,
           has_formula_sheet, has_data_booklet, duration_minutes
    FROM cianfhoghlaim.leaving_cert.geography_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language,
           total_marks, total_questions,
           CASE WHEN total_questions = 0 THEN 0
                ELSE ROUND(total_marks * 1.0 / total_questions, 2) END,
           has_formula_sheet, has_data_booklet, duration_minutes
    FROM cianfhoghlaim.leaving_cert.english_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language,
           total_marks, total_questions,
           CASE WHEN total_questions = 0 THEN 0
                ELSE ROUND(total_marks * 1.0 / total_questions, 2) END,
           has_formula_sheet, has_data_booklet, duration_minutes
    FROM cianfhoghlaim.leaving_cert.gaeilge_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language,
           total_marks, total_questions,
           CASE WHEN total_questions = 0 THEN 0
                ELSE ROUND(total_marks * 1.0 / total_questions, 2) END,
           has_formula_sheet, has_data_booklet, duration_minutes
    FROM cianfhoghlaim.leaving_cert.computer_science_papers
)
SELECT
    subject,
    year,
    paper_code,
    level,
    language,
    total_marks,
    total_questions,
    avg_marks_per_question,
    CASE
        WHEN avg_marks_per_question >= 15 THEN 'high'
        WHEN avg_marks_per_question >= 8  THEN 'medium'
        ELSE 'low'
    END AS difficulty_band,
    has_formula_sheet,
    has_data_booklet,
    duration_minutes
FROM paper_difficulty
ORDER BY subject, year, paper_code
"""


LC_EXAM_DIFFICULTY_DIVE = DiveSpec(
    name="lc_exam_difficulty",
    description=(
        "BIEP v1 — Per-subject per-year per-paper difficulty score "
        "(computed from Pydantic v2 mark weight x part complexity). "
        "Drill-down: click a paper → view the questions + the matching "
        "marking scheme descriptors."
    ),
    sql=DIVE_SQL,
    charts=[
        {
            "type": "bar",
            "title": "Average marks per question per paper (bar chart)",
            "x": "year",
            "y": "avg_marks_per_question",
            "color": "paper_code",
            "facet": "subject",
        },
        {
            "type": "heatmap",
            "title": "Difficulty band distribution per year per subject (heatmap)",
            "x": "year",
            "y": "subject",
            "value": "n_papers",
            "color_by": "difficulty_band",
        },
    ],
    filters=[
        {"column": "subject", "type": "multi_select", "options": list(BIEP_SUBJECTS)},
        {"column": "level", "type": "multi_select", "options": ["hl", "ol", "fl"]},
        {"column": "language", "type": "multi_select", "options": ["en", "ga"]},
        {"column": "year", "type": "range", "min": 1990, "max": 2026},
        {"column": "difficulty_band", "type": "multi_select", "options": ["high", "medium", "low"]},
    ],
)


LC_EXAM_BLOOM_TRIAGE_SQL = """
-- 5-level explicit-rubric Bloom cognitive demand scoring (never bare numbers, which split probability evenly).
-- Materialize once before joining with deterministic SQL counts for downstream TabPFN-v2 / TabPFN-3.5
-- (note: TabPFN-3.5 is non-commercial research only; use TabPFNv2 or TabICL v2 for commercial workloads).
CREATE OR REPLACE TABLE md:cianfhoghlaim.leaving_cert.exam_bloom_jev_enriched AS
WITH base_papers AS (
    SELECT
        subject, year, paper_code, level, language,
        total_marks, total_questions, has_formula_sheet, has_data_booklet, duration_minutes,
        concat_ws(' | ', subject, level, paper_code, 'marks=' || cast(total_marks AS VARCHAR), 'questions=' || cast(total_questions AS VARCHAR)) AS paper_summary
    FROM cianfhoghlaim.leaving_cert.mathematics_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language, total_marks, total_questions, has_formula_sheet, has_data_booklet, duration_minutes,
           concat_ws(' | ', subject, level, paper_code, 'marks=' || cast(total_marks AS VARCHAR), 'questions=' || cast(total_questions AS VARCHAR))
    FROM cianfhoghlaim.leaving_cert.chemistry_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language, total_marks, total_questions, has_formula_sheet, has_data_booklet, duration_minutes,
           concat_ws(' | ', subject, level, paper_code, 'marks=' || cast(total_marks AS VARCHAR), 'questions=' || cast(total_questions AS VARCHAR))
    FROM cianfhoghlaim.leaving_cert.geography_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language, total_marks, total_questions, has_formula_sheet, has_data_booklet, duration_minutes,
           concat_ws(' | ', subject, level, paper_code, 'marks=' || cast(total_marks AS VARCHAR), 'questions=' || cast(total_questions AS VARCHAR))
    FROM cianfhoghlaim.leaving_cert.english_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language, total_marks, total_questions, has_formula_sheet, has_data_booklet, duration_minutes,
           concat_ws(' | ', subject, level, paper_code, 'marks=' || cast(total_marks AS VARCHAR), 'questions=' || cast(total_questions AS VARCHAR))
    FROM cianfhoghlaim.leaving_cert.gaeilge_papers
    UNION ALL BY NAME
    SELECT subject, year, paper_code, level, language, total_marks, total_questions, has_formula_sheet, has_data_booklet, duration_minutes,
           concat_ws(' | ', subject, level, paper_code, 'marks=' || cast(total_marks AS VARCHAR), 'questions=' || cast(total_questions AS VARCHAR))
    FROM cianfhoghlaim.leaving_cert.computer_science_papers
),
judged AS (
    SELECT
        *,
        prompt_jev(
            paper_summary,
            questions := {
                bloom_cognitive_demand: {
                    type: 'score',
                    instructions: 'Rate the dominant Bloom cognitive demand required across this Leaving Certificate examination paper.',
                    criteria: [
                        'Remember: direct recall of definitions, dates, terms, or memorized formulae',
                        'Understand: explaining concepts, paraphrasing, or straightforward classification in familiar contexts',
                        'Apply: executing multi-step standard calculations, algorithms, or structured procedures',
                        'Analyze: decomposing unfamiliar problems, interpreting evidence, or comparing competing factors',
                        'Evaluate and Create: open-ended synthesis, formal proof construction, or sustained critical judgment'
                    ]
                }
            }
        ) AS jev_out
    FROM base_papers
)
SELECT
    subject,
    year,
    paper_code,
    level,
    language,
    total_marks,
    total_questions,
    CASE WHEN total_questions = 0 THEN 0 ELSE ROUND(total_marks * 1.0 / total_questions, 2) END AS avg_marks_per_question,
    has_formula_sheet,
    has_data_booklet,
    duration_minutes,
    jev_out.bloom_cognitive_demand.score AS bloom_score_0_to_4,
    jev_out.bloom_cognitive_demand.confidence AS bloom_confidence,
    (jev_out.bloom_cognitive_demand.confidence < 0.70) AS needs_system2_review
FROM judged;
""".strip()


def build_exam_difficulty_feature_matrix_sql(
    enriched_table: str = "md:cianfhoghlaim.leaving_cert.exam_bloom_jev_enriched",
    *,
    min_year: int = 2010,
) -> str:
    """Return SQL joining deterministic paper counts with Jev Bloom scores for TabPFN + Split Conformal Prediction."""
    return f"""
SELECT
    subject,
    year,
    paper_code,
    level,
    language,
    total_marks,
    total_questions,
    avg_marks_per_question,
    CASE WHEN duration_minutes > 0 THEN ROUND(total_marks * 1.0 / duration_minutes, 4) ELSE 0.0 END AS marks_per_minute,
    CAST(coalesce(has_formula_sheet, false) AS INTEGER) AS has_formula_sheet_flag,
    CAST(coalesce(has_data_booklet, false) AS INTEGER) AS has_data_booklet_flag,
    duration_minutes,
    bloom_score_0_to_4,
    bloom_confidence
FROM {enriched_table}
WHERE year >= {int(min_year)}
  AND bloom_confidence IS NOT NULL
ORDER BY subject, year, paper_code;
""".strip()


def save_dive_definition() -> dict[str, Any]:
    """Return the Dive spec as a JSON-serialisable dict for save_dive()."""
    return LC_EXAM_DIFFICULTY_DIVE.to_dict()


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--json":
        print(json.dumps(save_dive_definition(), indent=2))
    else:
        print(f"Dive: {LC_EXAM_DIFFICULTY_DIVE.name}")
        print(f"Description: {LC_EXAM_DIFFICULTY_DIVE.description}")
        print(f"Charts: {len(LC_EXAM_DIFFICULTY_DIVE.charts)}")
        print(f"Filters: {len(LC_EXAM_DIFFICULTY_DIVE.filters)}")
