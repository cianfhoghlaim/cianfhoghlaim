"""Google ADK 2.16+ Multi-Agent Deep Research → Lakehouse & Plan Compiler Workflow.

Implements a deterministic 3-stage Google ADK workflow graph:
  1. `Stage1_NormalizeAndCite` (LlmAgent / FunctionTool) — extracts Markdown, GFM
     tables, headings, and Works Cited URLs from `.docx` / `.pdf` exports.
  2. `Stage2_ParallelIntelligence` (`ParallelAgent`) — runs:
     - `TaxonomyAndDecisionsAgent` (Project taxonomy + Gemini Decisions API)
     - `GoogleAiDocsVerifierAgent` (Checks against `google_ai_ecosystem_docs`)
     - `RepoGroundTruthReconcilerAgent` (Maps retired terms & active `epic-01`..`10`)
  3. `Stage3_PlanCompilerLoop` (`LoopAgent`, max_iterations=2) — emits Context Brief
     or reconciled Antigravity `/plan` + OpenSpec v2.3 draft and validates invariants.

Also exposes `get_a2a_agent_card()` for `/.well-known/agent.json` interoperability
with ADK Web Studio (`bonneagar/stacks/adk-web/` on `:8020`) and Agno A2A peers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agents.adk.config import config as adk_config

try:
    from google.adk.agents import (  # type: ignore[import-not-found]
        LlmAgent,
        LoopAgent,
        ParallelAgent,
        SequentialAgent,
    )

    ADK_AVAILABLE = True
except ImportError:  # pragma: no cover - slim data-only venv fallback
    LlmAgent = None
    LoopAgent = None
    ParallelAgent = None
    SequentialAgent = None
    ADK_AVAILABLE = False


@dataclass(frozen=True)
class AdkWorkflowDescriptor:
    """Introspectable topology descriptor (works even without `google-adk` installed)."""

    name: str
    model: str
    adk_runtime_available: bool
    stages: tuple[str, ...] = (
        "Stage1_NormalizeAndCite",
        "Stage2_ParallelIntelligence(TaxonomyAndDecisions | GoogleAiDocsVerifier | RepoGroundTruthReconciler)",
        "Stage3_PlanCompilerLoop(max_iterations=2)",
    )
    a2a_skills: tuple[str, ...] = (
        "sync_gdrive_deep_research",
        "ingest_deep_research_export",
        "classify_project_taxonomy",
        "reconcile_repo_ground_truth",
        "compile_antigravity_openspec_plan",
    )


def tool_sync_gdrive_deep_research(
    folder_name: str = "Gemini Deep Research",
    scan_root: bool = False,
    export_format: str = "md",
    dry_run: bool = False,
    max_files: int | None = None,
) -> dict[str, Any]:
    """ADK FunctionTool: incrementally sync Gemini Deep Research Google Docs into `stedding/deep_research/gdrive_exports/`."""
    from scripts.deep_research.gdrive_sync import sync_gdrive_deep_research

    fmt = "docx" if export_format == "docx" else "md"
    result = sync_gdrive_deep_research(
        folder_name=folder_name,
        scan_root=scan_root,
        export_format=fmt,
        dry_run=dry_run,
        max_files=max_files,
    )
    return result.to_dict()


def tool_normalize_research_file(file_path: str) -> dict[str, Any]:
    """ADK FunctionTool: convert a `.docx` or `.pdf` Deep Research export to Markdown + citations."""
    from dlt_sources.raw_files._citation_extractor import extract_citations
    from meaisinfhoghlaim.document_factory.converters.docx_converter import DocxConverter

    path = Path(file_path)
    if not path.exists():
        return {"status": "error", "error": f"File not found: {file_path}"}

    if path.suffix.lower() == ".docx":
        conv = DocxConverter()
        extracted = conv.extract_sync(path)
        markdown = extracted.content_text
        meta = extracted.metadata
    else:
        import pymupdf

        doc = pymupdf.open(str(path))
        markdown = "\n\n".join(page.get_text() for page in doc)
        meta = {"page_count": len(doc)}
        doc.close()

    cites = extract_citations(path)
    return {
        "status": "ok",
        "file_name": path.name,
        "char_count": len(markdown),
        "citation_count": cites.get("citation_count", 0),
        "metadata": meta,
        "preview": markdown[:1200],
    }


def tool_classify_and_reconcile(file_name: str, markdown_preview: str) -> dict[str, Any]:
    """ADK FunctionTool: classify quadrant, teams, intent, and retired references."""
    from cianfhoghlaim.dlt_common.project_taxonomy import (
        classify_research_document,
        detect_retired_references,
    )

    classification = classify_research_document(
        title=file_name, text=markdown_preview, file_name=file_name
    )
    retired = detect_retired_references(markdown_preview)
    return {
        "classification": classification.to_dict(),
        "retired_references": [r.to_dict() for r in retired],
    }


def build_deep_research_adk_workflow(*, model: str | None = None) -> Any:
    """Build the native Google ADK 2.16+ `SequentialAgent` workflow (or descriptor if offline)."""
    resolved_model = model or adk_config.model_name
    if not ADK_AVAILABLE:
        return AdkWorkflowDescriptor(
            name="deep_research_to_lakehouse_workflow",
            model=resolved_model,
            adk_runtime_available=False,
        )

    stage1_normalize = LlmAgent(
        name="Stage1_NormalizeAndCite",
        model=resolved_model,
        description="Converts Gemini Deep Research .docx/.pdf exports into Markdown, GFM tables, and deduplicated citations.",
        instruction=(
            "Call tool_normalize_research_file on the input export path and preserve all "
            "heading paths, tables, and Works Cited URLs."
        ),
        tools=[tool_sync_gdrive_deep_research, tool_normalize_research_file],
        output_key="normalized_doc",
    )

    taxonomy_agent = LlmAgent(
        name="TaxonomyAndDecisionsAgent",
        model=resolved_model,
        description="Classifies the report across Cianfhoghlaim quadrants, sruth/* verticals, teams, tags, and intent.",
        instruction=(
            "Call tool_classify_and_reconcile to assign primary quadrant, target sruth/* verticals, "
            "teams, jurisdiction tags, and ResearchIntentClass (actionable plan vs context-only)."
        ),
        tools=[tool_classify_and_reconcile],
        output_key="taxonomy_result",
    )

    docs_verifier_agent = LlmAgent(
        name="GoogleAiDocsVerifierAgent",
        model=resolved_model,
        description="Checks Google ADK, Gemini Interactions/Decisions API, and Antigravity references against primary docs.",
        instruction=(
            "Verify every referenced Gemini/DeepMind/Antigravity API against our canonical "
            "google_ai_ecosystem_docs catalog and flag deprecated interfaces."
        ),
        output_key="google_ai_docs_check",
    )

    ground_truth_agent = LlmAgent(
        name="RepoGroundTruthReconcilerAgent",
        model=resolved_model,
        description="Reconciles proposed file paths and providers against GEMINI.md and active epic-01..10.",
        instruction=(
            "Translate retired terms (opencode.json, llama-swap, ollama, op://) into canonical "
            "Antigravity, Unsloth Studio Gemma 4 (:8888), and Infisical equivalents; enforce sruth/* isolation."
        ),
        output_key="reconciliation_notes",
    )

    stage2_parallel = ParallelAgent(
        name="Stage2_ParallelIntelligence",
        sub_agents=[taxonomy_agent, docs_verifier_agent, ground_truth_agent],
    )

    plan_compiler_agent = LlmAgent(
        name="PlanCompilerAndValidator",
        model=resolved_model,
        description="Compiles Context Intelligence Cards or reconciled Antigravity /plan + OpenSpec v2.3 drafts.",
        instruction=(
            "If ResearchIntentClass is CORPUS_AND_CONTEXT_SYNTHESIS, emit a Context Intelligence Brief. "
            "Otherwise compile an Antigravity implementation plan and OpenSpec v2.3 spec delta with "
            "SHALL/MUST requirements and WHEN/THEN scenarios."
        ),
        output_key="compiled_plan",
    )

    stage3_loop = LoopAgent(
        name="Stage3_PlanCompilerLoop",
        sub_agents=[plan_compiler_agent],
        max_iterations=2,
    )

    return SequentialAgent(
        name="deep_research_to_lakehouse_workflow",
        sub_agents=[stage1_normalize, stage2_parallel, stage3_loop],
    )


def get_a2a_agent_card(base_url: str = "https://adk.cianfhoghlaim.ie") -> dict[str, Any]:
    """Return an A2A `/.well-known/agent.json` card for this ADK workflow."""
    return {
        "name": "cianfhoghlaim-deep-research-lakehouse-agent",
        "description": (
            "Ingests Gemini Deep Research (.docx/.pdf) exports and official Google AI docs into "
            "DuckLake, LanceDB, Cognee, and Graphiti, and compiles reconciled Antigravity/OpenSpec plans."
        ),
        "url": f"{base_url.rstrip('/')}/a2a/deep_research_to_lakehouse",
        "version": "1.0.0",
        "capabilities": {"streaming": True, "stateTransitionHistory": True},
        "skills": [
            {"id": "sync_gdrive_deep_research", "name": "Sync Google Drive Deep Research Exports"},
            {"id": "ingest_deep_research_export", "name": "Ingest Deep Research Export"},
            {"id": "classify_project_taxonomy", "name": "Classify Project Taxonomy & Intent"},
            {"id": "reconcile_repo_ground_truth", "name": "Reconcile Repo Ground Truth"},
            {"id": "compile_antigravity_openspec_plan", "name": "Compile Reconciled Plan"},
        ],
    }


__all__ = [
    "ADK_AVAILABLE",
    "AdkWorkflowDescriptor",
    "build_deep_research_adk_workflow",
    "get_a2a_agent_card",
    "tool_classify_and_reconcile",
    "tool_normalize_research_file",
    "tool_sync_gdrive_deep_research",
]
