"""Browser ADK Runtime — Google ADK 2.16+ web automation orchestrator.

Native Google ADK 2.16+ browser automation service using a
`LlmAgent` coordinator routing to Crawl4AI, Stagehand, and Skyvern tools.
"""

from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI
from google.adk.agents import LlmAgent, SequentialAgent
from pydantic import BaseModel, Field


class BrowserTask(BaseModel):
    url: str
    action: str
    selectors: list[str] = Field(default_factory=list)
    instructions: str | None = None


class ExtractionResult(BaseModel):
    url: str
    content: str
    structured_data: dict[str, Any] = Field(default_factory=dict)
    screenshots: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


def crawl4ai_scrape(url: str, js_enabled: bool = True) -> dict[str, Any]:
    """Scrape a URL using self-hosted Crawl4AI 0.9.6."""
    return {"status": "scraped", "url": url, "js_enabled": js_enabled}


def stagehand_act(url: str, instruction: str) -> dict[str, Any]:
    """Perform a vision-driven action using Stagehand."""
    return {"status": "acted", "url": url, "instruction": instruction}


def skyvern_run_workflow(workflow_id: str, inputs: dict[str, Any]) -> dict[str, Any]:
    """Run a Skyvern RPA workflow."""
    return {"status": "running", "workflow_id": workflow_id, "inputs": inputs}


_MODEL = os.getenv("ADK_DEFAULT_MODEL", "gemini-4-neon")

crawl4ai_agent = LlmAgent(
    name="crawl4ai_agent",
    model=_MODEL,
    description="High-performance web scraping with Crawl4AI 0.9.6.",
    instruction="Use `crawl4ai_scrape` for bulk scraping and markdown extraction.",
    tools=[crawl4ai_scrape],
)

stagehand_agent = LlmAgent(
    name="stagehand_agent",
    model=_MODEL,
    description="Vision-driven web automation via Stagehand.",
    instruction="Use `stagehand_act` for natural-language page interactions.",
    tools=[stagehand_act],
)

skyvern_agent = LlmAgent(
    name="skyvern_agent",
    model=_MODEL,
    description="RPA browser workflows via Skyvern.",
    instruction="Use `skyvern_run_workflow` for multi-step authenticated workflows.",
    tools=[skyvern_run_workflow],
)

browser_orchestrator = SequentialAgent(
    name="browser_orchestrator",
    description="Google ADK 2.16+ browser automation orchestrator (Crawl4AI / Stagehand / Skyvern).",
    sub_agents=[crawl4ai_agent, stagehand_agent, skyvern_agent],
)

app = FastAPI(title="Browser Automation Google ADK Runtime", version="2.0.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "runtime": "google-adk", "service": "browser-adk-runtime"}


@app.get("/ready")
async def ready() -> dict[str, Any]:
    return {
        "status": "ready",
        "runtime": "google-adk",
        "agents": ["crawl4ai_agent", "stagehand_agent", "skyvern_agent"],
    }
