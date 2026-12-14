"""Canonical FastAPI AG-UI Registry & SSE Bridge (`/api/agui/*`).

Exposes the Python `AGENT_REGISTRY` (12+ specialist agents), live memory layer
health, and an AG-UI protocol SSE streaming endpoint (`POST /api/agui/run`) that
grounds responses in live `search_curriculum()` LanceDB/DuckLake results.

Consumed by:
- Domain 7 Hono API (`web/hono-api/src/routes/agui/index.ts`) via `PYTHON_AGENTS_API_URL`
- CopilotKit / AG-UI clients connecting directly to `:8010`
"""
from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import AsyncGenerator
from typing import Any

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agui", tags=["agui"])


class AGUIRunRequest(BaseModel):
    """Canonical AG-UI run request payload."""

    thread_id: str | None = Field(default=None, alias="threadId")
    run_id: str | None = Field(default=None, alias="runId")
    agent_id: str = Field(default="curriculum_agent", alias="agentId")
    messages: list[dict[str, Any]] = Field(default_factory=list)
    state: dict[str, Any] = Field(default_factory=dict)

    model_config = {"populate_by_name": True}


def _sse(event_type: str, payload: dict[str, Any]) -> str:
    data = {"type": event_type, "timestamp": int(time.time() * 1000), **payload}
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/agents")
async def list_registered_agents() -> dict[str, Any]:
    """List all registered Python specialist agents and active memory layer."""
    from agents.agent_registry import AGENT_REGISTRY
    from agents.memory_layer import get_default_memory_layer

    memory = get_default_memory_layer()
    agents_list = [
        {
            "id": name,
            "framework": getattr(spec, "framework", "adk"),
            "description": getattr(spec, "description", ""),
            "domain": getattr(spec, "domain", "cianfhoghlaim"),
        }
        for name, spec in AGENT_REGISTRY.items()
    ]
    return {
        "count": len(agents_list),
        "memory_layer": memory.kind,
        "agents": agents_list,
    }


@router.post("/run")
async def run_agui_agent(request: AGUIRunRequest) -> StreamingResponse:
    """Stream canonical AG-UI SSE events backed by AGENT_REGISTRY + live LanceDB/DuckLake."""
    thread_id = request.thread_id or f"thread-{uuid.uuid4().hex[:8]}"
    run_id = request.run_id or f"run-{uuid.uuid4().hex[:8]}"
    message_id = f"msg-{uuid.uuid4().hex[:8]}"
    tool_call_id = f"tc-{uuid.uuid4().hex[:8]}"

    user_query = ""
    for msg in reversed(request.messages):
        if msg.get("role") == "user":
            content = msg.get("content", "")
            user_query = content if isinstance(content, str) else str(content)
            break

    async def _stream() -> AsyncGenerator[str, None]:
        from agents.agent_registry import AGENT_REGISTRY
        from agents.tools.curriculum_search import search_curriculum

        yield _sse("RUN_STARTED", {"threadId": thread_id, "runId": run_id, "agentId": request.agent_id})

        if user_query:
            yield _sse(
                "TOOL_CALL_START",
                {
                    "toolCallId": tool_call_id,
                    "toolCallName": "search_curriculum",
                    "parentMessageId": message_id,
                },
            )
            hits = await search_curriculum(query=user_query, limit=3)
            serialized_hits = [h.model_dump() for h in hits]
            yield _sse(
                "TOOL_CALL_RESULT",
                {
                    "toolCallId": tool_call_id,
                    "result": serialized_hits,
                },
            )
            yield _sse("TOOL_CALL_END", {"toolCallId": tool_call_id})
        else:
            serialized_hits = []

        yield _sse(
            "TEXT_MESSAGE_START",
            {"messageId": message_id, "role": "assistant"},
        )
        registered = request.agent_id in AGENT_REGISTRY
        if serialized_hits:
            lines = [
                f"Grounded via `{request.agent_id}` ({'registered' if registered else 'fallback'}) from live Cianfhoghlaim lakehouse:"
            ]
            for idx, h in enumerate(serialized_hits, start=1):
                snippet = str(h.get("text", "")).replace("\n", " ")[:180]
                lines.append(
                    f"{idx}. [{h.get('nation')}] {h.get('subject')} (score={h.get('score')}): {snippet}"
                )
            reply_text = "\n".join(lines)
        else:
            reply_text = (
                f"Agent `{request.agent_id}` ready ({len(AGENT_REGISTRY)} agents registered in AGENT_REGISTRY). "
                "Send a curriculum query to search live DuckLake + LanceDB."
            )

        yield _sse(
            "TEXT_MESSAGE_CONTENT",
            {"messageId": message_id, "delta": reply_text},
        )
        yield _sse("TEXT_MESSAGE_END", {"messageId": message_id})
        yield _sse("RUN_FINISHED", {"threadId": thread_id, "runId": run_id})

    return StreamingResponse(
        _stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-AG-UI-Bridge": "cianfhoghlaim-python-fastapi",
        },
    )
