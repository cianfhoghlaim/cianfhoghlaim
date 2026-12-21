"""Celtic Tutor Agent for Tuath (`agents.adk.tuatha_mmo.celtic_tutor_agent`)."""
from __future__ import annotations

import datetime
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from ..litellm_agent import litellm_model
from ..tools.tuatha_curriculum_search import get_learning_outcomes, search_curriculum
from ..tools.tuatha_translation import get_vocabulary, translate_text
from ..tuatha_config import config


async def search_curriculum_tool(
    query: str,
    language: str | None = None,
    level: str | None = None,
) -> list[dict[str, Any]]:
    """Search curriculum content for teaching material."""
    try:
        results = await search_curriculum(query, language=language, level=level, limit=5)
        items = results.results if hasattr(results, "results") else []
        return [r.model_dump() if hasattr(r, "model_dump") else r for r in items]
    except Exception:
        return []


async def get_vocabulary_tool(
    word: str,
    source_language: str = "en",
    target_language: str = "ga",
) -> dict[str, Any]:
    """Get vocabulary entry with translations and examples."""
    try:
        res = await get_vocabulary(word, source_language, target_language)
        return res.model_dump() if hasattr(res, "model_dump") else dict(res)
    except Exception:
        return {"error": "Vocabulary lookup failed"}


async def translate_text_tool(
    text: str,
    source_language: str,
    target_language: str,
) -> dict[str, Any]:
    """Translate text between Celtic languages and English."""
    try:
        res = await translate_text(text, source_language, target_language)
        return res.model_dump() if hasattr(res, "model_dump") else dict(res)
    except Exception:
        return {"error": "Translation failed"}


async def get_learning_outcomes_tool(
    topic: str,
    nation: str | None = None,
    level: str | None = None,
) -> list[dict[str, Any]]:
    """Get curriculum learning outcomes for a topic."""
    try:
        return await get_learning_outcomes(topic, nation=nation, level=level)
    except Exception:
        return []


curriculum_tool = FunctionTool(func=search_curriculum_tool)
vocabulary_tool = FunctionTool(func=get_vocabulary_tool)
translate_tool = FunctionTool(func=translate_text_tool)
outcomes_tool = FunctionTool(func=get_learning_outcomes_tool)

celtic_tutor_agent = LlmAgent(
    name="celtic_tutor_agent",
    model=litellm_model(config.worker_model),
    description="Language learning tutor for Irish (Gaeilge), Scottish Gaelic (Gàidhlig), and Welsh (Cymraeg).",
    instruction=(
        "You are a Celtic Language Tutor teaching Irish (Gaeilge), Scottish Gaelic (Gàidhlig), "
        "and Welsh (Cymraeg). Always provide Celtic text alongside English translations, explain "
        "mutations (séimhiú, urú, lenition, soft/nasal/aspirate), VSO word order, and copula forms, "
        f"and connect lessons to curriculum learning outcomes. Current date: {datetime.datetime.now(tz=datetime.UTC).strftime('%Y-%m-%d')}. "
        "Go n-éirí an t-ádh leat!"
    ),
    tools=[curriculum_tool, vocabulary_tool, translate_tool, outcomes_tool],
    output_key="teaching_response",
)

__all__ = [
    "celtic_tutor_agent",
    "curriculum_tool",
    "get_learning_outcomes_tool",
    "get_vocabulary_tool",
    "outcomes_tool",
    "search_curriculum_tool",
    "translate_text_tool",
    "translate_tool",
    "vocabulary_tool",
]
