"""UC 7: CrossLinguistic concept extraction & alignment across Celtic + Channel Islands vernaculars.

Per the 2026-08-15-meaisinfhoghlaim-ireland-england-roadmap (Plan 2, UC 7) and `epic-09`.

Wraps the existing Pydantic v2 ExtractCrossLinguisticConcept function (at
schemas_src/british_isles/ireland/education/lc_extraction/cross_linguistic.py)
and persists the output to the bilingual_concept_registry (Plan 2 module 6).

Architecture:
  1. ExtractCrossLinguisticHandler.extract(page_text) / align_bilingual_pair(...)
     calls the Pydantic v2 function or parameterized alignment pipeline
  2. Supports all 7 Celtic vernaculars + Channel Islands Norman-French:
     GA (Irish), GD (Scottish Gaelic), CY (Welsh), GV (Manx), KW (Cornish),
     BR (Breton), ULS (Ulster Scots), NRF-JE (Jèrriais), NRF-GG (Guernésiais)
  3. Preserves full backward compatibility with legacy (english_text, irish_text)
     callers and EN<->GA `LanguagePair` schemas.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from meaisinfhoghlaim.alignment.schema import (
    CrossLinguisticConcept,
    LanguagePair,
    Stage,
)

logger = logging.getLogger(__name__)

SUPPORTED_SOURCE_LANGUAGES: tuple[str, ...] = ("EN", "FR")
SUPPORTED_TARGET_LANGUAGES: tuple[str, ...] = (
    "GA",      # Irish (Gaeilge)
    "GD",      # Scottish Gaelic (Gàidhlig)
    "CY",      # Welsh (Cymraeg)
    "GV",      # Manx (Gaelg)
    "KW",      # Cornish (Kernewek)
    "BR",      # Breton (Brezhoneg)
    "ULS",     # Ulster Scots (Ulstèr-Scotch)
    "NRF-JE",  # Jèrriais (Jersey)
    "NRF-GG",  # Guernésiais (Guernsey)
)

_SCHEMA_PAIR_MAP: dict[tuple[str, str], LanguagePair] = {
    ("EN", "GA"): LanguagePair.EN_GA,
    ("EN", "CY"): LanguagePair.EN_CY,
    ("EN", "GD"): LanguagePair.EN_GD,
}


def normalize_lang_code(code: str) -> str:
    """Normalize ISO / BCP-47 vernacular codes to canonical uppercase form."""
    normalized = code.strip().upper().replace("_", "-")
    aliases = {
        "GLE": "GA",
        "IRISH": "GA",
        "GLA": "GD",
        "CYM": "CY",
        "WELSH": "CY",
        "MNX": "GV",
        "MANX": "GV",
        "COR": "KW",
        "CORNISH": "KW",
        "BRE": "BR",
        "BRETON": "BR",
        "ULSTER-SCOTS": "ULS",
        "JER": "NRF-JE",
        "JERRIAIS": "NRF-JE",
        "GUE": "NRF-GG",
        "GUERNESIAIS": "NRF-GG",
    }
    return aliases.get(normalized, normalized)


def format_language_pair(source_lang: str = "EN", target_lang: str = "GA") -> str:
    """Format a normalized language pair string such as ``en-ga`` or ``en-nrf-je``."""
    return f"{normalize_lang_code(source_lang).lower()}-{normalize_lang_code(target_lang).lower()}"


class ExtractCrossLinguisticHandler:
    """The canonical handler for UC 7 across all Celtic + Channel Islands vernaculars.

    Wraps the Pydantic v2 ExtractCrossLinguisticConcept function + the bilingual
    concept registry. Stateless beyond the optional Pydantic v2 client injection.
    """

    def __init__(self, structured_client: Any | None = None) -> None:
        self._structured_client = structured_client
        self._structured_available: bool | None = None

    def _get_structured_client(self) -> Any | None:
        """Lazy-load the Pydantic v2 client; returns None if not available."""
        if self._structured_available is False:
            return None
        if self._structured_client is not None:
            return self._structured_client
        try:
            from schemas_src import extractors as b  # type: ignore[import-not-found]
            self._structured_client = b
            self._structured_available = True
            return b
        except ImportError:
            self._structured_available = False
            return None

    async def extract(
        self,
        page_text: str,
        subject: str | None = None,
        concept_id: str | None = None,
        language_pair: LanguagePair | str = LanguagePair.EN_GA,
        target_text: str = "",
        source_lang: str | None = None,
        target_lang: str | None = None,
    ) -> list[CrossLinguisticConcept]:
        """Run the Pydantic v2 ExtractCrossLinguisticConcept function.

        Args:
            page_text: Source-language text (EN by default) to extract concepts from.
            subject: Optional subject context.
            concept_id: Optional concept_id filter.
            language_pair: ``LanguagePair`` enum or pair string (e.g. ``"en-kw"``).
            target_text: Optional parallel target-language text.
            source_lang: Optional explicit source language override.
            target_lang: Optional explicit target language override.

        Returns:
            list of CrossLinguisticConcept (empty list if Pydantic v2 client unavailable).
        """
        pair_str = (
            language_pair.value
            if isinstance(language_pair, LanguagePair)
            else str(language_pair)
        )
        if source_lang is None or target_lang is None:
            parts = pair_str.split("-", 1)
            src = normalize_lang_code(source_lang or parts[0])
            tgt = normalize_lang_code(target_lang or (parts[1] if len(parts) > 1 else "GA"))
        else:
            src = normalize_lang_code(source_lang)
            tgt = normalize_lang_code(target_lang)

        structured_extractors = self._get_structured_client()
        if structured_extractors is None:
            logger.warning(
                "Pydantic v2 client unavailable; ExtractCrossLinguisticHandler returns empty list "
                "(pair=%s-%s)",
                src,
                tgt,
            )
            return []
        try:
            # Prefer parameterized Pydantic v2 extractor if generated; otherwise fall back
            # to the canonical ExtractCrossLinguisticConcept(english_text, irish_text).
            if hasattr(structured_extractors, "ExtractCrossLinguisticPair"):
                result = structured_extractors.ExtractCrossLinguisticPair(
                    source_text=page_text,
                    target_text=target_text,
                    source_lang=src,
                    target_lang=tgt,
                    subject=subject,
                    concept_id=concept_id,
                )
            else:
                result = structured_extractors.ExtractCrossLinguisticConcept(
                    english_text=page_text,
                    irish_text=target_text,
                    subject=subject,
                    concept_id=concept_id,
                )
            if hasattr(result, "__iter__"):
                return list(result)
            return [result]
        except Exception as exc:
            logger.exception("Pydantic v2 ExtractCrossLinguisticConcept failed: %s", exc)
            return []

    def merge_into_bilingual_registry(
        self,
        concepts: list[CrossLinguisticConcept],
        cohort_key: str,
        subject_id: str,
        stage: Stage,
        topic_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Convert Pydantic v2 output to bilingual_concept_registry-ready rows."""
        rows: list[dict[str, Any]] = []
        for concept in concepts:
            if not concept.en_term or not concept.ga_term:
                continue
            row = {
                "pair_id": concept.concept_id,
                "en_term": concept.en_term,
                "ga_term": concept.ga_term,
                "definition_en": concept.definition_en,
                "definition_ga": concept.definition_ga,
                "language_pair": concept.language_pair.value,
                "subject_id": subject_id,
                "stage": stage.value,
                "topic_id": topic_id or concept.topic_id,
                "confidence": concept.translation_fidelity,
                "source_url": concept.source_url,
                "extraction_method": "structured",
                "cohort_key": cohort_key,
            }
            rows.append(row)
        return rows


def align_bilingual_pair(
    english_text: str | None = None,
    irish_text: str | None = None,
    *,
    source_text: str | None = None,
    target_text: str | None = None,
    source_lang: str = "EN",
    target_lang: str = "GA",
    subject: str | None = None,
    concept_id: str | None = None,
    structured_client: Any | None = None,
) -> dict[str, Any]:
    """Align a bilingual text pair across all 7 Celtic vernaculars + Channel Islands.

    Supports both:
      - Parameterized multi-pair callers:
        ``align_bilingual_pair(source_text=..., target_text=..., source_lang="EN", target_lang="KW")``
      - Legacy EN<->GA callers:
        ``align_bilingual_pair(english_text, irish_text)``
        ``align_bilingual_pair(english_text=..., irish_text=...)``

    Supported ``target_lang`` codes:
      ``GA``, ``GD``, ``CY``, ``GV``, ``KW``, ``BR``, ``ULS``, ``NRF-JE``, ``NRF-GG``.
    """
    src_text = source_text if source_text is not None else (english_text or "")
    tgt_text = target_text if target_text is not None else (irish_text or "")

    src = normalize_lang_code(source_lang)
    tgt = normalize_lang_code(target_lang)
    if tgt not in SUPPORTED_TARGET_LANGUAGES:
        raise ValueError(
            f"Unsupported target_lang={target_lang!r} (normalized={tgt!r}). "
            f"Supported vernaculars: {SUPPORTED_TARGET_LANGUAGES}"
        )

    pair_code = format_language_pair(src, tgt)
    schema_pair = _SCHEMA_PAIR_MAP.get((src, tgt))
    handler = ExtractCrossLinguisticHandler(structured_client=structured_client)
    structured_extractors = handler._get_structured_client()

    extracted_concepts: list[Any] = []
    extraction_method = "lexical_alignment"

    if structured_extractors is not None:
        try:
            if hasattr(structured_extractors, "ExtractCrossLinguisticPair"):
                raw = structured_extractors.ExtractCrossLinguisticPair(
                    source_text=src_text,
                    target_text=tgt_text,
                    source_lang=src,
                    target_lang=tgt,
                    subject=subject,
                    concept_id=concept_id,
                )
            else:
                raw = structured_extractors.ExtractCrossLinguisticConcept(
                    english_text=src_text,
                    irish_text=tgt_text,
                    subject=subject,
                    concept_id=concept_id,
                )
            extracted_concepts = list(raw) if hasattr(raw, "__iter__") else [raw]
            extraction_method = "structured"
        except Exception as exc:
            logger.warning(
                "align_bilingual_pair: Pydantic v2 call failed for %s (%s); returning structural alignment",
                pair_code,
                exc,
            )

    src_lines = [line.strip() for line in src_text.splitlines() if line.strip()]
    tgt_lines = [line.strip() for line in tgt_text.splitlines() if line.strip()]
    aligned_segments = [
        {
            "index": idx,
            "source_lang": src,
            "target_lang": tgt,
            "source_text": s_line,
            "target_text": t_line,
        }
        for idx, (s_line, t_line) in enumerate(zip(src_lines, tgt_lines, strict=False))
    ]

    return {
        "alignment_id": concept_id or str(uuid.uuid4()),
        "source_lang": src,
        "target_lang": tgt,
        "language_pair": pair_code,
        "schema_language_pair": schema_pair.value if schema_pair else None,
        "subject": subject,
        "source_text": src_text,
        "target_text": tgt_text,
        # Backward-compatible aliases for existing EN/GA callers
        "english_text": src_text,
        "irish_text": tgt_text,
        "aligned_segments": aligned_segments,
        "concepts": extracted_concepts,
        "extraction_method": extraction_method,
    }


__all__ = [
    "SUPPORTED_SOURCE_LANGUAGES",
    "SUPPORTED_TARGET_LANGUAGES",
    "CrossLinguisticConcept",
    "ExtractCrossLinguisticHandler",
    "LanguagePair",
    "Stage",
    "align_bilingual_pair",
    "format_language_pair",
    "normalize_lang_code",
]
