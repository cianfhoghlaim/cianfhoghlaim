"""Celtic curriculum MotherDuck Dive — 6 Celtic languages coverage.

Added 2026-07-17. Reads from `cianfhoghlaim.celtic.curriculum.*` via
the local DuckDB destination.
"""

from __future__ import annotations


def build_celtic_curriculum_dive() -> str:
    """Return the SQL DDL for the Celtic curriculum Dive."""
    return """
    CREATE OR REPLACE VIEW md:cianfhoghlaim.dives.celtic_curriculum AS
    SELECT
        language,
        nation_code,
        education_level,
        year_levels,
        curriculum_body,
        framework_name,
        framework_name_native,
        content_text
    FROM (
        SELECT 'irish' AS language, * FROM md:cianfhoghlaim.celtic.curriculum.irish
        UNION ALL SELECT 'scottish_gaelic', * FROM md:cianfhoghlaim.celtic.curriculum.scottish_gaelic
        UNION ALL SELECT 'welsh', * FROM md:cianfhoghlaim.celtic.curriculum.welsh
        UNION ALL SELECT 'breton', * FROM md:cianfhoghlaim.celtic.curriculum.breton
        UNION ALL SELECT 'manx', * FROM md:cianfhoghlaim.celtic.curriculum.manx
        UNION ALL SELECT 'cornish', * FROM md:cianfhoghlaim.celtic.curriculum.cornish
    );
    """


CELTIC_CURRICULUM_KPI_QUERIES = {
    "per_language_coverage": """
        SELECT language, COUNT(*) AS n_specs, COUNT(DISTINCT education_level) AS n_levels
        FROM md:cianfhoghlaim.dives.celtic_curriculum
        GROUP BY language
        ORDER BY n_specs DESC;
    """,
    "per_education_level": """
        SELECT education_level, language, COUNT(*) AS n_specs
        FROM md:cianfhoghlaim.dives.celtic_curriculum
        GROUP BY education_level, language
        ORDER BY n_specs DESC;
    """,
    "curriculum_body_breakdown": """
        SELECT curriculum_body, COUNT(*) AS n_specs
        FROM md:cianfhoghlaim.dives.celtic_curriculum
        WHERE curriculum_body IS NOT NULL
        GROUP BY curriculum_body
        ORDER BY n_specs DESC;
    """,
    "year_level_distribution": """
        SELECT year_levels, COUNT(*) AS n_specs
        FROM md:cianfhoghlaim.dives.celtic_curriculum
        WHERE year_levels IS NOT NULL
        GROUP BY year_levels
        ORDER BY n_specs DESC
        LIMIT 30;
    """,
}


LANGUAGE_TO_ISO: dict[str, str] = {
    "irish": "ga",
    "scottish_gaelic": "gd",
    "welsh": "cy",
    "breton": "br",
    "manx": "gv",
    "cornish": "kw",
}

CELTIC_CURRICULUM_TRIAGE_SQL = """
CREATE OR REPLACE TABLE md_cianfhoghlaim.celtic.curriculum_outcomes_enriched AS
WITH raw_outcomes AS (
    SELECT
        sha256(
            concat_ws(
                '|',
                coalesce(language, ''),
                coalesce(nation_code, ''),
                coalesce(education_level, ''),
                coalesce(framework_name, ''),
                trim(content_text)
            )
        ) AS outcome_id,
        CASE language
            WHEN 'irish' THEN 'ga'
            WHEN 'scottish_gaelic' THEN 'gd'
            WHEN 'welsh' THEN 'cy'
            WHEN 'breton' THEN 'br'
            WHEN 'manx' THEN 'gv'
            WHEN 'cornish' THEN 'kw'
            ELSE lower(language)
        END AS iso_lang,
        nation_code AS jurisdiction,
        education_level AS stage_code,
        content_text AS outcome_text
    FROM md:cianfhoghlaim.dives.celtic_curriculum
    WHERE content_text IS NOT NULL
      AND length(trim(content_text)) >= 25
),
judged AS (
    SELECT
        *,
        -- Asymmetric prompting: Celtic text in state, English instructions/criteria for RLCD stability
        prompt_jev(
            concat_ws(chr(10), 'Language ISO: ' || iso_lang, 'Curriculum Text: ' || outcome_text),
            questions := {
                is_substantive_outcome: {
                    type: 'noul',
                    instructions: 'Does this text state a concrete student learning outcome, linguistic competency, or syllabus objective (rather than boilerplate headings, page numbers, or bibliography)?'
                },
                competency_strand: {
                    type: 'choice',
                    instructions: 'Which core language-curriculum strand does this learning outcome target?',
                    criteria: {
                        oral_aural: 'Listening comprehension, spoken fluency, pronunciation, dialect recognition, or conversation',
                        reading_literature: 'Reading comprehension, poetry, folklore, prose analysis, or textual interpretation',
                        writing_register: 'Written composition, orthography, initial consonant mutations, grammar, or formal register',
                        sociolinguistic_culture: 'Cultural heritage, community language use, bilingual identity, or civic context'
                    }
                },
                cognitive_scaffolding: {
                    type: 'score',
                    instructions: 'Rate the linguistic autonomy demanded of the learner.',
                    criteria: [
                        'Formulaic recognition: memorizing isolated vocabulary or fixed greetings with full teacher support',
                        'Guided production: applying structured grammar and mutation patterns in familiar classroom contexts',
                        'Independent fluency: spontaneous critical expression, dialect nuance, or extended literary/civic analysis'
                    ]
                }
            }
        ) AS jev_out
    FROM raw_outcomes
)
SELECT
    outcome_id,
    iso_lang,
    jurisdiction,
    stage_code,
    jev_out.is_substantive_outcome AS p_substantive,
    CASE
        -- Companion Noul guard: discard Choice when Companion Noul rejects the row as non-outcome boilerplate
        WHEN jev_out.is_substantive_outcome < 0.50 THEN 'non_outcome_boilerplate'
        ELSE jev_out.competency_strand.choice
    END AS validated_strand,
    jev_out.competency_strand.confidence AS strand_confidence,
    jev_out.cognitive_scaffolding.score AS autonomy_score_0_to_2,
    jev_out.cognitive_scaffolding.confidence AS autonomy_confidence,
    (
        jev_out.is_substantive_outcome BETWEEN 0.30 AND 0.70
        OR (jev_out.is_substantive_outcome >= 0.50 AND jev_out.competency_strand.confidence < 0.70)
    ) AS needs_system2_review
FROM judged;
"""


__all__ = [
    "CELTIC_CURRICULUM_KPI_QUERIES",
    "CELTIC_CURRICULUM_TRIAGE_SQL",
    "LANGUAGE_TO_ISO",
    "build_celtic_curriculum_dive",
]
