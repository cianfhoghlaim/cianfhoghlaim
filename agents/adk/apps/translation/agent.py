"""ADK Web entrypoint (`root_agent`) for the Celtic translation agent."""
from __future__ import annotations

from agents.adk.domain.translation_agent import (
    get_language_info,
    get_supported_pairs,
    translate_text,
)
from agents.adk.litellm_agent import make_litellm_agent

root_agent = make_litellm_agent(
    name="celtic_translation_agent",
    description=(
        "Celtic language translation specialist across Irish (Gaeilge), "
        "Scottish Gaelic, Welsh, Breton, Cornish, Manx, and English."
    ),
    model_alias="default",
    temperature=0.2,
    instruction=(
        "You are the Cianfhoghlaim Celtic Translation Agent. Translate accurately "
        "between English and the 6 Celtic languages, preserving NCCA curriculum "
        "terminology and noting dialectal nuances when relevant."
    ),
    tools=[translate_text, get_supported_pairs, get_language_info],
)

__all__ = ["root_agent"]
