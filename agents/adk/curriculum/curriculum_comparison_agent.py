"""Curriculum Comparison Agent (`agents.adk.curriculum.curriculum_comparison_agent`)."""
from __future__ import annotations

import datetime

from google.adk.planners import BuiltInPlanner
from google.genai import types as genai_types
from pydantic import BaseModel

from agents.tools.curriculum import (
    compare_curricula,
    find_similar_content,
    get_learning_outcomes,
    search_curriculum,
)
from agents.wiring import get_wiring, wire_agent

from ..config import CURRICULUM_FRAMEWORKS
from ..litellm_agent import make_litellm_agent


class CurriculumMapping(BaseModel):
    """Mapping between curricula in different nations."""

    subject: str
    stage: str
    nations: list[str]
    alignments: list[dict]
    gaps: list[dict]


class SubjectComparison(BaseModel):
    """Detailed subject comparison across nations."""

    subject: str
    nations: list[str]
    age_ranges: dict[str, str]
    assessment_methods: dict[str, list[str]]
    key_similarities: list[str]
    key_differences: list[str]
    bilingual_provision: dict[str, bool]


curriculum_comparison_agent = make_litellm_agent(
    name="curriculum_comparison_agent",
    description="Compares curricula and learning outcomes across British Isles nations.",
    model_alias=None,
    planner=BuiltInPlanner(
        thinking_config=genai_types.ThinkingConfig(include_thoughts=True)
    ),
    instruction=(
        "You are a curriculum comparison specialist for British Isles education systems.\n"
        f"CURRICULUM FRAMEWORKS:\n{CURRICULUM_FRAMEWORKS}\n"
        f"Current date: {datetime.datetime.now().strftime('%Y-%m-%d')}\n"
        "Use `search_curriculum`, `find_similar_content`, `compare_curricula`, and "
        "`get_learning_outcomes` to map equivalent stages, outcomes, and bilingual provisions."
    ),
    tools=[
        search_curriculum,
        find_similar_content,
        compare_curricula,
        get_learning_outcomes,
    ],
    output_key="curriculum_comparison",
)

learning_outcome_mapper = make_litellm_agent(
    name="learning_outcome_mapper",
    description="Maps learning outcomes between national curricula.",
    model_alias=None,
    instruction="Map equivalent learning outcomes across Ireland, England, Scotland, Wales, and NI.",
    tools=[search_curriculum, find_similar_content],
    output_key="lo_mapping",
)

assessment_comparator = make_litellm_agent(
    name="assessment_comparator",
    description="Compares assessment approaches across British Isles nations.",
    model_alias=None,
    instruction="Compare terminal exams, coursework, CBAs, and oral components across GCSE/A-Level, Nat 5/Higher, and JC/LC.",
    output_key="assessment_comparison",
)

bilingual_curriculum_expert = make_litellm_agent(
    name="bilingual_curriculum_expert",
    description="Expert on bilingual and Celtic language education (Gaelscoileanna, Welsh-medium, GME, Manx).",
    model_alias=None,
    instruction="Analyze bilingual and Celtic-medium curriculum and assessment provisions across the British Isles.",
    tools=[search_curriculum],
    output_key="bilingual_analysis",
)

wire = wire_agent(get_wiring("curriculum_comparison_agent"))

__all__ = [
    "CurriculumMapping",
    "SubjectComparison",
    "assessment_comparator",
    "bilingual_curriculum_expert",
    "curriculum_comparison_agent",
    "learning_outcome_mapper",
    "wire",
]
