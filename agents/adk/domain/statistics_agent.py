"""Statistics Agent (`agents.adk.domain.statistics_agent`)."""
from __future__ import annotations

import datetime
from typing import Any

from google.adk.planners import BuiltInPlanner
from google.genai import types as genai_types
from pydantic import BaseModel

from agents.tools.statistics import (
    compare_nations,
    get_trend,
    list_available_metrics,
    query_statistics,
)
from agents.wiring import get_wiring, wire_agent

from ..litellm_agent import make_litellm_agent


class StatisticsAnalysis(BaseModel):
    metric: str
    nations_analyzed: list[str]
    key_findings: list[str]
    trends: list[dict]
    recommendations: list[str]


class BenchmarkReport(BaseModel):
    metric: str
    year: str
    rankings: list[dict]
    uk_average: float | None
    analysis: str


class StatisticsAgent:
    """Orchestrator-compatible wrapper for `RootAgent`."""

    async def process(self, context: Any) -> Any:
        from ..orchestrators.root_agent import AgentDomain, AgentResponse

        metrics = await list_available_metrics(nation=context.nation)
        return AgentResponse(
            content=(
                f"Statistics agent ready ({len(metrics)} DuckLake metrics cataloged) "
                f"for query: {context.query}"
            ),
            domain=AgentDomain.STATISTICS,
        )


statistics_agent = make_litellm_agent(
    name="statistics_agent",
    description="Analyzes education statistics and cross-nation benchmarks across the British Isles.",
    model_alias=None,
    planner=BuiltInPlanner(
        thinking_config=genai_types.ThinkingConfig(include_thoughts=True)
    ),
    instruction=(
        "You are an education statistics analyst for England, Scotland, Wales, Northern Ireland, "
        f"and Ireland. Note attainment comparability caveats. Current date: {datetime.datetime.now().strftime('%Y-%m-%d')}."
    ),
    tools=[query_statistics, compare_nations, get_trend, list_available_metrics],
    output_key="statistics_analysis",
)

trend_analyst = make_litellm_agent(
    name="trend_analyst",
    description="Analyzes education statistics trends over time.",
    model_alias=None,
    instruction="Analyze year-over-year education trends and policy inflection points.",
    tools=[get_trend, query_statistics],
    output_key="trend_analysis",
)

benchmarking_analyst = make_litellm_agent(
    name="benchmarking_analyst",
    description="Benchmarks comparable education metrics across British Isles nations.",
    model_alias=None,
    instruction="Benchmark comparable metrics (attendance, workforce, funding) across British Isles nations.",
    tools=[compare_nations, query_statistics],
    output_key="benchmark_report",
)

data_gap_identifier = make_litellm_agent(
    name="data_gap_identifier",
    description="Identifies gaps and comparability limits in British Isles education data.",
    model_alias=None,
    instruction="Identify cross-nation data gaps and suggest valid proxy metrics.",
    tools=[list_available_metrics],
    output_key="data_gap_report",
)

wire = wire_agent(get_wiring("statistics_agent"))

__all__ = [
    "BenchmarkReport",
    "StatisticsAgent",
    "StatisticsAnalysis",
    "benchmarking_analyst",
    "data_gap_identifier",
    "statistics_agent",
    "trend_analyst",
    "wire",
]
