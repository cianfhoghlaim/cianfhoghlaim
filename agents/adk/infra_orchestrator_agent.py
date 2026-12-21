"""agents/adk/infra_orchestrator_agent.py — Google ADK Agent for Infrastructure Catalog &
Cross-Domain iPad/Apple Pencil Document Workflows.

Bridges:
  - bonneagar/ deployed, planned, and documented stacks (`infra_catalog`)
  - Education LC/JC/A-Level/GCSE exam paper staging & Apple Pencil writeback
  - Courts / Policing / Defence one-button fillable forms (strict Zero-Egress Local Gemma 4 `:8888`)
"""
from __future__ import annotations

import os

from agents.adk.tools.infra_and_document_tools import INFRA_AND_DOCUMENT_TOOLS

def _default_infra_model() -> str:
    explicit = os.environ.get("ADK_DEFAULT_MODEL")
    if explicit:
        return explicit
    try:
        from meaisinfhoghlaim.models import MODEL_REGISTRY

        return MODEL_REGISTRY.resolve("text_llm", "fast")
    except Exception:
        return "gemini-4-neon-aistudio"


try:
    from google.adk.agents import LlmAgent

    infra_orchestrator_agent = LlmAgent(
        name="infra_orchestrator_agent",
        model=_default_infra_model(),
        description=(
            "Queries the centralised bonneagar infrastructure & source catalog (deployed/planned/"
            "documented stacks) and orchestrates cross-domain iPad/Apple Pencil document and "
            "fillable-form workflows across Comics, Education, Courts, and Policing/Defence."
        ),
        instruction=(
            "You are the Cianfhoghlaim Infrastructure & Document Workflow Orchestrator. "
            "Use `query_infra_catalog` and `query_documented_sources` to answer questions about "
            "deployed, planned, and documented stacks or upstream sources. "
            "Use `stage_education_paper_for_ipad` for LC/JC/A-Level/GCSE blank exam PDFs, "
            "`launch_fillable_form` for one-button DocuSeal court/policy forms, and "
            "`ingest_annotated_artefact` for Apple Pencil writeback. "
            "CRITICAL: Never route `zero_egress_vault` (dlithe_vault, chosaint_vault, identity) "
            "artefacts to any external cloud LLM — always enforce Tier-3 Local Gemma 4 (:8888)."
        ),
        tools=INFRA_AND_DOCUMENT_TOOLS,
    )
except Exception:  # pragma: no cover - fallback when google-adk is not installed
    infra_orchestrator_agent = None  # type: ignore[assignment]
