"""Geospatial Agent (`agents.adk.domain.geospatial_agent`)."""
from __future__ import annotations

import datetime
from typing import Any

from google.adk.planners import BuiltInPlanner
from google.genai import types as genai_types
from pydantic import BaseModel

from agents.tools.geospatial import (
    find_nearby_schools,
    get_area_statistics,
    get_deprivation_correlation,
    query_by_area,
)
from agents.wiring import get_wiring, wire_agent

from ..google_ecosystem import get_google_grounding_tools
from ..litellm_agent import make_litellm_agent


class SpatialAnalysis(BaseModel):
    area_type: str
    areas_analyzed: int
    key_findings: list[str]
    hotspots: list[dict]
    deprivation_correlation: dict | None


class SchoolAccessAnalysis(BaseModel):
    location: dict[str, float]
    schools_found: int
    average_distance_km: float
    school_types: dict[str, int]
    accessibility_rating: str


class GeospatialAgent:
    """Orchestrator-compatible wrapper for `RootAgent`."""

    async def process(self, context: Any) -> Any:
        from ..orchestrators.root_agent import AgentDomain, AgentResponse

        agg = await get_area_statistics(nation=context.nation or "ireland")
        return AgentResponse(
            content=(
                f"Geospatial query '{context.query}' evaluated across "
                f"{agg.total_areas} areas and {agg.total_schools} schools."
            ),
            domain=AgentDomain.GEOSPATIAL,
        )


geospatial_agent = make_litellm_agent(
    name="geospatial_agent",
    description="Analyzes education data at LSOA / Data Zone / Small Area level across the British Isles.",
    model_alias=None,
    planner=BuiltInPlanner(
        thinking_config=genai_types.ThinkingConfig(include_thoughts=True)
    ),
    instruction=(
        "You are a geospatial education analyst for England, Scotland, Wales, Northern Ireland, "
        f"and Ireland (LSOA, Data Zone, Small Area, Gaeltacht). Current date: {datetime.datetime.now().strftime('%Y-%m-%d')}."
    ),
    tools=[
        query_by_area,
        get_area_statistics,
        find_nearby_schools,
        get_deprivation_correlation,
        *get_google_grounding_tools(search=False, url_ctx=False, maps=True),
    ],
    output_key="spatial_analysis",
)

deprivation_analyst = make_litellm_agent(
    name="deprivation_analyst",
    description="Analyzes links between deprivation indices (IMD, SIMD, WIMD, NIMDM, Pobal HP) and education.",
    model_alias=None,
    instruction="Analyze socioeconomic deprivation correlations with educational outcomes and state caveats.",
    tools=[get_deprivation_correlation, get_area_statistics],
    output_key="deprivation_analysis",
)

school_accessibility_analyst = make_litellm_agent(
    name="school_accessibility_analyst",
    description="Analyzes school accessibility, catchment radius, and Irish/Welsh/Gaelic-medium provision.",
    model_alias=None,
    instruction="Analyze school distances, provision diversity, and urban/rural accessibility.",
    tools=[find_nearby_schools, query_by_area],
    output_key="accessibility_analysis",
)

regional_comparison_analyst = make_litellm_agent(
    name="regional_comparison_analyst",
    description="Compares education metrics across regions and local authorities.",
    model_alias=None,
    instruction="Compare education metrics across local authorities and regions with demographic context.",
    tools=[get_area_statistics, query_by_area],
    output_key="regional_comparison",
)

wire = wire_agent(get_wiring("geospatial_agent"))

__all__ = [
    "GeospatialAgent",
    "SchoolAccessAnalysis",
    "SpatialAnalysis",
    "deprivation_analyst",
    "geospatial_agent",
    "regional_comparison_analyst",
    "school_accessibility_analyst",
    "wire",
]
