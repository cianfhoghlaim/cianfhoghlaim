"""Canonical ADK Agent Registry (`agents.adk.agent_registry`).

Exposes the 4-stage British Isles agents (`lc_subject_agent`, `jc_subject_agent`,
`alevel_subject_agent`, `gcse_subject_agent`) plus all domain-subpackage ADK
baseline agents (`agents.adk.{curriculum,domain,research,tuatha_mmo,media,operator}`).
"""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import NamedTuple


class AgentWiring(NamedTuple):
    """The post-v4 wiring metadata for a single ADK agent."""

    name: str
    agent: object
    description: str
    stage: str | None
    tools: list[object]


def _try_import(module_path: str, attr: str) -> object | None:
    try:
        module = __import__(module_path, fromlist=[attr])
        return getattr(module, attr, None)
    except Exception:
        return None


def _build_registry() -> dict[str, AgentWiring]:
    from .stages.stage_agents import (
        ALEVEL_TOOLS,
        GCSE_TOOLS,
        JC_SUBJECT_TOOLS,
        LC_SUBJECT_TOOLS,
        alevel_subject_agent,
        gcse_subject_agent,
        jc_subject_agent,
        lc_subject_agent,
    )

    registry: dict[str, AgentWiring] = {
        "lc_subject_agent": AgentWiring(
            name="lc_subject_agent",
            agent=lc_subject_agent,
            description="Expert on Irish Leaving Certificate (LC) subjects (14 subjects).",
            stage="lc",
            tools=LC_SUBJECT_TOOLS,
        ),
        "jc_subject_agent": AgentWiring(
            name="jc_subject_agent",
            agent=jc_subject_agent,
            description="Expert on Irish Junior Cycle (JC) subjects (8 NCCA JC subjects).",
            stage="jc",
            tools=JC_SUBJECT_TOOLS,
        ),
        "alevel_subject_agent": AgentWiring(
            name="alevel_subject_agent",
            agent=alevel_subject_agent,
            description="Expert on England A-Level subjects (15 x 3 boards).",
            stage="alevel",
            tools=ALEVEL_TOOLS,
        ),
        "gcse_subject_agent": AgentWiring(
            name="gcse_subject_agent",
            agent=gcse_subject_agent,
            description="Expert on England GCSE subjects (9 x 3 boards).",
            stage="gcse",
            tools=GCSE_TOOLS,
        ),
    }

    baseline_agents = [
        (
            "agui_curriculum_agent",
            "agents.adk.curriculum.agui_curriculum_agent",
            "agui_curriculum_agent",
            "Curriculum agent exposed via the AG-UI 1.0 Protocol.",
        ),
        (
            "curriculum_agent",
            "agents.adk.curriculum.curriculum_agent",
            "curriculum_agent",
            "8-subnation British Isles curriculum search specialist.",
        ),
        (
            "curriculum_comparison_agent",
            "agents.adk.curriculum.curriculum_comparison_agent",
            "curriculum_comparison_agent",
            "Cross-nation curriculum mapping (IE <-> EN <-> SCT <-> WLS <-> NI).",
        ),
        (
            "mcp_curriculum_agent",
            "agents.adk.curriculum.mcp_curriculum_agent",
            "mcp_curriculum_agent",
            "MCP-bridged curriculum research agent (Crawl4AI + LanceDB + Cognee).",
        ),
        (
            "translation_agent",
            "agents.adk.domain.translation_agent",
            "translation_agent",
            "6-Celtic-language translation and terminology specialist.",
        ),
        (
            "corpus_agent",
            "agents.adk.domain.corpus_agent",
            "corpus_agent",
            "Dúchas, Gaois, UD, Canúint, and eDIL Celtic corpus specialist.",
        ),
        (
            "geospatial_agent",
            "agents.adk.domain.geospatial_agent",
            "geospatial_agent",
            "LSOA / Data Zone / Small Area spatial education analysis.",
        ),
        (
            "statistics_agent",
            "agents.adk.domain.statistics_agent",
            "statistics_agent",
            "British Isles education metrics and benchmarking.",
        ),
        (
            "research_agent",
            "agents.adk.research.research_agent",
            "research_agent",
            "Deep research with citations (Celtic focus).",
        ),
        (
            "research_assistant_agent",
            "agents.adk.research.research_agent",
            "research_assistant_agent",
            "Research assistant with curriculum & mythology citation tracking.",
        ),
        (
            "education_research_agent",
            "agents.adk.research.education_research_agent",
            "education_research_agent",
            "Cross-nation education policy research.",
        ),
        (
            "bunchloch_research_agent",
            "agents.adk.research.bunchloch_research_agent",
            "bunchloch_research_agent",
            "Local bunchloch & UoG academic archive research pipeline.",
        ),
        (
            "celtic_tutor_agent",
            "agents.adk.tuatha_mmo.celtic_tutor_agent",
            "celtic_tutor_agent",
            "Celtic language tutor agent (Irish, Scottish Gaelic, Welsh).",
        ),
        (
            "mythology_narrator_agent",
            "agents.adk.tuatha_mmo.mythology_narrator_agent",
            "mythology_narrator_agent",
            "Celtic mythology narrator.",
        ),
        (
            "quest_guide_agent",
            "agents.adk.tuatha_mmo.quest_guide_agent",
            "quest_guide_agent",
            "Tuatha quest guide with NCCA learning outcome tracking.",
        ),
        (
            "image_generation_agent",
            "agents.adk.media.image_generation_agent",
            "image_generation_agent",
            "2D educational diagrams and PBR asset generation via MODEL_REGISTRY.",
        ),
        (
            "comic_scholarship_agent",
            "agents.adk.media.comic_scholarship_agent",
            "comic_scholarship_agent",
            "Comic scholarship, VLM attribution, Issuarr/Codex CBL bridge & Tuatha design study.",
        ),
        (
            "retro_pattern_agent",
            "agents.adk.media.retro_pattern_agent",
            "retro_pattern_agent",
            "Description-only retro gameplay design pattern cataloguer.",
        ),
        (
            "email_triage_agent",
            "agents.adk.operator.email_triage_agent",
            "email_triage_agent",
            "Email triage (4 accounts: DKIT + 2 Gmail + Hotmail).",
        ),
        (
            "infra_orchestrator_agent",
            "agents.adk.operator.infra_orchestrator_agent",
            "infra_orchestrator_agent",
            "Centralised bonneagar infra/source catalog & cross-domain iPad/Apple Pencil document workflows.",
        ),
        (
            "personal_archive_module_assistant",
            "agents.adk.operator.personal_archive_module_assistant",
            "personal_archive_module_assistant",
            "UoG personal archive Pydantic v2 + 768-d semantic search assistant.",
        ),
        (
            "dev_env_demo_agent",
            "agents.adk.operator.dev_env_demo_agent",
            "dev_env_demo_agent",
            "Read-only 8-tool developer environment assistant.",
        ),
    ]

    for name, module_path, attr, description in baseline_agents:
        agent = _try_import(module_path, attr)
        if agent is not None:
            registry[name] = AgentWiring(
                name=name,
                agent=agent,
                description=description,
                stage=None,
                tools=list(getattr(agent, "tools", []) or []),
            )

    return registry


class _LazyAgentRegistry(Mapping[str, AgentWiring]):
    """Lazy mapping wrapper that builds the ADK agent registry on first access."""

    def __init__(self) -> None:
        self._cache: dict[str, AgentWiring] | None = None

    def _ensure(self) -> dict[str, AgentWiring]:
        if self._cache is None:
            self._cache = _build_registry()
        return self._cache

    def __getitem__(self, key: str) -> AgentWiring:
        return self._ensure()[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._ensure())

    def __len__(self) -> int:
        return len(self._ensure())


AGENT_REGISTRY: Mapping[str, AgentWiring] = _LazyAgentRegistry()


def get_agent_registry() -> dict[str, AgentWiring]:
    """Return the materialized ADK agent registry dict."""
    return dict(AGENT_REGISTRY)


__all__ = [
    "AGENT_REGISTRY",
    "AgentWiring",
    "get_agent_registry",
]
