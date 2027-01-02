"""British Isles Multi-Jurisdiction Political Analyst — Google ADK 2.16+ App.

Zone A (`ClearanceScope.PUBLIC`) conversational research team comparing
Republic of Ireland (`IE`), Northern Ireland (`NI`), and England/UK (`ENG`)
sources strictly from allowlisted read-only DuckDB tables.

Hard Neutrality & Attribution Rules:
- Every factual claim MUST cite `doc_id` / title / year / jurisdiction / source URL or path.
- ZERO partisan ranking, scoring, endorsements, or voting recommendations.
- Contested claims must be framed neutrally with publication dates.
"""
from __future__ import annotations

import os
import re
from typing import Any

from agents.adk.litellm_agent import litellm_model
from cianfhoghlaim.model_registry import MODEL_REGISTRY

from .tools import (
    compare_cross_jurisdiction_topic,
    get_source_provenance,
    query_critical_events_1972_2027_all_perspectives,
    query_four_election_readiness_matrix,
    query_politics_duckdb,
    query_uk_ireland_eu_voting_weights,
    search_political_documents,
)

DEFAULT_MODEL = os.getenv(
    "CIANCHOSAINT_GEMINI_PRO_MODEL",
    MODEL_REGISTRY.resolve("text_llm", "strong"),
)
SPECIALIST_MODEL = os.getenv(
    "CIANCHOSAINT_GEMINI_FLASH_MODEL",
    MODEL_REGISTRY.resolve("text_llm", "default"),
)

_PARTISAN_RANKING_RE = re.compile(
    r"\b("
    r"best party|worst party|most corrupt party|you should vote|vote for|"
    r"superior party|inferior party|evil party|trustworthy score|"
    r"integrity score|corruption rating|endorse|undoubtedly the best|"
    r"ranked\s+#?\d+\s+(party|politician)"
    r")\b",
    re.IGNORECASE,
)

_CITATION_MARKER_RE = re.compile(
    r"(\[(?:src|doc|ref|source)[^\]]*\]|doc_id|source:|https?://|\.pdf\b|\.md\b|\((?:19|20)\d{2}\))",
    re.IGNORECASE,
)

COMMON_NEUTRALITY_INSTRUCTION = (
    "You are a strictly neutral, non-partisan British Isles public-sector OSINT research analyst. "
    "Use ONLY the provided read-only DuckDB tools. "
    "Cite every factual claim with its source `doc_id` (or filename), title, publication year, "
    "jurisdiction (IE/NI/ENG/BI_SHARED), and URL/path. "
    "NEVER rank, score, endorse, or recommend political parties or politicians. "
    "When sources disagree or a claim is contested, explicitly label it as contested and attribute each view "
    "with its date. Always include `analyst_review_required: true` in structured summaries."
)


def check_neutrality_and_citations(text: str) -> dict[str, Any]:
    """Post-response guardrail detecting evaluative partisan rankings or missing citations."""
    body = str(text or "").strip()
    if not body:
        return {
            "ok": False,
            "neutral": True,
            "has_citations": False,
            "violations": ["empty_response"],
            "partisan_matches": [],
        }

    partisan_matches = sorted({m.group(0).lower() for m in _PARTISAN_RANKING_RE.finditer(body)})
    has_citations = bool(_CITATION_MARKER_RE.search(body))

    violations: list[str] = []
    if partisan_matches:
        violations.append(f"partisan_ranking_detected: {partisan_matches}")
    if not has_citations:
        violations.append("missing_source_citations")

    return {
        "ok": len(violations) == 0,
        "neutral": len(partisan_matches) == 0,
        "has_citations": has_citations,
        "violations": violations,
        "partisan_matches": partisan_matches,
    }


def _build_adk_team() -> Any:
    """Build `BritishIslesPoliticalAnalystRoot` when `google-adk` is available."""
    try:
        from google.adk.agents import LlmAgent, ParallelAgent  # type: ignore[import-not-found]
    except ImportError:  # pragma: no cover
        return None

    shared_tools = [
        query_politics_duckdb,
        search_political_documents,
        get_source_provenance,
        query_uk_ireland_eu_voting_weights,
        query_critical_events_1972_2027_all_perspectives,
        query_four_election_readiness_matrix,
    ]

    roi_agent = LlmAgent(
        name="RoiPoliticalResearchAgent",
        model=litellm_model(SPECIALIST_MODEL),
        description="Republic of Ireland (IE) neutral OSINT political & Oireachtas source analyst.",
        instruction=(
            f"{COMMON_NEUTRALITY_INSTRUCTION}\n"
            "Scope strictly to Republic of Ireland (`jurisdiction='IE'`): Oireachtas, CSO/RSA, "
            "Fine Gael, Fianna Fáil, Sinn Féin (ROI), Galway West, referendums, and Irish statutory sources."
        ),
        tools=shared_tools,
    )

    ni_agent = LlmAgent(
        name="NiPoliticalResearchAgent",
        model=litellm_model(SPECIALIST_MODEL),
        description="Northern Ireland (NI) neutral OSINT political & Stormont source analyst.",
        instruction=(
            f"{COMMON_NEUTRALITY_INSTRUCTION}\n"
            "Scope strictly to Northern Ireland (`jurisdiction='NI'`): Stormont Assembly, NISRA/EONI, "
            "Alliance, DUP, Sinn Féin (NI), SDLP, UUP, devolution, and 2027 Assembly election sources."
        ),
        tools=shared_tools,
    )

    eng_agent = LlmAgent(
        name="EngUkPoliticalResearchAgent",
        model=litellm_model(SPECIALIST_MODEL),
        description="England / UK (ENG) neutral OSINT political & Westminster source analyst.",
        instruction=(
            f"{COMMON_NEUTRALITY_INSTRUCTION}\n"
            "Scope strictly to England / UK Westminster (`jurisdiction='ENG'`): UK Parliament, Electoral Commission, "
            "Labour, Conservative, Liberal Democrats, Reform UK, and advisory/think-tank registers."
        ),
        tools=shared_tools,
    )

    fan_out = ParallelAgent(
        name="CrossJurisdictionResearchFanOut",
        description="Runs equal-budget parallel read-only research across IE, NI, and ENG.",
        sub_agents=[roi_agent, ni_agent, eng_agent],
    )

    return LlmAgent(
        name="BritishIslesPoliticalAnalystRoot",
        model=litellm_model(DEFAULT_MODEL),
        description=(
            "Unbiased, source-attributed multi-jurisdiction British Isles political research analyst "
            "(Zone A PUBLIC, read-only DuckDB, zero partisan ranking)."
        ),
        instruction=(
            f"{COMMON_NEUTRALITY_INSTRUCTION}\n"
            "For cross-jurisdiction questions, call `compare_cross_jurisdiction_topic` or delegate "
            "to `CrossJurisdictionResearchFanOut` so IE, NI, and ENG receive equal research budgets. "
            "Local air-gapped fallback: Tier-3 Unsloth Studio Gemma 4 (`:8888`) when cloud egress is disabled."
        ),
        tools=[*shared_tools, compare_cross_jurisdiction_topic],
        sub_agents=[fan_out],
    )


root_agent = _build_adk_team()

__all__ = [
    "COMMON_NEUTRALITY_INSTRUCTION",
    "DEFAULT_MODEL",
    "SPECIALIST_MODEL",
    "check_neutrality_and_citations",
    "root_agent",
]
