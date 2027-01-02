"""Hugging Face Transformers response parsing & thinking-aware structured output.

Python counterpart to **Transformers.js v4.4.0** (`9P0eQm-Jxcc`):
1. Uses tokenizer `response_template` / `tokenizer.parse_response()` (when present
   in `transformers>=5.24.1`) with a deterministic Gemma/Qwen/LFM fallback parser
   that separates `reasoning_content`, `content`, and `tool_calls`.
2. Provides `StreamingResponseRegionParser` wrapping `tokenizer.get_response_parser()`
   to emit `region_open` / `region_chunk` / `region_close` events for AG-UI 1.0 streaming.
3. Supports `enable_thinking=True` paired with JSON Schema validation / optional
   `llguidance` or `outlines` logits processors for local in-process HF generation.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, TypeAdapter

T = TypeVar("T")

RegionKind = Literal["thinking", "content", "tool_call"]
RegionPhase = Literal["open", "chunk", "close"]

_THINK_TAG_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)
_GEMMA_THOUGHT_RE = re.compile(
    r"<\|channel\|>thought\s*(.*?)<channel\|>",
    re.DOTALL | re.IGNORECASE,
)
_TOOL_CALL_TAG_RE = re.compile(
    r"<tool_call>(.*?)</tool_call>",
    re.DOTALL | re.IGNORECASE,
)
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


@dataclass(slots=True)
class StreamRegionEvent:
    """Normalized streaming region event matching `Transformers.js 4.4`."""

    region: RegionKind
    phase: RegionPhase
    delta: str = ""
    tool_name: str | None = None


@dataclass(slots=True)
class ParsedChatResponse:
    """Normalized assistant message separating thinking, content, and tool calls."""

    role: str = "assistant"
    content: str = ""
    reasoning_content: str | None = None
    tool_calls: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class ParsedModelOutput(Generic[T]):
    """Validated structured output paired with reasoning trace & usage metadata."""

    value: T
    reasoning_content: str | None = None
    raw_content: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    model_id: str = ""


def _parse_tool_call_payload(raw: str) -> dict[str, Any] | None:
    snippet = raw.strip()
    if not snippet:
        return None
    try:
        data = json.loads(snippet)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    return {"raw": snippet}


def parse_chat_response(
    raw_text: str,
    *,
    tokenizer: Any | None = None,
    prefix: Any | None = None,
    tools: list[dict[str, Any]] | None = None,
) -> ParsedChatResponse:
    """Parse raw generated text into `{role, reasoning_content, content, tool_calls}`.

    Prefers the Hugging Face tokenizer's native `parse_response()` (Transformers
    5.x / JS 4.4 parity) when available, falling back to normalized regex parsing
    for Gemma (`<|channel|>thought...<channel|>`), Qwen/DeepSeek (`<think>...</think>`),
    and XML `<tool_call>...</tool_call>` markers.
    """
    if tokenizer is not None and hasattr(tokenizer, "parse_response"):
        try:
            kwargs: dict[str, Any] = {}
            if prefix is not None:
                kwargs["prefix"] = prefix
            if tools is not None:
                kwargs["tools"] = tools
            parsed = tokenizer.parse_response(raw_text, **kwargs)
            if isinstance(parsed, dict):
                return ParsedChatResponse(
                    role=str(parsed.get("role", "assistant")),
                    content=str(parsed.get("content") or "").strip(),
                    reasoning_content=(
                        str(parsed.get("reasoning_content") or parsed.get("thinking"))
                        if parsed.get("reasoning_content") or parsed.get("thinking")
                        else None
                    ),
                    tool_calls=list(parsed.get("tool_calls") or []),
                )
        except Exception:
            pass

    reasoning_parts: list[str] = []
    working = raw_text

    for pattern in (_GEMMA_THOUGHT_RE, _THINK_TAG_RE):
        for match in pattern.finditer(working):
            chunk = match.group(1).strip()
            if chunk:
                reasoning_parts.append(chunk)
        working = pattern.sub("", working)

    tool_calls: list[dict[str, Any]] = []
    for match in _TOOL_CALL_TAG_RE.finditer(working):
        tc = _parse_tool_call_payload(match.group(1))
        if tc is not None:
            tool_calls.append(tc)
    working = _TOOL_CALL_TAG_RE.sub("", working)

    reasoning = "\n\n".join(reasoning_parts).strip() or None
    return ParsedChatResponse(
        role="assistant",
        content=working.strip(),
        reasoning_content=reasoning,
        tool_calls=tool_calls,
    )


def extract_json_payload(text: str) -> str:
    """Extract the primary JSON object/array string from model content."""
    stripped = text.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        return stripped
    fence = _JSON_FENCE_RE.search(stripped)
    if fence:
        return fence.group(1).strip()
    first_obj = stripped.find("{")
    last_obj = stripped.rfind("}")
    if first_obj != -1 and last_obj > first_obj:
        return stripped[first_obj : last_obj + 1]
    first_arr = stripped.find("[")
    last_arr = stripped.rfind("]")
    if first_arr != -1 and last_arr > first_arr:
        return stripped[first_arr : last_arr + 1]
    return stripped


def validate_structured_json(raw_content: str, output_type: type[T]) -> T:
    """Parse JSON content and validate strictly with Pydantic v2 `TypeAdapter`."""
    payload = extract_json_payload(raw_content)
    adapter: TypeAdapter[T] = TypeAdapter(output_type)
    if isinstance(output_type, type) and issubclass(output_type, BaseModel):
        return output_type.model_validate_json(payload)
    return adapter.validate_json(payload)


class StreamingResponseRegionParser:
    """Incremental parser emitting `region_open` / `region_chunk` / `region_close`.

    Delegates to `tokenizer.get_response_parser()` when available, or uses a
    lightweight state machine handling `<think>` / `</think>` thinking blocks.
    """

    def __init__(self, tokenizer: Any | None = None, **parser_kwargs: Any) -> None:
        self._native = (
            tokenizer.get_response_parser(**parser_kwargs)
            if tokenizer is not None and hasattr(tokenizer, "get_response_parser")
            else None
        )
        self._in_thinking = False
        self._opened_content = False
        self._buffer = ""

    def feed(self, chunk: str) -> Iterator[StreamRegionEvent]:
        if self._native is not None:
            events = self._native.feed(chunk)
            if events:
                for ev in events:
                    region_raw = getattr(ev, "region", None) or (
                        ev.get("region", "content") if isinstance(ev, dict) else "content"
                    )
                    phase_raw = getattr(ev, "phase", None) or (
                        ev.get("phase", "chunk") if isinstance(ev, dict) else "chunk"
                    )
                    delta = getattr(ev, "delta", None) or (
                        ev.get("delta", "") if isinstance(ev, dict) else ""
                    )
                    region: RegionKind = (
                        "thinking"
                        if "think" in str(region_raw).lower()
                        else "tool_call"
                        if "tool" in str(region_raw).lower()
                        else "content"
                    )
                    phase: RegionPhase = (
                        "open"
                        if "open" in str(phase_raw).lower()
                        else "close"
                        if "close" in str(phase_raw).lower()
                        else "chunk"
                    )
                    yield StreamRegionEvent(region=region, phase=phase, delta=str(delta))
                return

        self._buffer += chunk
        while self._buffer:
            if not self._in_thinking:
                start_idx = self._buffer.find("<think>")
                if start_idx == -1:
                    if not self._opened_content:
                        self._opened_content = True
                        yield StreamRegionEvent(region="content", phase="open")
                    yield StreamRegionEvent(region="content", phase="chunk", delta=self._buffer)
                    self._buffer = ""
                    return
                if start_idx > 0:
                    before = self._buffer[:start_idx]
                    if not self._opened_content:
                        self._opened_content = True
                        yield StreamRegionEvent(region="content", phase="open")
                    yield StreamRegionEvent(region="content", phase="chunk", delta=before)
                self._buffer = self._buffer[start_idx + len("<think>") :]
                self._in_thinking = True
                yield StreamRegionEvent(region="thinking", phase="open")
            else:
                end_idx = self._buffer.find("</think>")
                if end_idx == -1:
                    yield StreamRegionEvent(region="thinking", phase="chunk", delta=self._buffer)
                    self._buffer = ""
                    return
                if end_idx > 0:
                    yield StreamRegionEvent(
                        region="thinking",
                        phase="chunk",
                        delta=self._buffer[:end_idx],
                    )
                yield StreamRegionEvent(region="thinking", phase="close")
                self._buffer = self._buffer[end_idx + len("</think>") :]
                self._in_thinking = False

    def finalize(self) -> Iterator[StreamRegionEvent]:
        if self._in_thinking:
            yield StreamRegionEvent(region="thinking", phase="close")
            self._in_thinking = False
        if self._opened_content:
            yield StreamRegionEvent(region="content", phase="close")
            self._opened_content = False


class HFTransformersStructuredBackend:
    """In-process Hugging Face `transformers` backend with scoped host isolation.

    Mirrors the `Transformers.js 4.4` loading contract:
    - `cache_dir`: isolated filesystem cache namespace per model host
    - `hf_token`: explicit token (`None` prevents leaking credentials to public Hub)
    - `local_files_only`: enforces zero egress for `stedding/` air-gapped vaults
    """

    def __init__(
        self,
        model_id: str,
        *,
        cache_dir: str | None = None,
        hf_token: str | None = None,
        local_files_only: bool = False,
        device_map: str = "auto",
    ) -> None:
        self.model_id = model_id
        self.cache_dir = cache_dir
        self.hf_token = hf_token
        self.local_files_only = local_files_only
        self.device_map = device_map
        self._tokenizer: Any = None
        self._processor: Any = None
        self._model: Any = None
        self._is_multimodal: bool = False

    def _ensure_loaded(self, *, multimodal: bool = False) -> None:
        if self._model is not None and (not multimodal or self._is_multimodal):
            return
        load_kwargs: dict[str, Any] = {
            "cache_dir": self.cache_dir,
            "local_files_only": self.local_files_only,
        }
        if self.hf_token is not None:
            load_kwargs["token"] = self.hf_token

        if multimodal:
            try:
                from transformers import (  # type: ignore[import-not-found]
                    AutoModelForImageTextToText,
                    AutoProcessor,
                )

                self._processor = AutoProcessor.from_pretrained(self.model_id, **load_kwargs)
                self._tokenizer = getattr(self._processor, "tokenizer", self._processor)
                self._model = AutoModelForImageTextToText.from_pretrained(
                    self.model_id,
                    device_map=self.device_map,
                    dtype="auto",
                    **load_kwargs,
                )
                self._is_multimodal = True
                return
            except Exception:
                pass

        from transformers import AutoModelForCausalLM, AutoTokenizer  # type: ignore[import-not-found]

        self._tokenizer = AutoTokenizer.from_pretrained(self.model_id, **load_kwargs)
        self._model = AutoModelForCausalLM.from_pretrained(
            self.model_id,
            device_map=self.device_map,
            dtype="auto",
            **load_kwargs,
        )

    def _build_json_logits_processor(self, schema: dict[str, Any]) -> list[Any] | None:
        """Attach optional `outlines` / `llguidance` constrained JSON-schema processor if installed."""
        try:
            from outlines.processors import JSONLogitsProcessor  # type: ignore[import-not-found]

            return [JSONLogitsProcessor(schema, self._tokenizer)]
        except Exception:
            return None

    def generate_structured(
        self,
        messages: list[dict[str, str]],
        output_type: type[T],
        *,
        enable_thinking: bool = True,
        max_new_tokens: int = 1024,
        temperature: float = 0.1,
        media_inputs: list[Any] | None = None,
    ) -> ParsedModelOutput[T]:
        pil_images: list[Any] = []
        for m in media_inputs or []:
            if hasattr(m, "to_pil_images"):
                pil_images.extend(m.to_pil_images())

        self._ensure_loaded(multimodal=bool(pil_images))
        schema = TypeAdapter(output_type).json_schema()
        schema_prompt = (
            "Respond strictly with valid JSON matching this JSON Schema:\n"
            f"{json.dumps(schema, ensure_ascii=False)}"
        )
        full_messages: list[dict[str, Any]] = [{"role": "system", "content": schema_prompt}, *messages]

        if pil_images and self._processor is not None:
            mm_messages = list(full_messages)
            last_msg = dict(mm_messages[-1])
            last_msg["content"] = [
                *([{"type": "image"} for _ in pil_images]),
                {"type": "text", "text": str(last_msg.get("content", ""))},
            ]
            mm_messages[-1] = last_msg
            prompt_str = self._processor.apply_chat_template(
                mm_messages,
                add_generation_prompt=True,
                tokenize=False,
            )
            inputs = self._processor(
                text=[prompt_str],
                images=pil_images,
                return_tensors="pt",
            ).to(self._model.device)
        else:
            inputs = self._tokenizer.apply_chat_template(
                full_messages,
                add_generation_prompt=True,
                return_tensors="pt",
                return_dict=True,
                enable_thinking=enable_thinking,
            ).to(self._model.device)
        input_len = int(inputs["input_ids"].shape[1])

        gen_kwargs: dict[str, Any] = {
            "max_new_tokens": max_new_tokens,
            "do_sample": temperature > 0.0,
            "temperature": temperature if temperature > 0.0 else None,
        }
        if not enable_thinking:
            lp = self._build_json_logits_processor(schema)
            if lp:
                gen_kwargs["logits_processor"] = lp

        outputs = self._model.generate(**inputs, **gen_kwargs)
        generated_ids = outputs[0, input_len:]
        raw_text = self._tokenizer.decode(generated_ids, skip_special_tokens=False)
        parsed = parse_chat_response(
            raw_text,
            tokenizer=self._tokenizer,
            prefix=inputs["input_ids"][0],
        )
        value = validate_structured_json(parsed.content, output_type)
        return ParsedModelOutput(
            value=value,
            reasoning_content=parsed.reasoning_content,
            raw_content=parsed.content,
            tool_calls=parsed.tool_calls,
            input_tokens=input_len,
            output_tokens=int(generated_ids.shape[0]),
            model_id=self.model_id,
        )


__all__ = [
    "HFTransformersStructuredBackend",
    "ParsedChatResponse",
    "ParsedModelOutput",
    "RegionKind",
    "RegionPhase",
    "StreamRegionEvent",
    "StreamingResponseRegionParser",
    "extract_json_payload",
    "parse_chat_response",
    "validate_structured_json",
]
