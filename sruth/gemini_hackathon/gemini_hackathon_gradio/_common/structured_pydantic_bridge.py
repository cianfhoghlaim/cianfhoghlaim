"""gemini_hackathon_gradio._common.structured_pydantic_bridge — Pydantic v2 structured JSON extraction bridge."""

from __future__ import annotations

import logging
import re
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

_log = logging.getLogger("structured_pydantic_bridge")

T = TypeVar("T", bound=BaseModel)


def mirror_structured_schema(model_cls: type[T]) -> dict[str, Any]:
    """Generate the JSON Schema dict from a Pydantic v2 model."""
    return model_cls.model_json_schema()


def pydantic_to_structured_prompt_hint(model_cls: type[T]) -> str:
    """Return a compact human-readable schema description for the LLM prompt."""
    schema = mirror_structured_schema(model_cls)
    lines: list[str] = []
    for field_name, field_info in schema.get("properties", {}).items():
        required = field_name in schema.get("required", [])
        type_str = field_info.get("type", "any")
        desc = field_info.get("description", "")
        line = f"- {field_name} ({type_str}"
        if required:
            line += ", required"
        line += ")"
        if desc:
            line += f": {desc}"
        lines.append(line)
    return "\n".join(lines)


def extract_via_llm(
    model_cls: type[T],
    messages: list[dict[str, str]],
    *,
    timeout: int = 60,
    temperature: float = 0.1,
) -> T | None:
    """Call the 3-tier LLM and parse the response into a Pydantic model."""
    _ = timeout
    schema_hint = pydantic_to_structured_prompt_hint(model_cls)
    sys_prompt = (
        "You are an expert extractor. From the input below, extract every "
        "field in the return type. Return ONLY valid JSON (no markdown "
        "wrapping, no preamble) matching this schema:\n\n"
        f"{schema_hint}\n"
    )
    full_messages = [{"role": "system", "content": sys_prompt}, *messages]
    try:
        from .structured_client import chat_complete_json

        parsed, _model = chat_complete_json(full_messages, temperature=temperature)
    except Exception as e:
        _log.warning("LLM extraction failed: %s", e)
        return None
    try:
        return model_cls.model_validate(parsed)
    except ValidationError as e:
        _log.warning("LLM JSON did not match schema: %s; raw: %s", e, parsed)
        return None


def fallback_regex(model_cls: type[T], text: str) -> T | None:
    """Last-resort offline extraction using conservative regex heuristics."""
    schema = mirror_structured_schema(model_cls)
    candidates: dict[str, Any] = {}
    for field_name, _field_info in schema.get("properties", {}).items():
        for pat in (
            rf"{re.escape(field_name)}\s*[:=]\s*[\"']?([^\"'\n,]+)",
            rf"\"{re.escape(field_name)}\"\s*:\s*[\"']?([^\"'\n,]+)",
        ):
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                candidates[field_name] = m.group(1).strip().strip("\"' ")
                break
    try:
        return model_cls.model_validate(candidates)
    except ValidationError:
        return None


def extract_with_fallback(
    model_cls: type[T],
    messages: list[dict[str, str]],
    raw_text: str,
    *,
    timeout: int = 60,
) -> T | None:
    """Try LLM first; fall back to regex on raw_text if LLM fails."""
    record = extract_via_llm(model_cls, messages, timeout=timeout)
    if record is not None:
        return record
    return fallback_regex(model_cls, raw_text)


__all__ = [
    "extract_via_llm",
    "extract_with_fallback",
    "fallback_regex",
    "mirror_structured_schema",
    "pydantic_to_structured_prompt_hint",
]
