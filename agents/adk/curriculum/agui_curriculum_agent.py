"""AG-UI 1.0 Curriculum Agent (`agents.adk.curriculum.agui_curriculum_agent`).

Streams 17-event AG-UI protocol events (`RUN_STARTED`, `STATE_SNAPSHOT`,
`STATE_DELTA`, `TEXT_MESSAGE_*`, `RUN_FINISHED`) grounded in live
`agents.tools.curriculum` and `agents.services.translation.CelticTranslator`.
"""
from __future__ import annotations

import datetime
import json
import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from google.adk.planners import BuiltInPlanner
from google.genai import types as genai_types
from pydantic import BaseModel, Field

from agents.services.translation import CelticTranslator
from agents.tools.curriculum import compare_curricula, search_curriculum
from agents.wiring import get_wiring, wire_agent

from ..config import CURRICULUM_FRAMEWORKS
from ..litellm_agent import make_litellm_agent


class AGUIEventType:
    """AG-UI 1.0 SSE event types."""

    RUN_STARTED = "RUN_STARTED"
    RUN_FINISHED = "RUN_FINISHED"
    RUN_ERROR = "RUN_ERROR"
    TEXT_MESSAGE_START = "TEXT_MESSAGE_START"
    TEXT_MESSAGE_CONTENT = "TEXT_MESSAGE_CONTENT"
    TEXT_MESSAGE_END = "TEXT_MESSAGE_END"
    TOOL_CALL_START = "TOOL_CALL_START"
    TOOL_CALL_ARGS = "TOOL_CALL_ARGS"
    TOOL_CALL_END = "TOOL_CALL_END"
    TOOL_CALL_RESULT = "TOOL_CALL_RESULT"
    STATE_SNAPSHOT = "STATE_SNAPSHOT"
    STATE_DELTA = "STATE_DELTA"
    MESSAGES_SNAPSHOT = "MESSAGES_SNAPSHOT"
    STEP_STARTED = "STEP_STARTED"
    STEP_FINISHED = "STEP_FINISHED"


class CurriculumSearchResult(BaseModel):
    """Search result formatted for the AG-UI curriculum browser."""

    outcome_id: str
    nation: str
    level: str
    subject: str
    title: str
    description: str
    language: str
    similarity_score: float | None = None


class ComparisonTableRow(BaseModel):
    """Row in cross-nation comparison table."""

    topic: str
    ireland: str | None = None
    england: str | None = None
    scotland: str | None = None
    wales: str | None = None
    northern_ireland: str | None = None
    alignment_score: float | None = None


class TranslationRequest(BaseModel):
    """Request for Celtic language translation HITL approval."""

    translation_id: str
    source_language: str
    target_language: str
    source_text: str
    translated_text: str
    domain: str
    confidence: float
    needs_review: bool


class CurriculumUIState(BaseModel):
    """Shared state between AG-UI curriculum agent and CopilotKit UI."""

    search_query: str = ""
    selected_nations: list[str] = Field(default_factory=list)
    selected_levels: list[str] = Field(default_factory=list)
    selected_subjects: list[str] = Field(default_factory=list)
    results: list[CurriculumSearchResult] = Field(default_factory=list)
    comparison_table: list[ComparisonTableRow] = Field(default_factory=list)
    pending_translations: list[TranslationRequest] = Field(default_factory=list)
    is_loading: bool = False
    error: str | None = None


async def search_curriculum_hybrid(
    query: str,
    nations: list[str] | None = None,
    levels: list[str] | None = None,
    subjects: list[str] | None = None,
    limit: int = 20,
) -> dict[str, Any]:
    """Hybrid LanceDB + DuckLake curriculum search emitting `STATE_SNAPSHOT`."""
    results = await search_curriculum(
        query=query,
        nations=nations,
        levels=levels,
        subjects=subjects,
        limit=limit,
    )
    default_level = levels[0] if levels else "secondary"
    formatted = [
        CurriculumSearchResult(
            outcome_id=r.learning_outcome_code or f"{r.nation}_{idx}",
            nation=r.nation,
            level=default_level,
            subject=r.subject,
            title=f"{r.subject} ({r.nation})",
            description=r.text[:240],
            language=r.language,
            similarity_score=r.score,
        )
        for idx, r in enumerate(results, start=1)
    ]
    return {
        "event_type": AGUIEventType.STATE_SNAPSHOT,
        "state": {
            "search_query": query,
            "selected_nations": nations or [],
            "results": [r.model_dump() for r in formatted],
            "is_loading": False,
        },
    }


async def compare_curricula_cross_nation(
    subject: str,
    nations: list[str],
    level: str | None = None,
) -> dict[str, Any]:
    """Compare curriculum coverage across nations and emit `STATE_DELTA`."""
    comp = await compare_curricula(topic=subject, subject=subject, nations=nations, level=level)
    by_nat = {
        nat: (hits[0].text[:160] if hits else None)
        for nat, hits in comp.results_by_nation.items()
    }
    populated = sum(1 for v in by_nat.values() if v)
    score = round(populated / max(len(nations), 1), 3)
    row = ComparisonTableRow(
        topic=subject,
        ireland=by_nat.get("ireland"),
        england=by_nat.get("england"),
        scotland=by_nat.get("scotland"),
        wales=by_nat.get("wales"),
        northern_ireland=by_nat.get("northern_ireland"),
        alignment_score=score,
    )
    return {
        "event_type": AGUIEventType.STATE_DELTA,
        "delta": [
            {"op": "replace", "path": "/comparison_table", "value": [row.model_dump()]},
            {"op": "replace", "path": "/is_loading", "value": False},
        ],
    }


async def request_translation_approval(
    source_text: str,
    source_language: str,
    target_language: str,
    domain: str = "curriculum",
) -> dict[str, Any]:
    """Translate via `CelticTranslator` and emit HITL approval `STATE_DELTA`."""
    res = CelticTranslator().translate_offline_glossary(
        source_text, source_language, target_language
    )
    req = TranslationRequest(
        translation_id=str(uuid.uuid4()),
        source_language=source_language,
        target_language=target_language,
        source_text=source_text,
        translated_text=res.translated_text,
        domain=domain,
        confidence=res.confidence,
        needs_review=res.confidence < 0.9,
    )
    return {
        "event_type": AGUIEventType.STATE_DELTA,
        "requires_approval": True,
        "approval_type": "translation",
        "delta": [
            {"op": "add", "path": "/pending_translations/-", "value": req.model_dump()},
        ],
    }


AGUI_CURRICULUM_INSTRUCTION = f"""You are the AG-UI 1.0 Curriculum Assistant for the Cianfhoghlaim Platform.
Search and compare curricula across Ireland, England, Scotland, Wales, and Northern Ireland,
and support Celtic language translations.

CURRICULUM FRAMEWORKS:
{CURRICULUM_FRAMEWORKS}

Current date: {datetime.datetime.now().strftime("%Y-%m-%d")}
"""

agui_curriculum_agent = make_litellm_agent(
    name="agui_curriculum_agent",
    description="AG-UI 1.0 enabled curriculum assistant with real-time SSE UI updates.",
    model_alias=None,
    planner=BuiltInPlanner(
        thinking_config=genai_types.ThinkingConfig(include_thoughts=True)
    ),
    instruction=AGUI_CURRICULUM_INSTRUCTION,
    tools=[
        search_curriculum_hybrid,
        compare_curricula_cross_nation,
        request_translation_approval,
    ],
    output_key="curriculum_response",
)

wire = wire_agent(get_wiring("agui_curriculum_agent"))


def create_agui_app() -> FastAPI:
    """Create FastAPI app with live Lakehouse-grounded AG-UI 1.0 SSE endpoint."""
    app = FastAPI(title="Cianfhoghlaim Curriculum AG-UI 1.0 Agent")

    @app.post("/agent")
    async def run_agent(request: Request) -> StreamingResponse:
        body = await request.json()
        messages = body.get("messages", [])
        run_id = body.get("run_id") or f"run-{uuid.uuid4().hex[:8]}"
        msg_id = f"msg-{uuid.uuid4().hex[:8]}"

        user_query = ""
        for msg in reversed(messages):
            if isinstance(msg, dict) and msg.get("role") == "user":
                user_query = str(msg.get("content") or "")
                break

        async def event_stream():
            yield f"data: {json.dumps({'type': AGUIEventType.RUN_STARTED, 'runId': run_id})}\n\n"
            try:
                snap = await search_curriculum_hybrid(query=user_query or "curriculum", limit=5)
                yield f"data: {json.dumps({'type': AGUIEventType.STATE_SNAPSHOT, 'snapshot': snap['state']})}\n\n"
                yield f"data: {json.dumps({'type': AGUIEventType.TEXT_MESSAGE_START, 'messageId': msg_id, 'role': 'assistant'})}\n\n"
                hits = snap["state"]["results"]
                summary = (
                    f"Retrieved {len(hits)} curriculum outcomes for '{user_query}'."
                    if hits
                    else f"No local outcomes matched '{user_query}'."
                )
                yield f"data: {json.dumps({'type': AGUIEventType.TEXT_MESSAGE_CONTENT, 'messageId': msg_id, 'delta': summary})}\n\n"
                yield f"data: {json.dumps({'type': AGUIEventType.TEXT_MESSAGE_END, 'messageId': msg_id})}\n\n"
                yield f"data: {json.dumps({'type': AGUIEventType.RUN_FINISHED, 'runId': run_id})}\n\n"
            except Exception as exc:
                yield f"data: {json.dumps({'type': AGUIEventType.RUN_ERROR, 'message': str(exc)})}\n\n"

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
        )

    return app


__all__ = [
    "AGUIEventType",
    "ComparisonTableRow",
    "CurriculumSearchResult",
    "CurriculumUIState",
    "TranslationRequest",
    "agui_curriculum_agent",
    "compare_curricula_cross_nation",
    "create_agui_app",
    "request_translation_approval",
    "search_curriculum_hybrid",
    "wire",
]
