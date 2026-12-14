"""ciancheiltis.agents.teanga.gaelic_lexicographer_agent — Multi-Celtic lexicon lookup agent."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TeangaConfig
from ..tools.lexicographer import lexicographer_lookup

config = TeangaConfig.from_env()


gaelic_lexicographer_agent = LlmAgent(
    name="gaelic_lexicographer_agent",
    model=config.litellm.resolve_model("text_llm", "lexicon"),
    description=(
        "Gaelic & Celtic lexicographer agent. Looks up lemmas, initial "
        "mutations, definitions, and translations across Foclóir, Gaois, "
        "Téarma, Dwelly, GPC, Gerlyver Meur, Cregeen, and Favereau."
    ),
    instruction=(
        "You are the Gaelic & Celtic lexicographer agent. When the user "
        "provides a word in Irish, Welsh, Scottish Gaelic, Breton, Cornish, "
        "or Manx, look it up in the canonical lexicon using the "
        "lexicographer_lookup tool and return lemma, definition, POS, "
        "morphology, citations, and cross-language cognates."
    ),
    tools=[lexicographer_lookup],
)


async def run_lex_lookup(word: str, lang: str = "ga") -> dict[str, Any]:
    """Look up a word in the Celtic lexicon."""
    return await lexicographer_lookup(word, lang)


__all__ = ["gaelic_lexicographer_agent", "run_lex_lookup"]
