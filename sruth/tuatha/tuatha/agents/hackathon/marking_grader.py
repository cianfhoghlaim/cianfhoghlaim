"""tuatha.agents.hackathon.marking_grader — the Adaptive Marking Grader.

Per the
`openspec/changes/2026-08-21-biiep-hackathon-agentic-educational-system-v1/`:
the student uploads answer + marking scheme → instant grade + feedback.
"""
from __future__ import annotations

from google.adk.agents import LlmAgent

from ...config import TuathaConfig
from ...routing import build_wire

_wire = build_wire(
    ncca_subject="marking_grader",
    module_slug="marking_grader",
    display_name="Marking Grader",
    schema_prefix="MarkGrade",
    langfuse_trace_name="agent.marking_grader.<verb>",
    cognee_dataset="cianfhoghlaim_marking_grader",
    letta_agent_id="cianfhoghlaim-marking-grader-agent",
)

config = TuathaConfig.from_env()


marking_grader_agent = LlmAgent(
    name="marking_grader_agent",
    model=config.litellm.resolve_model("text_llm", "hackathon_agent"),
    description=(
        "Adaptive Marking Grader. Student uploads answer + "
        "marking scheme → instant grade + feedback. Supports the "
        "6 canonical jurisdictions {NCCA, AQA, SQA, WJEC, CCEA, IoM}. "
        "Uses the OCR Router + Pydantic v2 ScoreMarkingScheme + Pydantic v2 "
        "GenerateFeedback."
    ),
    instruction=(
        "You are the Adaptive Marking Grader. The student "
        "uploads (1) their written answer (PDF or photo) and "
        "(2) the marking scheme PDF. Extract via the OCR Router, "
        "match against the marking scheme, write personalised "
        "feedback, and persist the grade to the Cognee memory "
        "bank.\n\n"
        "THE 6 CANONICAL JURISDICTIONS: {NCCA, AQA, SQA, WJEC, CCEA, IoM}.\n\n"
        "LANGUAGE: English only."
    ),
    output_key="marking_grader_response",
)


__all__ = ["_wire", "config", "marking_grader_agent"]
