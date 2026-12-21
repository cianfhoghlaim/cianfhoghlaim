"""
Marking Scheme Complexity Dive — BIEP v1 MotherDuck Dive (definition + dashboard).

A live MotherDuck dashboard for per-subject per-topic average
descriptor count + grade-band distribution.

Drill-down: click a topic → view the full marking scheme text for
the years it appeared.

Dive name: ``lc_marking_complexity``
DuckLake tables read:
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


DIVE_SQL = """
WITH marking_union AS (
    SELECT subject, year, level, language, topic, band,
           cardinality(descriptor_text_en) AS descriptor_word_count
    FROM cianfhoghlaim.leaving_cert.mathematics_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band,
           cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.chemistry_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band,
           cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.geography_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band,
           cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.english_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band,
           cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.gaeilge_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band,
           cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.computer_science_marking
)
SELECT
    subject,
    topic,
    level,
    language,
    band,
    year,
    count(*) AS n_descriptors,
    avg(descriptor_word_count) AS avg_descriptor_word_count,
    max(year) AS most_recent_year
FROM marking_union
WHERE subject IN ('mathematics', 'chemistry', 'geography', 'gaeilge', 'english', 'computer_science')
GROUP BY subject, topic, level, language, band, year
ORDER BY subject, topic, band
"""


LC_MARKING_COMPLEXITY_DIVE = DiveSpec(
    name="lc_marking_complexity",
    description=(
        "BIEP v1 — Per-subject per-topic average descriptor count + "
        "grade-band distribution. Drill-down: click a topic → view the "
        "full marking scheme text for the years it appeared."
    ),
    sql=DIVE_SQL,
    charts=[
        {
            "type": "heatmap",
            "title": "Marking scheme complexity per subject per topic (heatmap)",
            "x": "topic",
            "y": "subject",
            "value": "n_descriptors",
        },
        {
            "type": "bar",
            "title": "Grade-band distribution per subject (bar chart)",
            "x": "band",
            "y": "n_descriptors",
            "color": "band",
            "facet": "subject",
        },
    ],
    filters=[
        {"column": "subject", "type": "multi_select", "options": list(BIEP_SUBJECTS)},
        {"column": "level", "type": "multi_select", "options": ["hl", "ol", "fl"]},
        {"column": "language", "type": "multi_select", "options": ["en", "ga"]},
        {"column": "year", "type": "range", "min": 1990, "max": 2026},
    ],
)


LC_MARKING_DISCRETION_TRIAGE_SQL = """
-- 5-level explicit-rubric marker judgment discretion + atomic partial-credit trap Noul.
-- Materialize once before joining with deterministic SQL counts for TabPFN + Split Conformal Prediction.
CREATE OR REPLACE TABLE md:cianfhoghlaim.leaving_cert.marking_discretion_jev_enriched AS
WITH base_descriptors AS (
    SELECT subject, year, level, language, topic, band, array_to_string(descriptor_text_en, ' ') AS descriptor_text, cardinality(descriptor_text_en) AS descriptor_word_count
    FROM cianfhoghlaim.leaving_cert.mathematics_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band, array_to_string(descriptor_text_en, ' '), cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.chemistry_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band, array_to_string(descriptor_text_en, ' '), cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.geography_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band, array_to_string(descriptor_text_en, ' '), cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.english_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band, array_to_string(descriptor_text_en, ' '), cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.gaeilge_marking
    UNION ALL BY NAME
    SELECT subject, year, level, language, topic, band, array_to_string(descriptor_text_en, ' '), cardinality(descriptor_text_en)
    FROM cianfhoghlaim.leaving_cert.computer_science_marking
),
judged AS (
    SELECT
        *,
        prompt_jev(
            concat_ws(chr(10), 'Subject: ' || subject, 'Topic: ' || coalesce(topic, ''), 'Band: ' || coalesce(band, ''), 'Descriptor: ' || coalesce(descriptor_text, '')),
            questions := {
                marker_judgment_discretion: {
                    type: 'score',
                    instructions: 'Rate how much subjective examiner judgment this marking-scheme descriptor requires when awarding marks.',
                    criteria: [
                        'Fully objective: exact numeric answer, single token, or unambiguous binary checklist match',
                        'Structured equivalence: accepts a small closed set of listed synonyms, units, or algebraic forms',
                        'Guided partial credit: examiner matches candidate work against banded error-carried-forward rules',
                        'Substantial discretion: examiner weighs quality of argument, SRP depth, or alternative valid methods',
                        'High holistic judgment: broad qualitative rubric across extended prose, essay, or creative expression'
                    ]
                },
                has_partial_credit_trap: {
                    type: 'noul',
                    instructions: 'Does this descriptor contain a specific deduction, unit penalty, fada/orthography condition, or error-carried-forward trap that commonly causes candidates to lose partial credit?'
                }
            }
        ) AS jev_out
    FROM base_descriptors
    WHERE descriptor_text IS NOT NULL
      AND length(trim(descriptor_text)) >= 10
)
SELECT
    subject,
    year,
    level,
    language,
    topic,
    band,
    descriptor_word_count,
    jev_out.marker_judgment_discretion.score AS discretion_score_0_to_4,
    jev_out.marker_judgment_discretion.confidence AS discretion_confidence,
    jev_out.has_partial_credit_trap AS p_partial_credit_trap,
    (
        jev_out.marker_judgment_discretion.confidence < 0.70
        OR jev_out.has_partial_credit_trap BETWEEN 0.30 AND 0.70
    ) AS needs_system2_review
FROM judged;
""".strip()


def build_marking_complexity_feature_matrix_sql(
    enriched_table: str = "md:cianfhoghlaim.leaving_cert.marking_discretion_jev_enriched",
    *,
    min_year: int = 2010,
) -> str:
    """Return aggregated marking-complexity features combining SQL counts and Jev discretion/trap signals."""
    return f"""
SELECT
    subject,
    topic,
    level,
    language,
    band,
    year,
    count(*) AS n_descriptors,
    avg(descriptor_word_count) AS avg_descriptor_word_count,
    avg(discretion_score_0_to_4) AS avg_discretion_score,
    avg(discretion_confidence) AS avg_discretion_confidence,
    avg(p_partial_credit_trap) AS partial_credit_trap_rate
FROM {enriched_table}
WHERE year >= {int(min_year)}
GROUP BY subject, topic, level, language, band, year
ORDER BY subject, topic, band;
""".strip()


def save_dive_definition() -> dict[str, Any]:
    """Return the Dive spec as a JSON-serialisable dict for save_dive()."""
    return LC_MARKING_COMPLEXITY_DIVE.to_dict()


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--json":
        print(json.dumps(save_dive_definition(), indent=2))
    else:
        print(f"Dive: {LC_MARKING_COMPLEXITY_DIVE.name}")
        print(f"Description: {LC_MARKING_COMPLEXITY_DIVE.description}")
        print(f"Charts: {len(LC_MARKING_COMPLEXITY_DIVE.charts)}")
        print(f"Filters: {len(LC_MARKING_COMPLEXITY_DIVE.filters)}")
