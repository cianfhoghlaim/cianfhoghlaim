"""Celtic Multilingual Detection, Normalization & Embedding Helpers."""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

from .._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

IRISH_MARKERS = (
    "agus",
    "an",
    "ar",
    "atá",
    "bhí",
    "chun",
    "de",
    "do",
    "é",
    "faoi",
    "go",
    "i",
    "is",
    "le",
    "leis",
    "mar",
    "mé",
    "ná",
    "nó",
    "ó",
    "sé",
    "sí",
    "tá",
    "ach",
    "ag",
    "ní",
    "níl",
    "bhfuil",
    "dhéanamh",
    "féin",
    "fhéin",
    "maith",
    "céad",
    "gaeilge",
    "éireann",
    "éire",
    "á",
    "í",
    "ú",
    "bh",
    "ch",
    "dh",
    "fh",
    "gh",
    "mh",
    "ph",
    "sh",
    "th",
)

SCOTTISH_GAELIC_MARKERS = (
    "agus",
    "an",
    "air",
    "tha",
    "bha",
    "gu",
    "de",
    "do",
    "e",
    "mu",
    "le",
    "mar",
    "mi",
    "na",
    "no",
    "o",
    "thu",
    "ach",
    "ag",
    "chan",
    "nach",
    "dèanamh",
    "fhèin",
    "math",
    "ceud",
    "gàidhlig",
    "alba",
    "à",
    "è",
    "ì",
    "ò",
    "ù",
    "bh",
    "ch",
    "dh",
    "fh",
    "gh",
    "mh",
    "ph",
    "sh",
    "th",
)

WELSH_MARKERS = (
    "a",
    "ac",
    "am",
    "ar",
    "bod",
    "bydd",
    "chi",
    "cymraeg",
    "cymru",
    "da",
    "dw",
    "dy",
    "ei",
    "fe",
    "fi",
    "gan",
    "gyda",
    "i",
    "mae",
    "maen",
    "mi",
    "na",
    "neu",
    "ni",
    "o",
    "ond",
    "rwy",
    "sy",
    "wedi",
    "y",
    "yn",
    "yr",
    "ydy",
    "yw",
    "dydw",
    "nid",
    "ddim",
    "hefyd",
    "ll",
    "ff",
    "dd",
    "rh",
    "ng",
    "ch",
    "ph",
    "th",
    "ŵ",
    "ŷ",
)

CelticLanguage = Literal["ga", "gd", "cy", "en", "unknown"]


def detect_celtic_language(text: str) -> CelticLanguage:
    """Detect whether text is Irish (`ga`), Scottish Gaelic (`gd`), Welsh (`cy`), or English (`en`)."""
    if not text:
        return "unknown"

    text_lower = text.lower()
    words = re.findall(r"\b[\wáéíóúàèìòùâêîôûŵŷ]+\b", text_lower)
    if not words:
        return "unknown"

    irish_score = float(sum(1 for w in words if w in IRISH_MARKERS))
    gaelic_score = float(sum(1 for w in words if w in SCOTTISH_GAELIC_MARKERS))
    welsh_score = float(sum(1 for w in words if w in WELSH_MARKERS))

    if "bhf" in text_lower or "gc" in text_lower or "nd" in text_lower:
        irish_score += 5.0
    if "éire" in text_lower or "gaeilge" in text_lower:
        irish_score += 10.0

    if "à" in text_lower or "è" in text_lower:
        gaelic_score += 3.0
    if "alba" in text_lower or "gàidhlig" in text_lower:
        gaelic_score += 10.0

    if "ll" in text_lower or "dd" in text_lower or "ff" in text_lower:
        welsh_score += 5.0
    if "cymru" in text_lower or "cymraeg" in text_lower:
        welsh_score += 10.0

    word_count = len(words)
    scores: dict[CelticLanguage, float] = {
        "ga": irish_score / word_count,
        "gd": gaelic_score / word_count,
        "cy": welsh_score / word_count,
    }
    max_lang = max(scores, key=lambda k: scores[k])
    if scores[max_lang] < 0.1:
        english_words = {
            "the",
            "and",
            "is",
            "are",
            "was",
            "were",
            "have",
            "has",
            "been",
            "will",
            "would",
        }
        english_score = sum(1 for w in words if w in english_words) / word_count
        return "en" if english_score > 0.1 else "unknown"
    return max_lang


def normalize_celtic_text(text: str) -> str:
    """Normalize Celtic text to NFC while preserving fadas, graves, circumflexes, and lenition."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFC", text)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return (
        normalized.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
    )


def get_language_name(code: CelticLanguage) -> str:
    names: dict[str, str] = {
        "ga": "Irish (Gaeilge)",
        "gd": "Scottish Gaelic (Gàidhlig)",
        "cy": "Welsh (Cymraeg)",
        "en": "English",
        "unknown": "Unknown",
    }
    return names.get(code, "Unknown")


def is_celtic_language(code: str) -> bool:
    return code in {"ga", "gd", "cy", "br", "kw", "gv"}


def multilingual_embed(text: str) -> list[float]:
    """Embed normalized Celtic/multilingual text via `EmbeddingGemma2Embedder` (`768`-d default)."""
    cleaned = normalize_celtic_text(text)
    return EmbeddingGemma2Embedder(EmbedderConfig()).embed(cleaned, role="document")


__all__ = [
    "CelticLanguage",
    "detect_celtic_language",
    "get_language_name",
    "is_celtic_language",
    "multilingual_embed",
    "normalize_celtic_text",
]
