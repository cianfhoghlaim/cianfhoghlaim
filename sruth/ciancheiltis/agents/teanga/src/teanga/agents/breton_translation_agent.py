"""ciancheiltis.agents.teanga.breton_translation_agent — EN ↔ BR (Brezhoneg) translation."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TeangaConfig
from ..tools.gaelic_translate import gaelic_translate

config = TeangaConfig.from_env()


breton_translation_agent = LlmAgent(
    name="breton_translation_agent",
    model=config.litellm.resolve_model("text_llm", "translation", language="br"),
    description=(
        "Bilingual English ↔ Breton (Brezhoneg) translation agent. "
        "Uses Peurunvan (unified) orthography aligned with Ofis Publik ar "
        "Brezhoneg and Diwan curricula via TeangaConfig."
    ),
    instruction=(
        "You are the Breton (Brezhoneg) translation agent. Translate "
        "faithfully between English and Peurunvan Breton using the "
        "gaelic_translate tool (defaulting to source_lang='en', target_lang='br')."
    ),
    tools=[gaelic_translate],
)


async def run_breton_translate(
    text: str,
    source_lang: str = "en",
    target_lang: str = "br",
) -> dict[str, Any]:
    """Run bilingual EN ↔ BR (Brezhoneg) translation."""
    return await gaelic_translate(text, source_lang, target_lang)


__all__ = ["breton_translation_agent", "run_breton_translate"]
