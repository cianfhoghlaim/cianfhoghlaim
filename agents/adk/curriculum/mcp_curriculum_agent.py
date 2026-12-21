"""MCP-Enabled Curriculum Research Agent (`agents.adk.curriculum.mcp_curriculum_agent`).

Replaces simulated placeholder tool calls with live Lakehouse & OSS-first Crawl4AI backends:
  - Semantic search -> `agents.tools.curriculum.search_curriculum` (LanceDB 768-d EmbeddingGemma 2 + DuckLake)
  - Web scraping/search -> `agents.meaisinfhoghlaim.oss_browser_mcp.OssBrowserMCPClient` (Crawl4AI `0.9.6` primary, `USE_FIRECRAWL_FALLBACK=1` optional)
  - Knowledge graph / memory -> `agents.core.memory.get_default_memory_layer()`
  - Vision analysis -> `agents.services.vision.analyze_artwork` (`MODEL_REGISTRY`)
  - Native ADK 2.16 `MCPToolset` integration (`mcp_curriculum_agent`)
"""
from __future__ import annotations

import datetime
import logging
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

from agents.core.memory import get_default_memory_layer
from agents.meaisinfhoghlaim.oss_browser_mcp import OssBrowserMCPClient
from agents.tools.curriculum import compare_curricula, search_curriculum
from agents.wiring import get_wiring, wire_agent
from cianfhoghlaim.model_registry import MODEL_REGISTRY

from ..litellm_agent import make_litellm_agent

logger = logging.getLogger(__name__)


class MCPTool(StrEnum):
    """Available MCP / Lakehouse tools for curriculum research."""

    CHUNKHOUND = "chunkhound"
    VISION = "vision-service"
    COGNEE = "cognee-mcp"
    CRAWL4AI = "crawl4ai-mcp"
    FIRECRAWL = "firecrawl-mcp"
    LANCEDB = "lancedb"


def _default_mcp_model() -> str:
    return MODEL_REGISTRY.resolve("text_llm", "default")


@dataclass
class MCPAgentConfig:
    """Configuration for MCP-enabled curriculum agent."""

    model_name: str = field(default_factory=_default_mcp_model)
    max_tokens: int = 8192
    temperature: float = 0.7
    enabled_tools: list[MCPTool] = field(
        default_factory=lambda: [
            MCPTool.CHUNKHOUND,
            MCPTool.CRAWL4AI,
            MCPTool.COGNEE,
        ]
    )
    max_search_results: int = 10
    max_iterations: int = 3
    default_nation: str = "ireland"
    supported_nations: list[str] = field(
        default_factory=lambda: [
            "ireland",
            "scotland",
            "wales",
            "england",
            "northern_ireland",
        ]
    )
    chunkhound_config: str = field(
        default_factory=lambda: os.getenv(
            "CHUNKHOUND_CONFIG",
            str(Path(__file__).resolve().parents[3] / ".chunkhound.json"),
        )
    )


class MCPToolWrapper:
    """Base wrapper tracking invocations across live Lakehouse / MCP tools."""

    def __init__(self, tool_name: str) -> None:
        self.tool_name = tool_name
        self.call_count = 0
        self.last_error: str | None = None


class ChunkhoundTool(MCPToolWrapper):
    """Live semantic search tool backed by LanceDB + DuckLake `search_curriculum`."""

    def __init__(self) -> None:
        super().__init__("chunkhound")

    async def search(
        self,
        query: str,
        collection: str = "curriculum",
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        self.call_count += 1
        hits = await search_curriculum(query=query, limit=limit)
        return [
            {
                "id": h.learning_outcome_code or f"{h.nation}_{idx}",
                "content": h.text,
                "score": h.score,
                "metadata": {
                    "collection": collection,
                    "nation": h.nation,
                    "subject": h.subject,
                    "language": h.language,
                },
            }
            for idx, h in enumerate(hits, start=1)
        ]


class Crawl4AITool(MCPToolWrapper):
    """OSS-first Crawl4AI `0.9.6` web scraping & corpus search tool (`USE_FIRECRAWL_FALLBACK=1` optional)."""

    def __init__(self) -> None:
        super().__init__("crawl4ai-mcp")
        self._client = OssBrowserMCPClient()

    async def scrape(self, url: str, formats: list[str] | None = None) -> dict[str, Any]:
        self.call_count += 1
        res = self._client.scrape(url, formats=formats or ["markdown"])
        return {
            "url": url,
            "markdown": res.markdown,
            "links": res.links,
            "metadata": res.metadata,
        }

    async def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        self.call_count += 1
        res = self._client.search(query, limit=limit)
        return [
            {"url": str(item.url), "title": item.title, "description": item.description}
            for item in res.web[:limit]
        ]


# Backward-compat class alias
FirecrawlTool = Crawl4AITool


class CogneeTool(MCPToolWrapper):
    """Knowledge-graph & polyglot memory tool backed by `get_default_memory_layer()`."""

    def __init__(self) -> None:
        super().__init__("cognee-mcp")

    async def add_knowledge(
        self,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.call_count += 1
        layer = get_default_memory_layer()
        ds = str((metadata or {}).get("dataset") or "cianfhoghlaim_curriculum")
        ok = await layer.add(content, dataset_name=ds)
        return {"ok": ok, "backend": layer.kind, "dataset": ds}

    async def query(self, question: str, context: str | None = None) -> dict[str, Any]:
        self.call_count += 1
        _ = context
        layer = get_default_memory_layer()
        hits = await layer.search(question, top_k=5)
        return {
            "answer": "\n".join(hits) if hits else "",
            "sources": hits,
            "backend": layer.kind,
            "confidence": 0.85 if hits else 0.0,
        }


class VisionTool(MCPToolWrapper):
    """Vision analysis tool routed through `agents.services.vision` (`MODEL_REGISTRY`)."""

    def __init__(self) -> None:
        super().__init__("vision-service")

    async def analyze_image(self, image_path: str, prompt: str) -> dict[str, Any]:
        self.call_count += 1
        _ = prompt
        from agents.services.vision import analyze_artwork

        res = await analyze_artwork(image_path, detailed=False)
        return res.to_dict()


@dataclass
class ResearchStep:
    name: str
    description: str
    tool: MCPTool
    status: str = "pending"
    result: Any = None
    error: str | None = None
    duration_ms: int = 0


@dataclass
class ResearchPlan:
    query: str
    nation: str
    steps: list[ResearchStep] = field(default_factory=list)
    created_at: str = field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC).isoformat()
    )

    def add_step(self, name: str, description: str, tool: MCPTool) -> ResearchStep:
        step = ResearchStep(name=name, description=description, tool=tool)
        self.steps.append(step)
        return step


class MCPCurriculumAgent:
    """Curriculum research agent orchestrating LanceDB, Crawl4AI, and MemoryLayer."""

    def __init__(self, cfg: MCPAgentConfig | None = None) -> None:
        self.config = cfg or MCPAgentConfig()
        crawl_tool = Crawl4AITool()
        self.tools: dict[MCPTool, Any] = {
            MCPTool.CHUNKHOUND: ChunkhoundTool(),
            MCPTool.CRAWL4AI: crawl_tool,
            MCPTool.FIRECRAWL: crawl_tool,
            MCPTool.COGNEE: CogneeTool(),
            MCPTool.VISION: VisionTool(),
        }
        self.current_plan: ResearchPlan | None = None
        self.research_history: list[ResearchPlan] = []

    def _create_plan(self, query: str, nation: str) -> ResearchPlan:
        plan = ResearchPlan(query=query, nation=nation)
        plan.add_step("semantic_search", f"Search curriculum documents for: {query}", MCPTool.CHUNKHOUND)
        if MCPTool.CRAWL4AI in self.config.enabled_tools or MCPTool.FIRECRAWL in self.config.enabled_tools:
            plan.add_step("web_search", f"Search corpus/web for {nation}: {query}", MCPTool.CRAWL4AI)
        if MCPTool.COGNEE in self.config.enabled_tools:
            plan.add_step("knowledge_query", f"Query memory layer: {query}", MCPTool.COGNEE)
        plan.add_step("synthesize", "Synthesize findings", MCPTool.CHUNKHOUND)
        return plan

    async def _execute_step(self, step: ResearchStep) -> Any:
        assert self.current_plan is not None
        step.status = "running"
        start = datetime.datetime.now(datetime.UTC)
        try:
            if step.name == "semantic_search":
                result = await self.tools[MCPTool.CHUNKHOUND].search(
                    query=f"{self.current_plan.nation} {self.current_plan.query}".strip(),
                    limit=self.config.max_search_results,
                )
            elif step.name == "web_search":
                result = await self.tools[MCPTool.CRAWL4AI].search(
                    query=f"{self.current_plan.nation} curriculum {self.current_plan.query}",
                    limit=5,
                )
            elif step.name == "knowledge_query":
                result = await self.tools[MCPTool.COGNEE].query(question=self.current_plan.query)
            elif step.name == "synthesize":
                prior = [s.result for s in self.current_plan.steps if s.result]
                result = self._synthesize_results(prior)
            else:
                result = {}
            step.result = result
            step.status = "completed"
            return result
        except Exception as exc:
            step.error = str(exc)
            step.status = "failed"
            return None
        finally:
            step.duration_ms = int(
                (datetime.datetime.now(datetime.UTC) - start).total_seconds() * 1000
            )

    @staticmethod
    def _synthesize_results(results: list[Any]) -> dict[str, Any]:
        content_parts: list[str] = []
        sources: list[dict[str, Any]] = []
        for res in results:
            if isinstance(res, list):
                for item in res:
                    if isinstance(item, dict):
                        if item.get("content"):
                            content_parts.append(str(item["content"]))
                        if item.get("url"):
                            sources.append(item)
            elif isinstance(res, dict):
                if res.get("answer"):
                    content_parts.append(str(res["answer"]))
                if res.get("markdown"):
                    content_parts.append(str(res["markdown"]))
        return {
            "summary": f"Found {len(content_parts)} grounded curriculum segments.",
            "content": "\n\n".join(content_parts[:5]),
            "sources": sources[:10],
            "confidence": 0.85 if content_parts else 0.3,
        }

    async def research(self, query: str, nation: str | None = None) -> dict[str, Any]:
        nat = nation or self.config.default_nation
        self.current_plan = self._create_plan(query, nat)
        for step in self.current_plan.steps:
            await self._execute_step(step)
        self.research_history.append(self.current_plan)
        synth = next((s for s in self.current_plan.steps if s.name == "synthesize"), None)
        return {
            "status": "success" if synth and synth.result else "partial",
            "query": query,
            "nation": nat,
            "result": synth.result if synth else {},
            "steps": [
                {"name": s.name, "status": s.status, "duration_ms": s.duration_ms}
                for s in self.current_plan.steps
            ],
        }

    async def compare_curricula(self, topic: str, nations: list[str]) -> dict[str, Any]:
        comp = await compare_curricula(topic=topic, nations=nations)
        return comp.model_dump()

    async def stream_research(
        self,
        query: str,
        nation: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        nat = nation or self.config.default_nation
        self.current_plan = self._create_plan(query, nat)
        yield {"event": "plan_created", "steps": [s.name for s in self.current_plan.steps]}
        for step in self.current_plan.steps:
            yield {"event": "step_started", "step": step.name}
            await self._execute_step(step)
            yield {
                "event": "step_completed",
                "step": step.name,
                "status": step.status,
                "duration_ms": step.duration_ms,
            }
            if step.result:
                yield {"event": "step_result", "step": step.name, "result": step.result}
        yield {"event": "research_complete", "query": query, "nation": nat}


try:
    from google.adk.tools.mcp_tool import MCPToolset, StreamableHTTPConnectionParams

    _HAS_MCP_TOOLSET = True
except ImportError:
    _HAS_MCP_TOOLSET = False
    MCPToolset = None  # type: ignore[assignment,misc]
    StreamableHTTPConnectionParams = None  # type: ignore[assignment,misc]


def build_mcp_toolsets(server_urls: list[str] | None = None) -> list[Any]:
    if not _HAS_MCP_TOOLSET or MCPToolset is None or StreamableHTTPConnectionParams is None:
        return []
    if server_urls is None:
        raw = os.getenv("MCP_CURRICULUM_SERVERS", "").strip()
        server_urls = [u.strip() for u in raw.split(",") if u.strip()]
    toolsets: list[Any] = []
    for url in server_urls:
        try:
            toolsets.append(
                MCPToolset(connection_params=StreamableHTTPConnectionParams(url=url))
            )
        except Exception as exc:
            logger.warning("mcp_curriculum_agent: skipping MCP server %s (%s)", url, exc)
    return toolsets


def create_mcp_curriculum_agent(cfg: MCPAgentConfig | None = None) -> MCPCurriculumAgent:
    return MCPCurriculumAgent(cfg)


async def research_curriculum(query: str, nation: str = "ireland") -> dict[str, Any]:
    return await create_mcp_curriculum_agent().research(query, nation)


def build_mcp_curriculum_adk_agent(server_urls: list[str] | None = None) -> Any:
    toolsets = build_mcp_toolsets(server_urls=server_urls)
    tools: list[Any] = [search_curriculum, compare_curricula, research_curriculum, *toolsets]
    return make_litellm_agent(
        name="mcp_curriculum_agent",
        description="MCP-bridged British Isles curriculum research agent (Crawl4AI + LanceDB + MemoryLayer).",
        model_alias=None,
        temperature=0.3,
        max_output_tokens=8192,
        instruction=(
            "You are the MCP Curriculum Research Agent for Cianfhoghlaim. "
            "Use attached Lakehouse, Crawl4AI, and MCP tools to research and compare "
            "Irish and British Isles curricula."
        ),
        tools=tools,
    )


mcp_curriculum_agent = build_mcp_curriculum_adk_agent()
wire = wire_agent(get_wiring("mcp_curriculum_agent"))

__all__ = [
    "ChunkhoundTool",
    "CogneeTool",
    "Crawl4AITool",
    "FirecrawlTool",
    "MCPAgentConfig",
    "MCPCurriculumAgent",
    "MCPTool",
    "MCPToolWrapper",
    "ResearchPlan",
    "ResearchStep",
    "VisionTool",
    "build_mcp_curriculum_adk_agent",
    "build_mcp_toolsets",
    "create_mcp_curriculum_agent",
    "mcp_curriculum_agent",
    "research_curriculum",
    "wire",
]
