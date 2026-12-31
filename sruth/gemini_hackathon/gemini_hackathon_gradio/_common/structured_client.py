"""gemini_hackathon_gradio._common.structured_client — 3-tier LLM client for the 5 Studios."""

from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.request
from typing import Any, Final

_log = logging.getLogger("structured_client")

T1_BASE_URL: Final[str] = os.environ.get("LITELLM_BASE_URL", "http://litellm:4000/v1")
T1_DEFAULT_MODEL: Final[str] = os.environ.get("LITELLM_MODEL", "gemini-4-neon-aistudio")
T1_API_KEY: Final[str] = os.environ.get("LITELLM_MASTER_KEY", os.environ.get("LITELLM_API_KEY", ""))

T2_BASE_URL: Final[str] = os.environ.get("UNSLOTH_BASE_URL", "http://127.0.0.1:8888/v1")
T2_MODEL: Final[str] = os.environ.get("UNSLOTH_MODEL", "unsloth/gemma-4-26B-A4B-it-GGUF")
T2_API_KEY: Final[str] = os.environ.get("UNSLOTH_API_KEY", "ollama")

T3_BASE_URL: Final[str] = os.environ.get("HF_INFERENCE_URL") or "https://router.huggingface.co/v1"
T3_FALLBACK_CHAIN: Final[tuple[str, ...]] = (
    "Qwen/Qwen2.5-7B-Instruct",
    "meta-llama/Llama-3.1-8B-Instruct",
    "google/gemma-2-9b-it",
)
T3_API_KEY: Final[str] = os.environ.get("HF_TOKEN", "")

_OPENAI_CHAT_PATH: Final[str] = "/chat/completions"


def get_client_config() -> dict[str, Any]:
    """Return the resolved 3-tier client config (for logging + UI display)."""
    return {
        "tier1_litellm": {
            "base_url": T1_BASE_URL,
            "model": T1_DEFAULT_MODEL,
            "key_set": bool(T1_API_KEY),
        },
        "tier2_unsloth": {
            "base_url": T2_BASE_URL,
            "model": T2_MODEL,
            "key_set": bool(T2_API_KEY),
        },
        "tier3_hf_inference": {
            "base_url": T3_BASE_URL,
            "fallback_chain": list(T3_FALLBACK_CHAIN),
            "key_set": bool(T3_API_KEY),
        },
    }


def _build_payload(
    messages: list[dict[str, str]],
    model: str,
    *,
    max_tokens: int = 4096,
    temperature: float = 0.1,
    response_format_json: bool = True,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if response_format_json:
        payload["response_format"] = {"type": "json_object"}
    return payload


def _post_json(url: str, payload: dict[str, Any], token: str, timeout: int) -> dict[str, Any]:
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body)


def _extract_message(payload: dict[str, Any]) -> str:
    try:
        return str(payload["choices"][0]["message"]["content"])
    except (KeyError, IndexError, TypeError) as e:
        raise ValueError(f"Malformed chat-completion response: {e}") from e


def _try_tier(
    tier_name: str,
    base_url: str,
    model: str,
    api_key: str,
    messages: list[dict[str, str]],
    *,
    max_tokens: int,
    temperature: float,
    timeout: int,
) -> tuple[str, str] | None:
    if not api_key and tier_name != "unsloth":
        _log.info("%s key not set; skipping tier %s", tier_name, tier_name)
        return None
    url = base_url.rstrip("/") + _OPENAI_CHAT_PATH
    payload = _build_payload(messages, model, max_tokens=max_tokens, temperature=temperature)
    try:
        start = time.time()
        resp = _post_json(url, payload, api_key, timeout)
        elapsed = time.time() - start
        _log.info("%s OK: %s (%.2fs)", tier_name, model, elapsed)
        return _extract_message(resp), model
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        _log.warning("%s failed: %s; falling through", tier_name, e)
        return None


def chat_complete(
    messages: list[dict[str, str]],
    *,
    max_tokens: int = 4096,
    temperature: float = 0.1,
    timeout: int = 60,
    max_model_retries: int = 1,
) -> tuple[str, str]:
    _ = max_model_retries
    last_err: Exception | None = None

    for tier_name, base_url, model, api_key in (
        ("tier1_litellm", T1_BASE_URL, T1_DEFAULT_MODEL, T1_API_KEY),
        ("tier2_unsloth", T2_BASE_URL, T2_MODEL, T2_API_KEY),
        ("tier3_hf_inference", T3_BASE_URL, T3_FALLBACK_CHAIN[0], T3_API_KEY),
    ):
        result = _try_tier(
            tier_name,
            base_url,
            model,
            api_key,
            messages,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=timeout,
        )
        if result is not None:
            return result
        last_err = RuntimeError(f"{tier_name} failed")

    raise RuntimeError(
        f"All 3 LLM tiers failed (LiteLLM + Unsloth Studio + HF Inference). Last error: {last_err}"
    )


def chat_complete_json(
    messages: list[dict[str, str]],
    *,
    max_tokens: int = 4096,
    temperature: float = 0.1,
) -> tuple[dict[str, Any], str]:
    text, model = chat_complete(messages, max_tokens=max_tokens, temperature=temperature)
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines)
    try:
        return json.loads(text), model
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned invalid JSON: {e}; text was: {text[:200]}") from e
