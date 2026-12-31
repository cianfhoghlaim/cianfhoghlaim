"""marimo_structured — exposes `schemas_src.extractors` callables as a marimo chat handler.

Imports `schemas_src.extractors` and wraps each canonical `@structured_extractor`
function as a `mo.ui.chat` handler so operators can interactively query and extract
curriculum specifications, exam layouts, marking guidelines, and quest packs.

Usage:
    from notebooks._shared.marimo_structured import make_structured_chat
    chat = make_structured_chat(
        functions=["ExtractCurriculumSyllabus", "ExtractExamPaperLayout"],
        subject="chemistry",
    )
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

try:
    from schemas_src import extractors as _extractors

    _HAS_STRUCTURED_OUTPUT = True
except ImportError:
    _HAS_STRUCTURED_OUTPUT = False
    _extractors = None  # type: ignore[assignment]


LC6_FUNCTIONS: list[str] = [
    "ExtractCurriculumSyllabus",
    "ExtractExamPaperLayout",
    "ExtractMarkingSchemeGuideline",
    "ExtractCrossLinguisticConcept",
    "ExtractSyllabusDiagram",
]

JC_FUNCTIONS: list[str] = [
    "ExtractJuniorCycleCurriculum",
    "ExtractJuniorCycleExamPaper",
    "ExtractJuniorCycleCBADescriptor",
    "ExtractJuniorCycleShortCourse",
]

QPACK_FUNCTIONS: list[str] = [
    "GenerateSubjectQuestPack",
    "GenerateSubjectFormativeItem",
    "ScoreSubjectFormativeResponse",
]


def get_structured_function(name: str) -> Callable[..., Any]:
    """Look up a registered `@structured_extractor` callable by name."""
    if not _HAS_STRUCTURED_OUTPUT or _extractors is None:
        raise ImportError(
            "schemas_src and cianfhoghlaim-structured-output are required."
        )
    fn = getattr(_extractors, name, None)
    if fn is None:
        raise ValueError(f"Structured extractor `{name}` does not exist in `schemas_src.extractors`.")
    return fn


def make_structured_chat(
    functions: list[str] | None = None,
    *,
    subject: str | None = None,
    default_message: str = "Ask me about the curriculum",
) -> Any:
    """Create a `mo.ui.chat` handler backed by `schemas_src.extractors` callables."""
    import marimo as mo

    functions = functions or LC6_FUNCTIONS
    extractor_fns = [get_structured_function(name) for name in functions]

    async def chat_handler(messages: Any, config: Any) -> Any:
        _ = config
        user_message = messages[-1].content if messages else ""
        if not extractor_fns:
            yield "No structured extractors configured."
            return
        try:
            response = extractor_fns[0](pdf_text=user_message, subject=subject)
            yield str(response)
        except Exception as exc:
            yield f"Error: {exc}"

    return mo.ui.chat(
        chat_handler,
        prompts=[default_message],
        show_configuration_controls=True,
    )


def make_structured_ai_llm(
    model: str = "minimax-m3",
    base_url: str = "${LITELLM_BASE_URL}",
) -> Callable[..., Any]:
    """Create a `mo.ai.llm.openai` wrapper for the canonical LiteLLM gateway."""
    import marimo as mo

    return mo.ai.llm.openai(
        model=model,
        base_url=base_url,
    )


__all__ = [
    "JC_FUNCTIONS",
    "LC6_FUNCTIONS",
    "QPACK_FUNCTIONS",
    "_HAS_STRUCTURED_OUTPUT",
    "get_structured_function",
    "make_structured_ai_llm",
    "make_structured_chat",
]
