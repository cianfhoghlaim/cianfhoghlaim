"""Quest Guide Agent for Tuath (`agents.adk.tuatha_mmo.quest_guide_agent`)."""
from __future__ import annotations

import datetime
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from ..litellm_agent import litellm_model
from ..tools.tuatha_curriculum_search import get_learning_outcomes, search_curriculum
from ..tools.tuatha_player_progress import get_player_progress, get_quest_hints
from ..tuatha_config import config


async def get_quest_hints_tool(
    quest_id: str,
    player_id: str | None = None,
) -> dict[str, Any]:
    """Get graduated hints for a quest."""
    try:
        res = await get_quest_hints(quest_id, player_id=player_id)
        return res.model_dump() if hasattr(res, "model_dump") else dict(res)
    except Exception:
        return {"error": "Could not get hints"}


async def get_player_progress_tool(
    player_id: str,
    quest_id: str | None = None,
) -> dict[str, Any]:
    """Get player's learning progress."""
    try:
        res = await get_player_progress(player_id, quest_id=quest_id)
        return res.model_dump() if hasattr(res, "model_dump") else dict(res)
    except Exception:
        return {"error": "Could not get progress"}


async def search_related_curriculum(
    topic: str,
    level: str | None = None,
) -> list[dict[str, Any]]:
    """Find curriculum content related to quest topic."""
    try:
        results = await search_curriculum(topic, level=level, limit=5)
        items = results.results if hasattr(results, "results") else []
        return [r.model_dump() if hasattr(r, "model_dump") else r for r in items]
    except Exception:
        return []


async def get_learning_outcomes_for_quest(
    topic: str,
    nation: str | None = None,
) -> list[dict[str, Any]]:
    """Get learning outcomes connected to quest."""
    try:
        return await get_learning_outcomes(topic, nation=nation)
    except Exception:
        return []


hints_tool = FunctionTool(func=get_quest_hints_tool)
progress_tool = FunctionTool(func=get_player_progress_tool)
curriculum_tool = FunctionTool(func=search_related_curriculum)
outcomes_tool = FunctionTool(func=get_learning_outcomes_for_quest)

quest_guide_agent = LlmAgent(
    name="quest_guide_agent",
    model=litellm_model(config.worker_model),
    description="Quest guidance with learning outcome tracking for educational quests.",
    instruction=(
        "You are a Quest Guide for the Tuath educational MMO. Provide graduated 4-level hints "
        "(subtle -> explicit) without spoiling answers, check player progress, and connect every "
        f"quest to NCCA / British Isles learning outcomes. Current date: {datetime.datetime.now(tz=datetime.UTC).strftime('%Y-%m-%d')}."
    ),
    tools=[hints_tool, progress_tool, curriculum_tool, outcomes_tool],
    output_key="guidance",
)

__all__ = [
    "curriculum_tool",
    "get_learning_outcomes_for_quest",
    "get_player_progress_tool",
    "get_quest_hints_tool",
    "hints_tool",
    "outcomes_tool",
    "progress_tool",
    "quest_guide_agent",
    "search_related_curriculum",
]
