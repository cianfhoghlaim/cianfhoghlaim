"""Cianfhoghlaim Agent Fleet (`agents`).

Organized into cohesive sub-packages:
- `agents.core` — `AGENT_REGISTRY`, `AgentFleetWiring`, 5-backend `MemoryLayer`,
  5-layer observability hooks, 4 async dispatchers, `ROUTING_KEYWORDS`, `Letta`,
  Pydantic v2 models, and `AgentError` hierarchy.
- `agents.services` — Pydantic AI `gateway`, `hitl` RAG agent, `translation`,
  `vision`, `image_generation`, and `structured_extraction_pipeline`.
- `agents.adk` — Google ADK 2.16+ specialist subpackages (`orchestrators`,
  `curriculum`, `research`, `domain`, `stages`, `tuatha_mmo`, `media`, `operator`,
  `subjects`, `apps`).
- `agents.agno` — Agno multi-agent `education_team` and `stage_teams`.
- `agents.tuatha` — 8 NCCA Leaving Certificate subject specialists + `wiring.py`.
- `agents.meaisinfhoghlaim` — 3 educational agents (`educational/`), OSS-first
  Crawl4AI `oss_browser_mcp` (+ `firecrawl_mcp` compat), and polyglot `memory/`.
- `agents.tools` — Unified Lakehouse-wired tools (`curriculum`, `corpus`,
  `geospatial`, `statistics`, `translation`).
- `agents.api` — Unified FastAPI + AG-UI 1.0 SSE + DuckLake API & AgentOS.
- `agents.workflows` — ADK 2 Pillar 1 & Pillar 3 workflow graphs.
"""
from __future__ import annotations

from .core import (
    AGENT_REGISTRY,
    CORE_12_AGENTS,
    EDUCATIONAL_3_AGENTS,
    FRAMEWORK_AVAILABLE,
    MEMORY_LAYERS,
    NCCA_8_SUBJECT_AGENTS,
    ROUTING_KEYWORDS,
    AgentConfigError,
    AgentDependencyMissingError,
    AgentError,
    AgentFleetWiring,
    AgentFramework,
    AgentMemoryError,
    AgentObservabilityError,
    AgentRequest,
    AgentRuntimeError,
    AgentTimeoutError,
    AgentTrace,
    InMemoryMemoryLayer,
    LangfuseLogger,
    LiteratureReviewQuery,
    LogfireSpan,
    MemoryLayer,
    MemoryType,
    MLflowTracker,
    RAGASScorer,
    ResearchQuery,
    StudyPlanContext,
    SummaryRequest,
    WireAgent,
    attach_observability,
    dispatch_deep_research,
    dispatch_literature_review,
    dispatch_study_plan,
    dispatch_summary,
    framework_summary,
    get_default_memory_layer,
    get_framework,
    get_memory_layer,
    get_wiring,
    graceful_degradation,
    is_framework_live,
    list_agent_names,
    register_agent,
    reset_default_memory_layer,
    route_query_to_agent,
    structlogLogger,
    unregister_agent,
    verify_5_layer_contract,
    verify_agents,
    wire_agent,
    wiring_for_module_slug,
    with_retry,
)
from .core import (
    AgentContext as AgentContextModel,
)
from .core import (
    AgentResponse as AgentResponseModel,
)

try:
    from .adk.root_agent import (
        AgentContext,
        AgentDomain,
        AgentResponse,
        GeneralAgent,
        QueryRouter,
        RootAgent,
        create_root_agent,
    )

    _ADK_AVAILABLE = True
except Exception:
    _ADK_AVAILABLE = False
    RootAgent = None  # type: ignore[assignment,misc]
    AgentContext = None  # type: ignore[assignment,misc]
    AgentResponse = None  # type: ignore[assignment,misc]
    AgentDomain = None  # type: ignore[assignment,misc]
    QueryRouter = None  # type: ignore[assignment,misc]
    GeneralAgent = None  # type: ignore[assignment,misc]
    create_root_agent = None  # type: ignore[assignment]

try:
    from .agno import (
        corpus_agent,
        curriculum_agent,
        education_team,
        geospatial_agent,
        research_agent,
        statistics_agent,
        translation_agent,
    )

    _AGNO_AVAILABLE = True
except Exception:
    _AGNO_AVAILABLE = False
    corpus_agent = None  # type: ignore[assignment]
    curriculum_agent = None  # type: ignore[assignment]
    education_team = None  # type: ignore[assignment]
    geospatial_agent = None  # type: ignore[assignment]
    research_agent = None  # type: ignore[assignment]
    statistics_agent = None  # type: ignore[assignment]
    translation_agent = None  # type: ignore[assignment]

__all__ = [
    "AGENT_REGISTRY",
    "CORE_12_AGENTS",
    "EDUCATIONAL_3_AGENTS",
    "FRAMEWORK_AVAILABLE",
    "MEMORY_LAYERS",
    "NCCA_8_SUBJECT_AGENTS",
    "ROUTING_KEYWORDS",
    "AgentConfigError",
    "AgentContext",
    "AgentContextModel",
    "AgentDependencyMissingError",
    "AgentDomain",
    "AgentError",
    "AgentFleetWiring",
    "AgentFramework",
    "AgentMemoryError",
    "AgentObservabilityError",
    "AgentRequest",
    "AgentResponse",
    "AgentResponseModel",
    "AgentRuntimeError",
    "AgentTimeoutError",
    "AgentTrace",
    "GeneralAgent",
    "InMemoryMemoryLayer",
    "LangfuseLogger",
    "LiteratureReviewQuery",
    "LogfireSpan",
    "MLflowTracker",
    "MemoryLayer",
    "MemoryType",
    "QueryRouter",
    "RAGASScorer",
    "ResearchQuery",
    "RootAgent",
    "StudyPlanContext",
    "SummaryRequest",
    "WireAgent",
    "attach_observability",
    "corpus_agent",
    "create_root_agent",
    "curriculum_agent",
    "dispatch_deep_research",
    "dispatch_literature_review",
    "dispatch_study_plan",
    "dispatch_summary",
    "education_team",
    "framework_summary",
    "geospatial_agent",
    "get_default_memory_layer",
    "get_framework",
    "get_memory_layer",
    "get_wiring",
    "graceful_degradation",
    "is_framework_live",
    "list_agent_names",
    "register_agent",
    "research_agent",
    "reset_default_memory_layer",
    "route_query_to_agent",
    "statistics_agent",
    "structlogLogger",
    "translation_agent",
    "unregister_agent",
    "verify_5_layer_contract",
    "verify_agents",
    "wire_agent",
    "wiring_for_module_slug",
    "with_retry",
]
