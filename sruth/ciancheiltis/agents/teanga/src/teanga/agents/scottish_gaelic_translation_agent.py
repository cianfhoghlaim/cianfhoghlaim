"""ciancheiltis.agents.teanga.scottish_gaelic_translation_agent — EN ↔ GD (Gàidhlig) translation."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TeangaConfig
from ..tools.gaelic_translate import gaelic_translate

config = TeangaConfig.from_env()


scottish_gaelic_translation_agent = LlmAgent(
    name="scottish_gaelic_translation_agent",
    model=config.litellm.resolve_model("text_llm", "translation", language="gd"),
    description=(
        "Bilingual English ↔ Scottish Gaelic (Gàidhlig) translation agent. "
        "Respects SQA / Stòrlann Gaelic Orthographic Conventions (GOC) and "
        "Hebridean varieties via TeangaConfig."
    ),
    instruction=(
        "You are the Scottish Gaelic (Gàidhlig) translation agent. Translate "
        "faithfully between English and Scottish Gaelic using the "
        "gaelic_translate tool (defaulting to source_lang='en', target_lang='gd'), "
        "adhering to Gaelic Orthographic Conventions (GOC)."
    ),
    tools=[gaelic_translate],
)


async def run_scottish_gaelic_translate(
    text: str,
    source_lang: str = "en",
    target_lang: str = "gd",
) -> dict[str, Any]:
    """Run bilingual EN ↔ GD (Gàidhlig) translation."""
    return await gaelic_translate(text, source_lang, target_lang)


__all__ = ["run_scottish_gaelic_translate", "scottish_gaelic_translation_agent"]
