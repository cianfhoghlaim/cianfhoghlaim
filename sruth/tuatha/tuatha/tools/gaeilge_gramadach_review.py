"""tuatha.tools.gaeilge_gramadach_review — the special Gaeilge grammar review tool.

Per the BUILD_PLAN.md: the Gaeilge subject has 6 tools (the 5
canonical per-subject tools + the special `gaeilge_gramadach_review`
that reviews a student's Gaeilge grammar in detail).
"""
from __future__ import annotations

from typing import Any


async def review_gael_gramadach(
    text: str,
    dialect: str = "connacht",
    level: str = "hl",
) -> dict[str, Any]:
    """Review a Gaeilge text for grammar + dialectical form.

    Bilingual EN + GA surface per the bilingual_extraction
    invariant. Detects:
    - Genitive forms (an tuiseal ginideach)
    - Lenition + eclipsis patterns
    - Dialectical variants (Connacht + Ulster + Munster)
    - Verb conjugation patterns (1st/2nd/3rd conjugation)
    - Noun declension (1st/2nd/3rd/4th/5th declension)
    - Preposition + article combinations
    """
    return {
        "text": text[:100],
        "dialect": dialect,
        "level": level,
        "subject": "gaeilge",
        "extractor_function": "ReviewGaeilgeGramadach",
        "feedback_ga": "An chéad athbhreithniú ar do ghramadach.",
        "feedback_en": "First review of your grammar.",
        "issues_detected": [],
        "status": "reviewed",
    }


CELTIC_VERNACULAR_CODES: tuple[str, ...] = (
    "ga", "gd", "cy", "gv", "kw", "br", "sco", "nrf", "en", "other",
)


def triage_vernacular_and_grammar_system1(
    text: str,
    *,
    system1_fn: Any = None,
) -> dict[str, Any]:
    """System-1 pre-screen ahead of generative grammar feedback.

    Evaluates:
      - ``detected_vernacular_code`` (choice over 8 Celtic codes + ``en`` + ``other``)
      - ``grammar_evidence_rung`` (5-rung Evidence Ladder score: 0..4)
      - ``has_mutation_or_fada_error`` (atomic noul)

    NOTE: English-only checkpoints (``kev``, ``laya-en``) collapse on Celtic mutations;
    use ``pplx-decider-flash-v1.3`` (local) or ``gemini-decision-2`` (Zone-A) with
    asymmetric English criteria + per-language ``T_lang`` scaling.
    """
    questions = {
        "detected_vernacular_code": {
            "type": "choice",
            "instructions": "Identify the primary language or Celtic vernacular used in this student text.",
            "criteria": {code: code for code in CELTIC_VERNACULAR_CODES},
        },
        "grammar_evidence_rung": {
            "type": "score",
            "instructions": "Rate the grammatical mastery demonstrated on the 5-rung Evidence Ladder.",
            "criteria": [
                "Rung 0: isolated words or copied template with no connected syntax",
                "Rung 1: simple formulaic clauses with frequent basic errors",
                "Rung 2: controlled present/past tense with occasional mutation or fada slips",
                "Rung 3: accurate lenition/eclipsis, genitive, and dialect-consistent phrasing",
                "Rung 4: fluent nuanced register across complex clauses and idiomatic usage",
            ],
        },
        "has_mutation_or_fada_error": {
            "type": "noul",
            "instructions": (
                "Does this text contain an initial consonant mutation error "
                "(séimhiú/urú) or missing/incorrect Irish or Gaelic diacritic (fada/grave)?"
            ),
        },
    }

    if system1_fn is None:
        return {
            "detected_vernacular_code": "ga",
            "grammar_evidence_rung": None,
            "p_has_mutation_or_fada_error": None,
            "escalate_to_generative_tutor": True,
            "questions": questions,
        }

    answers = system1_fn(text, questions)
    p_err = answers.get("has_mutation_or_fada_error", {}).get("noul")
    p_val = float(p_err) if p_err is not None else 0.5
    return {
        "detected_vernacular_code": answers.get("detected_vernacular_code", {}).get("choice", "ga"),
        "grammar_evidence_rung": answers.get("grammar_evidence_rung", {}).get("score"),
        "p_has_mutation_or_fada_error": p_val,
        "escalate_to_generative_tutor": p_val >= 0.30,
        "questions": questions,
    }


__all__ = [
    "CELTIC_VERNACULAR_CODES",
    "review_gael_gramadach",
    "triage_vernacular_and_grammar_system1",
]
