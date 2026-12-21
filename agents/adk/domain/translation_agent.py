"""Celtic Translation Agent (`agents.adk.domain.translation_agent`).

Wired end-to-end to `agents.services.translation.CelticTranslator` (`MODEL_REGISTRY`)
and `agents.tools.translation.lookup_tearma` (DuckLake `tearma_terminology` + Crawl4AI).
Exports both `TranslationAgent` (orchestrator class) and `translation_agent` (ADK `LlmAgent`).
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from agents.services.translation import CelticTranslator
from agents.tools.translation import lookup_tearma
from agents.wiring import get_wiring, wire_agent

from ..config import TRANSLATION_PAIRS, config, get_language_name, get_translation_models
from ..litellm_agent import make_litellm_agent


class TranslationRequest(BaseModel):
    """A translation request between Celtic languages."""

    source_text: str = Field(description="Text to translate")
    source_language: str = Field(description="Source language code (ga, gd, cy, etc.)")
    target_language: str = Field(description="Target language code")
    domain: str | None = Field(default=None, description="Domain hint")
    preserve_formatting: bool = Field(default=True, description="Preserve formatting")


class TranslationResult(BaseModel):
    """Result of a Celtic language translation."""

    translated_text: str = Field(description="Translated text")
    source_language: str = Field(description="Source language code")
    target_language: str = Field(description="Target language code")
    model_used: str = Field(description="Translation model used")
    confidence: float = Field(description="Confidence score (0-1)")
    terminology_notes: list[str] | None = Field(default=None, description="Terminology notes")


class TerminologyLookup(BaseModel):
    """Terminology lookup result from Téarma.ie / DuckLake."""

    term_ga: str = Field(description="Irish term")
    term_en: str = Field(description="English term")
    domain: str | None = Field(default=None, description="Domain/field")
    definition: str | None = Field(default=None, description="Definition if available")


async def translate_text(
    text: str,
    source_lang: str,
    target_lang: str,
    domain: str | None = None,
) -> TranslationResult:
    """Translate text between Celtic languages using `CelticTranslator` + Téarma glossary."""
    translator = CelticTranslator()
    res = translator.translate_offline_glossary(text, source_lang, target_lang)
    notes: list[str] = []
    if target_lang == "ga" or source_lang == "ga":
        hits = await lookup_tearma(text, domain=domain)
        for h in hits[:3]:
            if h.term_ga and h.term_en:
                notes.append(f"{h.term_en} -> {h.term_ga} ({h.domain})")
    return TranslationResult(
        translated_text=res.translated_text,
        source_language=source_lang,
        target_language=target_lang,
        model_used=res.model_used,
        confidence=res.confidence,
        terminology_notes=notes or None,
    )


def get_supported_pairs() -> list[tuple[str, str]]:
    return list(TRANSLATION_PAIRS.keys())


def validate_language_pair(source: str, target: str) -> bool:
    return (source, target) in TRANSLATION_PAIRS


def get_language_info(code: str) -> dict[str, Any]:
    return {
        "code": code,
        "name": get_language_name(code),
        "is_supported": code in config.supported_languages,
        "models": get_translation_models("en", code) if code != "en" else ["passthrough"],
    }


class TranslationAgent:
    """Orchestrator-compatible wrapper for `RootAgent`."""

    async def process(self, context: Any) -> Any:
        from ..orchestrators.root_agent import AgentDomain, AgentResponse

        target = "en" if getattr(context, "language", "en") == "ga" else "ga"
        res = await translate_text(context.query, source_lang=context.language, target_lang=target)
        return AgentResponse(
            content=res.translated_text,
            domain=AgentDomain.TRANSLATION,
            metadata={"model_used": res.model_used, "confidence": res.confidence},
        )


translation_agent = make_litellm_agent(
    name="translation_agent",
    description="Celtic language translation specialist (Irish, Scottish Gaelic, Welsh, Breton, Cornish, Manx).",
    model_alias=None,
    temperature=0.2,
    instruction=(
        "You are the Cianfhoghlaim Celtic Translation Agent. Translate accurately "
        "between English and the 6 Celtic languages using An Caighdeán Oifigiúil "
        "and official Téarma.ie / DuckLake terminology."
    ),
    tools=[translate_text, get_supported_pairs, get_language_info],
    output_key="translation_result",
)

wire = wire_agent(get_wiring("translation_agent"))

__all__ = [
    "TerminologyLookup",
    "TranslationAgent",
    "TranslationRequest",
    "TranslationResult",
    "get_language_info",
    "get_supported_pairs",
    "translate_text",
    "translation_agent",
    "validate_language_pair",
    "wire",
]
