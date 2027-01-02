"""3-tier `StructuredClientRegistry` and `@structured_extractor` runtime."""
from __future__ import annotations

import asyncio
import concurrent.futures
import functools
import inspect
import json
import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Generic, TypeVar

from jinja2 import Template
from pydantic import TypeAdapter
from pydantic_core import from_json as _pydantic_from_json

from cianfhoghlaim.model_registry.offline_registry import (
    is_offline_mode,
    is_zone_b_private,
)

from .base import BinaryMediaInput
from .collector import ExtractionCallRecord, ExtractionCollector, ExtractionUsage
from .hf_response_parser import (
    HFTransformersStructuredBackend,
    parse_chat_response,
    validate_structured_json,
)

T = TypeVar("T")

_DEFAULT_TIER1_MODEL = "gemini-4-neon-aistudio"
_DEFAULT_TIER1_STRONG = "gemini-4-carbon-aistudio"
_DEFAULT_TIER1_FAST = "gemini-4-hydrogen-aistudio"
_DEFAULT_TIER2_VERTEX = "gemini-3.5-flash"
_DEFAULT_TIER3_LOCAL = "unsloth/gemma-4-26B-A4B-it-GGUF"
_DEFAULT_TIER3_LIGHT = "unsloth/gemma-4-E4B-it-GGUF"


@dataclass(slots=True)
class ClientEndpointSpec:
    """Single model endpoint configuration inside a fallback chain."""

    name: str
    backend: str  # "google_ai_ultra" | "vertex_ai" | "openai_compatible" | "hf_transformers"
    model: str
    base_url: str | None = None
    api_key_env: str | None = None
    temperature: float = 0.2
    cache_dir: str | None = None
    local_files_only: bool = False


@dataclass(slots=True)
class StructuredClientRegistry:
    """3-tier runtime client registry (Google AI Ultra -> Vertex AI -> Local Unsloth/HF)."""

    primary: str = "Primary"
    offline_only: bool = False
    source_path: str | None = None
    clients: dict[str, list[ClientEndpointSpec]] = field(default_factory=dict)

    def list_clients(self) -> list[str]:
        if self.clients:
            return sorted(self.clients.keys())
        return ["Emergency", "Fallback", "LastResort", "Primary"]

    def resolve_chain(self, client_name: str | None = None) -> list[ClientEndpointSpec]:
        key = client_name or self.primary
        if key in self.clients:
            chain = list(self.clients[key])
        else:
            chain = _default_chain_for(key)

        effective_offline = (
            self.offline_only
            or is_offline_mode(self.source_path)
            or (self.source_path is not None and is_zone_b_private(self.source_path))
        )
        if effective_offline:
            local_base = _resolve_unsloth_base_url()
            local_model = os.environ.get("UNSLOTH_MODEL", _DEFAULT_TIER3_LOCAL)
            light_model = os.environ.get("UNSLOTH_VISION_MODEL", _DEFAULT_TIER3_LIGHT)
            return [
                ClientEndpointSpec(
                    name="UnslothGemma4",
                    backend="openai_compatible",
                    model=light_model if "vision" in key.lower() or "light" in key.lower() else local_model,
                    base_url=local_base,
                    api_key_env="UNSLOTH_API_KEY",
                    temperature=0.1,
                    local_files_only=True,
                ),
                ClientEndpointSpec(
                    name="HFTransformersLocalFallback",
                    backend="hf_transformers",
                    model=os.environ.get("HF_LOCAL_MODEL_ID", "google/gemma-4-E4B-it"),
                    cache_dir=os.environ.get("HF_LOCAL_CACHE_DIR", "./stedding/models/hf-local"),
                    local_files_only=True,
                    temperature=0.1,
                ),
            ]
        return chain


def _resolve_unsloth_base_url() -> str:
    raw = os.environ.get("UNSLOTH_BASE_URL", "http://localhost:8888/v1")
    in_docker = Path("/.dockerenv").exists() or os.environ.get("IN_DOCKER") == "1"
    if not in_docker:
        return raw.replace("host.docker.internal", "localhost")
    return raw


def _default_chain_for(client_name: str) -> list[ClientEndpointSpec]:
    lower = client_name.lower()
    is_vision = "vision" in lower or "ocr" in lower or "particle" in lower or "scene" in lower
    if "offline" in lower or "unsloth" in lower or "vault" in lower:
        local_model = (
            os.environ.get("UNSLOTH_VISION_MODEL", _DEFAULT_TIER3_LIGHT)
            if is_vision or "light" in lower or "e4b" in lower
            else os.environ.get("UNSLOTH_MODEL", _DEFAULT_TIER3_LOCAL)
        )
        return [
            ClientEndpointSpec(
                name="UnslothGemma4",
                backend="openai_compatible",
                model=local_model,
                base_url=_resolve_unsloth_base_url(),
                api_key_env="UNSLOTH_API_KEY",
                temperature=0.1,
                local_files_only=True,
            ),
            ClientEndpointSpec(
                name="HFTransformersLocalFallback",
                backend="hf_transformers",
                model=os.environ.get("HF_LOCAL_MODEL_ID", "google/gemma-4-E4B-it"),
                cache_dir=os.environ.get("HF_LOCAL_CACHE_DIR", "./stedding/models/hf-local"),
                local_files_only=True,
                temperature=0.1,
            ),
        ]

    tier1_model = (
        os.environ.get("GEMINI_STRONG_MODEL", _DEFAULT_TIER1_STRONG)
        if "strong" in lower or "carbon" in lower
        else os.environ.get("GEMINI_FAST_MODEL", _DEFAULT_TIER1_FAST)
        if "fast" in lower or "lite" in lower or "hydrogen" in lower or "haiku" in lower
        else os.environ.get("GEMINI_PRIMARY_MODEL", _DEFAULT_TIER1_MODEL)
    )
    tier3_local_model = (
        os.environ.get("UNSLOTH_VISION_MODEL", _DEFAULT_TIER3_LIGHT)
        if is_vision
        else os.environ.get("UNSLOTH_MODEL", _DEFAULT_TIER3_LOCAL)
    )
    return [
        ClientEndpointSpec(
            name=f"GoogleAIUltra:{tier1_model}",
            backend="google_ai_ultra",
            model=tier1_model,
            base_url="https://generativelanguage.googleapis.com/v1beta/openai",
            api_key_env="GEMINI_API_KEY",
            temperature=0.2,
        ),
        ClientEndpointSpec(
            name="VertexGemini35Flash",
            backend="vertex_ai",
            model=os.environ.get("GEMINI_MODEL", _DEFAULT_TIER2_VERTEX),
            temperature=0.2,
        ),
        ClientEndpointSpec(
            name="UnslothGemma4",
            backend="openai_compatible",
            model=tier3_local_model,
            base_url=_resolve_unsloth_base_url(),
            api_key_env="UNSLOTH_API_KEY",
            temperature=0.1,
        ),
    ]


class _ExtractorRegistry:
    """Global registry of all `@structured_extractor` callables."""

    def __init__(self) -> None:
        self._items: dict[str, ExtractorCallable[Any]] = {}

    def register(self, extractor: ExtractorCallable[Any]) -> None:
        self._items[extractor.name] = extractor

    def get(self, name: str) -> ExtractorCallable[Any] | None:
        return self._items.get(name)

    def __getattr__(self, name: str) -> ExtractorCallable[Any]:
        if name in self._items:
            return self._items[name]
        raise AttributeError(f"Structured extractor {name!r} is not registered")

    def list_names(self) -> list[str]:
        return sorted(self._items)

    def __contains__(self, name: object) -> bool:
        return name in self._items

    def __len__(self) -> int:
        return len(self._items)


EXTRACTORS = _ExtractorRegistry()


@functools.lru_cache(maxsize=1024)
def _get_type_adapter(output_type: type[Any]) -> TypeAdapter[Any]:
    """Memoize `TypeAdapter` instances to avoid repeated schema compilation."""
    adapter = TypeAdapter(output_type)
    try:
        adapter.json_schema()
    except Exception:
        try:
            from schemas_src import types as st

            adapter.rebuild(force=True, _types_namespace=vars(st))
        except Exception:
            pass
    return adapter


def stream_partial_json(buffer: str, output_type: type[Any] | None = None) -> Any:
    """Parse an incomplete streaming JSON buffer via `pydantic_core.from_json`.

    Enables progressive AG-UI partial object emission with zero regex hacks.
    """
    raw = buffer.strip()
    if not raw:
        return None
    try:
        parsed = _pydantic_from_json(raw, allow_partial="trailing-strings")
    except ValueError:
        return None
    if output_type is not None:
        try:
            return _get_type_adapter(output_type).validate_python(parsed)
        except Exception:
            return parsed
    return parsed


def _run_google_genai_native_sync(
    spec: ClientEndpointSpec,
    prompt_text: str,
    output_type: type[T],
    *,
    enable_thinking: bool = False,
    media_inputs: list[BinaryMediaInput] | None = None,
) -> tuple[T, ExtractionCallRecord]:
    """Run Tier 1 (AI Studio) or Tier 2 (Vertex AI) via native `google-genai` SDK.

    Uses `GenerateContentConfig(response_mime_type="application/json", response_json_schema=...)`
    and native `ThinkingConfig(include_thoughts=enable_thinking)`.
    """
    from google import genai  # type: ignore[import-not-found]
    from google.genai import types  # type: ignore[import-not-found]

    start = time.perf_counter()
    if spec.backend == "vertex_ai":
        client = genai.Client(vertexai=True)
    else:
        api_key = os.environ.get(spec.api_key_env or "GEMINI_API_KEY", "")
        if not api_key:
            raise RuntimeError(f"Missing API key env {spec.api_key_env or 'GEMINI_API_KEY'}")
        client = genai.Client(api_key=api_key)

    json_schema = _get_type_adapter(output_type).json_schema()
    config_kwargs: dict[str, Any] = {
        "response_mime_type": "application/json",
        "response_json_schema": json_schema,
        "temperature": spec.temperature,
    }
    if enable_thinking and hasattr(types, "ThinkingConfig"):
        config_kwargs["thinking_config"] = types.ThinkingConfig(include_thoughts=True)

    contents: Any = (
        [prompt_text, *(m.to_genai_part() for m in media_inputs)]
        if media_inputs
        else prompt_text
    )
    response = client.models.generate_content(
        model=spec.model,
        contents=contents,
        config=types.GenerateContentConfig(**config_kwargs),
    )

    thinking_parts: list[str] = []
    text_parts: list[str] = []
    candidates = getattr(response, "candidates", None) or []
    for cand in candidates:
        content = getattr(cand, "content", None)
        for part in getattr(content, "parts", None) or []:
            part_text = getattr(part, "text", None)
            if not part_text:
                continue
            if getattr(part, "thought", False):
                thinking_parts.append(part_text)
            else:
                text_parts.append(part_text)

    raw_content = "".join(text_parts) or (getattr(response, "text", "") or "")
    value = _get_type_adapter(output_type).validate_json(raw_content) if text_parts else validate_structured_json(raw_content, output_type)
    usage = getattr(response, "usage_metadata", None)
    duration_ms = (time.perf_counter() - start) * 1000.0
    return (
        value,
        ExtractionCallRecord(
            extractor_name="",
            model_id=spec.model,
            backend=spec.backend,
            usage=ExtractionUsage(
                input_tokens=int(getattr(usage, "prompt_token_count", 0) or 0),
                output_tokens=int(getattr(usage, "candidates_token_count", 0) or 0),
            ),
            reasoning_content="\n".join(thinking_parts) or None,
            raw_llm_response=raw_content,
            http_response="200",
            duration_ms=duration_ms,
        ),
    )


def _run_openai_compat_sync(
    spec: ClientEndpointSpec,
    prompt_text: str,
    output_type: type[T],
    *,
    enable_thinking: bool = False,
    media_inputs: list[BinaryMediaInput] | None = None,
) -> tuple[T, ExtractionCallRecord]:
    import httpx

    start = time.perf_counter()
    base = (spec.base_url or "http://localhost:8888/v1").rstrip("/")
    api_key = (
        os.environ.get(spec.api_key_env, "")
        if spec.api_key_env
        else os.environ.get("UNSLOTH_API_KEY", "local-unsloth")
    )
    if spec.backend == "google_ai_ultra" and not api_key:
        raise RuntimeError(f"Missing API key env {spec.api_key_env or 'GEMINI_API_KEY'}")
    schema = _get_type_adapter(output_type).json_schema()
    schema_name = getattr(output_type, "__name__", "StructuredOutput")
    sys_msg = (
        "Extract structured JSON matching this JSON Schema exactly. "
        "Return valid JSON only for the final answer.\n"
        f"{json.dumps(schema, ensure_ascii=False)}"
    )
    image_parts: list[dict[str, Any]] = []
    for media in media_inputs or []:
        image_parts.extend(media.to_openai_content_parts())
    user_content: Any = (
        [{"type": "text", "text": prompt_text}, *image_parts]
        if image_parts
        else prompt_text
    )
    payload: dict[str, Any] = {
        "model": spec.model,
        "messages": [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_content},
        ],
        "temperature": spec.temperature,
        "max_tokens": 4096,
    }
    if spec.backend != "google_ai_ultra":
        payload["chat_template_kwargs"] = {"enable_thinking": enable_thinking}
    if not enable_thinking:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": schema_name,
                "strict": True,
                "schema": schema,
            },
        }
    headers = {"Authorization": f"Bearer {api_key or 'local-unsloth'}"}
    with httpx.Client(timeout=180.0) as client:
        resp = client.post(f"{base}/chat/completions", json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    msg_obj = data["choices"][0]["message"]
    raw_content = str(msg_obj.get("content") or "")
    server_reasoning = msg_obj.get("reasoning_content")
    parsed = parse_chat_response(raw_content)
    value = validate_structured_json(parsed.content, output_type)
    usage = data.get("usage") or {}
    duration_ms = (time.perf_counter() - start) * 1000.0
    return (
        value,
        ExtractionCallRecord(
            extractor_name="",
            model_id=spec.model,
            backend=spec.backend,
            usage=ExtractionUsage(
                input_tokens=int(usage.get("prompt_tokens") or 0),
                output_tokens=int(usage.get("completion_tokens") or 0),
            ),
            reasoning_content=str(server_reasoning) if server_reasoning else parsed.reasoning_content,
            raw_llm_response=raw_content,
            http_response=str(resp.status_code),
            duration_ms=duration_ms,
        ),
    )


def _emit_logfire_call(
    *,
    extractor_name: str,
    rec: ExtractionCallRecord,
    schema_name: str,
    thinking_enabled: bool,
    source_path: str | None,
) -> None:
    airgapped = is_offline_mode(source_path) or (
        source_path is not None and is_zone_b_private(source_path)
    )
    try:
        from cianfhoghlaim.observability.logfire_config import log_llm_call

        log_llm_call(
            model=rec.model_id,
            backend=rec.backend,
            input_tokens=rec.usage.input_tokens,
            output_tokens=rec.usage.output_tokens,
            duration_ms=rec.duration_ms,
            schema_name=f"{extractor_name}:{schema_name}",
            thinking_enabled=thinking_enabled,
            source_path=source_path,
            status="ok",
        )
    except Exception:
        pass

    # Structured JSON log line (picked up by Dozzle with correlated trace_id/span_id)
    try:
        from cianfhoghlaim.observability.logging import get_logger as _get_obs_logger

        _get_obs_logger("structured_output").info(
            "structured_output.extract",
            extractor=extractor_name,
            schema=schema_name,
            model=rec.model_id,
            backend=rec.backend,
            input_tokens=rec.usage.input_tokens,
            output_tokens=rec.usage.output_tokens,
            duration_ms=round(rec.duration_ms, 2),
            airgapped=airgapped,
        )
    except Exception:
        pass

    # Optional MLflow 3.18 run/metric logging (`cianfhoghlaim-structured-output`) for Zone-A runs
    if not airgapped and os.environ.get("CIANFHOGHLAIM_EXTRACTOR_LOG_MLFLOW", "").lower() in {
        "1",
        "true",
        "yes",
    }:
        try:
            from cianfhoghlaim.observability.mlflow_config import mlflow_run

            with mlflow_run(
                run_name=f"extract:{extractor_name}",
                tags={"extractor": extractor_name, "schema": schema_name, "backend": rec.backend},
                nested=True,
            ) as run:
                if run is not None:
                    import mlflow  # type: ignore[import-untyped]

                    mlflow.log_metrics(
                        {
                            "duration_ms": float(rec.duration_ms),
                            "input_tokens": float(rec.usage.input_tokens),
                            "output_tokens": float(rec.usage.output_tokens),
                        }
                    )
        except Exception:
            pass


class _JinjaRoleShim:
    """Safe compatibility shim for templates containing legacy `{{ _.role(...) }}`."""

    @staticmethod
    def role(_name: str = "user") -> str:
        return ""


class _JinjaCtxShim:
    """Safe compatibility shim for templates containing `{{ ctx.output_format(...) }}`."""

    def __init__(self, output_type: type[Any]) -> None:
        self._output_type = output_type

    def output_format(self, **_kwargs: Any) -> str:
        schema = _get_type_adapter(self._output_type).json_schema()
        return f"Respond with valid JSON matching schema: {json.dumps(schema, ensure_ascii=False)}"

    def __str__(self) -> str:
        return self.output_format()


def _collect_media_inputs(value: Any, out: list[BinaryMediaInput]) -> Any:
    """Extract `BinaryMediaInput` objects while replacing them with descriptive placeholders for text rendering."""
    if isinstance(value, BinaryMediaInput):
        out.append(value)
        src = value.source_url or f"<{value.__class__.__name__} ({value.media_type})>"
        return f"[Attached {value.__class__.__name__}: {src}]"
    if isinstance(value, (list, tuple)):
        return [_collect_media_inputs(v, out) for v in value]
    if isinstance(value, dict):
        return {k: _collect_media_inputs(v, out) for k, v in value.items()}
    return value


@functools.lru_cache(maxsize=1)
def _get_schema_enum_jinja_context() -> dict[str, str]:
    """Expose `schemas_src.types` enums as readable value lists for Jinja templates like `{{ GCSESubjectSlug }}`."""
    ctx: dict[str, str] = {}
    try:
        from enum import Enum

        from schemas_src import types as st

        for name, obj in vars(st).items():
            if isinstance(obj, type) and issubclass(obj, Enum):
                ctx[name] = ", ".join(str(m.value) for m in obj)
    except Exception:
        pass
    return ctx


class ExtractorCallable(Generic[T]):
    """Callable wrapper around a transpiled or authored `@structured_extractor`."""

    def __init__(
        self,
        func: Callable[..., Any],
        *,
        name: str,
        output_type: type[T],
        client: str = "Primary",
        prompt_template: str = "",
        enable_thinking: bool = False,
        retries: int = 2,
    ) -> None:
        self._func = func
        self.name = name
        self.output_type = output_type
        self.client = client
        self.prompt_template = prompt_template
        self.enable_thinking = enable_thinking
        self.retries = retries
        self.__name__ = name
        self.__doc__ = func.__doc__ or f"Structured extractor `{name}` -> `{output_type}`"
        self.__signature__ = inspect.signature(func)
        self.__annotations__ = getattr(func, "__annotations__", {})

    def _bind_and_extract_media(
        self, *args: Any, **kwargs: Any
    ) -> tuple[dict[str, Any], list[BinaryMediaInput]]:
        sig = inspect.signature(self._func)
        bound = sig.bind_partial(*args, **kwargs)
        bound.apply_defaults()
        media_inputs: list[BinaryMediaInput] = []
        render_args = {
            k: _collect_media_inputs(v, media_inputs) for k, v in bound.arguments.items()
        }
        return render_args, media_inputs

    def render_prompt(self, *args: Any, **kwargs: Any) -> str:
        render_args, _ = self._bind_and_extract_media(*args, **kwargs)
        if self.prompt_template:
            ctx = {
                **_get_schema_enum_jinja_context(),
                "_": _JinjaRoleShim(),
                "ctx": _JinjaCtxShim(self.output_type),
                **render_args,
            }
            return Template(self.prompt_template).render(**ctx).strip()
        return "\n".join(f"{k}: {v}" for k, v in render_args.items())

    def __call__(
        self,
        *args: Any,
        structured_options: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> T:
        opts = structured_options or {}
        collector: ExtractionCollector | None = opts.get("collector")
        registry: StructuredClientRegistry = opts.get("client_registry") or StructuredClientRegistry(
            primary=self.client,
            source_path=opts.get("source_path"),
        )
        enable_thinking = bool(opts.get("enable_thinking", self.enable_thinking))
        render_args, media_inputs = self._bind_and_extract_media(*args, **kwargs)
        if self.prompt_template:
            prompt_ctx = {
                **_get_schema_enum_jinja_context(),
                "_": _JinjaRoleShim(),
                "ctx": _JinjaCtxShim(self.output_type),
                **render_args,
            }
            prompt_text = Template(self.prompt_template).render(**prompt_ctx).strip()
        else:
            prompt_text = "\n".join(f"{k}: {v}" for k, v in render_args.items())

        chain = registry.resolve_chain(self.client)
        source_path: str | None = opts.get("source_path")
        schema_name = getattr(self.output_type, "__name__", str(self.output_type))
        last_err: Exception | None = None
        for spec in chain:
            try:
                if spec.backend == "hf_transformers":
                    backend = HFTransformersStructuredBackend(
                        spec.model,
                        cache_dir=spec.cache_dir,
                        local_files_only=spec.local_files_only,
                    )
                    out = backend.generate_structured(
                        [{"role": "user", "content": prompt_text}],
                        self.output_type,
                        enable_thinking=enable_thinking,
                        temperature=spec.temperature,
                        media_inputs=media_inputs or None,
                    )
                    rec = ExtractionCallRecord(
                        extractor_name=self.name,
                        model_id=spec.model,
                        backend=spec.backend,
                        usage=ExtractionUsage(
                            input_tokens=out.input_tokens,
                            output_tokens=out.output_tokens,
                        ),
                        reasoning_content=out.reasoning_content,
                        raw_llm_response=out.raw_content,
                    )
                    if collector is not None:
                        collector.record(rec)
                    _emit_logfire_call(
                        extractor_name=self.name,
                        rec=rec,
                        schema_name=schema_name,
                        thinking_enabled=enable_thinking,
                        source_path=source_path,
                    )
                    return out.value
                if spec.backend in {"google_ai_ultra", "vertex_ai"}:
                    try:
                        value, rec = _run_google_genai_native_sync(
                            spec,
                            prompt_text,
                            self.output_type,
                            enable_thinking=enable_thinking,
                            media_inputs=media_inputs or None,
                        )
                    except ImportError:
                        value, rec = _run_openai_compat_sync(
                            spec,
                            prompt_text,
                            self.output_type,
                            enable_thinking=enable_thinking,
                            media_inputs=media_inputs or None,
                        )
                else:
                    value, rec = _run_openai_compat_sync(
                        spec,
                        prompt_text,
                        self.output_type,
                        enable_thinking=enable_thinking,
                        media_inputs=media_inputs or None,
                    )
                rec.extractor_name = self.name
                if collector is not None:
                    collector.record(rec)
                _emit_logfire_call(
                    extractor_name=self.name,
                    rec=rec,
                    schema_name=schema_name,
                    thinking_enabled=enable_thinking,
                    source_path=source_path,
                )
                return value
            except Exception as exc:
                last_err = exc
                continue
        raise RuntimeError(
            f"All endpoints failed for extractor {self.name!r}: {last_err}"
        ) from last_err

    async def acall(self, *args: Any, **kwargs: Any) -> T:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: self(*args, **kwargs))

    def call_sync(self, *args: Any, **kwargs: Any) -> T:
        try:
            loop = asyncio.get_running_loop()
            if loop.is_running():
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                    return ex.submit(self, *args, **kwargs).result()
        except RuntimeError:
            pass
        return self(*args, **kwargs)


def _resolve_output_type_hint(func: Callable[..., Any], explicit: Any) -> Any:
    """Resolve `from __future__ import annotations` string return types to live Python/Pydantic types."""
    candidate = explicit if explicit is not None else func.__annotations__.get("return", dict[str, Any])
    if not isinstance(candidate, str):
        return candidate
    try:
        import typing

        hints = typing.get_type_hints(func)
        if "return" in hints and not isinstance(hints["return"], str):
            return hints["return"]
    except Exception:
        pass
    try:
        from schemas_src import types as st

        cleaned = candidate.removeprefix("st.").strip()
        if hasattr(st, cleaned):
            return getattr(st, cleaned)
        return eval(candidate, {"st": st, **vars(st)})  # noqa: S307
    except Exception:
        return candidate


def structured_extractor(
    *,
    name: str | None = None,
    output_type: type[Any] | None = None,
    client: str = "Primary",
    prompt_template: str = "",
    enable_thinking: bool = False,
    retries: int = 2,
) -> Callable[[Callable[..., Any]], ExtractorCallable[Any]]:
    """Decorator registering a typed extraction specification in `EXTRACTORS`."""

    def decorator(func: Callable[..., Any]) -> ExtractorCallable[Any]:
        ext_name = name or func.__name__
        resolved_type = _resolve_output_type_hint(func, output_type)
        wrapper = ExtractorCallable(
            func,
            name=ext_name,
            output_type=resolved_type,  # type: ignore[arg-type]
            client=client,
            prompt_template=prompt_template,
            enable_thinking=enable_thinking,
            retries=retries,
        )
        EXTRACTORS.register(wrapper)
        return wrapper

    return decorator


__all__ = [
    "EXTRACTORS",
    "ClientEndpointSpec",
    "ExtractorCallable",
    "StructuredClientRegistry",
    "stream_partial_json",
    "structured_extractor",
]
