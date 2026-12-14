"""ciancheiltis.agents.teanga.cornish_translation_agent — EN ↔ KW (Kernewek) translation."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TeangaConfig
from ..tools.gaelic_translate import gaelic_translate

config = TeangaConfig.from_env()


cornish_translation_agent = LlmAgent(
    name="cornish_translation_agent",
    model=config.litellm.resolve_model("text_llm", "translation", language="kw"),
    description=(
        "Bilingual English ↔ Cornish (Kernewek) translation agent. "
        "Uses Standard Written Form (SWF / Furv Skrifys Savonek) orthography "
        "via TeangaConfig."
    ),
    instruction=(
        "You are the Cornish (Kernewek) translation agent. Translate "
        "faithfully between English and Standard Written Form (SWF) Cornish "
        "using the gaelic_translate tool (defaulting to source_lang='en', target_lang='kw')."
    ),
    tools=[gaelic_translate],
)


async def run_cornish_translate(
    text: str,
    source_lang: str = "en",
    target_lang: str = "kw",
) -> dict[str, Any]:
    """Run bilingual EN ↔ KW (Kernewek) translation."""
    return await gaelic_translate(text, source_lang, target_lang)


__all__ = ["cornish_translation_agent", "run_cornish_translate"]
