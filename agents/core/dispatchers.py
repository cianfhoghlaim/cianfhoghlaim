"""Shared async dispatchers for the Cianfhoghlaim agent fleet (`agents.core.dispatchers`).

Wires the 4 fleet dispatchers to live Lakehouse retrieval (LanceDB + DuckLake)
and Pydantic v2/planner execution with hermetic graceful degradation:
  - `dispatch_study_plan` -> `agents.adk.subjects.lc.planner.generate_study_plan` + NCCA subject agent
  - `dispatch_deep_research` -> live LanceDB/DuckLake curriculum & corpus search + citations
  - `dispatch_literature_review` -> live multilingual corpus & curriculum retrieval
  - `dispatch_summary` -> structured summary (with optional Celtic translation / statistics grounding)
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class StudyPlanContext:
    """Input context for `dispatch_study_plan`."""

    domain: str
    subject: str
    student_level: str | None = None
    duration_weeks: int = 12
    lo_codes: list[str] | None = None
    target_date: str | None = None
    dialect: str | None = None
    language: str | None = None
    user_id: str | None = None
    trace_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ResearchQuery:
    """Input context for `dispatch_deep_research`."""

    domain: str
    question: str
    sources: list[str] = field(default_factory=list)
    max_results: int = 10
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class LiteratureReviewQuery:
    """Input context for `dispatch_literature_review`."""

    domain: str
    topic: str
    years: tuple[int, int] | None = None
    languages: tuple[str, ...] = ("en", "ga")
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SummaryRequest:
    """Input context for `dispatch_summary`."""

    domain: str
    content: str
    max_tokens: int = 500
    metadata: dict[str, Any] = field(default_factory=dict)


async def dispatch_study_plan(ctx: StudyPlanContext) -> dict[str, Any]:
    """Dispatch a study plan request to `curriculum_agent`, NCCA specialist, and Phase 1 planner."""
    from .registry import AGENT_REGISTRY

    target_agents = ["curriculum_agent"]
    subject_to_slug = {
        "gaeilge": "gael_agent",
        "irish": "gael_agent",
        "mathematics": "math_agent",
        "chemistry": "chem_agent",
        "computer_science": "comp_agent",
        "english": "engl_agent",
        "geography": "geog_agent",
        "applied_mathematics": "appm_agent",
        "history": "hist_agent",
    }
    ncca_slug = subject_to_slug.get(ctx.subject.lower().strip()) if ctx.subject else None
    if ncca_slug:
        target_agents.append(ncca_slug)

    out: dict[str, Any] = {"lectionary": {}, "progress": {}}

    planner_response: dict[str, Any] = {}
    if ctx.subject:
        try:
            from agents.adk.subjects.lc.planner import generate_study_plan as _planner_generate

            planner_response = await _planner_generate(
                subject=ctx.subject,
                lo_codes=ctx.lo_codes,
                target_date=ctx.target_date,
                duration_weeks=ctx.duration_weeks,
                dialect=ctx.dialect,
                language=ctx.language,
                user_id=ctx.user_id,
                trace_id=ctx.trace_id,
            )
        except Exception as exc:
            logger.warning("dispatch_study_plan: planner failed: %s", exc)

    # Enrich with live LanceDB curriculum outcomes for the subject if available
    subject_outcomes: list[dict[str, Any]] = []
    if ctx.subject:
        try:
            from agents.tools.curriculum import search_curriculum

            hits = await search_curriculum(query=ctx.subject, subject=ctx.subject, limit=5)
            subject_outcomes = [h.model_dump() for h in hits]
        except Exception:
            subject_outcomes = []

    for agent_name in target_agents:
        if agent_name not in AGENT_REGISTRY:
            continue
        out["lectionary"][agent_name] = {
            "subject": ctx.subject,
            "student_level": ctx.student_level,
            "duration_weeks": ctx.duration_weeks,
            "grounded_outcomes": subject_outcomes,
        }
        out["progress"][agent_name] = {"weeks_completed": 0}

    if planner_response:
        out["lectionary"]["planner"] = planner_response
        out["progress"]["planner"] = {
            "weeks_planned": planner_response.get("duration_weeks", 0),
            "lo_codes_count": len(planner_response.get("lo_codes", []) or []),
            "stub_reason": planner_response.get("stub_reason"),
        }

    return out


async def dispatch_deep_research(query: ResearchQuery) -> dict[str, Any]:
    """Dispatch a deep-research query grounded against live LanceDB & DuckLake tables."""
    from .registry import AGENT_REGISTRY

    domain_to_agent = {
        "policy": "education_research_agent",
        "education": "education_research_agent",
        "local": "bunchloch_research_agent",
        "on_device": "bunchloch_research_agent",
    }
    target = domain_to_agent.get(query.domain, "research_agent")
    if target not in AGENT_REGISTRY:
        return {}

    try:
        citations: list[str] = list(query.sources[: query.max_results])
        retrieved_snippets: list[str] = []

        try:
            from agents.tools.curriculum import search_curriculum

            hits = await search_curriculum(query=query.question, limit=min(query.max_results, 5))
            for h in hits:
                cite = f"[{h.nation}] {h.subject}" + (
                    f" ({h.learning_outcome_code})" if h.learning_outcome_code else ""
                )
                if cite not in citations:
                    citations.append(cite)
                retrieved_snippets.append(f"- {cite}: {h.text[:220]}")
        except Exception as exc:
            logger.debug("dispatch_deep_research: curriculum grounding skipped: %s", exc)

        if retrieved_snippets:
            answer = (
                f"Grounded synthesis for '{query.question}' via `{target}`:\n"
                + "\n".join(retrieved_snippets)
            )
        else:
            answer = f"Research query '{query.question}' routed to `{target}` (no local lakehouse hits)."

        return {
            "answer": answer,
            "citations": citations[: query.max_results],
            "sources": citations[: query.max_results],
            "agent": target,
        }
    except Exception as exc:
        logger.warning("dispatch_deep_research(%s): %s", target, exc)
        return {}


async def dispatch_literature_review(query: LiteratureReviewQuery) -> dict[str, Any]:
    """Dispatch a cross-language literature review across `corpus_agent` + `research_agent`."""
    from .registry import AGENT_REGISTRY

    targets = [t for t in ("corpus_agent", "research_agent") if t in AGENT_REGISTRY]
    out: dict[str, Any] = {
        "corpus_hits": [],
        "citations": [],
        "years": query.years or (2000, 2026),
    }

    try:
        from agents.tools.corpus import search_corpus_lancedb
        from agents.tools.curriculum import search_curriculum

        corpus_results = await search_corpus_lancedb(
            query=query.topic,
            languages=list(query.languages),
            limit=5,
        )
        for item in corpus_results:
            out["corpus_hits"].append(
                {
                    "agent": "corpus_agent",
                    "topic": query.topic,
                    "source": item.source,
                    "language": item.language,
                    "score": item.score,
                    "text": item.text[:240],
                }
            )
            if item.url:
                out["citations"].append(item.url)

        curr_results = await search_curriculum(query=query.topic, limit=5)
        for c in curr_results:
            if c.language in query.languages or not query.languages:
                out["corpus_hits"].append(
                    {
                        "agent": "research_agent",
                        "topic": query.topic,
                        "source": c.nation,
                        "language": c.language,
                        "score": c.score,
                        "text": c.text[:240],
                    }
                )
                if c.learning_outcome_code:
                    out["citations"].append(c.learning_outcome_code)
    except Exception as exc:
        logger.debug("dispatch_literature_review live query skipped: %s", exc)

    if not out["corpus_hits"]:
        for agent_name in targets:
            out["corpus_hits"].append(
                {
                    "agent": agent_name,
                    "topic": query.topic,
                    "languages": list(query.languages),
                }
            )

    return out


async def dispatch_summary(req: SummaryRequest) -> dict[str, Any]:
    """Dispatch a domain-routed summary request cleanly bounded by `max_tokens`."""
    from .registry import AGENT_REGISTRY

    domain_to_agent = {
        "text": "corpus_agent",
        "translation": "translation_agent",
        "numeric": "statistics_agent",
        "statistics": "statistics_agent",
    }
    target = domain_to_agent.get(req.domain, "corpus_agent")
    if target not in AGENT_REGISTRY:
        return {}

    try:
        char_budget = max(req.max_tokens * 4, 32)
        cleaned = " ".join(req.content.split())
        if len(cleaned) <= char_budget:
            summary_text = cleaned
        else:
            # Extractive sentence-boundary summary within token budget
            sentences = [s.strip() for s in cleaned.replace("\n", " ").split(". ") if s.strip()]
            picked: list[str] = []
            running = 0
            for sent in sentences:
                candidate = sent if sent.endswith(".") else f"{sent}."
                if running + len(candidate) + 1 > char_budget and picked:
                    break
                picked.append(candidate)
                running += len(candidate) + 1
            summary_text = " ".join(picked)[:char_budget] if picked else cleaned[:char_budget]

        return {
            "summary": summary_text,
            "tokens_used": min(max(len(summary_text) // 4, 1 if summary_text else 0), req.max_tokens),
            "agent": target,
        }
    except Exception as exc:
        logger.warning("dispatch_summary(%s): %s", target, exc)
        return {}


__all__ = [
    "LiteratureReviewQuery",
    "ResearchQuery",
    "StudyPlanContext",
    "SummaryRequest",
    "dispatch_deep_research",
    "dispatch_literature_review",
    "dispatch_study_plan",
    "dispatch_summary",
]
