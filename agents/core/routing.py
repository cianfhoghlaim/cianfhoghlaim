"""Routing keyword buckets for the Cianfhoghlaim agent fleet.

Canonical seed consumed by `root_agent` and `CelticAgentOpsComponent` (Layer 5).
Covers the 12 core fleet agents, 2 expansion media/image agents, 8 NCCA Leaving
Certificate subject specialists, and 3 educational agents.
"""
from __future__ import annotations

from typing import Any

ROUTING_KEYWORDS: dict[str, list[str]] = {
    "root_agent": [],
    "curriculum_agent": [
        "curriculum", "spec", "learning outcome", "ncca", "cfe", "cfw",
        "ccea", "sqa", "leaving cert", "gcse", "a-level",
    ],
    "translation_agent": [
        "translate", "gaeilge", "irish", "scottish gaelic", "welsh",
        "cymraeg", "brezhoneg", "cornish", "manx",
    ],
    "corpus_agent": [
        "corpus", "duchas", "gaois", "tearma", "logainm", "canuint",
        "foclóir",
    ],
    "research_agent": ["research", "paper", "cite", "doi", "arxiv"],
    "education_research_agent": [
        "policy", "report", "oecd", "european commission", "unesco",
    ],
    "bunchloch_research_agent": [
        "m4", "macbook", "local model", "federated", "on-device", "bunchloch",
    ],
    "geospatial_agent": [
        "geospatial", "lsoa", "data zone", "map", "school location",
    ],
    "statistics_agent": [
        "statistics", "metric", "benchmark", "performance", "kpi",
    ],
    "curriculum_comparison_agent": [
        "compare", "cross-nation", "side-by-side", "uk vs ireland",
    ],
    "agui_curriculum_agent": ["ag-ui", "streaming", "copilot", "react"],
    "mcp_curriculum_agent": ["mcp", "model context protocol", "tool"],
    "image_generation_agent": [
        "generate image", "diagram", "illustration", "sprite", "flux", "fibo",
    ],
    "media_descriptor_agent": [
        "media descriptor", "media intel", "comparative study", "hades",
        "wheel of time", "avatar", "x-men", "design pattern",
    ],
    # 8 NCCA Leaving Certificate subject specialists (`agents.tuatha`)
    "gael_agent": ["gaeilge", "irish", "gaelic", "lc-gael"],
    "math_agent": ["mathematics", "maths", "lc maths", "lc-math"],
    "appm_agent": ["applied mathematics", "applied maths", "mechanics", "lc-appm"],
    "chem_agent": ["chemistry", "ceimic", "lc-chem"],
    "comp_agent": ["computer science", "lc cs", "lc computing", "lc-comp"],
    "engl_agent": ["english", "béarla", "shakespeare", "lc-engl"],
    "geog_agent": ["geography", "tíreolaíocht", "lc-geog"],
    "hist_agent": ["history", "irish history", "stair", "lc-hist"],
    # 3 educational agents (`agents.meaisinfhoghlaim.educational`)
    "academic_history_agent": [
        "my history", "my notes", "my modules", "my assignments",
        "my exam history", "my answers", "my progress", "my timeline",
        "what have i done", "what did i cover", "how am i doing",
        "summarise my degree", "summarise my year",
        "what should i revise", "next step",
        "academic record", "transcript", "study history",
        "stair acadúil", "mo chuid cuntas", "mo nótaí",
        "mo shonraí", "mo mhodúil", "mo scrúduithe",
        "mo chuid oibre", "my work", "my essays",
        "what have i submitted", "my last attempt",
        "my strengths", "my weaknesses",
        "st311", "st312", "ma335", "ma347", "ma410",
        "ms421", "st412", "st419", "cs402",
        "numerical analysis", "nonlinear systems",
    ],
    "celtic_grammar_agent": [
        "grammar pattern", "copula", "initial mutation", "lenition",
        "eclipsis", "gramadach", "séimhiú", "urú",
    ],
    "celtic_morphology_agent": [
        "morphology", "conjugation", "declension", "inflection",
        "deilbhíocht", "réimniú", "díochlaonadh",
    ],
}


ZONE_B_ONLY_AGENTS: frozenset[str] = frozenset({"academic_history_agent"})
LOCAL_SYSTEM1_ROUTING_URL: str = "http://127.0.0.1:8892/v1/systemone"

_COURSE_CODE_OVERRIDES: dict[str, str] = {
    "st311": "academic_history_agent",
    "st312": "academic_history_agent",
    "ma335": "academic_history_agent",
    "ma347": "academic_history_agent",
    "ma410": "academic_history_agent",
    "ms421": "academic_history_agent",
    "st412": "academic_history_agent",
    "st419": "academic_history_agent",
    "cs402": "academic_history_agent",
    "lc-gael": "gael_agent",
    "lc-math": "math_agent",
    "lc-appm": "appm_agent",
    "lc-chem": "chem_agent",
    "lc-comp": "comp_agent",
    "lc-engl": "engl_agent",
    "lc-geog": "geog_agent",
    "lc-hist": "hist_agent",
}


def stage0_course_code_override(query: str) -> str | None:
    """Deterministic Stage-0 exact course/subject code override (zero LLM cost)."""
    lowered = query.lower()
    for code, agent_name in _COURSE_CODE_OVERRIDES.items():
        if code in lowered:
            return agent_name
    return None


def _is_academic_history_zone_b_query(query: str) -> bool:
    """Detect personal academic-history queries that must stay on local Zone-B ``:8892``."""
    lowered = query.lower()
    return any(kw in lowered for kw in ROUTING_KEYWORDS.get("academic_history_agent", ()))


def route_query_to_agent(
    query: str,
    default: str = "root_agent",
    *,
    system1_router: Any = None,
) -> str:
    """Classify a user query into a canonical `AGENT_REGISTRY` key.

    1. Deterministic Stage-0 course/subject code override.
    2. Optional ``system1_router`` (Zone-B ``:8892`` enforced for
       ``academic_history_agent`` personal queries; never routed to cloud).
    3. Exact legacy ``ROUTING_KEYWORDS`` fallback when disabled/offline.
    """
    override = stage0_course_code_override(query)
    if override is not None:
        return override

    if system1_router is not None:
        zone_b = _is_academic_history_zone_b_query(query)
        try:
            if zone_b:
                routed = system1_router(
                    query,
                    candidates=list(ROUTING_KEYWORDS.keys()),
                    local_system1_url=LOCAL_SYSTEM1_ROUTING_URL,
                    zone_b_only=True,
                )
            else:
                routed = system1_router(
                    query,
                    candidates=list(ROUTING_KEYWORDS.keys()),
                )
            if isinstance(routed, str) and routed in ROUTING_KEYWORDS:
                return routed
        except Exception:
            pass

    lowered = query.lower()
    best_agent = default
    best_score = 0
    for agent_name, keywords in ROUTING_KEYWORDS.items():
        if not keywords:
            continue
        score = sum(1 for kw in keywords if kw in lowered)
        if score > best_score:
            best_score = score
            best_agent = agent_name
    return best_agent


__all__ = [
    "LOCAL_SYSTEM1_ROUTING_URL",
    "ROUTING_KEYWORDS",
    "ZONE_B_ONLY_AGENTS",
    "route_query_to_agent",
    "stage0_course_code_override",
]
