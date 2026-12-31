"""Unified Google ADK 2.16+ & Google Ecosystem Runtime Helpers (`agents.adk.google_ecosystem`).

Centralizes native Google ADK and `google-genai` 3.7+ capabilities across the
Cianfhoghlaim monorepo and `sruth/*` verticals:
  - `resolve_adk_model`: Dual native `google.adk.models.google_llm.Gemini`
    (with optional `use_interactions_api=True`) and 3-tier `LiteLlm` routing,
    with strict fail-closed Zone-B zero-egress locking to local Tier-3
    Unsloth Studio Gemma 4 (`http://localhost:8888/v1`).
  - `build_celtic_adk_app` / `build_celtic_adk_runner`: Wraps any root
    `BaseAgent` in `google.adk.apps.App` with `ContextCacheConfig`,
    `EventsCompactionConfig`, `ResumabilityConfig`, and standard ADK 2.16
    plugins (`ToolCallIntegrityPlugin`, `ReflectAndRetryToolPlugin`,
    `AutoTracingPlugin`).
  - `get_google_grounding_tools`: Returns native Gemini server-side grounding
    tools (`google_search`, `url_context`, `google_maps_grounding`) only when
    backed by native `Gemini` (safe no-op for offline Gemma 4).
  - `expose_agent_a2a`: Exposes any ADK agent via `google.adk.a2a.utils.agent_to_a2a`
    (`/.well-known/agent.json` + JSON-RPC 2.0 over SSE) with graceful fallback.
"""

from __future__ import annotations

import logging
import os
import secrets
from typing import Any

from cianfhoghlaim.model_registry import MODEL_REGISTRY

logger = logging.getLogger(__name__)

_TRUTHY = frozenset({"1", "true", "yes", "on"})

try:
    from google.adk.apps.app import (
        App,
        ContextCacheConfig,
        EventsCompactionConfig,
        ResumabilityConfig,
    )
    from google.adk.models.google_llm import Gemini
    from google.adk.models.lite_llm import LiteLlm
    from google.adk.plugins import (
        AutoTracingPlugin,
        ReflectAndRetryToolPlugin,
        ToolCallIntegrityPlugin,
    )
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService

    _HAS_ADK = True
except ImportError:  # pragma: no cover
    _HAS_ADK = False
    App = None  # type: ignore[assignment,misc]
    ContextCacheConfig = None  # type: ignore[assignment,misc]
    EventsCompactionConfig = None  # type: ignore[assignment,misc]
    ResumabilityConfig = None  # type: ignore[assignment,misc]
    Gemini = None  # type: ignore[assignment,misc]
    LiteLlm = None  # type: ignore[assignment,misc]
    AutoTracingPlugin = None  # type: ignore[assignment,misc]
    ReflectAndRetryToolPlugin = None  # type: ignore[assignment,misc]
    ToolCallIntegrityPlugin = None  # type: ignore[assignment,misc]
    Runner = None  # type: ignore[assignment,misc]
    InMemorySessionService = None  # type: ignore[assignment,misc]


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in _TRUTHY


def _litellm_api_base() -> str:
    try:
        from cianfhoghlaim.observability import env_config

        default_base = env_config.LITELLM_URL
    except Exception:
        default_base = "http://localhost:4000"
    raw = os.getenv("LITELLM_API_BASE", os.getenv("LITELLM_BASE_URL", default_base)).rstrip("/")
    return raw if raw.endswith("/v1") else f"{raw}/v1"


def _unsloth_api_base() -> str:
    raw = os.getenv("UNSLOTH_BASE_URL", os.getenv("UNSLOTH_API_BASE", "http://localhost:8888/v1")).rstrip("/")
    return raw if raw.endswith("/v1") else f"{raw}/v1"


def _to_native_gemini_model_id(resolved_id: str) -> str:
    """Normalize registry aliases (`gemini-4-neon-aistudio`) to Google GenAI SDK IDs."""
    cleaned = resolved_id.removeprefix("gemini/").removeprefix("vertex_ai/")
    if cleaned.endswith("-aistudio"):
        return cleaned.removesuffix("-aistudio")
    return cleaned


def is_native_gemini_enabled(
    *,
    zone: str = "zone_a",
    local_only: bool = False,
    prefer_native_gemini: bool | None = None,
) -> bool:
    """Return True iff native `google.adk.models.google_llm.Gemini` should be used."""
    if local_only or zone.lower() == "zone_b":
        return False
    if _env_flag("LITELLM_FORCE_PROXY", default=False):
        return False
    has_creds = bool(
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or _env_flag("GOOGLE_GENAI_USE_VERTEXAI", default=False)
    )
    if not has_creds:
        return False
    if prefer_native_gemini is not None:
        return prefer_native_gemini
    return _env_flag("ADK_USE_NATIVE_GEMINI", default=False)


def resolve_adk_model(
    role_or_model: str | None = None,
    *,
    zone: str = "zone_a",
    local_only: bool = False,
    prefer_native_gemini: bool | None = None,
    use_interactions_api: bool | None = None,
    api_base_override: str | None = None,
) -> Any:
    """Resolve a Google ADK model instance enforcing 3-tier routing & Zone-B air-gap.

    - Zone-B / `local_only=True`: Strictly returns `LiteLlm` targeting local
      Tier-3 Unsloth Studio Gemma 4 (`http://localhost:8888/v1`). Zero cloud egress.
    - Zone-A with credentials and native mode enabled: returns native
      `google.adk.models.google_llm.Gemini` supporting `use_interactions_api`,
      Context Caching, `BuiltInPlanner`, and Google Grounding tools.
    - Default fallback: returns `LiteLlm` pointing at Pangolin AI Gateway / LiteLLM.
    """
    if not _HAS_ADK:
        raise ImportError(
            "google-adk>=2.16.0 is required. Install with `uv add 'google-adk[a2a]>=2.16.0'`."
        )

    if local_only or zone.lower() == "zone_b":
        local_model = (
            role_or_model
            if role_or_model and "gemma-4" in role_or_model.lower()
            else MODEL_REGISTRY.resolve("text_llm", "fallback")
        )
        return LiteLlm(
            model=local_model,
            api_base=api_base_override or _unsloth_api_base(),
            api_key=os.getenv("UNSLOTH_API_KEY", "unsloth"),
        )

    if role_or_model is None or role_or_model in {"default", "neon", "multimodal"}:
        resolved_id = MODEL_REGISTRY.resolve("text_llm", "default")
    elif role_or_model in {"strong", "carbon", "reasoning"}:
        resolved_id = MODEL_REGISTRY.resolve("text_llm", "strong")
    elif role_or_model in {"fast", "hydrogen", "lite"}:
        resolved_id = MODEL_REGISTRY.resolve("text_llm", "fast")
    else:
        resolved_id = role_or_model

    if is_native_gemini_enabled(
        zone=zone,
        local_only=local_only,
        prefer_native_gemini=prefer_native_gemini,
    ):
        interactions = (
            use_interactions_api
            if use_interactions_api is not None
            else _env_flag("ADK_USE_INTERACTIONS_API", default=False)
        )
        return Gemini(
            model=_to_native_gemini_model_id(resolved_id),
            use_interactions_api=interactions,
        )

    return LiteLlm(
        model=resolved_id,
        api_base=api_base_override or _litellm_api_base(),
        api_key=os.getenv("LITELLM_API_KEY", "") or "sk-placeholder",
    )


def get_google_grounding_tools(
    *,
    search: bool = True,
    url_ctx: bool = True,
    maps: bool = False,
    zone: str = "zone_a",
    local_only: bool = False,
    prefer_native_gemini: bool | None = None,
) -> list[Any]:
    """Return Google server-side grounding tools when native Gemini mode is active."""
    if not is_native_gemini_enabled(
        zone=zone,
        local_only=local_only,
        prefer_native_gemini=prefer_native_gemini,
    ):
        return []

    tools: list[Any] = []
    if search:
        try:
            from google.adk.tools import google_search

            tools.append(google_search)
        except Exception as exc:  # pragma: no cover
            logger.debug("google_search tool unavailable: %s", exc)
    if url_ctx:
        try:
            from google.adk.tools import url_context

            tools.append(url_context)
        except Exception as exc:  # pragma: no cover
            logger.debug("url_context tool unavailable: %s", exc)
    if maps:
        try:
            from google.adk.tools import google_maps_grounding

            tools.append(google_maps_grounding)
        except Exception as exc:  # pragma: no cover
            logger.debug("google_maps_grounding tool unavailable: %s", exc)
    return tools


def build_default_adk_plugins(
    *,
    extra_plugins: list[Any] | None = None,
    enable_auto_tracing: bool = True,
    enable_tool_integrity: bool = True,
    enable_retry_plugin: bool = True,
    enable_artifacts: bool = False,
) -> list[Any]:
    """Assemble the canonical Google ADK 2.16+ plugin stack for Cianfhoghlaim apps."""
    if not _HAS_ADK:
        return list(extra_plugins or [])

    plugins: list[Any] = []
    if enable_tool_integrity:
        env_key = os.getenv("ADK_TOOL_INTEGRITY_SECRET")
        integrity_key = env_key.encode("utf-8") if env_key else secrets.token_bytes(32)
        plugins.append(ToolCallIntegrityPlugin(secret_key=integrity_key))
    if enable_retry_plugin:
        plugins.append(ReflectAndRetryToolPlugin())
    if enable_auto_tracing:
        plugins.append(AutoTracingPlugin())
    if enable_artifacts:
        try:
            from google.adk.plugins import SaveFilesAsArtifactsPlugin

            plugins.append(SaveFilesAsArtifactsPlugin())
        except Exception as exc:  # pragma: no cover
            logger.debug("SaveFilesAsArtifactsPlugin unavailable: %s", exc)
    if extra_plugins:
        plugins.extend(extra_plugins)
    return plugins


def build_celtic_adk_app(
    name: str,
    root_agent: Any,
    *,
    extra_plugins: list[Any] | None = None,
    enable_context_cache: bool | None = None,
    enable_compaction: bool = True,
    resumable: bool = True,
    cache_min_tokens: int = 2048,
    cache_ttl_seconds: int = 1800,
    compaction_interval: int = 12,
    compaction_overlap: int = 2,
) -> Any:
    """Wrap a Google ADK root agent in a production `App` with caching, compaction, and plugins."""
    if not _HAS_ADK:
        raise ImportError("google-adk>=2.16.0 is required to construct an ADK App.")

    use_cache = (
        enable_context_cache
        if enable_context_cache is not None
        else _env_flag("ADK_ENABLE_CONTEXT_CACHE", default=True)
    )
    plugins = build_default_adk_plugins(extra_plugins=extra_plugins)
    return App(
        name=name,
        root_agent=root_agent,
        plugins=plugins,
        context_cache_config=(
            ContextCacheConfig(
                min_tokens=cache_min_tokens,
                ttl_seconds=cache_ttl_seconds,
                cache_intervals=10,
            )
            if use_cache
            else None
        ),
        events_compaction_config=(
            EventsCompactionConfig(
                compaction_interval=compaction_interval,
                overlap_size=compaction_overlap,
            )
            if enable_compaction
            else None
        ),
        resumability_config=ResumabilityConfig(is_resumable=resumable),
    )


def build_session_service(db_url: str | None = None) -> Any:
    """Return a `DatabaseSessionService` when configured, else `InMemorySessionService`."""
    if not _HAS_ADK:
        raise ImportError("google-adk>=2.16.0 is required for session services.")

    resolved_url = db_url or os.getenv("ADK_SESSION_DB_URL", "").strip()
    if resolved_url:
        try:
            from google.adk.sessions import DatabaseSessionService

            return DatabaseSessionService(db_url=resolved_url)
        except Exception as exc:
            logger.warning("DatabaseSessionService(%s) unavailable, falling back to in-memory: %s", resolved_url, exc)
    return InMemorySessionService()


def build_celtic_adk_runner(
    app: Any,
    *,
    session_service: Any | None = None,
    artifact_service: Any | None = None,
    memory_service: Any | None = None,
    auto_create_session: bool = True,
) -> Any:
    """Create a Google ADK `Runner` bound to `app` with durable or in-memory services."""
    if not _HAS_ADK:
        raise ImportError("google-adk>=2.16.0 is required to construct an ADK Runner.")

    resolved_sessions = session_service or build_session_service()
    if artifact_service is None:
        try:
            from google.adk.artifacts import InMemoryArtifactService

            artifact_service = InMemoryArtifactService()
        except Exception:
            artifact_service = None
    return Runner(
        app=app,
        session_service=resolved_sessions,
        artifact_service=artifact_service,
        memory_service=memory_service,
        auto_create_session=auto_create_session,
    )


def expose_agent_a2a(
    agent: Any,
    *,
    host: str = "127.0.0.1",
    port: int = 8020,
) -> Any | None:
    """Wrap an ADK agent as an A2A FastAPI app (`/.well-known/agent.json`), if `a2a-sdk` is installed."""
    try:
        from google.adk.a2a.utils.agent_to_a2a import to_a2a

        return to_a2a(agent, host=host, port=port)
    except Exception as exc:
        logger.debug("ADK A2A exposure unavailable for %s: %s", getattr(agent, "name", agent), exc)
        return None


__all__ = [
    "build_celtic_adk_app",
    "build_celtic_adk_runner",
    "build_default_adk_plugins",
    "build_session_service",
    "expose_agent_a2a",
    "get_google_grounding_tools",
    "is_native_gemini_enabled",
    "resolve_adk_model",
]
