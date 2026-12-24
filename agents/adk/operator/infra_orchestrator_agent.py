"""Infrastructure Catalog & Cross-Domain iPad/Apple Pencil Document Workflows ADK Agent (`agents.adk.operator.infra_orchestrator_agent`)."""
from __future__ import annotations

import os

from cianfhoghlaim.model_registry import MODEL_REGISTRY

from ..litellm_agent import litellm_model
from ..tools.infra_and_document_tools import INFRA_AND_DOCUMENT_TOOLS
from ..tools.mcp_toolsets import build_infra_mcp_toolsets
from ..tools.repo_research_tools import REPO_RESEARCH_TOOLS


def _default_infra_model() -> str:
    explicit = os.environ.get("ADK_DEFAULT_MODEL")
    if explicit:
        return explicit
    return MODEL_REGISTRY.resolve("text_llm", "fast")


try:
    from google.adk.agents import LlmAgent

    infra_orchestrator_agent = LlmAgent(
        name="infra_orchestrator_agent",
        model=litellm_model(_default_infra_model()),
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
            "Use `query_stack_source_plans`, `query_browser_sessions`, `query_game_captures`, "
            "`search_code_semantic`, `query_lakehouse_catalog`, and `get_iac_prompt` for read-only "
            "repo, source-plan, lakehouse, and Prompt-as-IaC research. "
            "CRITICAL: Never route `zero_egress_vault` (dlithe_vault, chosaint_vault, identity) "
            "artefacts to any external cloud LLM — always enforce Tier-3 Local Gemma 4 (:8888)."
        ),
        tools=[*INFRA_AND_DOCUMENT_TOOLS, *REPO_RESEARCH_TOOLS, *build_infra_mcp_toolsets()],
    )
except Exception:  # pragma: no cover
    infra_orchestrator_agent = None  # type: ignore[assignment]

__all__ = ["_default_infra_model", "infra_orchestrator_agent"]
