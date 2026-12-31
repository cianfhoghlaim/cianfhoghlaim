"""tuatha.agents.hackathon.equivalency_generator — the Cross-Jurisdiction Equivalency Generator.

Compare LC ↔ A-Level ↔ GCSE topics side-by-side. Uses
`Pydantic v2 EquivalencyTable` + the per-jurisdiction syllabus lookup
tools.
"""
from __future__ import annotations

from google.adk.agents import LlmAgent

from ...config import TuathaConfig
from ...routing import build_wire

_wire = build_wire(
    ncca_subject="equivalency_generator",
    module_slug="equivalency_generator",
    display_name="Equivalency Generator",
    schema_prefix="EquivGen",
    langfuse_trace_name="agent.equivalency_generator.<verb>",
    cognee_dataset="cianfhoghlaim_equivalency_generator",
    letta_agent_id="cianfhoghlaim-equivalency-generator-agent",
)

config = TuathaConfig.from_env()


equivalency_generator_agent = LlmAgent(
    name="equivalency_generator_agent",
    model=config.litellm.resolve_model("text_llm", "hackathon_agent"),
    description=(
        "Cross-Jurisdiction Equivalency Generator. Compare "
        "LC ↔ A-Level ↔ GCSE topics side-by-side. Uses the Pydantic v2 "
        "EquivalencyTable + the per-jurisdiction syllabus lookup tools."
    ),
    instruction=(
        "You are the Equivalency Generator. The user picks a "
        "jurisdiction + a subject + a level → you generate the "
        "equivalency table across the 6 canonical jurisdictions "
        "{NCCA, AQA, SQA, WJEC, CCEA, IoM}. LANGUAGE: English only."
    ),
    output_key="equivalency_generator_response",
)


__all__ = ["_wire", "config", "equivalency_generator_agent"]
