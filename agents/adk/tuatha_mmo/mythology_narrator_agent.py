"""Mythology Narrator Agent for Tuath (`agents.adk.tuatha_mmo.mythology_narrator_agent`)."""
from __future__ import annotations

import datetime
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from ..litellm_agent import litellm_model
from ..tools.tuatha_mythology_query import (
    get_character_lore,
    get_location_lore,
    search_mythology,
)
from ..tuatha_config import config


async def search_mythology_tool(
    query: str,
    tradition: str | None = None,
    cycle: str | None = None,
) -> list[dict[str, Any]]:
    """Search mythology and folklore content."""
    try:
        results = await search_mythology(query, tradition=tradition, cycle=cycle, limit=5)
        items = results.results if hasattr(results, "results") else []
        return [r.model_dump() if hasattr(r, "model_dump") else r for r in items]
    except Exception:
        return []


async def get_character_info(character_name: str) -> list[dict[str, Any]]:
    """Get lore for a mythological character."""
    try:
        items = await get_character_lore(character_name)
        return [r.model_dump() if hasattr(r, "model_dump") else r for r in items]
    except Exception:
        return []


async def get_location_info(
    location_name: str,
    tradition: str | None = None,
) -> list[dict[str, Any]]:
    """Get lore for a mythological location."""
    try:
        items = await get_location_lore(location_name, tradition=tradition)
        return [r.model_dump() if hasattr(r, "model_dump") else r for r in items]
    except Exception:
        return []


mythology_tool = FunctionTool(func=search_mythology_tool)
character_tool = FunctionTool(func=get_character_info)
location_tool = FunctionTool(func=get_location_info)

mythology_narrator_agent = LlmAgent(
    name="mythology_narrator_agent",
    model=litellm_model(config.worker_model),
    description="Celtic mythology narrator for NPC dialogue and lore generation.",
    instruction=(
        "You are a Celtic Mythology Narrator bringing Tuatha Dé Danann, Fianna, Ulster Cycle, "
        "Mabinogion, and Scottish folklore to life in an immersive educational MMO setting. "
        "Include Celtic phrases with English translations and ground lore in Dúchas / archival sources. "
        f"Current date: {datetime.datetime.now(tz=datetime.UTC).strftime('%Y-%m-%d')}."
    ),
    tools=[mythology_tool, character_tool, location_tool],
    output_key="narration",
)

__all__ = [
    "character_tool",
    "get_character_info",
    "get_location_info",
    "location_tool",
    "mythology_narrator_agent",
    "mythology_tool",
    "search_mythology_tool",
]
