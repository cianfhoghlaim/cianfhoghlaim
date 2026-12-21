"""Celtic Translation Pipeline (`agents.services.translation`).

Resolves translation models through `cianfhoghlaim.model_registry.MODEL_REGISTRY`
with graceful offline lexicon/LiteLLM fallback when HuggingFace weights are not
cached locally.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class CelticLanguage(StrEnum):
    """Celtic languages supported for translation."""

    ENGLISH = "en"
    IRISH = "ga"
    SCOTTISH_GAELIC = "gd"
    WELSH = "cy"
    MANX = "gv"
    CORNISH = "kw"
    BRETON = "br"

    @classmethod
    def celtic_only(cls) -> list[CelticLanguage]:
        return [
            cls.IRISH,
            cls.SCOTTISH_GAELIC,
            cls.WELSH,
            cls.MANX,
            cls.CORNISH,
            cls.BRETON,
        ]


NLLB_CODES = {
    "en": "eng_Latn",
    "ga": "gle_Latn",
    "gd": "gla_Latn",
    "cy": "cym_Latn",
    "br": "bre_Latn",
}

OPUS_MT_MODELS = {
    ("en", "ga"): "Helsinki-NLP/opus-mt-en-ga",
    ("ga", "en"): "Helsinki-NLP/opus-mt-ga-en",
    ("en", "cy"): "Helsinki-NLP/opus-mt-en-cy",
    ("cy", "en"): "Helsinki-NLP/opus-mt-cy-en",
    ("en", "gd"): "Helsinki-NLP/opus-mt-en-gd",
    ("gd", "en"): "Helsinki-NLP/opus-mt-gd-en",
}

# Built-in educational glossary for instant offline deterministic fallback
_OFFLINE_GLOSSARY: dict[tuple[str, str], dict[str, str]] = {
    ("en", "ga"): {
        "hello": "dia duit",
        "mathematics": "matamaitic",
        "chemistry": "ceimic",
        "geography": "tíreolaíocht",
        "history": "stair",
        "computer science": "ríomheolaíocht",
        "learning outcome": "toradh foghlama",
        "curriculum": "curaclam",
        "marking scheme": "scéim mharcála",
        "exam paper": "páipéar scrúdaithe",
    },
    ("ga", "en"): {
        "dia duit": "hello",
        "matamaitic": "mathematics",
        "ceimic": "chemistry",
        "tíreolaíocht": "geography",
        "stair": "history",
        "ríomheolaíocht": "computer science",
        "toradh foghlama": "learning outcome",
        "curaclam": "curriculum",
        "scéim mharcála": "marking scheme",
        "páipéar scrúdaithe": "exam paper",
    },
}


@dataclass
class TranslationResult:
    """Result of a translation operation."""

    source_text: str
    source_lang: str
    target_lang: str
    translated_text: str
    model_used: str
    confidence: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class MultilingualTranslation:
    """Translations to multiple Celtic languages."""

    source_text: str
    source_lang: str
    translations: dict[str, TranslationResult] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_text": self.source_text,
            "source_lang": self.source_lang,
            "translations": {
                lang: {
                    "text": result.translated_text,
                    "model": result.model_used,
                    "confidence": result.confidence,
                }
                for lang, result in self.translations.items()
            },
        }


class CelticTranslator:
    """Translator for Celtic languages backed by `MODEL_REGISTRY`."""

    _PRIMARY_MODEL_FALLBACK = "facebook/nllb-200-distilled-600M"
    _FALLBACK_MODEL_FALLBACK = "facebook/m2m100_418M"

    @staticmethod
    def _resolve_translation_upstream(role: str) -> str:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        entries = MODEL_REGISTRY.filter(family="translation")
        entry = next((e for e in entries if e.role == role), None)
        if entry is None:
            raise KeyError(f"No translation entry with role={role!r} in MODEL_REGISTRY")
        return str(getattr(entry, "upstream_id", None) or entry.key)

    def __init__(
        self,
        primary_model: str | None = None,
        fallback_model: str | None = None,
        device: str = "cpu",
        batch_size: int = 8,
    ) -> None:
        if primary_model is None:
            try:
                primary_model = self._resolve_translation_upstream("strong_multilingual")
            except Exception:
                primary_model = self._PRIMARY_MODEL_FALLBACK
        if fallback_model is None:
            try:
                fallback_model = self._resolve_translation_upstream("multilingual")
            except Exception:
                fallback_model = self._FALLBACK_MODEL_FALLBACK
        self.primary_model = primary_model
        self.fallback_model = fallback_model
        self.device = device
        self.batch_size = batch_size

        self._nllb_pipeline: Any = None
        self._m2m_model: Any = None
        self._m2m_tokenizer: Any = None
        self._opus_models: dict[tuple[str, str], Any] = {}

    def _get_nllb_pipeline(self) -> Any:
        if self._nllb_pipeline is None:
            from transformers import pipeline

            self._nllb_pipeline = pipeline(
                "translation",
                model=self.primary_model,
                device=self.device,
            )
        return self._nllb_pipeline

    def _get_m2m_pipeline(self) -> tuple[Any, Any]:
        if self._m2m_model is None:
            from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer

            self._m2m_tokenizer = M2M100Tokenizer.from_pretrained(self.fallback_model)
            self._m2m_model = M2M100ForConditionalGeneration.from_pretrained(self.fallback_model)
        return self._m2m_model, self._m2m_tokenizer

    def _get_opus_model(self, source_lang: str, target_lang: str) -> Any:
        key = (source_lang, target_lang)
        if key not in self._opus_models:
            model_name = OPUS_MT_MODELS.get(key)
            if model_name:
                from transformers import pipeline

                self._opus_models[key] = pipeline(
                    "translation",
                    model=model_name,
                    device=self.device,
                )
            else:
                self._opus_models[key] = None
        return self._opus_models[key]

    def translate_offline_glossary(
        self, text: str, source_lang: str, target_lang: str
    ) -> TranslationResult:
        """Fast lexicon/glossary fallback without downloading multi-GB HF checkpoints."""
        if source_lang == target_lang:
            return TranslationResult(
                source_text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                translated_text=text,
                model_used="passthrough",
                confidence=1.0,
            )
        lexicon = _OFFLINE_GLOSSARY.get((source_lang, target_lang), {})
        normalized = text.strip().lower()
        if normalized in lexicon:
            return TranslationResult(
                source_text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                translated_text=lexicon[normalized],
                model_used="cianfhoghlaim-terminology-glossary",
                confidence=0.95,
            )
        translated = text
        matches = 0
        for src_term, tgt_term in lexicon.items():
            if src_term in translated.lower():
                translated = translated.replace(src_term, tgt_term).replace(
                    src_term.title(), tgt_term.title()
                )
                matches += 1
        return TranslationResult(
            source_text=text,
            source_lang=source_lang,
            target_lang=target_lang,
            translated_text=translated if matches else f"[{target_lang}] {text}",
            model_used="cianfhoghlaim-terminology-glossary",
            confidence=0.75 if matches else 0.5,
            metadata={"glossary_matches": matches},
        )

    def translate(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        if source_lang == target_lang:
            return TranslationResult(
                source_text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                translated_text=text,
                model_used="passthrough",
                confidence=1.0,
            )

        try:
            opus_pipeline = self._get_opus_model(source_lang, target_lang)
            if opus_pipeline:
                result = opus_pipeline(text, max_length=512)
                return TranslationResult(
                    source_text=text,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    translated_text=result[0]["translation_text"],
                    model_used=OPUS_MT_MODELS[(source_lang, target_lang)],
                    confidence=0.9,
                )

            if source_lang in NLLB_CODES and target_lang in NLLB_CODES:
                pipe = self._get_nllb_pipeline()
                result = pipe(
                    text,
                    src_lang=NLLB_CODES[source_lang],
                    tgt_lang=NLLB_CODES[target_lang],
                    max_length=512,
                )
                return TranslationResult(
                    source_text=text,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    translated_text=result[0]["translation_text"],
                    model_used=self.primary_model,
                    confidence=0.85,
                )

            model, tokenizer = self._get_m2m_pipeline()
            tokenizer.src_lang = source_lang
            encoded = tokenizer(text, return_tensors="pt")
            generated = model.generate(
                **encoded,
                forced_bos_token_id=tokenizer.get_lang_id(target_lang),
                max_length=512,
            )
            translated = tokenizer.decode(generated[0], skip_special_tokens=True)
            return TranslationResult(
                source_text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                translated_text=translated,
                model_used=self.fallback_model,
                confidence=0.7,
            )
        except Exception:
            return self.translate_offline_glossary(text, source_lang, target_lang)

    def translate_with_pivot(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        pivot_lang: str = "en",
    ) -> TranslationResult:
        if source_lang == target_lang:
            return self.translate(text, source_lang, target_lang)
        try:
            return self.translate(text, source_lang, target_lang)
        except Exception:
            intermediate = self.translate(text, source_lang, pivot_lang)
            final = self.translate(intermediate.translated_text, pivot_lang, target_lang)
            return TranslationResult(
                source_text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                translated_text=final.translated_text,
                model_used=f"{intermediate.model_used} -> {final.model_used}",
                confidence=intermediate.confidence * final.confidence,
                metadata={"pivot_lang": pivot_lang},
            )

    async def translate_to_all_celtic(
        self,
        text: str,
        source_lang: str = "en",
    ) -> MultilingualTranslation:
        result = MultilingualTranslation(source_text=text, source_lang=source_lang)
        for lang in CelticLanguage.celtic_only():
            if lang.value != source_lang:
                result.translations[lang.value] = self.translate_with_pivot(
                    text, source_lang, lang.value
                )
        return result

    def translate_batch(
        self,
        texts: list[str],
        source_lang: str,
        target_lang: str,
    ) -> list[TranslationResult]:
        return [self.translate(t, source_lang, target_lang) for t in texts]


class CurriculumTranslationPipeline:
    """Pipeline for translating curriculum pages on ingestion."""

    def __init__(
        self,
        translator: CelticTranslator | None = None,
        target_languages: list[str] | None = None,
    ) -> None:
        self.translator = translator or CelticTranslator()
        self.target_languages = target_languages or [
            lang.value for lang in CelticLanguage.celtic_only()
        ]

    async def process_curriculum_page(self, page: dict[str, Any]) -> dict[str, Any]:
        content = page.get("content", "")
        source_lang = page.get("language", "en")
        if not content:
            return page
        translations = await self.translator.translate_to_all_celtic(content, source_lang)
        page["translations"] = translations.to_dict()["translations"]
        return page

    def process_batch(self, pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        async def _run() -> list[dict[str, Any]]:
            return list(
                await asyncio.gather(*(self.process_curriculum_page(page) for page in pages))
            )

        return asyncio.run(_run())


def assess_translation_quality(
    source: str,
    translation: str,
    source_lang: str,
    target_lang: str,
) -> dict[str, Any]:
    source_len = len(source.split())
    trans_len = len(translation.split())
    length_ratio = min(source_len, trans_len) / max(source_len, trans_len, 1)
    issues: list[str] = []
    if not translation.strip():
        issues.append("empty_translation")
    if trans_len < source_len * 0.3:
        issues.append("too_short")
    if trans_len > source_len * 3:
        issues.append("too_long")
    words = translation.split()
    if len(words) > 5 and (len(set(words)) / len(words)) < 0.3:
        issues.append("repetition")
    quality_score = length_ratio * (0.5 ** len(issues)) if issues else length_ratio
    return {
        "quality_score": quality_score,
        "length_ratio": length_ratio,
        "source_words": source_len,
        "translation_words": trans_len,
        "source_lang": source_lang,
        "target_lang": target_lang,
        "issues": issues,
    }


TranslationService = CelticTranslator

__all__ = [
    "NLLB_CODES",
    "OPUS_MT_MODELS",
    "CelticLanguage",
    "CelticTranslator",
    "CurriculumTranslationPipeline",
    "MultilingualTranslation",
    "TranslationResult",
    "TranslationService",
    "assess_translation_quality",
]
