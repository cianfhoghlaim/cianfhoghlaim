"""ciancheiltis.meaisinfhoghlaim.models.teanga_registry — the teanga-specific model registry.

Aligned with the canonical platform `cianfhoghlaim.model_registry`:
  - Tier 1: Google AI Ultra (`gemini-4-carbon-aistudio`, `gemini-4-neon-aistudio`, `gemini-3.5-flash-aistudio`, `gemini-3.5-flash-lite`)
  - Tier 2: Vertex AI Gemini (`gemini-3.5-flash`)
  - Tier 3: Unsloth Studio Local Gemma 4 (`gemma-4-26b-a4b-it`, `gemma-4-12b-it`, `gemma-4-e4b-it`, `gemma-4-e2b-it`)
  - Domain NLP specialists: UDPipe-2, fastText-176, MMS-300M Teanga

All legacy Qwen (`qwen3.8-27b-instruct`, `qwen3-vl-8b-instruct`, `qwen3-vl-32b-instruct`)
and `ministral-8b-instruct` entries have been retired in favor of Gemma 4 + Google AI Ultra.
"""
from __future__ import annotations

from typing import Any

ALL_CELTIC_LANGS = ["en", "ga", "cy", "gd", "br", "kw", "gv", "uls"]

TEANGA_MODEL_REGISTRY: dict[str, dict[str, Any]] = {
    # === Tier 1: Google AI Ultra Gemini family ===
    "gemini-4-carbon-aistudio": {
        "model_key": "gemini-4-carbon-aistudio",
        "display_name": "Gemini 4 Carbon (Google AI Ultra, Strong Reasoning)",
        "backend": "aistudio",
        "model_id": "gemini-2.5-pro",
        "available": True,
        "context_length": 1048576,
        "capabilities": ["text", "chat", "reasoning", "bilingual_translation", "tool_calling"],
        "languages": ALL_CELTIC_LANGS,
        "use_case": "Deep philological reasoning, cross-Celtic grammar synthesis, long-context analysis",
    },
    "gemini-4-neon-aistudio": {
        "model_key": "gemini-4-neon-aistudio",
        "display_name": "Gemini 4 Neon (Google AI Ultra, Multimodal)",
        "backend": "aistudio",
        "model_id": "gemini-3.5-flash",
        "available": True,
        "context_length": 1048576,
        "capabilities": ["vision", "ocr", "htr", "vqa", "multilingual", "audio"],
        "languages": ALL_CELTIC_LANGS,
        "use_case": "Cloud multimodal HTR & TG4 Foghlaim audio-visual extraction",
    },
    "gemini-3.5-flash-aistudio": {
        "model_key": "gemini-3.5-flash-aistudio",
        "display_name": "Gemini 3.5 Flash (Google AI Studio, Tier 1 Default)",
        "backend": "aistudio",
        "model_id": "gemini-3.5-flash",
        "available": True,
        "context_length": 1048576,
        "capabilities": ["text", "chat", "bilingual_translation", "tool_calling"],
        "languages": ALL_CELTIC_LANGS,
        "use_case": "Primary cloud bilingual translation, terminology extraction, and agent chat",
    },
    "gemini-3.5-flash-lite": {
        "model_key": "gemini-3.5-flash-lite",
        "display_name": "Gemini 3.5 Flash-Lite (Google AI Studio, Fast Sweep)",
        "backend": "aistudio",
        "model_id": "gemini-3.5-flash-lite",
        "available": True,
        "context_length": 1048576,
        "capabilities": ["text", "chat", "bilingual_translation"],
        "languages": ALL_CELTIC_LANGS,
        "use_case": "High-throughput corpus normalization and glossary sweeps",
    },
    # === Tier 3: Unsloth Studio Gemma 4 GGUF family (Apple Metal GPU primary) ===
    "gemma-4-26b-a4b-it": {
        "model_key": "gemma-4-26b-a4b-it",
        "display_name": "Gemma 4 26B-A4B IT (Unsloth GGUF MoE, Text + Vision)",
        "backend": "unsloth_studio",
        "model_id": "unsloth/gemma-4-26B-A4B-it-GGUF",
        "gguf_variant": "UD-Q4_K_XL",
        "available": True,
        "context_length": 32768,
        "capabilities": ["text", "chat", "vision", "ocr", "htr", "vqa", "translation", "bilingual_reasoning"],
        "languages": ALL_CELTIC_LANGS,
        "use_case": "Primary local bilingual translation, reasoning, and Duchas.ie manuscript HTR",
    },
    "gemma-4-12b-it": {
        "model_key": "gemma-4-12b-it",
        "display_name": "Gemma 4 12B IT (Unsloth GGUF, Unified Text + Vision)",
        "backend": "unsloth_studio",
        "model_id": "unsloth/gemma-4-12B-it-GGUF",
        "gguf_variant": "UD-Q4_K_XL",
        "available": True,
        "context_length": 32768,
        "capabilities": ["text", "chat", "vision", "ocr", "htr", "translation"],
        "languages": ALL_CELTIC_LANGS,
        "use_case": "Mid-size bilingual translation and manuscript VQA",
    },
    "gemma-4-e4b-it": {
        "model_key": "gemma-4-e4b-it",
        "display_name": "Gemma 4 E4B IT (Unsloth GGUF, Light Text + Vision)",
        "backend": "unsloth_studio",
        "model_id": "unsloth/gemma-4-E4B-it-GGUF",
        "gguf_variant": "UD-Q4_K_XL",
        "available": True,
        "context_length": 32768,
        "capabilities": ["text", "chat", "vision", "alignment_finetune"],
        "languages": ALL_CELTIC_LANGS,
        "use_case": "Bilingual alignment fine-tune (fast_align + eflomal) and low-latency local chat",
    },
    "gemma-4-e2b-it": {
        "model_key": "gemma-4-e2b-it",
        "display_name": "Gemma 4 E2B IT (Unsloth GGUF, Compact Edge)",
        "backend": "unsloth_studio",
        "model_id": "unsloth/gemma-4-E2B-it-GGUF",
        "gguf_variant": "UD-Q4_K_XL",
        "available": True,
        "context_length": 16384,
        "capabilities": ["text", "chat", "bilingual_translation"],
        "languages": ALL_CELTIC_LANGS,
        "use_case": "Compact edge deployment for mobile/offline Celtic translation",
    },
    # === UDPipe-2 (UD parsing) ===
    "udpipe-2-irish-gaeilge": {
        "model_key": "udpipe-2-irish-gaeilge",
        "display_name": "UDPipe-2 Irish (Gaeilge)",
        "backend": "udpipe_2",
        "model_id": "irish-gaeilge",
        "available": True,
        "context_length": 0,
        "capabilities": ["ud_parse", "pos_tag", "lemma", "dep_parse"],
        "languages": ["gle"],
        "use_case": "Universal Dependencies parsing for Irish text",
    },
    "udpipe-2-welsh": {
        "model_key": "udpipe-2-welsh",
        "display_name": "UDPipe-2 Welsh (Cymraeg)",
        "backend": "udpipe_2",
        "model_id": "cym",
        "available": True,
        "context_length": 0,
        "capabilities": ["ud_parse", "pos_tag", "lemma", "dep_parse"],
        "languages": ["cym"],
        "use_case": "UD parsing for Welsh text",
    },
    "udpipe-2-scottish-gaelic": {
        "model_key": "udpipe-2-scottish-gaelic",
        "display_name": "UDPipe-2 Scottish Gaelic (Gàidhlig)",
        "backend": "udpipe_2",
        "model_id": "gla",
        "available": True,
        "context_length": 0,
        "capabilities": ["ud_parse", "pos_tag", "lemma", "dep_parse"],
        "languages": ["gla"],
        "use_case": "UD parsing for Scottish Gaelic text",
    },
    "udpipe-2-breton": {
        "model_key": "udpipe-2-breton",
        "display_name": "UDPipe-2 Breton (Brezhoneg)",
        "backend": "udpipe_2",
        "model_id": "bre",
        "available": True,
        "context_length": 0,
        "capabilities": ["ud_parse", "pos_tag", "lemma", "dep_parse"],
        "languages": ["bre", "br"],
        "use_case": "UD parsing for Breton text",
    },
    "udpipe-2-manx": {
        "model_key": "udpipe-2-manx",
        "display_name": "UDPipe-2 Manx (Gaelg)",
        "backend": "udpipe_2",
        "model_id": "manx-cadhan",
        "available": True,
        "context_length": 0,
        "capabilities": ["ud_parse", "pos_tag", "lemma", "dep_parse"],
        "languages": ["mnx", "gv"],
        "use_case": "UD parsing for Manx Gaelic (Gaelg) text via Cadhan treebank",
    },
    "udpipe-2-cornish": {
        "model_key": "udpipe-2-cornish",
        "display_name": "UDPipe-2 Cornish (Kernewek)",
        "backend": "udpipe_2",
        "model_id": "cor-swff",
        "available": True,
        "context_length": 0,
        "capabilities": ["ud_parse", "pos_tag", "lemma", "dep_parse"],
        "languages": ["cor", "kw"],
        "use_case": "UD parsing and morphological analysis for Standard Written Form Cornish (Kernewek)",
    },
    "nlp-ulster-scots": {
        "model_key": "nlp-ulster-scots",
        "display_name": "Ulster Scots (Ulstèr-Scotch) Lexicon & Morphology",
        "backend": "unsloth_studio",
        "model_id": "unsloth/gemma-4-26B-A4B-it-GGUF",
        "available": True,
        "context_length": 32768,
        "capabilities": ["pos_tag", "lemma", "bilingual_translation", "glossary"],
        "languages": ["uls"],
        "use_case": "Ulster Scots (Ulstèr-Scotch) Northern Ireland curriculum & CCEA glossary normalization",
    },
    # === fastText language detection ===
    "fasttext-langdetect-176": {
        "model_key": "fasttext-langdetect-176",
        "display_name": "fastText language identification (176 langs)",
        "backend": "fasttext",
        "model_id": "facebook/fasttext-language-identification",
        "available": True,
        "context_length": 0,
        "capabilities": ["lang_detect"],
        "languages": ["all"],
        "use_case": "Language detection for EN/GA/CY/GD/BR/KW/GV/ULS text",
    },
    # === MMS multilingual speech (ASR / TTS across 7 vernaculars) ===
    "mms-300m-teanga": {
        "model_key": "mms-300m-teanga",
        "display_name": "MMS 300M Teanga (multilingual speech)",
        "backend": "transformers",
        "model_id": "facebook/mms-300m",
        "available": True,
        "context_length": 0,
        "capabilities": ["asr", "tts", "lang_detect"],
        "languages": ["gle", "ga", "cym", "cy", "gla", "gd", "bre", "br", "cor", "kw", "mnx", "gv", "uls"],
        "use_case": "ASR/TTS backbone for the 7 British Isles & Breton vernaculars (ga, gd, cy, br, kw, gv, uls)",
    },
    "mms-tts-manx": {
        "model_key": "mms-tts-manx",
        "display_name": "MMS / Gemma 4 Manx Speech Adapter (Gaelg)",
        "backend": "transformers",
        "model_id": "facebook/mms-300m",
        "available": True,
        "context_length": 0,
        "capabilities": ["asr", "tts"],
        "languages": ["mnx", "gv"],
        "use_case": "Manx (gv) pronunciation & oral assessment speech adapter",
    },
    "mms-tts-cornish": {
        "model_key": "mms-tts-cornish",
        "display_name": "MMS / Gemma 4 Cornish Speech Adapter (Kernewek)",
        "backend": "transformers",
        "model_id": "facebook/mms-300m",
        "available": True,
        "context_length": 0,
        "capabilities": ["asr", "tts"],
        "languages": ["cor", "kw"],
        "use_case": "Cornish (kw) pronunciation & oral assessment speech adapter",
    },
    "mms-tts-ulster-scots": {
        "model_key": "mms-tts-ulster-scots",
        "display_name": "Ulster Scots Regional Speech Adapter (Ulstèr-Scotch)",
        "backend": "transformers",
        "model_id": "facebook/mms-300m",
        "available": True,
        "context_length": 0,
        "capabilities": ["asr", "tts"],
        "languages": ["uls"],
        "use_case": "Ulster Scots (uls) Northern Ireland regional speech & oral assessment adapter",
    },
}


def get_teanga_model(model_key: str) -> dict[str, Any] | None:
    """Get a teanga model by its canonical key."""
    return TEANGA_MODEL_REGISTRY.get(model_key)


def list_teanga_models(language: str | None = None) -> list[str]:
    """List all active teanga model keys, optionally filtered by language."""
    active = {k: v for k, v in TEANGA_MODEL_REGISTRY.items() if v.get("available", True)}
    if language is None:
        return list(active.keys())
    return [
        key for key, model in active.items()
        if language in model.get("languages", []) or "all" in model.get("languages", [])
    ]


__all__ = [
    "TEANGA_MODEL_REGISTRY",
    "get_teanga_model",
    "list_teanga_models",
]
