# CIANCHOSAINT — epic-07 RBAC Clearance Scope Policy (Agno 3.x) & ADK 2.16 HITL Guard.
#
# Enforces:
# 1. `ClearanceScope` RBAC model-egress policy:
#    - `public`:     allows Tier 1-3 (Google AI Ultra Gemini -> Vertex AI -> Unsloth Studio Gemma 4)
#    - `internal`:   enforces local-only Tier 3 Unsloth Studio Gemma 4 (zero external cloud egress)
#    - `restricted`: enforces local-only Tier 3 Unsloth Studio Gemma 4 (zero external cloud egress)
# 2. `require_hitl_confirmation` ADK 2.16 tool-confirmation checkpoint decorator & guard.
#
# Licence: BUSL-1.1 (per LICENSE.md)

"""Agno 3.x RBAC clearance scope policy and ADK 2.16 HITL tool-confirmation checkpoint guard."""

from __future__ import annotations

import contextlib
import contextvars
import functools
import inspect
import ipaddress
import logging
import os
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from urllib.parse import urlparse

from cianfhoghlaim.model_registry import FALLBACK_CHAIN_TEXT_LLM, MODEL_REGISTRY

logger = logging.getLogger(__name__)


# =============================================================================
# 1. ClearanceScope & Zero-Cloud-Egress RBAC Policy (Agno 3.x + ADK 2.16)
# =============================================================================


class ClearanceScope(StrEnum):
    """Data classification & model-egress clearance scope for cianchosaint agents."""

    PUBLIC = "public"
    INTERNAL = "internal"
    RESTRICTED = "restricted"


class ClearanceViolationError(PermissionError):
    """Raised when an internal/restricted workload attempts external cloud model egress."""


LOCAL_TIER3_GEMMA4_MODELS: frozenset[str] = frozenset(
    {
        "gemma-4-26b-a4b",
        "gemma-4-12b",
        "gemma-4-e4b",
        "gemma-4-e2b",
        "gemma-4-26B-A4B",
        "gemma-4-12B",
        "gemma-4-E4B",
        "gemma-4-E2B",
        "local/unsloth/gemma-4-26b-a4b",
        "local/unsloth/gemma-4-12b",
        "local/unsloth/gemma-4-e4b",
        "local/unsloth/gemma-4-e2b",
        "local/ocr/gemma-4-26B-A4B-vision",
    }
)

_LOCAL_CONTAINER_HOSTS: frozenset[str] = frozenset(
    {
        "localhost",
        "127.0.0.1",
        "::1",
        "host.docker.internal",
        "unsloth",
        "unsloth-studio",
        "unsloth-serve",
        "llama-swap",
    }
)

CLEARANCE_SCOPE_VAR: contextvars.ContextVar[ClearanceScope] = contextvars.ContextVar(
    "cianchosaint_clearance_scope",
    default=ClearanceScope.PUBLIC,
)


def normalize_clearance_scope(scope: ClearanceScope | str | None) -> ClearanceScope:
    """Normalize a string or enum into a validated `ClearanceScope`."""
    if scope is None:
        return CLEARANCE_SCOPE_VAR.get()
    if isinstance(scope, ClearanceScope):
        return scope
    try:
        return ClearanceScope(str(scope).strip().lower())
    except ValueError as exc:
        raise ValueError(
            f"Invalid clearance scope {scope!r}; expected one of {[s.value for s in ClearanceScope]}"
        ) from exc


@contextlib.contextmanager
def clearance_context(scope: ClearanceScope | str) -> Iterator[ClearanceScope]:
    """Context manager setting the active RBAC `ClearanceScope` for the current execution."""
    normalized = normalize_clearance_scope(scope)
    token = CLEARANCE_SCOPE_VAR.set(normalized)
    try:
        yield normalized
    finally:
        CLEARANCE_SCOPE_VAR.reset(token)


def is_local_unsloth_endpoint(url: str) -> bool:
    """Return True strictly if `url` resolves to a local / loopback / private-LAN host (zero cloud egress)."""
    if not url:
        return False
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False
    if host in _LOCAL_CONTAINER_HOSTS or host.endswith(".local") or host.endswith(".internal"):
        return True
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_loopback or ip.is_private or ip.is_link_local
    except ValueError:
        return False


@dataclass(frozen=True)
class ClearancePolicy:
    """Evaluated RBAC model routing policy for a given `ClearanceScope`."""

    scope: ClearanceScope
    allow_cloud_egress: bool
    allowed_models: tuple[str, ...]
    primary_model: str
    base_url: str


def get_clearance_policy(
    scope: ClearanceScope | str | None = None,
    *,
    role: str = "default",
    unsloth_base_url: str | None = None,
) -> ClearancePolicy:
    """Compute the canonical RBAC `ClearancePolicy` for `scope`."""
    resolved_scope = normalize_clearance_scope(scope)
    local_url = unsloth_base_url or os.getenv("UNSLOTH_BASE_URL", "http://localhost:8888/v1")

    if resolved_scope == ClearanceScope.PUBLIC:
        primary = resolve_model_for_clearance(resolved_scope, role=role)
        return ClearancePolicy(
            scope=resolved_scope,
            allow_cloud_egress=True,
            allowed_models=tuple(dict.fromkeys((*FALLBACK_CHAIN_TEXT_LLM, primary))),
            primary_model=primary,
            base_url=os.getenv("LITELLM_BASE_URL", local_url),
        )

    # INTERNAL or RESTRICTED -> strict local-only Tier 3 Unsloth Studio Gemma 4
    if not is_local_unsloth_endpoint(local_url):
        raise ClearanceViolationError(
            f"ClearanceScope.{resolved_scope.name} forbids external cloud endpoint {local_url!r}; "
            "UNSLOTH_BASE_URL must target a local Unsloth Studio host (e.g. http://localhost:8888/v1)."
        )
    primary = resolve_model_for_clearance(resolved_scope, role=role)
    local_models = (
        MODEL_REGISTRY.resolve("text_llm", "fallback"),
        MODEL_REGISTRY.resolve("text_llm", "fallback_medium"),
        MODEL_REGISTRY.resolve("text_llm", "fallback_light"),
        MODEL_REGISTRY.resolve("text_llm", "fallback_edge"),
    )
    return ClearancePolicy(
        scope=resolved_scope,
        allow_cloud_egress=False,
        allowed_models=local_models,
        primary_model=primary,
        base_url=local_url,
    )


def resolve_model_for_clearance(
    scope: ClearanceScope | str | None = None,
    *,
    role: str = "default",
) -> str:
    """Resolve a `MODEL_REGISTRY` key honoring RBAC `ClearanceScope`.

    - `public`: resolves Tier 1-3 (`gemini-3.5-flash-aistudio` / `gemini-4-carbon-aistudio` -> Gemma 4)
    - `internal` / `restricted`: enforces local Tier 3 Unsloth Studio Gemma 4 only
      (`gemma-4-26b-a4b` or `gemma-4-e4b`).
    """
    resolved_scope = normalize_clearance_scope(scope)
    clean_role = "default" if role in ("", "minimax", "minimax-m3") else role

    if resolved_scope == ClearanceScope.PUBLIC:
        try:
            return MODEL_REGISTRY.resolve("text_llm", clean_role)
        except KeyError:
            if clean_role in MODEL_REGISTRY and MODEL_REGISTRY[clean_role].available:
                return clean_role
            return MODEL_REGISTRY.resolve("text_llm", "default")

    # Local-only Tier 3 Gemma 4 mapping for INTERNAL and RESTRICTED
    light_roles = {"fast", "lite", "fallback_light", "gemma-4-e4b"}
    edge_roles = {"edge", "fallback_edge", "gemma-4-e2b"}
    medium_roles = {"medium", "fallback_medium", "gemma-4-12b"}
    if clean_role in light_roles:
        return MODEL_REGISTRY.resolve("text_llm", "fallback_light")
    if clean_role in edge_roles:
        return MODEL_REGISTRY.resolve("text_llm", "fallback_edge")
    if clean_role in medium_roles:
        return MODEL_REGISTRY.resolve("text_llm", "fallback_medium")
    return MODEL_REGISTRY.resolve("text_llm", "fallback")


def validate_model_for_clearance(
    model_id: str,
    scope: ClearanceScope | str | None = None,
    *,
    base_url: str | None = None,
) -> None:
    """Validate that `model_id` and `base_url` comply with `scope`; raise `ClearanceViolationError` on breach."""
    resolved_scope = normalize_clearance_scope(scope)
    if resolved_scope == ClearanceScope.PUBLIC:
        return

    # INTERNAL / RESTRICTED: forbid any cloud model or non-local endpoint
    if model_id not in LOCAL_TIER3_GEMMA4_MODELS:
        entry = MODEL_REGISTRY.get(model_id)
        is_local_entry = (
            entry is not None
            and entry.available
            and entry.backend in {"unsloth_studio", "unsloth", "llama-swap", "mlx", "local"}
            and "gemma-4" in entry.key.lower()
        )
        if not is_local_entry:
            raise ClearanceViolationError(
                f"ClearanceScope.{resolved_scope.name} forbids cloud/non-Gemma4 model {model_id!r}. "
                "Only local Tier 3 Unsloth Studio Gemma 4 models are permitted."
            )

    if base_url is not None and not is_local_unsloth_endpoint(base_url):
        raise ClearanceViolationError(
            f"ClearanceScope.{resolved_scope.name} forbids external cloud egress to {base_url!r}."
        )


def resolve_agno_model_for_clearance(
    scope: ClearanceScope | str | None = None,
    *,
    role: str = "default",
    unsloth_base_url: str | None = None,
) -> Any:
    """Construct an Agno 3.3.1 Model instance enforcing `ClearanceScope` egress rules."""
    from agno.models.openai import OpenAIChat

    policy = get_clearance_policy(scope, role=role, unsloth_base_url=unsloth_base_url)

    if not policy.allow_cloud_egress:
        validate_model_for_clearance(policy.primary_model, policy.scope, base_url=policy.base_url)
        return OpenAIChat(
            id=policy.primary_model,
            base_url=policy.base_url,
            api_key=os.getenv("UNSLOTH_API_KEY", "unsloth"),
        )

    # PUBLIC scope: allow Tier 1 Gemini (`GEMINI_API_KEY`) -> Tier 2/3 LiteLLM / Unsloth
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if gemini_key:
        try:
            from agno.models.google import Gemini

            is_strong = role in ("strong", "reasoning", "long_context")
            return Gemini(
                id="gemini-2.5-pro" if is_strong else "gemini-2.5-flash",
                api_key=gemini_key,
            )
        except ImportError:
            pass

    return OpenAIChat(
        id=policy.primary_model,
        base_url=policy.base_url,
        api_key=os.getenv("LITELLM_API_KEY", os.getenv("UNSLOTH_API_KEY", "unsloth")),
    )


def make_agno_clearance_guard(
    default_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
) -> Callable[..., None]:
    """Build an Agno 3.x `pre_hooks` guardrail that blocks external cloud egress for internal/restricted scopes."""
    fallback_scope = normalize_clearance_scope(default_scope)

    def _clearance_pre_hook(
        run_input: Any = None,
        agent: Any = None,
        session_state: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        raw_scope = (session_state or {}).get("clearance_scope")
        if raw_scope is None and agent is not None:
            meta = getattr(agent, "metadata", None) or {}
            raw_scope = meta.get("clearance_scope")
        active_scope = normalize_clearance_scope(raw_scope or fallback_scope)

        if agent is not None and getattr(agent, "model", None) is not None:
            model_obj = agent.model
            model_id = getattr(model_obj, "id", None) or str(model_obj)
            provider = getattr(model_obj, "provider", "")
            base_url = getattr(model_obj, "base_url", None) or getattr(model_obj, "api_base", None)
            if active_scope in (ClearanceScope.INTERNAL, ClearanceScope.RESTRICTED):
                if provider.lower() in {"google", "vertexai", "anthropic"} and base_url is None:
                    raise ClearanceViolationError(
                        f"ClearanceScope.{active_scope.name} blocks cloud provider {provider!r} "
                        f"(model={model_id!r})."
                    )
                if base_url is None:
                    raise ClearanceViolationError(
                        f"ClearanceScope.{active_scope.name} requires an explicit local Unsloth Studio "
                        f"base_url on model {model_id!r} (zero external cloud egress)."
                    )
                validate_model_for_clearance(str(model_id), active_scope, base_url=str(base_url))

    return _clearance_pre_hook


def make_clearance_scoped_agno_agent(
    name: str,
    *,
    clearance_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
    role: str = "default",
    description: str = "",
    instructions: list[str] | str | None = None,
    tools: list[Any] | None = None,
    unsloth_base_url: str | None = None,
    **kwargs: Any,
) -> Any:
    """Create an Agno 3.3.1 `Agent` pre-configured with RBAC `ClearanceScope` routing and egress pre-hook."""
    from agno.agent import Agent

    resolved_scope = normalize_clearance_scope(clearance_scope)
    model = resolve_agno_model_for_clearance(
        resolved_scope,
        role=role,
        unsloth_base_url=unsloth_base_url,
    )
    guard = make_agno_clearance_guard(resolved_scope)
    existing_pre_hooks = list(kwargs.pop("pre_hooks", None) or [])
    existing_metadata = dict(kwargs.pop("metadata", None) or {})
    existing_metadata["clearance_scope"] = resolved_scope.value
    existing_metadata["allow_cloud_egress"] = resolved_scope == ClearanceScope.PUBLIC

    return Agent(
        name=name,
        model=model,
        description=description,
        instructions=instructions,
        tools=tools,
        pre_hooks=[guard, *existing_pre_hooks],
        metadata=existing_metadata,
        **kwargs,
    )


# =============================================================================
# 2. ADK 2.16 HITL Tool-Confirmation Checkpoint Decorator & Guard
# =============================================================================


class HITLConfirmationRequiredError(PermissionError):
    """Raised when an unconfirmed HITL-protected tool is invoked with `raise_on_unconfirmed=True`."""


HITL_CONFIRMED_VAR: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "cianchosaint_hitl_confirmed",
    default=False,
)


@contextlib.contextmanager
def hitl_approved(approved: bool = True) -> Iterator[bool]:
    """Context manager granting explicit human-in-the-loop tool confirmation for testing or verified flows."""
    token = HITL_CONFIRMED_VAR.set(approved)
    try:
        yield approved
    finally:
        HITL_CONFIRMED_VAR.reset(token)


def _is_tool_context_confirmed(tool_name: str, tool_context: Any) -> bool:
    """Inspect an ADK 2.16 `ToolContext` (or dict-like state) for an approved confirmation."""
    if tool_context is None:
        return False

    confirmation = getattr(tool_context, "tool_confirmation", None)
    if confirmation is not None:
        if getattr(confirmation, "confirmed", False) is True:
            return True
        if isinstance(confirmation, dict) and confirmation.get("confirmed") is True:
            return True

    state = getattr(tool_context, "state", None)
    if isinstance(state, dict):
        if state.get("hitl_confirmed") is True:
            return True
        approvals = state.get("hitl_approvals")
        if isinstance(approvals, dict) and approvals.get(tool_name) is True:
            return True

    return False


def _build_hitl_checkpoint_payload(
    tool_name: str,
    *,
    reason: str,
    action_label: str,
    tool_context: Any = None,
) -> dict[str, Any]:
    """Trigger ADK 2.16 `tool_context.request_confirmation(...)` if available and return checkpoint metadata."""
    checkpoint_id = f"hitl_{uuid.uuid4().hex[:12]}"
    if tool_context is not None and callable(getattr(tool_context, "request_confirmation", None)):
        try:
            tool_context.request_confirmation(
                hint=reason,
                payload={"tool": tool_name, "checkpoint_id": checkpoint_id, "action_label": action_label},
            )
        except TypeError:
            try:
                tool_context.request_confirmation(hint=reason)
            except Exception:  # noqa: BLE001
                pass
        except Exception:  # noqa: BLE001
            pass

    return {
        "status": "hitl_confirmation_required",
        "confirmed": False,
        "tool": tool_name,
        "action_label": action_label,
        "reason": reason,
        "checkpoint_id": checkpoint_id,
        "requested_at": datetime.now(UTC).isoformat(),
    }


def require_hitl_confirmation(
    func: Callable[..., Any] | None = None,
    *,
    reason: str | None = None,
    action_label: str | None = None,
    raise_on_unconfirmed: bool = False,
) -> Any:
    """ADK 2.16 Human-in-the-Loop tool-confirmation checkpoint decorator/guard.

    Can be applied bare (`@require_hitl_confirmation`) or parameterized
    (`@require_hitl_confirmation(reason="Drafts external statutory submission")`).

    Fail-closed by default: when invoked without human confirmation (via ADK 2.16
    `ToolContext.tool_confirmation`, `tool_context.state["hitl_confirmed"]`,
    `hitl_confirmed=True`, or `with hitl_approved():`), halts before running `func`,
    triggers `tool_context.request_confirmation(...)` when running inside ADK 2.16,
    and returns a structured checkpoint payload (or raises `HITLConfirmationRequiredError`
    when `raise_on_unconfirmed=True`).
    """

    def _decorator(target: Callable[..., Any]) -> Callable[..., Any]:
        tool_name = target.__name__
        effective_label = action_label or tool_name
        effective_reason = reason or f"Human-in-the-loop confirmation required before executing {tool_name!r}."
        sig = inspect.signature(target)
        accepts_hitl_kwarg = "hitl_confirmed" in sig.parameters
        accepts_tool_ctx_kwarg = "tool_context" in sig.parameters
        accepts_var_kw = any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        )

        def _check_and_prepare_kwargs(
            args: tuple[Any, ...], kwargs: dict[str, Any]
        ) -> tuple[bool, Any, dict[str, Any]]:
            call_kwargs = dict(kwargs)
            explicit_flag = call_kwargs.get("hitl_confirmed")
            if not accepts_hitl_kwarg and not accepts_var_kw:
                call_kwargs.pop("hitl_confirmed", None)

            tool_ctx = call_kwargs.get("tool_context")
            if not accepts_tool_ctx_kwarg and not accepts_var_kw:
                call_kwargs.pop("tool_context", None)

            if tool_ctx is None:
                for arg in args:
                    if hasattr(arg, "tool_confirmation") or hasattr(arg, "request_confirmation"):
                        tool_ctx = arg
                        break

            is_confirmed = (
                bool(explicit_flag is True)
                or HITL_CONFIRMED_VAR.get() is True
                or _is_tool_context_confirmed(tool_name, tool_ctx)
            )
            return is_confirmed, tool_ctx, call_kwargs

        if inspect.iscoroutinefunction(target):

            @functools.wraps(target)
            async def _async_wrapper(*args: Any, **kwargs: Any) -> Any:
                confirmed, tool_ctx, clean_kwargs = _check_and_prepare_kwargs(args, kwargs)
                if not confirmed:
                    if raise_on_unconfirmed:
                        raise HITLConfirmationRequiredError(effective_reason)
                    return _build_hitl_checkpoint_payload(
                        tool_name,
                        reason=effective_reason,
                        action_label=effective_label,
                        tool_context=tool_ctx,
                    )
                return await target(*args, **clean_kwargs)

            _async_wrapper.__signature__ = sig  # type: ignore[attr-defined]
            _async_wrapper.__hitl_confirmation_required__ = True  # type: ignore[attr-defined]
            _async_wrapper.__hitl_reason__ = effective_reason  # type: ignore[attr-defined]
            return _async_wrapper

        @functools.wraps(target)
        def _sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            confirmed, tool_ctx, clean_kwargs = _check_and_prepare_kwargs(args, kwargs)
            if not confirmed:
                if raise_on_unconfirmed:
                    raise HITLConfirmationRequiredError(effective_reason)
                return _build_hitl_checkpoint_payload(
                    tool_name,
                    reason=effective_reason,
                    action_label=effective_label,
                    tool_context=tool_ctx,
                )
            return target(*args, **clean_kwargs)

        _sync_wrapper.__signature__ = sig  # type: ignore[attr-defined]
        _sync_wrapper.__hitl_confirmation_required__ = True  # type: ignore[attr-defined]
        _sync_wrapper.__hitl_reason__ = effective_reason  # type: ignore[attr-defined]
        return _sync_wrapper

    if func is not None:
        return _decorator(func)
    return _decorator


def wrap_adk_hitl_tool(
    func: Callable[..., Any],
    *,
    reason: str | None = None,
) -> Any:
    """Wrap `func` with `@require_hitl_confirmation` AND ADK 2.16 `FunctionTool(..., require_confirmation=True)`."""
    guarded = (
        func
        if getattr(func, "__hitl_confirmation_required__", False)
        else require_hitl_confirmation(func, reason=reason)
    )
    try:
        from google.adk.tools import FunctionTool

        return FunctionTool(func=guarded, require_confirmation=True)
    except ImportError:
        return guarded


def hitl_before_tool_callback(
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
) -> dict[str, Any] | None:
    """ADK 2.16 `before_tool_callback` enforcing HITL checkpoints on confirmation-gated tools."""
    func = getattr(tool, "func", None)
    requires_hitl = bool(
        getattr(tool, "__hitl_confirmation_required__", False)
        or getattr(func, "__hitl_confirmation_required__", False)
        or getattr(tool, "_require_confirmation", False)
    )
    if not requires_hitl:
        return None

    tool_name = getattr(tool, "name", None) or getattr(func, "__name__", "unknown_tool")
    if (
        args.get("hitl_confirmed") is True
        or HITL_CONFIRMED_VAR.get() is True
        or _is_tool_context_confirmed(tool_name, tool_context)
    ):
        return None

    reason = (
        getattr(tool, "__hitl_reason__", None)
        or getattr(func, "__hitl_reason__", None)
        or f"Human-in-the-loop confirmation required before executing {tool_name!r}."
    )
    return _build_hitl_checkpoint_payload(
        tool_name,
        reason=reason,
        action_label=tool_name,
        tool_context=tool_context,
    )


__all__ = [
    "CLEARANCE_SCOPE_VAR",
    "ClearancePolicy",
    "ClearanceScope",
    "ClearanceViolationError",
    "HITLConfirmationRequiredError",
    "HITL_CONFIRMED_VAR",
    "LOCAL_TIER3_GEMMA4_MODELS",
    "clearance_context",
    "get_clearance_policy",
    "hitl_approved",
    "hitl_before_tool_callback",
    "is_local_unsloth_endpoint",
    "make_agno_clearance_guard",
    "make_clearance_scoped_agno_agent",
    "normalize_clearance_scope",
    "require_hitl_confirmation",
    "resolve_agno_model_for_clearance",
    "resolve_model_for_clearance",
    "validate_model_for_clearance",
    "wrap_adk_hitl_tool",
]
