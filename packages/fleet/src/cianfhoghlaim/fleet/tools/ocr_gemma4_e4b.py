"""ocr_gemma4_e4b — Unsloth Studio Gemma 4 E4B fast local OCR/VLM tool.

Primary lightweight OCR/VLM tool calling Unsloth Studio (`UNSLOTH_BASE_URL`,
default `http://localhost:8888/v1`) with `gemma-4-e4b` resolved via
`cianfhoghlaim.model_registry.MODEL_REGISTRY`, with automatic LiteLLM fallback.
"""

from __future__ import annotations

import base64
import os
from typing import Any

import httpx

from cianfhoghlaim.model_registry import MODEL_REGISTRY


def _chat_completions_url(base_url: str) -> str:
    cleaned = base_url.rstrip("/")
    return f"{cleaned}/chat/completions" if cleaned.endswith("/v1") else f"{cleaned}/v1/chat/completions"


async def ocr_gemma4_e4b(file_path: str, languages: list[str] | None = None) -> dict[str, Any]:
    """OCR a PDF or image using Gemma 4 E4B via Unsloth Studio (`UNSLOTH_BASE_URL`), with LiteLLM fallback."""
    if languages is None:
        languages = ["en"]

    with open(file_path, "rb") as fh:
        b64_pdf = base64.b64encode(fh.read()).decode("ascii")

    unsloth_url = os.environ.get("UNSLOTH_BASE_URL", "http://localhost:8888/v1")
    unsloth_key = os.environ.get("UNSLOTH_API_KEY", "unsloth")
    litellm_url = os.environ.get("LITELLM_BASE_URL", os.environ.get("LITELLM_URL", "http://localhost:4000/v1"))
    litellm_key = os.environ.get("LITELLM_API_KEY", os.environ.get("LITELLM_MASTER_KEY", "sk-litellm"))
    timeout_seconds = int(os.environ.get("OCR_TIMEOUT_SECONDS", "300"))

    model_id = MODEL_REGISTRY.resolve("text_llm", "fallback_light")  # gemma-4-e4b
    entry = MODEL_REGISTRY.get(model_id)
    litellm_model_id = (entry.litellm_alias if entry and entry.litellm_alias else None) or f"local/unsloth/{model_id}"

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": f"Extract all text from this document. Languages: {','.join(languages)}.",
                },
                {"type": "file_b64", "data": b64_pdf, "media_type": "application/pdf"},
            ],
        }
    ]

    attempts = [
        (_chat_completions_url(unsloth_url), unsloth_key, model_id, "unsloth_studio"),
        (_chat_completions_url(litellm_url), litellm_key, litellm_model_id, "litellm"),
    ]

    last_exc: Exception | None = None
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        for url, api_key, target_model, backend_name in attempts:
            try:
                resp = await client.post(
                    url,
                    json={
                        "model": target_model,
                        "messages": messages,
                        "max_tokens": 8192,
                        "temperature": 0.0,
                    },
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                return {
                    "text": text,
                    "model": target_model,
                    "backend": backend_name,
                    "regions": [{"page": 0, "bbox": [0, 0, 0, 0], "confidence": 1.0, "text": text}],
                }
            except Exception as exc:  # noqa: BLE001
                last_exc = exc

    assert last_exc is not None
    raise last_exc


__all__ = ["ocr_gemma4_e4b"]
