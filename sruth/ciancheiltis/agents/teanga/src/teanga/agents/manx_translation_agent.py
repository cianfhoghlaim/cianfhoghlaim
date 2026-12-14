"""ciancheiltis.agents.teanga.manx_translation_agent — EN ↔ GV (Gaelg) translation."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TeangaConfig
from ..tools.gaelic_translate import gaelic_translate

config = TeangaConfig.from_env()


manx_translation_agent = LlmAgent(
    name="manx_translation_agent",
    model=config.litellm.resolve_model("text_llm", "translation", language="gv"),
    description=(
        "Bilingual English ↔ Manx Gaelic (Gaelg) translation agent. "
        "Uses Coonceil ny Gaelgey / Culture Vannin standard Manx orthography "
        "via TeangaConfig."
    ),
    instruction=(
        "You are the Manx Gaelic (Gaelg) translation agent. Translate "
        "faithfully between English and Manx Gaelic using the gaelic_translate "
        "tool (defaulting to source_lang='en', target_lang='gv')."
    ),
    tools=[gaelic_translate],
)


async def run_manx_translate(
    text: str,
    source_lang: str = "en",
    target_lang: str = "gv",
) -> dict[str, Any]:
    """Run bilingual EN ↔ GV (Gaelg) translation."""
    return await gaelic_translate(text, source_lang, target_lang)


__all__ = ["manx_translation_agent", "run_manx_translate"]
