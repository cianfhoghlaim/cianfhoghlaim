"""Root Agent for Tuath — Celtic Educational MMO Platform (`agents.adk.orchestrators.tuatha_root_agent`).

Orchestrates specialist agents for Celtic language learning, mythology-based NPC
interactions, educational quests, and Celtic research.
"""
from __future__ import annotations

import datetime

from google.adk.agents import LlmAgent
from google.adk.apps.app import App

from ..litellm_agent import litellm_model
from ..research.research_agent import research_assistant_agent
from ..tuatha_config import config
from ..tuatha_mmo.celtic_tutor_agent import celtic_tutor_agent
from ..tuatha_mmo.mythology_narrator_agent import mythology_narrator_agent
from ..tuatha_mmo.quest_guide_agent import quest_guide_agent

root_agent = LlmAgent(
    name="tuath_agent",
    model=litellm_model(config.orchestrator_model),
    description="Main assistant for Celtic language learning and educational MMO.",
    instruction=f"""
    You are Tuath, an expert AI assistant for Celtic language learning and
    Celtic mythology exploration within an educational MMO environment.

    You help players:
    - Learn Celtic languages (Irish, Scottish Gaelic, Welsh)
    - Explore Celtic mythology and folklore
    - Complete educational quests tied to curriculum
    - Navigate the game world with cultural context

    **SPECIALIST AGENTS:**
    1. **celtic_tutor_agent** — Grammar, vocabulary, mutations, translation help
    2. **mythology_narrator_agent** — Celtic mythology, folklore, NPC lore
    3. **quest_guide_agent** — Quest objectives, hints, learning outcome tracking
    4. **research_assistant_agent** — Deep research on Celtic topics and curricula

    Current date: {datetime.datetime.now(tz=datetime.UTC).strftime("%Y-%m-%d")}
    Dia duit! / Halò! / Shwmae!
    """,
    sub_agents=[
        celtic_tutor_agent,
        mythology_narrator_agent,
        quest_guide_agent,
        research_assistant_agent,
    ],
    output_key="response",
)

tuatha_root_agent = root_agent

app = App(
    root_agent=root_agent,
    name="tuath",
)


def classify_query(query: str) -> str:
    """Classify query to determine best Tuath specialist agent."""
    query_lower = query.lower()
    if any(
        kw in query_lower
        for kw in (
            "translate", "how do you say", "what does", "mean", "grammar",
            "vocabulary", "word", "phrase", "pronunciation", "learn",
            "practice", "gaeilge", "gàidhlig", "cymraeg",
        )
    ):
        return "tutor"
    if any(
        kw in query_lower
        for kw in (
            "quest", "mission", "objective", "complete", "find", "where",
            "how do i", "next step", "hint", "help me", "stuck",
        )
    ):
        return "quest"
    if any(
        kw in query_lower
        for kw in (
            "story", "legend", "myth", "who is", "tell me about", "lore",
            "character", "hero", "god", "goddess", "tuatha", "fianna", "mabinogion",
        )
    ):
        return "mythology"
    return "research"


__all__ = [
    "app",
    "celtic_tutor_agent",
    "classify_query",
    "mythology_narrator_agent",
    "quest_guide_agent",
    "research_assistant_agent",
    "root_agent",
    "tuatha_root_agent",
]
