"""SubjectAgentWiring & Factory for the 8 NCCA Leaving Certificate Subject Specialists (`agents.tuatha.wiring`).

Provides:
- `SubjectAgentWiring` dataclass + `NCCA_SUBJECT_SPECS`
- `build_ncca_subject_agent(slug)` constructing an ADK `LlmAgent` via `make_litellm_agent`
  with 5 live Lakehouse + Pydantic v2 tools (`syllabus_lookup`, `past_paper_lookup`,
  `marking_scheme_lookup`, `study_plan_generate`, `terminology_lookup`)
- `register_ncca_subjects_in_agent_registry()` ensuring all 8 NCCA subject specialists
  are registered in `agents.core.registry.AGENT_REGISTRY`.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Any

from agents.core.registry import AGENT_REGISTRY, register_agent
from agents.core.wiring import AgentFleetWiring, AgentFramework, WireAgent, wire_agent

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SubjectAgentWiring:
    """Canonical per-subject wiring metadata for the 8 NCCA LC specialists."""

    ncca_subject: str
    module_slug: str
    agent_name: str
    display_name: str
    ncca_code: str
    structured_prefix: str
    langfuse_trace_name: str
    cognee_dataset: str
    letta_agent_id: str
    tuatha_de: str
    lore: str


NCCA_SUBJECT_SPECS: dict[str, SubjectAgentWiring] = {
    "gael": SubjectAgentWiring(
        ncca_subject="gaeilge",
        module_slug="gael",
        agent_name="gael_agent",
        display_name="Gaeilge",
        ncca_code="LC-GAEL-LO",
        structured_prefix="Gael",
        langfuse_trace_name="agent.gaeilge.tutor",
        cognee_dataset="cianfhoghlaim.agents_lc_gaeilge",
        letta_agent_id="cianfhoghlaim-gaeilge-agent",
        tuatha_de="Ogma",
        lore="teanga-na-neireann",
    ),
    "math": SubjectAgentWiring(
        ncca_subject="mathematics",
        module_slug="math",
        agent_name="math_agent",
        display_name="Mathematics",
        ncca_code="LC-MATH-LO",
        structured_prefix="Math",
        langfuse_trace_name="agent.mathematics.tutor",
        cognee_dataset="cianfhoghlaim.agents_lc_mathematics",
        letta_agent_id="cianfhoghlaim-mathematics-agent",
        tuatha_de="Lugh",
        lore="matamaitic",
    ),
    "appm": SubjectAgentWiring(
        ncca_subject="applied_mathematics",
        module_slug="appm",
        agent_name="appm_agent",
        display_name="Applied Mathematics",
        ncca_code="LC-APM-LO",
        structured_prefix="AppMath",
        langfuse_trace_name="agent.applied_mathematics.tutor",
        cognee_dataset="cianfhoghlaim.agents_lc_applied_mathematics",
        letta_agent_id="cianfhoghlaim-applied-mathematics-agent",
        tuatha_de="Goibniu",
        lore="meicnic",
    ),
    "chem": SubjectAgentWiring(
        ncca_subject="chemistry",
        module_slug="chem",
        agent_name="chem_agent",
        display_name="Chemistry",
        ncca_code="LC-CHEM-LO",
        structured_prefix="Chem",
        langfuse_trace_name="agent.chemistry.tutor",
        cognee_dataset="cianfhoghlaim.agents_lc_chemistry",
        letta_agent_id="cianfhoghlaim-chemistry-agent",
        tuatha_de="Dian Cécht",
        lore="ceimic",
    ),
    "comp": SubjectAgentWiring(
        ncca_subject="computer_science",
        module_slug="comp",
        agent_name="comp_agent",
        display_name="Computer Science",
        ncca_code="LC-COMP-LO",
        structured_prefix="Comp",
        langfuse_trace_name="agent.computer_science.tutor",
        cognee_dataset="cianfhoghlaim.agents_lc_computer_science",
        letta_agent_id="cianfhoghlaim-computer-science-agent",
        tuatha_de="Ecne",
        lore="riomheolaiocht",
    ),
    "engl": SubjectAgentWiring(
        ncca_subject="english",
        module_slug="engl",
        agent_name="engl_agent",
        display_name="English",
        ncca_code="LC-ENGL-LO",
        structured_prefix="Engl",
        langfuse_trace_name="agent.english.tutor",
        cognee_dataset="cianfhoghlaim.agents_lc_english",
        letta_agent_id="cianfhoghlaim-english-agent",
        tuatha_de="Brigid",
        lore="litriocht-bearla",
    ),
    "geog": SubjectAgentWiring(
        ncca_subject="geography",
        module_slug="geog",
        agent_name="geog_agent",
        display_name="Geography",
        ncca_code="LC-GEOG-LO",
        structured_prefix="Geog",
        langfuse_trace_name="agent.geography.tutor",
        cognee_dataset="cianfhoghlaim.agents_lc_geography",
        letta_agent_id="cianfhoghlaim-geography-agent",
        tuatha_de="Manannán",
        lore="tireolaiocht",
    ),
    "hist": SubjectAgentWiring(
        ncca_subject="history",
        module_slug="hist",
        agent_name="hist_agent",
        display_name="History",
        ncca_code="LC-HIST-LO",
        structured_prefix="Hist",
        langfuse_trace_name="agent.history.tutor",
        cognee_dataset="cianfhoghlaim.agents_lc_history",
        letta_agent_id="cianfhoghlaim-history-agent",
        tuatha_de="Dagda",
        lore="stair",
    ),
}


def _make_subject_tools(spec: SubjectAgentWiring) -> list[Any]:
    """Create the 5 live Lakehouse + planner tools for an NCCA subject specialist."""
    subject = spec.ncca_subject

    async def syllabus_lookup(query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Search NCCA Leaving Certificate syllabus chunks in LanceDB & DuckLake."""
        from agents.tools.curriculum import search_curriculum

        hits = await search_curriculum(
            query=f"{subject} {query}",
            nation="ireland",
            subject=subject,
            limit=limit,
        )
        return [h.model_dump() for h in hits]

    async def past_paper_lookup(year: int | None = None, level: str | None = None) -> list[dict[str, Any]]:
        """Read Leaving Certificate past exam papers for this subject from DuckLake."""
        from agents.api._cianfhoghlaim_api.ducklake_reader import read_past_papers

        rows = read_past_papers(subject)
        if year is not None:
            rows = [r for r in rows if str(r.get("year")) == str(year)]
        if level:
            rows = [r for r in rows if level.lower() in str(r.get("level", "")).lower()]
        return rows[:20]

    async def marking_scheme_lookup(year: int | None = None, level: str | None = None) -> list[dict[str, Any]]:
        """Read SEC Leaving Certificate marking schemes for this subject from DuckLake."""
        from agents.api._cianfhoghlaim_api.ducklake_reader import read_marking_schemes

        rows = read_marking_schemes(subject)
        if year is not None:
            rows = [r for r in rows if str(r.get("year")) == str(year)]
        if level:
            rows = [r for r in rows if level.lower() in str(r.get("level", "")).lower()]
        return rows[:20]

    async def study_plan_generate(
        duration_weeks: int = 12,
        language: str = "en",
    ) -> dict[str, Any]:
        """Generate a personalized study plan via the canonical Phase 1 planner."""
        from agents.adk.subjects.lc.planner import generate_study_plan

        return await generate_study_plan(
            subject=subject,
            duration_weeks=duration_weeks,
            language=language,
        )

    async def terminology_lookup(term: str) -> list[dict[str, Any]]:
        """Look up bilingual English/Irish terminology for this subject."""
        from agents.tools.translation import lookup_tearma

        hits = await lookup_tearma(term)
        return [h.model_dump() for h in hits[:10]]

    syllabus_lookup.__name__ = f"{spec.module_slug}_syllabus_lookup"
    past_paper_lookup.__name__ = f"{spec.module_slug}_past_paper_lookup"
    marking_scheme_lookup.__name__ = f"{spec.module_slug}_marking_scheme_lookup"
    study_plan_generate.__name__ = f"{spec.module_slug}_study_plan_generate"
    terminology_lookup.__name__ = f"{spec.module_slug}_terminology_lookup"

    return [
        syllabus_lookup,
        past_paper_lookup,
        marking_scheme_lookup,
        study_plan_generate,
        terminology_lookup,
    ]


@dataclass
class FallbackSubjectAgent:
    """Lightweight fallback container when `google-adk` is unavailable."""

    name: str
    description: str
    tools: list[Any]
    spec: SubjectAgentWiring
    wire: WireAgent | None = None


def build_ncca_subject_agent(module_slug: str) -> tuple[Any, WireAgent]:
    """Construct `(agent, wire)` for one of the 8 NCCA subject specialists."""
    spec = NCCA_SUBJECT_SPECS[module_slug]
    tools = _make_subject_tools(spec)

    disable_subject_wire = os.getenv("SUBJECT_AGENT_DISABLE_WIRE", "").lower() in {
        "1",
        "true",
        "yes",
    }
    fleet_wiring = AGENT_REGISTRY.get(spec.agent_name) or AgentFleetWiring(
        agent_name=spec.agent_name,
        module_slug=spec.module_slug,
        module_path=f"cianfhoghlaim.agents.tuatha.{spec.agent_name}",
        framework=AgentFramework.ADK,
        display_name=f"NCCA {spec.display_name} Specialist",
        structured_prefix=spec.structured_prefix,
        langfuse_trace_name=spec.langfuse_trace_name,
        cognee_dataset=spec.cognee_dataset,
        letta_agent_id=spec.letta_agent_id,
        litellm_routing_key=spec.ncca_subject,
        domain="tuatha",
    )
    wire = (
        WireAgent(agent=fleet_wiring, structured_prefix=spec.structured_prefix)
        if disable_subject_wire
        else wire_agent(fleet_wiring)
    )

    description = (
        f"NCCA Leaving Certificate {spec.display_name} ({spec.ncca_code}) specialist agent "
        "with DuckLake syllabus/exam retrieval, Pydantic v2 formative items, and bilingual EN + GA support."
    )
    instruction = (
        f"You are the NCCA Leaving Certificate **{spec.display_name}** specialist (`{spec.agent_name}`).\n"
        f"- Cite official NCCA Learning Outcome codes (`{spec.ncca_code}-*`) and SEC marking schemes.\n"
        "- Ground answers using your 5 tools (syllabus_lookup, past_paper_lookup, "
        "marking_scheme_lookup, study_plan_generate, terminology_lookup).\n"
        "- Support bilingual English and Irish (Gaeilge) responses."
    )

    try:
        from agents.adk.litellm_agent import make_litellm_agent

        agent = make_litellm_agent(
            name=spec.agent_name,
            description=description,
            model_alias=None,
            temperature=0.3,
            instruction=instruction,
            tools=tools,
        )
    except Exception as exc:
        logger.debug("build_ncca_subject_agent(%s) ADK fallback: %s", module_slug, exc)
        agent = FallbackSubjectAgent(
            name=spec.agent_name,
            description=description,
            tools=tools,
            spec=spec,
            wire=wire,
        )

    return agent, wire


def register_ncca_subjects_in_agent_registry() -> list[str]:
    """Ensure all 8 NCCA subject specialists are registered in `AGENT_REGISTRY`."""
    registered: list[str] = []
    for spec in NCCA_SUBJECT_SPECS.values():
        if spec.agent_name not in AGENT_REGISTRY:
            register_agent(
                AgentFleetWiring(
                    agent_name=spec.agent_name,
                    module_slug=spec.module_slug,
                    module_path=f"cianfhoghlaim.agents.tuatha.{spec.agent_name}",
                    framework=AgentFramework.ADK,
                    display_name=f"NCCA {spec.display_name} Specialist",
                    structured_prefix=spec.structured_prefix,
                    langfuse_trace_name=spec.langfuse_trace_name,
                    cognee_dataset=spec.cognee_dataset,
                    letta_agent_id=spec.letta_agent_id,
                    litellm_routing_key=spec.ncca_subject,
                    domain="tuatha",
                    description=f"NCCA Leaving Certificate {spec.display_name} specialist.",
                    web_integration={"app": "oideachais", "route": f"/lc/{spec.ncca_subject}"},
                )
            )
        registered.append(spec.agent_name)
    return registered


__all__ = [
    "NCCA_SUBJECT_SPECS",
    "FallbackSubjectAgent",
    "SubjectAgentWiring",
    "build_ncca_subject_agent",
    "register_ncca_subjects_in_agent_registry",
]
