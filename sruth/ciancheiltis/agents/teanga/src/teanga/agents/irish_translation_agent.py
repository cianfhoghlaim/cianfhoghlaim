"""ciancheiltis.agents.teanga.irish_translation_agent — EN ↔ GA (Gaeilge) translation."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TeangaConfig
from ..tools.gaelic_translate import gaelic_translate

config = TeangaConfig.from_env()


irish_translation_agent = LlmAgent(
    name="irish_translation_agent",
    model=config.litellm.resolve_model("text_llm", "translation", language="ga"),
    description=(
        "Bilingual English ↔ Irish (Gaeilge) translation agent. Routes via "
        "TeangaConfig to Unsloth Studio Gemma 4 and Google AI Ultra Gemini "
        "for faithful translation respecting An Caighdeán Oifigiúil and "
        "regional Irish dialects."
    ),
    instruction=(
        "You are the Irish (Gaeilge) translation agent. When the user "
        "provides text in English or Irish, translate it faithfully using "
        "the gaelic_translate tool (defaulting to source_lang='en', target_lang='ga')."
    ),
    tools=[gaelic_translate],
)


async def run_irish_translate(
    text: str,
    source_lang: str = "en",
    target_lang: str = "ga",
) -> dict[str, Any]:
    """Run bilingual EN ↔ GA translation."""
    return await gaelic_translate(text, source_lang, target_lang)


__all__ = ["irish_translation_agent", "run_irish_translate"]
