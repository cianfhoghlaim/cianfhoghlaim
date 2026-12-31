"""Croílár ADK Runtime — stream-driven Google ADK 2.16+ runtime (`agents.api.adk_runtime.main`).

Stream-driven native Google ADK 2.16+ runtime with
`SequentialAgent` (`web_researcher` -> `analyst` -> `integrator`), wrapped in
`google.adk.apps.App` (`ContextCacheConfig`, `EventsCompactionConfig`,
`ResumabilityConfig`, `ToolCallIntegrityPlugin`, `ReflectAndRetryToolPlugin`,
`AutoTracingPlugin`), backed by `DatabaseSessionService` (SQLite) and optional
A2A (`/.well-known/agent.json`) exposure.

Usage:
    uv run python -m agents.api.adk_runtime.main --stream research
    uv run uvicorn agents.api.adk_runtime.main:app --host 0.0.0.0 --port 7774
"""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.planners import BuiltInPlanner
from google.genai import types as genai_types
from pydantic import BaseModel, Field

from agents.adk.google_ecosystem import (
    build_celtic_adk_app,
    build_celtic_adk_runner,
    build_session_service,
    get_google_grounding_tools,
    resolve_adk_model,
)
from agents.meaisinfhoghlaim.oss_browser_mcp import OssBrowserMCPClient


@dataclass
class Stream:
    id: str = "music"
    name: str = "Music"
    agent_port: int = 7774
    description: str = "Default fallback stream"
    owner_display_name: str = "Cianfhoghlaim"


_STREAMS: dict[str, Stream] = {
    "music": Stream(id="music", name="Music", agent_port=7774),
    "teaching": Stream(id="teaching", name="Teaching", agent_port=7775),
    "cv": Stream(id="cv", name="CV", agent_port=7776),
    "research": Stream(id="research", name="Research", agent_port=7777),
}


def get_stream(stream_id: str) -> Stream:
    if stream_id not in _STREAMS:
        raise KeyError(stream_id)
    return _STREAMS[stream_id]


def list_streams() -> list[Stream]:
    return list(_STREAMS.values())


def scrape_url_oss(url: str) -> str:
    """Scrape a web page to clean markdown via self-hosted Crawl4AI 0.9.6 (`OssBrowserMCPClient`)."""
    resp = OssBrowserMCPClient().scrape(url)
    return resp.markdown[:8000]


class ResearchSource(BaseModel):
    """A source from research."""

    title: str
    url: str
    snippet: str
    relevance_score: float = 1.0


class ResearchReport(BaseModel):
    """A research report."""

    topic: str
    summary: str
    key_findings: list[str] = Field(default_factory=list)
    sources: list[ResearchSource] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    confidence: float = 0.8


class ResearchResponse(BaseModel):
    """Response from the Google ADK research pipeline."""

    query: str
    report: ResearchReport
    cross_flow_data: dict[str, Any] = Field(default_factory=dict)


_DEFAULT_STREAM_ID = os.getenv("CROILAR_STREAM_ID", "music")
stream: Stream = get_stream(_DEFAULT_STREAM_ID) if _DEFAULT_STREAM_ID in _STREAMS else _STREAMS["music"]

STORAGE_DIR = Path(os.getenv("ADK_STORAGE_DIR", "./storage/sessions"))
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
_DEFAULT_DB_URL = os.getenv(
    "ADK_SESSION_DB_URL",
    f"sqlite:///{(STORAGE_DIR / f'adk_research_{stream.id}.db').as_posix()}",
)

web_researcher = LlmAgent(
    name="web_researcher",
    model=resolve_adk_model("default"),
    description="Performs comprehensive web research using Crawl4AI and Google Grounding.",
    instruction=(
        "Search for authoritative and recent sources, cross-reference multiple "
        "citations with URLs, and note source credibility and recency."
    ),
    tools=[
        scrape_url_oss,
        *get_google_grounding_tools(search=True, url_ctx=True, maps=False),
    ],
    output_key="research_findings",
)

analyst = LlmAgent(
    name="research_analyst",
    model=resolve_adk_model("strong"),
    description="Synthesizes research findings into coherent evidence-based reports.",
    instruction=(
        "Synthesize `{research_findings}`, identify patterns and contradictions, "
        "quantify confidence, and produce actionable follow-up questions."
    ),
    planner=BuiltInPlanner(
        thinking_config=genai_types.ThinkingConfig(include_thoughts=True)
    ),
    output_key="research_analysis",
)

integrator = LlmAgent(
    name="cross_stream_integrator",
    model=resolve_adk_model("default"),
    description="Integrates findings across Cianfhoghlaim, Crypteolas, and Browser ADK agents.",
    instruction=(
        "Combine `{research_analysis}` with domain notes across education "
        "(cianfhoghlaim/curriculum), crypto (crypteolas), and browser automation."
    ),
    output_key="final_report",
)

research_team = SequentialAgent(
    name=f"croilar_{stream.id}_research_pipeline",
    description=(
        f"Google ADK 2.16+ research pipeline for the {stream.id!r} stream "
        f"(owner={stream.owner_display_name})."
    ),
    sub_agents=[web_researcher, analyst, integrator],
)

_SVC_ID = f"croilar-{stream.id}-adk-runtime"
adk_app = build_celtic_adk_app(
    name=_SVC_ID.replace("-", "_"),
    root_agent=research_team,
)
runner = build_celtic_adk_runner(
    adk_app,
    session_service=build_session_service(_DEFAULT_DB_URL),
)

app = FastAPI(
    title=f"Croilar {stream.owner_display_name} ({stream.id}) Google ADK Runtime",
    version="2.0.0",
)


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "healthy",
        "runtime": "google-adk",
        "service": _SVC_ID,
        "stream_id": stream.id,
        "owner": stream.owner_display_name,
        "version": "2.0.0",
    }


@app.get("/ready")
async def ready() -> dict[str, Any]:
    return {
        "status": "ready",
        "runtime": "google-adk",
        "stream_id": stream.id,
        "agents": ["web_researcher", "research_analyst", "cross_stream_integrator"],
        "pipeline": research_team.name,
    }


@app.post("/research")
async def deep_research(request: dict[str, Any]) -> dict[str, Any]:
    """Execute the Google ADK `SequentialAgent` research pipeline."""
    query = request.get("query")
    if not query:
        raise HTTPException(400, "query required")

    session_id = str(request.get("session_id") or f"sess_{stream.id}")
    user_id = str(request.get("user_id") or "operator")
    content = genai_types.Content(
        role="user",
        parts=[genai_types.Part.from_text(text=str(query))],
    )
    events: list[str] = []
    async for ev in runner.run_async(
        user_id=user_id,
        session_id=session_id,
        new_message=content,
    ):
        ev_content = getattr(ev, "content", None)
        if ev_content and getattr(ev_content, "parts", None):
            for part in ev_content.parts:
                text = getattr(part, "text", None)
                if text:
                    events.append(text)
    return {
        "query": query,
        "stream_id": stream.id,
        "runtime": "google-adk",
        "session_id": session_id,
        "output": "\n".join(events),
    }


def main() -> None:
    import uvicorn

    parser = argparse.ArgumentParser(description="Croilar Google ADK Runtime (stream-driven)")
    parser.add_argument(
        "--stream",
        default=_DEFAULT_STREAM_ID,
        choices=[s.id for s in list_streams()],
        help="Stream id to serve.",
    )
    parser.add_argument(
        "--host",
        default=os.getenv("CROILAR_ADK_RUNTIME_HOST", "0.0.0.0"),
        help="Bind host.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Bind port (default: Stream.agent_port).",
    )
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload.")
    args = parser.parse_args()

    target = get_stream(args.stream)
    uvicorn.run(
        "agents.api.adk_runtime.main:app",
        host=args.host,
        port=args.port or target.agent_port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()
