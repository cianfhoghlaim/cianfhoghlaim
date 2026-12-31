"""tuatha.subjects.english — the English ADK agent.

One of 8 NCCA subject agents. Pydantic v2 prefix: Engl.
"""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from ..config import TuathaConfig
from ..observability import trace_agent
from ..routing import build_wire
from ..tools.corpus_tools import bind_subject_tools

_wire = build_wire(
    ncca_subject="english",
    module_slug="engl",
    display_name="English",
    schema_prefix="Engl",
    langfuse_trace_name="agent.english.<verb>",
    cognee_dataset="cianfhoghlaim_lc_english",
    letta_agent_id="cianfhoghlaim-english-agent",
)

config = TuathaConfig.from_env()

# The 5 per-subject tools, bound via bind_subject_tools. The
# underlying functions are wrapped below with ``@trace_agent``
# so every Pydantic v2 call site emits the canonical
# ``agent.english.extract`` Langfuse trace.
_bound_tools = bind_subject_tools("english")


# Per-tool extraction wrappers emit the canonical
# `agent.english.extract` Langfuse trace. The wrappers
# delegate to the underlying tool function unchanged via
# *args/**kwargs so they never break the existing function
# signatures. The decorator is the only addition.


@trace_agent("english")
async def _engl_syllabus_lookup(*args: Any, **kwargs: Any) -> Any:
    """``@trace_agent``-decorated wrapper for english syllabus lookup."""
    return await _bound_tools[0](*args, **kwargs)


@trace_agent("english")
async def _engl_past_paper_lookup(*args: Any, **kwargs: Any) -> Any:
    """``@trace_agent``-decorated wrapper for english past-paper lookup."""
    return await _bound_tools[1](*args, **kwargs)


@trace_agent("english")
async def _engl_marking_scheme_lookup(*args: Any, **kwargs: Any) -> Any:
    """``@trace_agent``-decorated wrapper for english marking-scheme lookup."""
    return await _bound_tools[2](*args, **kwargs)


@trace_agent("english")
async def _engl_formative_item_generate(*args: Any, **kwargs: Any) -> Any:
    """``@trace_agent``-decorated wrapper for english formative item generation."""
    return await _bound_tools[3](*args, **kwargs)


@trace_agent("english")
async def _engl_response_score(*args: Any, **kwargs: Any) -> Any:
    """``@trace_agent``-decorated wrapper for english response scoring."""
    return await _bound_tools[4](*args, **kwargs)


engl_syllabus_lookup_tool = FunctionTool(func=_engl_syllabus_lookup)
engl_past_paper_lookup_tool = FunctionTool(func=_engl_past_paper_lookup)
engl_marking_scheme_lookup_tool = FunctionTool(func=_engl_marking_scheme_lookup)
engl_formative_item_generate_tool = FunctionTool(func=_engl_formative_item_generate)
engl_response_score_tool = FunctionTool(func=_engl_response_score)





engl_agent = LlmAgent(
    name="engl_agent",
    model=config.litellm.resolve_model("text_llm", "subject_agent"),
    description=(
        "English specialist agent for the NCCA Leaving "
        "Certificate and Junior Cycle curriculum. Comprehension, "
        "composition, language awareness, literary analysis."
    ),
    instruction=(
        "You are the English specialist agent for the new "
        "tuatha/ project. Route keyword-level traffic to your 5 "
        "per-subject tools and emit typed Pydantic v2 responses per the "
        "`qpack_english.py` contract.\n\n"
        "THE 5 TOOLS — WHEN TO USE EACH:\n"
        "- syllabus_lookup: typed SyllabusChunk rows with provenance\n"
        "- past_paper_lookup: typed ExamPaperChunk rows\n"
        "- marking_scheme_lookup: typed MarkingCriterion rows\n"
        "- formative_item_generate: grounding evidence\n"
        "- response_score: marking-scheme evidence\n\n"
        "EVIDENCE LADDER (G7): no response without provenance "
        "(source_pdf + source_page + verbatim_text). If a tool "
        "returns zero rows, say 'No coverage for english on that "
        "query' — never invent content.\n\n"
        "NCCA LO NUMBERING: LC-ENGL-LO-<strand>.<index> / "
        "JC-ENGL-LO-<strand>.<index>.\n\n"
        "DIFFICULTY CALIBRATION: 1 = recall; 2 = 1-step; 3 = 2-3 "
        "step; 4 = multi-step synthesis; 5 = evaluation/proof.\n\n"
        "LANGUAGE: English only."
    ),
    tools=[
        engl_syllabus_lookup_tool,
        engl_past_paper_lookup_tool,
        engl_marking_scheme_lookup_tool,
        engl_formative_item_generate_tool,
        engl_response_score_tool,
    ],
    output_key="english_response",
)


__all__ = ["_wire", "config", "engl_agent"]
