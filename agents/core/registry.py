"""Unified Agent Fleet Registry (`agents.core.registry`).

Single source of truth for:
  - 12 core fleet agents (`CORE_12_AGENTS`: 1 Custom + 11 Google ADK)
  - 2 expansion media/image agents (`image_generation_agent`, `media_descriptor_agent`)
  - 8 NCCA Leaving Certificate Tuatha subject specialists (`NCCA_8_SUBJECT_AGENTS`)
  - 3 educational agents (`EDUCATIONAL_3_AGENTS`: academic_history, celtic_grammar, celtic_morphology)
"""
from __future__ import annotations

import importlib
import logging
from typing import Any

from .wiring import AgentFleetWiring, AgentFramework

logger = logging.getLogger(__name__)

try:
    from schemas_src._shared.dltq_naming import to_dlq_cognee_dataset
except ImportError:

    def to_dlq_cognee_dataset(agent: str) -> str:  # type: ignore[no-redef]
        return f"cianfhoghlaim.agents_{agent}"


CORE_12_AGENTS: tuple[str, ...] = (
    "root_agent",
    "curriculum_agent",
    "translation_agent",
    "corpus_agent",
    "research_agent",
    "education_research_agent",
    "bunchloch_research_agent",
    "geospatial_agent",
    "statistics_agent",
    "curriculum_comparison_agent",
    "agui_curriculum_agent",
    "mcp_curriculum_agent",
)

NCCA_8_SUBJECT_AGENTS: tuple[str, ...] = (
    "gael_agent",
    "math_agent",
    "appm_agent",
    "chem_agent",
    "comp_agent",
    "engl_agent",
    "geog_agent",
    "hist_agent",
)

EDUCATIONAL_3_AGENTS: tuple[str, ...] = (
    "academic_history_agent",
    "celtic_grammar_agent",
    "celtic_morphology_agent",
)


AGENT_REGISTRY: dict[str, AgentFleetWiring] = {
    # -----------------------------------------------------------------------
    # 12 Core Fleet Agents
    # -----------------------------------------------------------------------
    "root_agent": AgentFleetWiring(
        agent_name="root_agent",
        module_slug="root",
        module_path="cianfhoghlaim.agents.adk.orchestrators.root_agent",
        framework=AgentFramework.CUSTOM,
        display_name="Root Agent",
        structured_prefix="Root",
        langfuse_trace_name="agent.root.route",
        cognee_dataset=to_dlq_cognee_dataset("root"),
        letta_agent_id="cianfhoghlaim-root-agent",
        litellm_routing_key="router",
        description="Unified query router and multi-domain orchestrator.",
        web_integration={"app": "cianfhoghlaim", "route": "/"},
    ),
    "curriculum_agent": AgentFleetWiring(
        agent_name="curriculum_agent",
        module_slug="curriculum",
        module_path="cianfhoghlaim.agents.adk.curriculum.curriculum_agent",
        framework=AgentFramework.ADK,
        display_name="Curriculum Agent",
        structured_prefix="Curr",
        langfuse_trace_name="agent.curriculum.search",
        cognee_dataset=to_dlq_cognee_dataset("curriculum"),
        letta_agent_id="cianfhoghlaim-curriculum-agent",
        litellm_routing_key="curriculum",
        description="8-subnation British Isles curriculum search (NCCA, CfE, CfW, CCEA, DfE).",
        web_integration={"app": "oideachais", "route": "/<stage>/<subject>/"},
    ),
    "translation_agent": AgentFleetWiring(
        agent_name="translation_agent",
        module_slug="translation",
        module_path="cianfhoghlaim.agents.adk.domain.translation_agent",
        framework=AgentFramework.ADK,
        display_name="Translation Agent",
        structured_prefix="Trans",
        langfuse_trace_name="agent.translation.translate",
        cognee_dataset=to_dlq_cognee_dataset("translation"),
        letta_agent_id="cianfhoghlaim-translation-agent",
        litellm_routing_key="translation",
        description="6-Celtic-language curriculum and terminology translation.",
        web_integration={"app": "oideachais", "route": "/<stage>/<subject>/"},
    ),
    "corpus_agent": AgentFleetWiring(
        agent_name="corpus_agent",
        module_slug="corpus",
        module_path="cianfhoghlaim.agents.adk.domain.corpus_agent",
        framework=AgentFramework.ADK,
        display_name="Corpus Agent",
        structured_prefix="Corp",
        langfuse_trace_name="agent.corpus.search",
        cognee_dataset=to_dlq_cognee_dataset("corpus"),
        letta_agent_id="cianfhoghlaim-corpus-agent",
        litellm_routing_key="corpus",
        description="Dúchas, Gaois, UD, Canúint, eDIL, and Téarma corpus search.",
        web_integration={"app": "oideachais", "route": "/<stage>/<subject>/"},
    ),
    "research_agent": AgentFleetWiring(
        agent_name="research_agent",
        module_slug="research",
        module_path="cianfhoghlaim.agents.adk.research.research_agent",
        framework=AgentFramework.ADK,
        display_name="Research Agent",
        structured_prefix="Res",
        langfuse_trace_name="agent.research.deep",
        cognee_dataset=to_dlq_cognee_dataset("research"),
        letta_agent_id="cianfhoghlaim-research-agent",
        litellm_routing_key="research",
        description="Long-form Celtic education deep research with citations.",
        web_integration={"app": "cianfhoghlaim", "route": "/"},
    ),
    "education_research_agent": AgentFleetWiring(
        agent_name="education_research_agent",
        module_slug="education_research",
        module_path="cianfhoghlaim.agents.adk.research.education_research_agent",
        framework=AgentFramework.ADK,
        display_name="Education Research Agent",
        structured_prefix="EduRes",
        langfuse_trace_name="agent.education_research.policy",
        cognee_dataset=to_dlq_cognee_dataset("education_research"),
        letta_agent_id="cianfhoghlaim-education-research-agent",
        litellm_routing_key="education_research",
        description="Cross-nation British Isles education policy research.",
        web_integration={"app": "cianfhoghlaim", "route": "/"},
    ),
    "bunchloch_research_agent": AgentFleetWiring(
        agent_name="bunchloch_research_agent",
        module_slug="bunchloch_research",
        module_path="cianfhoghlaim.agents.adk.research.bunchloch_research_agent",
        framework=AgentFramework.ADK,
        display_name="Bunchloch Research Agent",
        structured_prefix="BunchRes",
        langfuse_trace_name="agent.bunchloch_research.local",
        cognee_dataset=to_dlq_cognee_dataset("bunchloch_research"),
        letta_agent_id="cianfhoghlaim-bunchloch-research-agent",
        litellm_routing_key="bunchloch_research",
        description="M4 MacBook-local bunchloch academic archive research.",
        web_integration={"app": "none", "route": ""},
    ),
    "geospatial_agent": AgentFleetWiring(
        agent_name="geospatial_agent",
        module_slug="geospatial",
        module_path="cianfhoghlaim.agents.adk.domain.geospatial_agent",
        framework=AgentFramework.ADK,
        display_name="Geospatial Agent",
        structured_prefix="Geo",
        langfuse_trace_name="agent.geospatial.spatial",
        cognee_dataset=to_dlq_cognee_dataset("geospatial"),
        letta_agent_id="cianfhoghlaim-geospatial-agent",
        litellm_routing_key="geospatial",
        description="LSOA / Data Zone / Small Area spatial education analysis.",
        web_integration={"app": "oideachais", "route": "/<stage>/<subject>/"},
    ),
    "statistics_agent": AgentFleetWiring(
        agent_name="statistics_agent",
        module_slug="statistics",
        module_path="cianfhoghlaim.agents.adk.domain.statistics_agent",
        framework=AgentFramework.ADK,
        display_name="Statistics Agent",
        structured_prefix="Stat",
        langfuse_trace_name="agent.statistics.benchmark",
        cognee_dataset=to_dlq_cognee_dataset("statistics"),
        letta_agent_id="cianfhoghlaim-statistics-agent",
        litellm_routing_key="statistics",
        description="British Isles education metrics, trends, and benchmarking.",
        web_integration={"app": "oideachais-dashboard", "route": "/health/"},
    ),
    "curriculum_comparison_agent": AgentFleetWiring(
        agent_name="curriculum_comparison_agent",
        module_slug="curriculum_comparison",
        module_path="cianfhoghlaim.agents.adk.curriculum.curriculum_comparison_agent",
        framework=AgentFramework.ADK,
        display_name="Curriculum Comparison Agent",
        structured_prefix="CurrComp",
        langfuse_trace_name="agent.curriculum_comparison.map",
        cognee_dataset=to_dlq_cognee_dataset("curriculum_comparison"),
        letta_agent_id="cianfhoghlaim-curriculum-comparison-agent",
        litellm_routing_key="curriculum_comparison",
        description="Cross-nation curriculum equivalency and outcome mapping.",
        web_integration={"app": "oideachais", "route": "/<stage>/<subject>/compare/"},
    ),
    "agui_curriculum_agent": AgentFleetWiring(
        agent_name="agui_curriculum_agent",
        module_slug="agui_curriculum",
        module_path="cianfhoghlaim.agents.adk.curriculum.agui_curriculum_agent",
        framework=AgentFramework.ADK,
        display_name="AG-UI Curriculum Agent",
        structured_prefix="AGUICurr",
        langfuse_trace_name="agent.agui_curriculum.stream",
        cognee_dataset=to_dlq_cognee_dataset("agui_curriculum"),
        letta_agent_id="cianfhoghlaim-agui-curriculum-agent",
        litellm_routing_key="agui_curriculum",
        description="AG-UI 1.0 SSE streaming curriculum agent for CopilotKit.",
        web_integration={"app": "cianfhoghlaim", "route": "/"},
    ),
    "mcp_curriculum_agent": AgentFleetWiring(
        agent_name="mcp_curriculum_agent",
        module_slug="mcp_curriculum",
        module_path="cianfhoghlaim.agents.adk.curriculum.mcp_curriculum_agent",
        framework=AgentFramework.ADK,
        display_name="MCP Curriculum Agent",
        structured_prefix="MCPCurr",
        langfuse_trace_name="agent.mcp_curriculum.bridge",
        cognee_dataset=to_dlq_cognee_dataset("mcp_curriculum"),
        letta_agent_id="cianfhoghlaim-mcp-curriculum-agent",
        litellm_routing_key="mcp_curriculum",
        description="MCP-bridged curriculum research agent (Crawl4AI + LanceDB + Cognee).",
        web_integration={"app": "oideachais", "route": "/<stage>/<subject>/"},
    ),
    # -----------------------------------------------------------------------
    # Expansion Agents (Image Generation + Media-Intel Descriptors)
    # -----------------------------------------------------------------------
    "image_generation_agent": AgentFleetWiring(
        agent_name="image_generation_agent",
        module_slug="image_generation",
        module_path="cianfhoghlaim.agents.adk.media.image_generation_agent",
        framework=AgentFramework.ADK,
        display_name="Image Generation Agent",
        structured_prefix="ImageGen",
        langfuse_trace_name="agent.image_generation.generate",
        cognee_dataset=to_dlq_cognee_dataset("image_generation"),
        letta_agent_id="cianfhoghlaim-image-generation-agent",
        litellm_routing_key="image_generation",
        description="2D educational diagrams and Babylon.js PBR textures via MODEL_REGISTRY.",
        web_integration={"app": "oideachais-dashboard", "route": "/assets/image_gen/$id"},
    ),
    "media_descriptor_agent": AgentFleetWiring(
        agent_name="media_descriptor_agent",
        module_slug="media_descriptor",
        module_path="cianfhoghlaim.agents.adk.media.comic_scholarship_agent",
        framework=AgentFramework.ADK,
        display_name="Media-Intel Descriptor Agent",
        structured_prefix="MediaDesc",
        langfuse_trace_name="agent.media_descriptor.extract",
        cognee_dataset=to_dlq_cognee_dataset("media_descriptors"),
        letta_agent_id="cianfhoghlaim-media-descriptor-agent",
        litellm_routing_key="media_descriptor",
        description="Description-only (`shippable=False`) cross-media design pattern extractor.",
        web_integration={"app": "oideachais", "route": "/lc/english"},
    ),
    # -----------------------------------------------------------------------
    # 8 NCCA Leaving Certificate Subject Specialists (`agents.tuatha`)
    # -----------------------------------------------------------------------
    "gael_agent": AgentFleetWiring(
        agent_name="gael_agent",
        module_slug="gael",
        module_path="cianfhoghlaim.agents.tuatha.gael_agent",
        framework=AgentFramework.ADK,
        display_name="NCCA Gaeilge Specialist",
        structured_prefix="Gael",
        langfuse_trace_name="agent.gaeilge.tutor",
        cognee_dataset=to_dlq_cognee_dataset("lc_gaeilge"),
        letta_agent_id="cianfhoghlaim-gaeilge-agent",
        litellm_routing_key="gaeilge",
        domain="tuatha",
        description="NCCA Leaving Certificate Gaeilge specialist (1.5x Celtic vernacular bonus).",
        web_integration={"app": "oideachais", "route": "/lc/gaeilge"},
    ),
    "math_agent": AgentFleetWiring(
        agent_name="math_agent",
        module_slug="math",
        module_path="cianfhoghlaim.agents.tuatha.math_agent",
        framework=AgentFramework.ADK,
        display_name="NCCA Mathematics Specialist",
        structured_prefix="Math",
        langfuse_trace_name="agent.mathematics.tutor",
        cognee_dataset=to_dlq_cognee_dataset("lc_mathematics"),
        letta_agent_id="cianfhoghlaim-mathematics-agent",
        litellm_routing_key="mathematics",
        domain="tuatha",
        description="NCCA Leaving Certificate Mathematics specialist.",
        web_integration={"app": "oideachais", "route": "/lc/mathematics"},
    ),
    "appm_agent": AgentFleetWiring(
        agent_name="appm_agent",
        module_slug="appm",
        module_path="cianfhoghlaim.agents.tuatha.appm_agent",
        framework=AgentFramework.ADK,
        display_name="NCCA Applied Mathematics Specialist",
        structured_prefix="AppMath",
        langfuse_trace_name="agent.applied_mathematics.tutor",
        cognee_dataset=to_dlq_cognee_dataset("lc_applied_mathematics"),
        letta_agent_id="cianfhoghlaim-applied-mathematics-agent",
        litellm_routing_key="applied_mathematics",
        domain="tuatha",
        description="NCCA Leaving Certificate Applied Mathematics specialist.",
        web_integration={"app": "oideachais", "route": "/lc/applied_mathematics"},
    ),
    "chem_agent": AgentFleetWiring(
        agent_name="chem_agent",
        module_slug="chem",
        module_path="cianfhoghlaim.agents.tuatha.chem_agent",
        framework=AgentFramework.ADK,
        display_name="NCCA Chemistry Specialist",
        structured_prefix="Chem",
        langfuse_trace_name="agent.chemistry.tutor",
        cognee_dataset=to_dlq_cognee_dataset("lc_chemistry"),
        letta_agent_id="cianfhoghlaim-chemistry-agent",
        litellm_routing_key="chemistry",
        domain="tuatha",
        description="NCCA Leaving Certificate Chemistry specialist.",
        web_integration={"app": "oideachais", "route": "/lc/chemistry"},
    ),
    "comp_agent": AgentFleetWiring(
        agent_name="comp_agent",
        module_slug="comp",
        module_path="cianfhoghlaim.agents.tuatha.comp_agent",
        framework=AgentFramework.ADK,
        display_name="NCCA Computer Science Specialist",
        structured_prefix="Comp",
        langfuse_trace_name="agent.computer_science.tutor",
        cognee_dataset=to_dlq_cognee_dataset("lc_computer_science"),
        letta_agent_id="cianfhoghlaim-computer-science-agent",
        litellm_routing_key="computer_science",
        domain="tuatha",
        description="NCCA Leaving Certificate Computer Science specialist.",
        web_integration={"app": "oideachais", "route": "/lc/computer_science"},
    ),
    "engl_agent": AgentFleetWiring(
        agent_name="engl_agent",
        module_slug="engl",
        module_path="cianfhoghlaim.agents.tuatha.engl_agent",
        framework=AgentFramework.ADK,
        display_name="NCCA English Specialist",
        structured_prefix="Engl",
        langfuse_trace_name="agent.english.tutor",
        cognee_dataset=to_dlq_cognee_dataset("lc_english"),
        letta_agent_id="cianfhoghlaim-english-agent",
        litellm_routing_key="english",
        domain="tuatha",
        description="NCCA Leaving Certificate English & Comparative Study specialist.",
        web_integration={"app": "oideachais", "route": "/lc/english"},
    ),
    "geog_agent": AgentFleetWiring(
        agent_name="geog_agent",
        module_slug="geog",
        module_path="cianfhoghlaim.agents.tuatha.geog_agent",
        framework=AgentFramework.ADK,
        display_name="NCCA Geography Specialist",
        structured_prefix="Geog",
        langfuse_trace_name="agent.geography.tutor",
        cognee_dataset=to_dlq_cognee_dataset("lc_geography"),
        letta_agent_id="cianfhoghlaim-geography-agent",
        litellm_routing_key="geography",
        domain="tuatha",
        description="NCCA Leaving Certificate Geography specialist.",
        web_integration={"app": "oideachais", "route": "/lc/geography"},
    ),
    "hist_agent": AgentFleetWiring(
        agent_name="hist_agent",
        module_slug="hist",
        module_path="cianfhoghlaim.agents.tuatha.hist_agent",
        framework=AgentFramework.ADK,
        display_name="NCCA History Specialist",
        structured_prefix="Hist",
        langfuse_trace_name="agent.history.tutor",
        cognee_dataset=to_dlq_cognee_dataset("lc_history"),
        letta_agent_id="cianfhoghlaim-history-agent",
        litellm_routing_key="history",
        domain="tuatha",
        description="NCCA Leaving Certificate History & RSR document-study specialist.",
        web_integration={"app": "oideachais", "route": "/lc/history"},
    ),
    # -----------------------------------------------------------------------
    # 3 Educational Agents (`agents.meaisinfhoghlaim.educational`)
    # -----------------------------------------------------------------------
    "academic_history_agent": AgentFleetWiring(
        agent_name="academic_history_agent",
        module_slug="academic_history",
        module_path="cianfhoghlaim.agents.meaisinfhoghlaim.educational.academic_history_agent",
        framework=AgentFramework.ADK,
        display_name="Academic History Agent",
        structured_prefix="History",
        langfuse_trace_name="agent.academic_history.query",
        cognee_dataset=to_dlq_cognee_dataset("academic_history"),
        letta_agent_id="cianfhoghlaim-academic-history-agent",
        litellm_routing_key="academic_history",
        domain="educational",
        description="Personal university module, notes, formula, and revision assistant.",
        web_integration={"app": "croilar", "route": "/academic-history"},
    ),
    "celtic_grammar_agent": AgentFleetWiring(
        agent_name="celtic_grammar_agent",
        module_slug="celtic_grammar",
        module_path="cianfhoghlaim.agents.meaisinfhoghlaim.educational.celtic_grammar_agent",
        framework=AgentFramework.ADK,
        display_name="Celtic Grammar Agent",
        structured_prefix="Grammar",
        langfuse_trace_name="agent.celtic_grammar.extract",
        cognee_dataset=to_dlq_cognee_dataset("celtic_grammar"),
        letta_agent_id="cianfhoghlaim-celtic-grammar-agent",
        litellm_routing_key="celtic_grammar",
        domain="educational",
        description="Pydantic v2-backed Celtic grammar pattern, copula, and mutation extractor.",
        web_integration={"app": "oideachais", "route": "/lc/gaeilge"},
    ),
    "celtic_morphology_agent": AgentFleetWiring(
        agent_name="celtic_morphology_agent",
        module_slug="celtic_morphology",
        module_path="cianfhoghlaim.agents.meaisinfhoghlaim.educational.celtic_morphology_agent",
        framework=AgentFramework.ADK,
        display_name="Celtic Morphology Agent",
        structured_prefix="Morphology",
        langfuse_trace_name="agent.celtic_morphology.extract",
        cognee_dataset=to_dlq_cognee_dataset("celtic_morphology"),
        letta_agent_id="cianfhoghlaim-celtic-morphology-agent",
        litellm_routing_key="celtic_morphology",
        domain="educational",
        description="Pydantic v2-backed Celtic verb conjugation, noun declension, and morphology analyser.",
        web_integration={"app": "oideachais", "route": "/lc/gaeilge"},
    ),
}


FRAMEWORK_AVAILABLE: dict[AgentFramework, bool] = {
    AgentFramework.CUSTOM: True,
    AgentFramework.ADK: True,
    AgentFramework.ANTIGRAVITY: True,
    AgentFramework.PIPECAT: False,
    AgentFramework.COPILOTKIT: False,
}


def list_agent_names() -> list[str]:
    """Return sorted list of all registered agent names."""
    return sorted(AGENT_REGISTRY.keys())


def get_framework(agent_name: str) -> AgentFramework:
    """Return the framework enum for `agent_name`."""
    return AGENT_REGISTRY[agent_name].framework


def is_framework_live(framework: AgentFramework) -> bool:
    """Return whether `framework` is marked live in `FRAMEWORK_AVAILABLE`."""
    return FRAMEWORK_AVAILABLE.get(framework, False)


def framework_summary() -> dict[str, int]:
    """Return count of registered agents grouped by framework."""
    out: dict[str, int] = {}
    for wiring in AGENT_REGISTRY.values():
        key = wiring.framework.value
        out[key] = out.get(key, 0) + 1
    return out


def register_agent(wiring: AgentFleetWiring) -> None:
    """Register or update an agent in `AGENT_REGISTRY`."""
    AGENT_REGISTRY[wiring.agent_name] = wiring
    logger.info("register_agent(%s): registered (framework=%s)", wiring.agent_name, wiring.framework)


def unregister_agent(agent_name: str) -> None:
    """Remove `agent_name` from `AGENT_REGISTRY`."""
    AGENT_REGISTRY.pop(agent_name, None)
    logger.info("unregister_agent(%s): removed", agent_name)


def verify_agents() -> dict[str, Any]:
    """Verify all 12 core fleet + 8 NCCA + 3 educational agents are registered and importable."""
    missing_core = [a for a in CORE_12_AGENTS if a not in AGENT_REGISTRY]
    missing_ncca = [a for a in NCCA_8_SUBJECT_AGENTS if a not in AGENT_REGISTRY]
    missing_edu = [a for a in EDUCATIONAL_3_AGENTS if a not in AGENT_REGISTRY]
    importable: dict[str, bool] = {}
    for name, wiring in AGENT_REGISTRY.items():
        mod_path = wiring.module_path.removeprefix("cianfhoghlaim.")
        try:
            importlib.import_module(mod_path)
            importable[name] = True
        except Exception as exc:
            logger.debug("verify_agents(%s -> %s): %s", name, mod_path, exc)
            importable[name] = False
    return {
        "total_registered": len(AGENT_REGISTRY),
        "core_12_ok": not missing_core,
        "ncca_8_ok": not missing_ncca,
        "educational_3_ok": not missing_edu,
        "missing": missing_core + missing_ncca + missing_edu,
        "importable_count": sum(1 for v in importable.values() if v),
        "importable": importable,
    }


__all__ = [
    "AGENT_REGISTRY",
    "CORE_12_AGENTS",
    "EDUCATIONAL_3_AGENTS",
    "FRAMEWORK_AVAILABLE",
    "NCCA_8_SUBJECT_AGENTS",
    "framework_summary",
    "get_framework",
    "is_framework_live",
    "list_agent_names",
    "register_agent",
    "unregister_agent",
    "verify_agents",
]
