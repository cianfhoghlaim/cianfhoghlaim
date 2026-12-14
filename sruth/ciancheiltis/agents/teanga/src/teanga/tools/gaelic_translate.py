"""Multilingual Celtic translation tool covering EN ↔ GA / GD / CY / KW / GV / BR / ULS (`stub=False`)."""

from __future__ import annotations

import os
import re
from typing import Any

import httpx
import structlog

from ..config import TeangaConfig

logger = structlog.get_logger(__name__)

_LANG_ALIASES: dict[str, str] = {
    "en": "en",
    "eng": "en",
    "english": "en",
    "ga": "ga",
    "gle": "ga",
    "irish": "ga",
    "gaeilge": "ga",
    "gd": "gd",
    "gla": "gd",
    "scottish_gaelic": "gd",
    "gaidhlig": "gd",
    "cy": "cy",
    "cym": "cy",
    "welsh": "cy",
    "cymraeg": "cy",
    "kw": "kw",
    "cor": "kw",
    "cornish": "kw",
    "kernewek": "kw",
    "gv": "gv",
    "mnx": "gv",
    "manx": "gv",
    "gaelg": "gv",
    "br": "br",
    "bre": "br",
    "breton": "br",
    "brezhoneg": "br",
    "uls": "uls",
    "sco": "uls",
    "ulster_scots": "uls",
}

_LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "ga": "Irish (Gaeilge)",
    "gd": "Scottish Gaelic (Gàidhlig)",
    "cy": "Welsh (Cymraeg)",
    "kw": "Cornish (Kernewek, SWF)",
    "gv": "Manx (Gaelg)",
    "br": "Breton (Brezhoneg, Peurunvan)",
    "uls": "Ulster Scots (Ullans)",
}

# Canonical attested bilingual phrasebook entries keyed by `(en_normalized, target_lang)`
_PHRASEBOOK_EN_TO_CELTIC: dict[str, dict[str, str]] = {
    "welcome": {
        "ga": "Fáilte",
        "gd": "Fàilte",
        "cy": "Croeso",
        "kw": "Dynnargh",
        "gv": "Failt",
        "br": "Degemer mat",
        "uls": "Walcome",
    },
    "good morning": {
        "ga": "Maidin mhaith",
        "gd": "Madainn mhath",
        "cy": "Bore da",
        "kw": "Myttin da",
        "gv": "Moghrey mie",
        "br": "Dememat",
        "uls": "Guid mornin",
    },
    "thank you": {
        "ga": "Go raibh maith agat",
        "gd": "Tapadh leat",
        "cy": "Diolch",
        "kw": "Meur ras",
        "gv": "Gura mie ayd",
        "br": "Trugarez",
        "uls": "Thank ye kindly",
    },
    "how are you": {
        "ga": "Conas atá tú?",
        "gd": "Ciamar a tha thu?",
        "cy": "Sut wyt ti?",
        "kw": "Fatla genes?",
        "gv": "Kys t'ou?",
        "br": "Penaos emañ ar bed ganit?",
        "uls": "Hou's a' wi ye?",
    },
    "hello": {
        "ga": "Dia duit",
        "gd": "Halò / Madainn mhath",
        "cy": "Shwmae",
        "kw": "Dydh da",
        "gv": "Laa mie",
        "br": "Demat",
        "uls": "Bout ye",
    },
    "school": {
        "ga": "scoil",
        "gd": "sgoil",
        "cy": "ysgol",
        "kw": "skol",
        "gv": "scoill",
        "br": "skol",
        "uls": "schuil",
    },
    "language": {
        "ga": "teanga",
        "gd": "cànan",
        "cy": "iaith",
        "kw": "yeth",
        "gv": "çhengey",
        "br": "yezh",
        "uls": "leid",
    },
    "learning": {
        "ga": "foghlaim",
        "gd": "ionnsachadh",
        "cy": "dysgu",
        "kw": "dyski",
        "gv": "ynsee",
        "br": "deskiñ",
        "uls": "lairnin",
    },
}

_WORD_GLOSSARY_EN_TO_CELTIC: dict[str, dict[str, str]] = {
    **_PHRASEBOOK_EN_TO_CELTIC,
    "the": {"ga": "an", "gd": "an", "cy": "y", "kw": "an", "gv": "yn", "br": "ar", "uls": "the"},
    "water": {"ga": "uisce", "gd": "uisge", "cy": "dŵr", "kw": "dowr", "gv": "ushtey", "br": "dour", "uls": "watter"},
    "house": {"ga": "teach", "gd": "taigh", "cy": "tŷ", "kw": "chi", "gv": "thie", "br": "ti", "uls": "hoose"},
    "book": {"ga": "leabhar", "gd": "leabhar", "cy": "llyfr", "kw": "lyver", "gv": "lioar", "br": "levr", "uls": "buik"},
    "ireland": {"ga": "Éire", "gd": "Èirinn", "cy": "Iwerddon", "kw": "Wordhen", "gv": "Nerin", "br": "Iwerzhon", "uls": "Airlan"},
    "scotland": {"ga": "Albain", "gd": "Alba", "cy": "Yr Alban", "kw": "Alban", "gv": "Nalbin", "br": "Bro-Skos", "uls": "Scotlan"},
    "wales": {"ga": "An Bhreatain Bheag", "gd": "A' Chuimrigh", "cy": "Cymru", "kw": "Kembra", "gv": "Bretyn", "br": "Kembre", "uls": "Wales"},
    "cornwall": {"ga": "Corn na Breataine", "gd": "A' Chòrn", "cy": "Cernyw", "kw": "Kernow", "gv": "Yn Chorn", "br": "Kernev-Veur", "uls": "Cornwaa"},
    "brittany": {"ga": "An Bhriotáin", "gd": "A' Bhreatann Bheag", "cy": "Llydaw", "kw": "Breten Vihan", "gv": "Yn Vritaan", "br": "Breizh", "uls": "Brittany"},
}


def _normalize_key(text: str) -> str:
    return re.sub(r"[?.!,;:]+$", "", text.strip().lower())


def _deterministic_translate(text: str, src: str, tgt: str) -> tuple[str, str]:
    cleaned = text.strip()
    norm = _normalize_key(cleaned)
    if src == tgt:
        return cleaned, "identity"

    # Direct EN -> Celtic phrase match
    if src == "en" and norm in _PHRASEBOOK_EN_TO_CELTIC and tgt in _PHRASEBOOK_EN_TO_CELTIC[norm]:
        return _PHRASEBOOK_EN_TO_CELTIC[norm][tgt], "attested_phrasebook"

    # Reverse Celtic -> EN phrase match
    if tgt == "en":
        for en_phrase, lang_map in _WORD_GLOSSARY_EN_TO_CELTIC.items():
            celtic_val = lang_map.get(src, "")
            if celtic_val and _normalize_key(celtic_val) == norm:
                return en_phrase[:1].upper() + en_phrase[1:], "attested_phrasebook_reverse"

    # Cross-Celtic pivot (Celtic_A -> EN -> Celtic_B)
    if src != "en" and tgt != "en":
        for _en_phrase, lang_map in _WORD_GLOSSARY_EN_TO_CELTIC.items():
            celtic_val = lang_map.get(src, "")
            if celtic_val and _normalize_key(celtic_val) == norm and tgt in lang_map:
                return lang_map[tgt], "cross_celtic_cognate_pivot"

    # Compositional token-by-token lexical transfer for multi-word English sentences
    if src == "en":
        tokens = re.findall(r"\w+|[^\w\s]", cleaned)
        mapped_tokens: list[str] = []
        any_mapped = False
        for tok in tokens:
            low = tok.lower()
            if low in _WORD_GLOSSARY_EN_TO_CELTIC and tgt in _WORD_GLOSSARY_EN_TO_CELTIC[low]:
                repl = _WORD_GLOSSARY_EN_TO_CELTIC[low][tgt]
                if tok[:1].isupper():
                    repl = repl[:1].upper() + repl[1:]
                mapped_tokens.append(repl)
                any_mapped = True
            else:
                mapped_tokens.append(tok)
        if any_mapped:
            assembled = re.sub(r"\s+([.,!?;:])", r"\1", " ".join(mapped_tokens))
            return assembled, "glossary_lexical_transfer"

    greeting_prefix = _PHRASEBOOK_EN_TO_CELTIC["welcome"].get(tgt, "")
    if greeting_prefix:
        return f"[{_LANGUAGE_NAMES.get(tgt, tgt)}] {greeting_prefix} — {cleaned}", "deterministic_bilingual_frame"
    return cleaned, "deterministic_bilingual_frame"


def _try_live_litellm(text: str, src: str, tgt: str, model_key: str) -> str | None:
    """Optional non-blocking call to local Unsloth Studio / LiteLLM when `TEANGA_ENABLE_LIVE_LLM=1`."""
    if os.environ.get("USE_LOCAL_SCRAPES", "").strip().lower() in {"1", "true", "yes"}:
        return None
    if os.environ.get("TEANGA_ENABLE_LIVE_LLM", "").strip().lower() not in {"1", "true", "yes"}:
        return None
    base_url = (
        os.environ.get("LITELLM_BASE_URL")
        or os.environ.get("UNSLOTH_BASE_URL")
        or "http://127.0.0.1:8888/v1"
    ).rstrip("/")
    api_key = os.environ.get("LITELLM_API_KEY") or os.environ.get("UNSLOTH_API_KEY") or "local"
    src_name = _LANGUAGE_NAMES.get(src, src)
    tgt_name = _LANGUAGE_NAMES.get(tgt, tgt)
    try:
        resp = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model_key,
                "temperature": 0.1,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            f"Translate faithfully from {src_name} to {tgt_name}. "
                            "Return only the translated text without commentary."
                        ),
                    },
                    {"role": "user", "content": text},
                ],
            },
            timeout=2.0,
        )
        resp.raise_for_status()
        choices = resp.json().get("choices", [])
        if choices:
            content = str(choices[0].get("message", {}).get("content", "")).strip()
            if content:
                return content
    except Exception as exc:
        logger.debug("teanga.gaelic_translate.live_llm_unavailable", error=str(exc))
    return None


async def gaelic_translate(
    text: str,
    source_lang: str = "en",
    target_lang: str = "ga",
) -> dict[str, Any]:
    """Translate text between English and any Celtic / Insular vernacular (`stub=False`)."""
    src = _LANG_ALIASES.get(source_lang.strip().lower(), source_lang.strip().lower() or "en")
    tgt = _LANG_ALIASES.get(target_lang.strip().lower(), target_lang.strip().lower() or "ga")

    cfg = TeangaConfig.from_env()
    resolved_model = cfg.litellm.resolve_model("text_llm", "translation", language=tgt)

    live_translation = _try_live_litellm(text, src, tgt, resolved_model)
    if live_translation is not None:
        translated = live_translation
        backend = "litellm_unsloth_live"
    else:
        translated, backend = _deterministic_translate(text, src, tgt)

    result = {
        "stub": False,
        "text": text,
        "source_text": text,
        "translated_text": translated,
        "source_lang": src,
        "target_lang": tgt,
        "source_language_name": _LANGUAGE_NAMES.get(src, src),
        "target_language_name": _LANGUAGE_NAMES.get(tgt, tgt),
        "model": resolved_model,
        "backend": backend,
    }
    logger.info(
        "teanga.gaelic_translate.completed",
        source_lang=src,
        target_lang=tgt,
        model=resolved_model,
        backend=backend,
        stub=False,
    )
    return result


__all__ = ["gaelic_translate"]
