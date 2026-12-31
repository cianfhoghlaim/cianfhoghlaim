"""4-Stage British Isles Subject Agents (`agents.adk.stages.stage_agents`).

DRY factory constructing the 4 canonical stage experts (`lc_subject_agent`,
`jc_subject_agent`, `gcse_subject_agent`, `alevel_subject_agent`) via
`make_litellm_agent` + `StructuredFunctionTool` + `agents.adk.subjects`.
"""
from __future__ import annotations

from typing import Any

from agents.integrations.structured_function_tool import StructuredFunctionTool
from agents.tools.curriculum import get_learning_outcomes, search_curriculum

from ..litellm_agent import make_litellm_agent

LC_SUBJECT_FUNCTIONS: list[str] = [
    "ExtractCurriculumSyllabus",
    "ExtractExamPaperLayout",
    "ExtractMarkingSchemeGuideline",
    "ExtractCrossLinguisticConcept",
    "ExtractSyllabusDiagram",
    "ExtractCircular",
    "LinkCircularToSyllabus",
    "ClassifyCircular",
    "ExtractLCTopicExtraction",
    "GenerateSubjectQuestPack",
    "GenerateSubjectFormativeItem",
    "ScoreSubjectFormativeResponse",
]

JC_SUBJECT_FUNCTIONS: list[str] = [
    "ExtractJuniorCycleCurriculum",
    "ExtractJuniorCycleExamPaper",
    "ExtractJuniorCycleCBADescriptor",
    "ExtractJuniorCycleShortCourse",
    "GenerateSubjectQuestPack",
]

GCSE_FUNCTIONS: list[str] = [
    "ExtractGCSECurriculumSyllabus",
    "ExtractGCSEExamPaperLayout",
    "ExtractGCSEMarkingSchemeGuideline",
    "ExtractGCSESyllabusDiagram",
    "ExtractGCSECrossSubjectTopics",
    "ExtractGCSEPerQuestionScheme",
    "GenerateSubjectQuestPack",
]

ALEVEL_FUNCTIONS: list[str] = [
    "ExtractALevelCurriculumSyllabus",
    "ExtractALevelExamPaperLayout",
    "ExtractALevelMarkingSchemeGuideline",
    "ExtractALevelSyllabusDiagram",
    "ExtractALevelCrossSubjectTopics",
    "ExtractALevelPerQuestionScheme",
    "GenerateSubjectQuestPack",
]


def _build_stage_tools(function_names: list[str]) -> list[Any]:
    return [StructuredFunctionTool(fn) for fn in function_names]


def build_stage_agent(
    *,
    name: str,
    description: str,
    instruction: str,
    tools: list[Any],
) -> Any:
    """Construct a stage `LlmAgent` routed through `MODEL_REGISTRY` via `make_litellm_agent`."""
    return make_litellm_agent(
        name=name,
        description=description,
        model_alias=None,
        temperature=0.3,
        max_output_tokens=8192,
        instruction=instruction,
        tools=tools,
    )


LC_SUBJECT_TOOLS = [
    *_build_stage_tools(LC_SUBJECT_FUNCTIONS),
    search_curriculum,
    get_learning_outcomes,
]
JC_SUBJECT_TOOLS = [
    *_build_stage_tools(JC_SUBJECT_FUNCTIONS),
    search_curriculum,
    get_learning_outcomes,
]
GCSE_TOOLS = _build_stage_tools(GCSE_FUNCTIONS)
ALEVEL_TOOLS = _build_stage_tools(ALEVEL_FUNCTIONS)

lc_subject_agent = build_stage_agent(
    name="lc_subject_agent",
    description=(
        "Expert on Irish Leaving Certificate (LC) subjects. Specialises in extracting "
        "curriculum syllabuses, exam papers, marking schemes, cross-linguistic concepts "
        "(EN <-> GA), and syllabus diagrams for the 14 NCCA LC subjects."
    ),
    instruction=(
        "You are the **Leaving Cycle (LC) Subject Agent** for the Irish Leaving Certificate. "
        "Always cite the NCCA LO code (e.g., `LC-CHEM-LO-023`) and source PDF page, and provide "
        "bilingual EN + GA fields where applicable."
    ),
    tools=LC_SUBJECT_TOOLS,
)

jc_subject_agent = build_stage_agent(
    name="jc_subject_agent",
    description=(
        "Expert on Irish Junior Cycle (JC) subjects (ages 12-15). Specialises in extracting "
        "NCCA Junior Cycle syllabuses, exam papers, CBA descriptors, and short courses for "
        "Mathematics, English, Gaeilge, Science, Geography, History, CSPE, and SPHE."
    ),
    instruction=(
        "You are the **Junior Cycle (JC) Subject Agent** for the Irish Junior Cycle (ages 12-15). "
        "Always cite the NCCA LO code (e.g., `JC-MATH-LO-001`) and source PDF page."
    ),
    tools=JC_SUBJECT_TOOLS,
)

gcse_subject_agent = build_stage_agent(
    name="gcse_subject_agent",
    description=(
        "Expert on England GCSE subjects (ages 14-16). Specialises in extracting AQA / OCR / "
        "Edexcel specification data for the 9 priority GCSE subjects (27 sub-spaces)."
    ),
    instruction=(
        "You are the **GCSE Subject Agent** for England GCSEs (AQA, OCR, Edexcel). "
        "Always cite the awarding-body LO code (e.g., `GCSE-MATH-LO-001`) and source PDF page."
    ),
    tools=GCSE_TOOLS,
)

alevel_subject_agent = build_stage_agent(
    name="alevel_subject_agent",
    description=(
        "Expert on England A-Level (GCE Advanced Level) subjects. Specialises in extracting "
        "AQA / OCR / Edexcel specification data for the 15 priority A-Level subjects (45 sub-spaces)."
    ),
    instruction=(
        "You are the **A-Level Subject Agent** for England GCE Advanced Level (AQA, OCR, Edexcel). "
        "Always cite the awarding-body LO code (e.g., `AL-MATH-LO-001`) and source PDF page."
    ),
    tools=ALEVEL_TOOLS,
)

__all__ = [
    "ALEVEL_FUNCTIONS",
    "ALEVEL_TOOLS",
    "GCSE_FUNCTIONS",
    "GCSE_TOOLS",
    "JC_SUBJECT_FUNCTIONS",
    "JC_SUBJECT_TOOLS",
    "LC_SUBJECT_FUNCTIONS",
    "LC_SUBJECT_TOOLS",
    "alevel_subject_agent",
    "build_stage_agent",
    "gcse_subject_agent",
    "jc_subject_agent",
    "lc_subject_agent",
]
