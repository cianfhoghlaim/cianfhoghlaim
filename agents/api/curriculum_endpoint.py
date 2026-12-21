"""AG-UI Curriculum Agent FastAPI Endpoint (`agents.api.curriculum_endpoint`).

Delegates to the unified `agents.api.app` FastAPI surface while exposing
the canonical ADK `curriculum_llm_agent` and hybrid Lakehouse search tools.
"""
from __future__ import annotations

import datetime
import uuid
from typing import Any

from fastapi import FastAPI
from google.adk.agents import LlmAgent
from google.adk.planners import BuiltInPlanner
from google.genai import types as genai_types

from ..adk.config import CURRICULUM_FRAMEWORKS
from ..adk.litellm_agent import litellm_model
from ..services.translation import CelticTranslator
from ..tools.curriculum import compare_curricula, search_curriculum
from .app import app, create_app

try:
    import ag_ui_adk  # type: ignore[import-not-found]  # noqa: F401

    HAS_AG_UI_ADK = True
except ImportError:
    HAS_AG_UI_ADK = False


async def search_curriculum_hybrid(
    query: str,
    nations: list[str] | None = None,
    levels: list[str] | None = None,
    subjects: list[str] | None = None,
    limit: int = 20,
) -> dict[str, Any]:
    """Search curriculum content with hybrid 768-d vector + keyword matching."""
    results = await search_curriculum(
        query=query,
        nations=nations,
        levels=levels,
        subjects=subjects,
        limit=limit,
    )
    return {
        "results": [r.model_dump() for r in results],
        "query": query,
        "count": len(results),
    }


async def compare_curricula_cross_nation(
    subject: str,
    nations: list[str],
    level: str | None = None,
) -> dict[str, Any]:
    """Compare curriculum coverage across British Isles nations."""
    comparison = await compare_curricula(
        subject=subject,
        nations=nations,
        level=level,
    )
    return comparison.model_dump()


async def request_translation_approval(
    source_text: str,
    source_language: str,
    target_language: str,
    domain: str = "curriculum",
) -> dict[str, Any]:
    """Translate via `CelticTranslator` and package HITL review metadata."""
    svc = CelticTranslator()
    res = await svc.translate(
        text=source_text,
        source_lang=source_language,
        target_lang=target_language,
    )
    confidence = float(res.confidence or 0.88)
    return {
        "translation_id": str(uuid.uuid4()),
        "source_language": source_language,
        "target_language": target_language,
        "source_text": source_text,
        "translated_text": res.translated_text,
        "domain": domain,
        "confidence": confidence,
        "needs_review": confidence < 0.9,
        "requires_approval": True,
    }


CURRICULUM_AGENT_INSTRUCTION = (
    "You are a curriculum assistant for the Cianfhoghlaim British Isles & Celtic Education Platform. "
    "Use `search_curriculum_hybrid`, `compare_curricula_cross_nation`, and `request_translation_approval` "
    f"across {list(CURRICULUM_FRAMEWORKS)}. Current date: {datetime.datetime.now(tz=datetime.UTC).strftime('%Y-%m-%d')}."
)

curriculum_llm_agent = LlmAgent(
    name="curriculum_assistant",
    model=litellm_model(),
    description="Pan-Celtic curriculum assistant with cross-nation comparison capabilities.",
    planner=BuiltInPlanner(
        thinking_config=genai_types.ThinkingConfig(include_thoughts=True)
    ),
    instruction=CURRICULUM_AGENT_INSTRUCTION,
    tools=[
        search_curriculum_hybrid,
        compare_curricula_cross_nation,
        request_translation_approval,
    ],
    output_key="curriculum_response",
)


def create_curriculum_app() -> FastAPI:
    """Return a fresh instance of the unified Cianfhoghlaim FastAPI app."""
    return create_app()


__all__ = [
    "CURRICULUM_AGENT_INSTRUCTION",
    "HAS_AG_UI_ADK",
    "app",
    "compare_curricula_cross_nation",
    "create_curriculum_app",
    "curriculum_llm_agent",
    "request_translation_approval",
    "search_curriculum_hybrid",
]
