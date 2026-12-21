"""Unified Root Agent & ADK Coordinator (`agents.adk.orchestrators.root_agent`).

Routes queries across the Cianfhoghlaim 12-agent fleet, 8 NCCA Leaving Certificate
Tuatha subject specialists (`agents.tuatha`), and 4 stage agents (`agents.adk.stages`).

All LLM calls resolve through `cianfhoghlaim.model_registry.MODEL_REGISTRY` (3-tier
Google AI Ultra Carbon/Neon/Hydrogen -> Vertex AI -> Local Unsloth Studio Gemma 4 `:8888`).
"""
from __future__ import annotations

import asyncio
import importlib
import logging
import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, ClassVar

from agents.core.memory import get_default_memory_layer
from agents.core.registry import AGENT_REGISTRY
from agents.core.wiring import wire_agent
from cianfhoghlaim.model_registry import MODEL_REGISTRY

logger = logging.getLogger(__name__)

try:
    from cianfhoghlaim.observability import (
        GeminiLLMSpan,
        annotate_span,
        create_generation,
        langfuse_trace,
    )

    HAS_OBSERVABILITY = True
except ImportError:
    HAS_OBSERVABILITY = False

try:
    from cianfhoghlaim.observability.logfire_config import (
        log_llm_call as logfire_log_llm,
    )

    HAS_LOGFIRE = True
except ImportError:
    HAS_LOGFIRE = False

try:
    from litellm import acompletion

    HAS_LITELLM = True
except ImportError:
    HAS_LITELLM = False

try:
    from kafka import AGENT_QUERIES, get_producer  # type: ignore[import-not-found]

    HAS_KAFKA = True
except ImportError:
    HAS_KAFKA = False


class AgentDomain(StrEnum):
    """Available agent domains across Cianfhoghlaim & Tuatha."""

    CURRICULUM = "curriculum"
    GEOSPATIAL = "geospatial"
    TRANSLATION = "translation"
    CORPUS = "corpus"
    STATISTICS = "statistics"
    MATH = "math"
    APPM = "appm"
    CHEM = "chem"
    GEOG = "geog"
    HIST = "hist"
    ENGL = "engl"
    GAEL = "gael"
    COMP = "comp"
    GENERAL = "general"


@dataclass
class AgentContext:
    """Context passed between agents."""

    query: str
    language: str = "en"
    nation: str | None = None
    session_id: str | None = None
    history: list[dict[str, str]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResponse:
    """Response from an agent."""

    content: str
    domain: AgentDomain
    sources: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    follow_up_queries: list[str] = field(default_factory=list)


class QueryRouter:
    """Routes queries to domain specialists via keyword matching + LiteLLM fallback."""

    DOMAIN_KEYWORDS: ClassVar[dict[AgentDomain, list[str]]] = {
        AgentDomain.CURRICULUM: [
            "curriculum", "syllabus", "learning outcome", "strand", "subject",
            "junior cycle", "leaving cert", "primary", "secondary",
            "specification", "assessment", "exam", "test",
            "siollabas", "curaclam", "toradh foghlama",
        ],
        AgentDomain.GEOSPATIAL: [
            "map", "location", "where", "near", "nearby", "boundary",
            "gaeltacht", "county", "region", "area", "district",
            "school location", "dialect region", "pronunciation area",
            "cá bhfuil", "in aice le", "ceantar",
        ],
        AgentDomain.TRANSLATION: [
            "translate", "translation", "irish", "welsh", "gaelic",
            "convert", "how do you say", "what is", "in irish",
            "aistrigh", "aistriúchán", "gaeilge", "cymraeg",
        ],
        AgentDomain.CORPUS: [
            "folklore", "story", "tale", "tradition", "custom",
            "duchas", "seanchas", "béaloideas", "scéal",
            "song", "amhrán", "proverb", "seanfhocal",
            "schools collection", "bailiúchán na scol",
        ],
        AgentDomain.STATISTICS: [
            "statistics", "data", "numbers", "percentage", "rate",
            "comparison", "compare", "trend", "change",
            "enrolment", "attainment", "performance",
            "staitisticí", "sonraí", "comparáid",
        ],
        AgentDomain.MATH: [
            "math", "mathematics", "matamaitic", "algebra", "calculus",
            "differentiation", "integration", "probability", "geometry",
            "trigonometry", "sequences", "series", "complex numbers",
            "lc-maths", "jc-maths", "lc-matamaitic", "jc-matamaitic",
        ],
        AgentDomain.APPM: [
            "applied mathematics", "matamaitic fheidhmeach", "mechanics",
            "dynamics", "appm", "vectors", "projectile", "friction",
            "circular motion", "shm", "simple harmonic", "rigid body",
            "statics", "hydrostatics", "differential equation", "lc-appm",
        ],
        AgentDomain.CHEM: [
            "chemistry", "ceimic", "molecule", "reaction", "equilibrium",
            "organic", "periodic table", "stoichiometry", "acid", "base",
            "thermodynamics", "electrochemistry", "rates of reaction",
            "redox", "titration", "spectroscopy", "lc-chem",
        ],
        AgentDomain.GEOG: [
            "geography", "tíreolaíocht", "tireolaiocht", "geog",
            "river", "coast", "climate", "biome", "tectonic", "glaciation",
            "ireland geography", "europe geography", "population", "urban",
            "economic geography", "geoecology", "fieldwork", "os map", "lc-geog",
        ],
        AgentDomain.HIST: [
            "history", "stair", "hist", "1916", "european history",
            "irish history", "modern ireland", "cold war", "world war",
            "research study", "document study", "early modern ireland",
            "partition", "easter rising", "war of independence", "lc-hist",
        ],
        AgentDomain.ENGL: [
            "english", "béarla", "bearla", "engl", "poetry", "shakespeare",
            "comparative", "unseen", "composition", "personal essay",
            "discursive", "argumentative", "narrative", "descriptive",
            "drama", "film", "media literacy", "lc-engl",
        ],
        AgentDomain.GAEL: [
            "gaeilge", "irish language", "gael", "gramadach", "litriocht",
            "filíocht", "filiocht", "prós", "pros", "léamhthuiscint",
            "leamhthuiscint", "scríbhneoireacht", "scribhneoireacht",
            "cluastuiscint", "gramadaí", "lc-gael", "jc-gaeilge",
        ],
        AgentDomain.COMP: [
            "computer science", "ríomheolaíocht", "riomheolaiocht",
            "comp", "algorithm", "data structure", "python", "complexity",
            "programming", "sorting", "searching", "binary", "sql",
            "database", "network", "computer systems", "lc-comp",
        ],
    }

    ROUTING_MODEL = MODEL_REGISTRY.resolve("text_llm", "default")
    ROUTING_FALLBACKS: ClassVar[list[str]] = [
        MODEL_REGISTRY.resolve("text_llm", "fast"),
        MODEL_REGISTRY.resolve("text_llm", "fallback"),
        MODEL_REGISTRY.resolve("text_llm", "fallback_light"),
    ]

    def __init__(self) -> None:
        self._llm: Any = None
        self._use_litellm = HAS_LITELLM

    def _get_llm(self) -> Any:
        if self._use_litellm:
            return "litellm"
        if self._llm is None:
            try:
                from google import genai

                self._llm = genai.Client()
            except Exception:
                self._llm = None
        return self._llm

    def route_by_keywords(self, query: str) -> AgentDomain | None:
        query_lower = query.lower()
        scores: dict[AgentDomain, int] = {}
        for domain, keywords in self.DOMAIN_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in query_lower)
            if score > 0:
                scores[domain] = score
        if scores:
            return max(scores, key=lambda d: scores[d])
        return None

    async def route_by_llm(self, query: str) -> AgentDomain:
        llm = self._get_llm()
        if llm is None:
            return AgentDomain.GENERAL

        prompt = (
            "Classify this Celtic education platform query into ONE domain:\n"
            "curriculum, geospatial, translation, corpus, statistics, "
            "math, appm, chem, geog, hist, engl, gael, comp, general.\n\n"
            f"Query: {query}\n\nRespond with ONLY the lowercase domain name."
        )
        messages = [
            {"role": "system", "content": "You are a query router. Respond with only the domain name."},
            {"role": "user", "content": prompt},
        ]
        start_time = time.time()
        try:
            if self._use_litellm and HAS_LITELLM:
                response = await acompletion(
                    model=self.ROUTING_MODEL,
                    messages=messages,
                    fallbacks=self.ROUTING_FALLBACKS,
                    max_tokens=20,
                    temperature=0.0,
                )
                domain_str = (response.choices[0].message.content or "").strip().lower()
                if HAS_LOGFIRE:
                    latency_ms = (time.time() - start_time) * 1000
                    logfire_log_llm(
                        model=self.ROUTING_MODEL,
                        messages=messages,
                        response=domain_str,
                        latency_ms=latency_ms,
                    )
            else:
                response = await asyncio.to_thread(
                    llm.models.generate_content,
                    model=self.ROUTING_MODEL,
                    contents=prompt,
                )
                domain_str = (response.text or "").strip().lower()

            for domain in AgentDomain:
                if domain.value == domain_str:
                    return domain
        except Exception as exc:
            logger.warning("LLM routing failed: %s", exc)

        return AgentDomain.GENERAL

    async def route(self, query: str) -> AgentDomain:
        domain = self.route_by_keywords(query)
        if domain is not None:
            return domain
        return await self.route_by_llm(query)


class _SubjectAgentWrapper:
    """Adapter wrapping the 8 NCCA subject ADK LlmAgents in `agents.tuatha`."""

    AGENT_MODULES: ClassVar[dict[AgentDomain, tuple[str, str]]] = {
        AgentDomain.MATH: ("agents.tuatha.math_agent", "math_agent"),
        AgentDomain.APPM: ("agents.tuatha.appm_agent", "appm_agent"),
        AgentDomain.CHEM: ("agents.tuatha.chem_agent", "chem_agent"),
        AgentDomain.GEOG: ("agents.tuatha.geog_agent", "geog_agent"),
        AgentDomain.HIST: ("agents.tuatha.hist_agent", "hist_agent"),
        AgentDomain.ENGL: ("agents.tuatha.engl_agent", "engl_agent"),
        AgentDomain.GAEL: ("agents.tuatha.gael_agent", "gael_agent"),
        AgentDomain.COMP: ("agents.tuatha.comp_agent", "comp_agent"),
    }

    SUBJECT_NAMES: ClassVar[dict[AgentDomain, str]] = {
        AgentDomain.MATH: "Mathematics",
        AgentDomain.APPM: "Applied Mathematics",
        AgentDomain.CHEM: "Chemistry",
        AgentDomain.GEOG: "Geography",
        AgentDomain.HIST: "History",
        AgentDomain.ENGL: "English",
        AgentDomain.GAEL: "Gaeilge",
        AgentDomain.COMP: "Computer Science",
    }

    def __init__(self, domain: AgentDomain) -> None:
        self.domain = domain
        self._adk_agent: Any = None
        self._load_attempted = False

    def _ensure_loaded(self) -> None:
        if self._adk_agent is not None or self._load_attempted:
            return
        self._load_attempted = True
        target = self.AGENT_MODULES.get(self.domain)
        if not target:
            return
        module_path, attr = target
        try:
            mod = importlib.import_module(module_path)
            self._adk_agent = getattr(mod, attr, None)
        except ImportError as exc:
            logger.debug("Could not import NCCA subject agent %s: %s", module_path, exc)

    async def process(self, context: AgentContext) -> AgentResponse:
        self._ensure_loaded()
        subject_name = self.SUBJECT_NAMES.get(self.domain, self.domain.value)

        if self._adk_agent is None:
            return AgentResponse(
                content=(
                    f"The {subject_name} specialist agent is currently offline. "
                    f"Use `search_curriculum` for {subject_name} learning outcomes."
                ),
                domain=self.domain,
                metadata={"agent_loaded": False, "subject": subject_name},
                follow_up_queries=[f"Search {subject_name} learning outcomes"],
            )

        try:
            from agents.tools.curriculum import search_curriculum

            hits = await search_curriculum(
                query=f"{subject_name} {context.query}",
                language=context.language,
                limit=5,
            )
            snippets = "\n".join(
                f"- **{h.get('title', subject_name)}**: {str(h.get('content', ''))[:240]}"
                for h in hits
            )
            content = (
                f"### NCCA {subject_name} Specialist (`{self.domain.value}_agent`)\n\n"
                f"{snippets or f'Matched NCCA {subject_name} curriculum query.'}"
            )
            return AgentResponse(
                content=content,
                domain=self.domain,
                sources=hits,
                metadata={
                    "agent_loaded": True,
                    "subject": subject_name,
                    "agent_name": getattr(self._adk_agent, "name", f"{self.domain.value}_agent"),
                },
            )
        except Exception as exc:
            logger.warning("NCCA subject processing failed for %s: %s", self.domain.value, exc)
            return AgentResponse(
                content=f"NCCA {subject_name} query error: {exc}",
                domain=self.domain,
                metadata={"agent_loaded": True, "subject": subject_name, "error": str(exc)},
            )


class GeneralAgent:
    """General-purpose fallback agent for unrouted queries."""

    async def process(self, context: AgentContext) -> AgentResponse:
        suggestions = [
            "Ask about curriculum content (e.g., 'What are the learning outcomes for Junior Cycle Irish?')",
            "Search for folklore (e.g., 'Find stories about the Fianna')",
            "Translate text (e.g., 'Translate hello to Irish')",
            "Find locations (e.g., 'Show schools near Galway')",
            "Compare statistics (e.g., 'Compare Irish-medium schools across nations')",
        ]
        bullets = "\n".join(f"- {s}" for s in suggestions)
        content = (
            "I can help you with British Isles & Celtic education content across Ireland, "
            f"Scotland, Wales, England, Northern Ireland, and the Crown Dependencies.\n\n"
            f"Here are some things you can ask me:\n\n{bullets}"
        )
        return AgentResponse(
            content=content,
            domain=AgentDomain.GENERAL,
            follow_up_queries=suggestions[:3],
        )


class _DomainToolAdapter:
    """Lightweight adapter providing `.process(context)` over domain tools when an ADK class isn't wrapped."""

    def __init__(self, domain: AgentDomain) -> None:
        self.domain = domain

    async def process(self, context: AgentContext) -> AgentResponse:
        if self.domain == AgentDomain.CURRICULUM:
            from agents.tools.curriculum import search_curriculum

            hits = await search_curriculum(
                query=context.query,
                nation=context.nation,
                language=context.language,
                limit=5,
            )
            lines = [f"- **{h.get('title', 'Result')}**: {str(h.get('content', ''))[:240]}" for h in hits]
            return AgentResponse(
                content="\n".join(lines) or f"No curriculum matches found for '{context.query}'.",
                domain=self.domain,
                sources=hits,
            )
        if self.domain == AgentDomain.CORPUS:
            from agents.tools.corpus import search_corpus_async

            hits = await search_corpus_async(query=context.query, language=context.language, limit=5)
            lines = [f"- **{h.get('title', 'Corpus Hit')}**: {str(h.get('content', ''))[:240]}" for h in hits]
            return AgentResponse(
                content="\n".join(lines) or f"No corpus matches found for '{context.query}'.",
                domain=self.domain,
                sources=hits,
            )
        if self.domain == AgentDomain.TRANSLATION:
            from agents.tools.translation import search_terminology_async

            hits = await search_terminology_async(term=context.query, limit=5)
            lines = [f"- **{h.get('ga', h.get('term', ''))}** — {h.get('en', '')}" for h in hits]
            return AgentResponse(
                content="\n".join(lines) or f"Terminology lookup completed for '{context.query}'.",
                domain=self.domain,
                sources=hits,
            )
        if self.domain == AgentDomain.GEOSPATIAL:
            from agents.tools.geospatial import get_gaeltacht_regions

            regions = get_gaeltacht_regions()
            return AgentResponse(
                content=f"Loaded {len(regions)} Gaeltacht / Celtic spatial regions for '{context.query}'.",
                domain=self.domain,
                sources=regions[:5],
            )
        if self.domain == AgentDomain.STATISTICS:
            from agents.tools.statistics import query_education_statistics_async

            stats = await query_education_statistics_async(nation=context.nation)
            return AgentResponse(
                content=f"Retrieved {stats.get('total_rows', 0)} education statistics rows.",
                domain=self.domain,
                sources=stats.get("rows", [])[:5],
            )
        return await GeneralAgent().process(context)


class RootAgent:
    """Unified root orchestrator agent for the Cianfhoghlaim 12-agent fleet."""

    def __init__(self, enable_memory: bool = True) -> None:
        self.router = QueryRouter()
        self._agents: dict[AgentDomain, Any] = {}
        self._memory_enabled = enable_memory

    async def _save_to_memory(self, context: AgentContext, response: AgentResponse) -> None:
        if not self._memory_enabled:
            return
        try:
            mem = get_default_memory_layer()
            await mem.add(
                f"Q: {context.query}\nA: {response.content[:500]}",
                dataset_name=f"cianfhoghlaim.agents_{response.domain.value}",
            )
        except Exception as exc:
            logger.debug("MemoryLayer add skipped: %s", exc)

    def _get_agent(self, domain: AgentDomain) -> Any:
        if domain not in self._agents:
            if domain == AgentDomain.CURRICULUM:
                from ..curriculum.curriculum_agent import CurriculumAgent

                self._agents[domain] = CurriculumAgent()
            elif domain in {
                AgentDomain.GEOSPATIAL,
                AgentDomain.TRANSLATION,
                AgentDomain.CORPUS,
                AgentDomain.STATISTICS,
            }:
                self._agents[domain] = _DomainToolAdapter(domain)
            elif domain in {
                AgentDomain.MATH,
                AgentDomain.APPM,
                AgentDomain.CHEM,
                AgentDomain.GEOG,
                AgentDomain.HIST,
                AgentDomain.ENGL,
                AgentDomain.GAEL,
                AgentDomain.COMP,
            }:
                self._agents[domain] = _SubjectAgentWrapper(domain)
            else:
                self._agents[domain] = GeneralAgent()
        return self._agents[domain]

    async def process(self, context: AgentContext) -> AgentResponse:
        start_time = time.time()
        query_id = str(uuid.uuid4())
        session_id = context.session_id or str(uuid.uuid4())

        if HAS_KAFKA:
            try:
                producer = get_producer()
                producer.produce(
                    AGENT_QUERIES.name,
                    key=session_id,
                    value={
                        "query_id": query_id,
                        "session_id": session_id,
                        "query": context.query,
                        "language": context.language,
                        "agent_name": "root_agent",
                    },
                )
            except Exception as exc:
                logger.debug("Kafka query publish skipped: %s", exc)

        domain = await self.router.route(context.query)
        agent = self._get_agent(domain)

        try:
            if HAS_OBSERVABILITY:
                active_model = MODEL_REGISTRY.resolve("text_llm", "default")
                with (
                    langfuse_trace(
                        name="root_agent_process",
                        user_id=context.metadata.get("user_id"),
                        session_id=session_id,
                        metadata={"domain": domain.value, "query_id": query_id},
                    ) as trace,
                    GeminiLLMSpan(active_model, context.query) as span,
                ):
                    raw = await agent.process(context)
                    response = (
                        raw
                        if isinstance(raw, AgentResponse)
                        else AgentResponse(
                            content=getattr(raw, "content", str(raw)),
                            domain=domain,
                            sources=getattr(raw, "sources", []),
                            metadata=getattr(raw, "metadata", {}),
                        )
                    )
                    response.domain = domain
                    latency_ms = (time.time() - start_time) * 1000
                    create_generation(
                        trace,
                        name=f"{domain.value}_agent",
                        model=active_model,
                        input_messages=[{"role": "user", "content": context.query}],
                        output=response.content,
                        usage={
                            "prompt_tokens": len(context.query.split()) * 2,
                            "completion_tokens": len(response.content.split()) * 2,
                        },
                    )
                    annotate_span(
                        input_data=context.query,
                        output_data=response.content,
                        metadata={"domain": domain.value, "sources_count": len(response.sources)},
                        metrics={"latency_ms": latency_ms, "sources_count": float(len(response.sources))},
                    )
                    span.set_response(
                        response.content,
                        input_tokens=len(context.query.split()) * 2,
                        output_tokens=len(response.content.split()) * 2,
                    )
            else:
                raw = await agent.process(context)
                response = (
                    raw
                    if isinstance(raw, AgentResponse)
                    else AgentResponse(
                        content=getattr(raw, "content", str(raw)),
                        domain=domain,
                        sources=getattr(raw, "sources", []),
                        metadata=getattr(raw, "metadata", {}),
                    )
                )
                response.domain = domain

            latency_ms = (time.time() - start_time) * 1000
            if HAS_LOGFIRE:
                logfire_log_llm(
                    model=f"agent/{domain.value}",
                    messages=[{"role": "user", "content": context.query}],
                    response=response.content,
                    latency_ms=latency_ms,
                )
            await self._save_to_memory(context, response)
            return response
        except Exception as exc:
            logger.error("Agent processing failed: %s", exc)
            return AgentResponse(
                content=f"I encountered an error processing your query: {exc!s}",
                domain=domain,
                metadata={"error": str(exc), "query_id": query_id},
            )

    async def stream(self, context: AgentContext):
        domain = await self.router.route(context.query)
        agent = self._get_agent(domain)
        if hasattr(agent, "stream"):
            async for chunk in agent.stream(context):
                yield chunk
        else:
            response = await self.process(context)
            yield response.content


def create_root_agent() -> RootAgent:
    """Create and return a `RootAgent` orchestrator instance."""
    return RootAgent()


def build_cian_root_adk_agent() -> Any:
    """Construct the Google ADK `cianfhoghlaim_root` coordinator (`cian_root_agent`)."""
    try:
        from ..domain.geospatial_agent import geospatial_agent
        from ..litellm_agent import make_litellm_agent
        from ..stages.stage_agents import jc_subject_agent, lc_subject_agent

        return make_litellm_agent(
            name="cianfhoghlaim_root",
            description=(
                "Cianfhoghlaim root educational coordinator routing across Irish "
                "Leaving Certificate, Junior Cycle, and British Isles geospatial agents."
            ),
            model_alias="default",
            temperature=0.3,
            instruction=(
                "You are the Cianfhoghlaim root coordinator. Delegate Leaving "
                "Certificate queries to `lc_subject_agent`, Junior Cycle queries to "
                "`jc_subject_agent`, and spatial/LSOA/school-access queries to "
                "`geospatial_agent`."
            ),
            sub_agents=[lc_subject_agent, jc_subject_agent, geospatial_agent],
        )
    except Exception as exc:  # pragma: no cover
        logger.debug("ADK cian_root_agent unavailable: %s", exc)
        return None


root_agent = create_root_agent()
cian_root_agent = build_cian_root_adk_agent()
wire = wire_agent(AGENT_REGISTRY["root_agent"])

__all__ = [
    "AgentContext",
    "AgentDomain",
    "AgentResponse",
    "GeneralAgent",
    "QueryRouter",
    "RootAgent",
    "build_cian_root_adk_agent",
    "cian_root_agent",
    "create_root_agent",
    "root_agent",
    "wire",
]
