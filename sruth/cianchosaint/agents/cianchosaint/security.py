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
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from urllib.parse import urlparse

from cianfhoghlaim.model_registry import FALLBACK_CHAIN_TEXT_LLM, MODEL_REGISTRY

try:
    from agno.exceptions import InputCheckError as _AgnoInputCheckError
except ImportError:  # pragma: no cover
    _AgnoInputCheckError = Exception  # type: ignore[assignment,misc]

logger = logging.getLogger(__name__)


# =============================================================================
# 1. ClearanceScope & Zero-Cloud-Egress RBAC Policy (Agno 3.x + ADK 2.16)
# =============================================================================


class ClearanceScope(StrEnum):
    """Data classification & model-egress clearance scope for cianchosaint agents."""

    PUBLIC = "public"
    INTERNAL = "internal"
    RESTRICTED = "restricted"


class ClearanceViolationError(PermissionError, _AgnoInputCheckError):
    """Raised when an internal/restricted workload attempts external cloud egress or unauthorized clearance."""

    def __init__(
        self,
        message: str,
        *,
        additional_data: dict[str, Any] | None = None,
    ) -> None:
        PermissionError.__init__(self, message)
        if _AgnoInputCheckError is not Exception:
            _AgnoInputCheckError.__init__(self, message, additional_data=additional_data)


CLEARANCE_RANK: dict[ClearanceScope, int] = {
    ClearanceScope.PUBLIC: 0,
    ClearanceScope.INTERNAL: 1,
    ClearanceScope.RESTRICTED: 2,
}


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
_CLEARANCE_EXPLICIT_VAR: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "cianchosaint_clearance_explicit",
    default=False,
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
        msg = f"Invalid clearance scope {scope!r}; expected one of {[s.value for s in ClearanceScope]}"
        raise ValueError(msg) from exc


def clearance_satisfies(
    active_scope: ClearanceScope | str | None,
    required_scope: ClearanceScope | str,
) -> bool:
    """Return True iff `active_scope` meets or exceeds `required_scope` (`public` < `internal` < `restricted`)."""
    active = normalize_clearance_scope(active_scope)
    required = normalize_clearance_scope(required_scope)
    return CLEARANCE_RANK[active] >= CLEARANCE_RANK[required]


def min_clearance_scope(
    first: ClearanceScope | str,
    second: ClearanceScope | str,
) -> ClearanceScope:
    """Return the lower (least-privileged) of two clearance scopes."""
    s1 = normalize_clearance_scope(first)
    s2 = normalize_clearance_scope(second)
    return s1 if CLEARANCE_RANK[s1] <= CLEARANCE_RANK[s2] else s2


def resolve_effective_clearance_scope(
    explicit_scope: ClearanceScope | str | None = None,
    *,
    tool_context: Any = None,
    agent_scope: ClearanceScope | str | None = None,
    strict_agent_ceiling: bool = True,
) -> ClearanceScope:
    """Resolve the active clearance scope from call args, ADK ToolContext, ContextVar, and agent ceiling."""
    candidate: ClearanceScope | None = None
    if explicit_scope is not None:
        candidate = normalize_clearance_scope(explicit_scope)
    elif tool_context is not None:
        state = getattr(tool_context, "state", None)
        if isinstance(state, dict) and state.get("clearance_scope") is not None:
            candidate = normalize_clearance_scope(state["clearance_scope"])

    if candidate is None:
        if _CLEARANCE_EXPLICIT_VAR.get():
            candidate = CLEARANCE_SCOPE_VAR.get()
        elif agent_scope is not None:
            candidate = normalize_clearance_scope(agent_scope)
        else:
            candidate = CLEARANCE_SCOPE_VAR.get()

    if strict_agent_ceiling and agent_scope is not None:
        return min_clearance_scope(candidate, agent_scope)
    return candidate


def enforce_minimum_clearance(
    scope: ClearanceScope | str | None,
    minimum_scope: ClearanceScope | str,
    *,
    persona: str,
) -> ClearanceScope:
    """Validate that a persona root agent meets its minimum required `ClearanceScope`."""
    req_min = normalize_clearance_scope(minimum_scope)
    resolved = req_min if scope is None else normalize_clearance_scope(scope)
    if not clearance_satisfies(resolved, req_min):
        msg = (
            f"Persona {persona!r} requires at least ClearanceScope.{req_min.name}; "
            f"downgrade to ClearanceScope.{resolved.name} is forbidden."
        )
        raise ClearanceViolationError(msg)
    return resolved


def select_tools_for_clearance(
    scope: ClearanceScope | str | None,
    *,
    public_tools: Iterable[Any] = (),
    internal_tools: Iterable[Any] = (),
    restricted_tools: Iterable[Any] = (),
) -> list[Any]:
    """Return tools permitted for `scope` (`public` <= `internal` <= `restricted`), deduplicated in order."""
    resolved = normalize_clearance_scope(scope)
    selected: list[Any] = [*public_tools]
    if clearance_satisfies(resolved, ClearanceScope.INTERNAL):
        selected.extend(internal_tools)
    if clearance_satisfies(resolved, ClearanceScope.RESTRICTED):
        selected.extend(restricted_tools)

    seen: set[int] = set()
    unique: list[Any] = []
    for tool in selected:
        marker = id(tool)
        if marker not in seen:
            seen.add(marker)
            unique.append(tool)
    return unique


@contextlib.contextmanager
def clearance_context(scope: ClearanceScope | str) -> Iterator[ClearanceScope]:
    """Context manager setting the active RBAC `ClearanceScope` for the current execution."""
    normalized = normalize_clearance_scope(scope)
    scope_token = CLEARANCE_SCOPE_VAR.set(normalized)
    explicit_token = _CLEARANCE_EXPLICIT_VAR.set(True)
    try:
        yield normalized
    finally:
        _CLEARANCE_EXPLICIT_VAR.reset(explicit_token)
        CLEARANCE_SCOPE_VAR.reset(scope_token)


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
        msg = (
            f"ClearanceScope.{resolved_scope.name} forbids external cloud endpoint {local_url!r}; "
            "UNSLOTH_BASE_URL must target a local Unsloth Studio host (e.g. http://localhost:8888/v1)."
        )
        raise ClearanceViolationError(msg)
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

    - `public`: resolves Tier 1-3 (`gemini-4-neon-aistudio` / `gemini-4-carbon-aistudio` -> Gemma 4)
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
            msg = (
                f"ClearanceScope.{resolved_scope.name} forbids cloud/non-Gemma4 model {model_id!r}. "
                "Only local Tier 3 Unsloth Studio Gemma 4 models are permitted."
            )
            raise ClearanceViolationError(msg)

    if base_url is not None and not is_local_unsloth_endpoint(base_url):
        msg = f"ClearanceScope.{resolved_scope.name} forbids external cloud egress to {base_url!r}."
        raise ClearanceViolationError(msg)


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
            model_id = (
                os.getenv("CIANCHOSAINT_GEMINI_PRO_MODEL", "gemini-4-carbon-aistudio")
                if is_strong
                else os.getenv("CIANCHOSAINT_GEMINI_FLASH_MODEL", "gemini-4-neon-aistudio")
            )
            return Gemini(
                id=model_id,
                api_key=gemini_key,
            )
        except ImportError:
            pass

    return OpenAIChat(
        id=policy.primary_model,
        base_url=policy.base_url,
        api_key=os.getenv("LITELLM_API_KEY", os.getenv("UNSLOTH_API_KEY", "unsloth")),
    )


def _extract_agno_scope(
    *,
    agent: Any = None,
    session_state: dict[str, Any] | None = None,
    run_context: Any = None,
    session: Any = None,
    metadata: dict[str, Any] | None = None,
    fallback_scope: ClearanceScope,
) -> ClearanceScope:
    """Resolve active `ClearanceScope` across Agno 3.x pre/tool hook arguments."""
    raw_scope = (session_state or {}).get("clearance_scope")
    if raw_scope is None and run_context is not None:
        rc_state = getattr(run_context, "session_state", None) or {}
        if isinstance(rc_state, dict):
            raw_scope = rc_state.get("clearance_scope")
        if raw_scope is None:
            rc_meta = getattr(run_context, "metadata", None) or {}
            if isinstance(rc_meta, dict):
                raw_scope = rc_meta.get("clearance_scope")
    if raw_scope is None and session is not None:
        session_data = getattr(session, "session_data", None) or {}
        if isinstance(session_data, dict):
            sess_state = session_data.get("session_state") or {}
            if isinstance(sess_state, dict):
                raw_scope = sess_state.get("clearance_scope")
    if raw_scope is None and isinstance(metadata, dict):
        raw_scope = metadata.get("clearance_scope")
    if raw_scope is None and agent is not None:
        agent_meta = getattr(agent, "metadata", None) or {}
        if isinstance(agent_meta, dict):
            raw_scope = agent_meta.get("clearance_scope")
    if raw_scope is None and _CLEARANCE_EXPLICIT_VAR.get():
        return CLEARANCE_SCOPE_VAR.get()
    return normalize_clearance_scope(raw_scope or fallback_scope)


def make_agno_clearance_guard(
    default_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
) -> Callable[..., None]:
    """Build an Agno 3.x `pre_hooks` guardrail that blocks external cloud egress for internal/restricted scopes."""
    fallback_scope = normalize_clearance_scope(default_scope)

    def _clearance_pre_hook(
        run_input: Any = None,
        agent: Any = None,
        session_state: dict[str, Any] | None = None,
        run_context: Any = None,
        session: Any = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        active_scope = _extract_agno_scope(
            agent=agent,
            session_state=session_state,
            run_context=run_context,
            session=session,
            metadata=metadata,
            fallback_scope=fallback_scope,
        )

        if agent is not None and getattr(agent, "model", None) is not None:
            model_obj = agent.model
            model_id = getattr(model_obj, "id", None) or str(model_obj)
            provider = str(getattr(model_obj, "provider", "") or "")
            base_url = getattr(model_obj, "base_url", None) or getattr(model_obj, "api_base", None)
            if active_scope in (ClearanceScope.INTERNAL, ClearanceScope.RESTRICTED):
                if provider.lower() in {"google", "vertexai", "anthropic", "gemini"} and base_url is None:
                    msg = (
                        f"ClearanceScope.{active_scope.name} blocks cloud provider {provider!r} "
                        f"(model={model_id!r})."
                    )
                    raise ClearanceViolationError(msg)
                if base_url is None:
                    msg = (
                        f"ClearanceScope.{active_scope.name} requires an explicit local Unsloth Studio "
                        f"base_url on model {model_id!r} (zero external cloud egress)."
                    )
                    raise ClearanceViolationError(msg)
                validate_model_for_clearance(str(model_id), active_scope, base_url=str(base_url))

    _clearance_pre_hook.__agent_clearance_scope__ = fallback_scope  # type: ignore[attr-defined]
    return _clearance_pre_hook


def _iter_callable_chain(obj: Any) -> Iterator[Any]:
    """Yield `obj` and any wrapped/delegate callables (`entrypoint`, `func`, `__wrapped__`)."""
    seen: set[int] = set()
    stack = [obj]
    while stack:
        current = stack.pop(0)
        if current is None or id(current) in seen:
            continue
        seen.add(id(current))
        yield current
        for attr in ("__wrapped__", "entrypoint", "func"):
            nested = getattr(current, attr, None)
            if nested is not None and id(nested) not in seen:
                stack.append(nested)


def _find_tool_security_attr(candidates: Iterable[Any], attr: str, default: Any = None) -> Any:
    """Find the first non-None security attribute across a callable / wrapper chain."""
    for root in candidates:
        if root is None:
            continue
        for node in _iter_callable_chain(root):
            val = getattr(node, attr, None)
            if val is not None:
                return val
    return default


def _lookup_agno_tool_callable(agent: Any, function_name: str, function_call: Any) -> Any:
    """Resolve the underlying Python callable for an Agno 3.x tool invocation."""
    for node in _iter_callable_chain(function_call):
        if (
            getattr(node, "__required_clearance_scope__", None) is not None
            or getattr(node, "__hitl_confirmation_required__", False)
        ):
            return node
    for entry in getattr(agent, "tools", None) or []:
        functions_map = getattr(entry, "functions", None)
        if isinstance(functions_map, dict) and function_name in functions_map:
            toolkit_fn = functions_map[function_name]
            return getattr(toolkit_fn, "entrypoint", None) or toolkit_fn
        entry_name = getattr(entry, "name", None) or getattr(entry, "__name__", None)
        if entry_name == function_name:
            return getattr(entry, "entrypoint", None) or getattr(entry, "func", None) or entry
        func_obj = getattr(entry, "func", None)
        if func_obj is not None and getattr(func_obj, "__name__", None) == function_name:
            return func_obj
    return function_call


def make_agno_tool_guard(
    default_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
) -> Callable[..., Any]:
    """Build an Agno 3.x `tool_hooks` middleware enforcing per-tool `ClearanceScope` RBAC and HITL."""
    fallback_scope = normalize_clearance_scope(default_scope)

    def _agno_tool_guard(
        function_name: str,
        function_call: Callable[..., Any],
        arguments: dict[str, Any],
        agent: Any = None,
        run_context: Any = None,
    ) -> Any:
        target = _lookup_agno_tool_callable(agent, function_name, function_call)
        candidates = (function_call, target)
        agent_meta = (getattr(agent, "metadata", None) or {}) if agent is not None else {}
        agent_scope = agent_meta.get("clearance_scope") if isinstance(agent_meta, dict) else None
        resolved_agent_scope = normalize_clearance_scope(agent_scope or fallback_scope)

        rc_state = getattr(run_context, "session_state", None) if run_context is not None else None
        explicit_arg_scope = arguments.get("clearance_scope") if isinstance(arguments, dict) else None
        if explicit_arg_scope is None and isinstance(rc_state, dict):
            explicit_arg_scope = rc_state.get("clearance_scope")

        active_scope = resolve_effective_clearance_scope(
            explicit_arg_scope,
            agent_scope=resolved_agent_scope,
        )

        required_scope = _find_tool_security_attr(candidates, "__required_clearance_scope__")
        if required_scope is not None and not clearance_satisfies(active_scope, required_scope):
            msg = (
                f"Tool {function_name!r} requires ClearanceScope.{normalize_clearance_scope(required_scope).name} "
                f"but active scope is ClearanceScope.{active_scope.name}."
            )
            raise ClearanceViolationError(msg)

        if bool(_find_tool_security_attr(candidates, "__hitl_confirmation_required__", False)):
            arg_confirmed = isinstance(arguments, dict) and arguments.get("hitl_confirmed") is True
            state_confirmed = isinstance(rc_state, dict) and rc_state.get("hitl_confirmed") is True
            hitl_now_confirmed = arg_confirmed or state_confirmed or HITL_CONFIRMED_VAR.get() is True
            if not hitl_now_confirmed:
                reason = _find_tool_security_attr(
                    candidates,
                    "__hitl_reason__",
                    f"Human-in-the-loop confirmation required before executing {function_name!r}.",
                )
                return _build_hitl_checkpoint_payload(
                    function_name,
                    reason=reason,
                    action_label=_find_tool_security_attr(
                        candidates, "__hitl_action_label__", function_name
                    ),
                )
        else:
            hitl_now_confirmed = HITL_CONFIRMED_VAR.get() is True

        def _invoke_guarded() -> Any:
            with clearance_context(active_scope):
                if hitl_now_confirmed:
                    with hitl_approved():
                        return function_call(**arguments)
                return function_call(**arguments)

        result = _invoke_guarded()
        if inspect.isawaitable(result):
            async def _await_in_security_context() -> Any:
                with clearance_context(active_scope):
                    if hitl_now_confirmed:
                        with hitl_approved():
                            return await result
                    return await result

            return _await_in_security_context()
        return result

    return _agno_tool_guard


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
    """Create an Agno 3.3.1 `Agent` pre-configured with RBAC `ClearanceScope` routing, pre-hook, and tool-hook."""
    from agno.agent import Agent

    resolved_scope = normalize_clearance_scope(clearance_scope)
    model = resolve_agno_model_for_clearance(
        resolved_scope,
        role=role,
        unsloth_base_url=unsloth_base_url,
    )
    guard = make_agno_clearance_guard(resolved_scope)
    tool_guard = make_agno_tool_guard(resolved_scope)
    existing_pre_hooks = list(kwargs.pop("pre_hooks", None) or [])
    existing_tool_hooks = list(kwargs.pop("tool_hooks", None) or [])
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
        tool_hooks=[tool_guard, *existing_tool_hooks],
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
            with contextlib.suppress(Exception):
                tool_context.request_confirmation(hint=reason)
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


def _copy_security_metadata(source: Any, target: Any) -> None:
    """Propagate clearance-scope and HITL attributes across decorator and FunctionTool layers."""
    for attr in (
        "__required_clearance_scope__",
        "__hitl_confirmation_required__",
        "__hitl_reason__",
        "__hitl_action_label__",
        "__accepts_tool_context__",
        "__accepts_clearance_scope__",
        "__accepts_hitl_confirmed__",
    ):
        val = getattr(source, attr, None)
        if val is not None and getattr(target, attr, None) is None:
            setattr(target, attr, val)


def require_clearance_scope(
    required_scope: ClearanceScope | str,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator enforcing `ClearanceScope` RBAC before a sensitive tool or helper executes."""
    normalized_required = normalize_clearance_scope(required_scope)

    def _decorator(target: Callable[..., Any]) -> Callable[..., Any]:
        tool_name = target.__name__
        sig = inspect.signature(target)
        accepts_scope_kwarg = "clearance_scope" in sig.parameters or bool(
            getattr(target, "__accepts_clearance_scope__", False)
        )
        accepts_tool_ctx_kwarg = "tool_context" in sig.parameters or bool(
            getattr(target, "__accepts_tool_context__", False)
        )
        accepts_var_kw = any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        )

        def _validate_and_prepare(
            args: tuple[Any, ...], kwargs: dict[str, Any]
        ) -> tuple[ClearanceScope, bool, dict[str, Any]]:
            call_kwargs = dict(kwargs)
            explicit_scope = call_kwargs.get("clearance_scope")
            if not accepts_scope_kwarg and not accepts_var_kw:
                call_kwargs.pop("clearance_scope", None)

            tool_ctx = call_kwargs.get("tool_context")
            if not accepts_tool_ctx_kwarg and not accepts_var_kw:
                call_kwargs.pop("tool_context", None)

            if tool_ctx is None:
                for arg in args:
                    if hasattr(arg, "state") or hasattr(arg, "tool_confirmation"):
                        tool_ctx = arg
                        break

            active_scope = resolve_effective_clearance_scope(
                explicit_scope,
                tool_context=tool_ctx,
            )
            if not clearance_satisfies(active_scope, normalized_required):
                msg = (
                    f"Tool {tool_name!r} requires ClearanceScope.{normalized_required.name} "
                    f"(denied under ClearanceScope.{active_scope.name})."
                )
                raise ClearanceViolationError(msg)
            has_explicit_ctx = explicit_scope is not None or (
                isinstance(getattr(tool_ctx, "state", None), dict)
                and tool_ctx.state.get("clearance_scope") is not None
            )
            return active_scope, has_explicit_ctx, call_kwargs

        if inspect.iscoroutinefunction(target):

            @functools.wraps(target)
            async def _async_clearance_wrapper(*args: Any, **kwargs: Any) -> Any:
                active_scope, has_explicit_ctx, clean_kwargs = _validate_and_prepare(args, kwargs)
                if has_explicit_ctx:
                    with clearance_context(active_scope):
                        return await target(*args, **clean_kwargs)
                return await target(*args, **clean_kwargs)

            _async_clearance_wrapper.__signature__ = sig  # type: ignore[attr-defined]
            _copy_security_metadata(target, _async_clearance_wrapper)
            _async_clearance_wrapper.__required_clearance_scope__ = normalized_required  # type: ignore[attr-defined]
            _async_clearance_wrapper.__accepts_clearance_scope__ = True  # type: ignore[attr-defined]
            _async_clearance_wrapper.__accepts_tool_context__ = True  # type: ignore[attr-defined]
            return _async_clearance_wrapper

        @functools.wraps(target)
        def _sync_clearance_wrapper(*args: Any, **kwargs: Any) -> Any:
            active_scope, has_explicit_ctx, clean_kwargs = _validate_and_prepare(args, kwargs)
            if has_explicit_ctx:
                with clearance_context(active_scope):
                    return target(*args, **clean_kwargs)
            return target(*args, **clean_kwargs)

        _sync_clearance_wrapper.__signature__ = sig  # type: ignore[attr-defined]
        _copy_security_metadata(target, _sync_clearance_wrapper)
        _sync_clearance_wrapper.__required_clearance_scope__ = normalized_required  # type: ignore[attr-defined]
        _sync_clearance_wrapper.__accepts_clearance_scope__ = True  # type: ignore[attr-defined]
        _sync_clearance_wrapper.__accepts_tool_context__ = True  # type: ignore[attr-defined]
        return _sync_clearance_wrapper

    return _decorator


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
        accepts_hitl_kwarg = "hitl_confirmed" in sig.parameters or bool(
            getattr(target, "__accepts_hitl_confirmed__", False)
        )
        accepts_tool_ctx_kwarg = "tool_context" in sig.parameters or bool(
            getattr(target, "__accepts_tool_context__", False)
        )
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
                with hitl_approved():
                    return await target(*args, **clean_kwargs)

            _async_wrapper.__signature__ = sig  # type: ignore[attr-defined]
            _copy_security_metadata(target, _async_wrapper)
            _async_wrapper.__hitl_confirmation_required__ = True  # type: ignore[attr-defined]
            _async_wrapper.__hitl_reason__ = effective_reason  # type: ignore[attr-defined]
            _async_wrapper.__hitl_action_label__ = effective_label  # type: ignore[attr-defined]
            _async_wrapper.__accepts_hitl_confirmed__ = True  # type: ignore[attr-defined]
            _async_wrapper.__accepts_tool_context__ = True  # type: ignore[attr-defined]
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
            with hitl_approved():
                return target(*args, **clean_kwargs)

        _sync_wrapper.__signature__ = sig  # type: ignore[attr-defined]
        _copy_security_metadata(target, _sync_wrapper)
        _sync_wrapper.__hitl_confirmation_required__ = True  # type: ignore[attr-defined]
        _sync_wrapper.__hitl_reason__ = effective_reason  # type: ignore[attr-defined]
        _sync_wrapper.__hitl_action_label__ = effective_label  # type: ignore[attr-defined]
        _sync_wrapper.__accepts_hitl_confirmed__ = True  # type: ignore[attr-defined]
        _sync_wrapper.__accepts_tool_context__ = True  # type: ignore[attr-defined]
        return _sync_wrapper

    if func is not None:
        return _decorator(func)
    return _decorator


def wrap_adk_hitl_tool(
    func: Callable[..., Any] | Any,
    *,
    reason: str | None = None,
    action_label: str | None = None,
    clearance_scope: ClearanceScope | str | None = None,
) -> Any:
    """Wrap `func` with optional `ClearanceScope` RBAC + `@require_hitl_confirmation` + ADK 2.16 `FunctionTool`."""
    raw_func = getattr(func, "func", func)
    guarded = (
        raw_func
        if getattr(raw_func, "__hitl_confirmation_required__", False)
        else require_hitl_confirmation(raw_func, reason=reason, action_label=action_label)
    )
    if clearance_scope is not None and getattr(guarded, "__required_clearance_scope__", None) is None:
        guarded = require_clearance_scope(clearance_scope)(guarded)
    elif getattr(func, "__required_clearance_scope__", None) is not None and getattr(guarded, "__required_clearance_scope__", None) is None:
        guarded = require_clearance_scope(func.__required_clearance_scope__)(guarded)

    try:
        from google.adk.tools import FunctionTool

        tool = FunctionTool(func=guarded, require_confirmation=True)
        _copy_security_metadata(guarded, tool)
        return tool
    except ImportError:
        return guarded


def make_adk_security_before_tool_callback(
    agent_clearance_scope: ClearanceScope | str | None = None,
) -> Callable[[Any, dict[str, Any], Any], dict[str, Any] | None]:
    """Create an ADK 2.16 `before_tool_callback` enforcing RBAC clearance scopes and HITL checkpoints."""
    resolved_agent_scope = (
        normalize_clearance_scope(agent_clearance_scope)
        if agent_clearance_scope is not None
        else None
    )

    def _security_before_tool_callback(
        tool: Any,
        args: dict[str, Any],
        tool_context: Any,
    ) -> dict[str, Any] | None:
        func = getattr(tool, "func", None)
        tool_name = getattr(tool, "name", None) or getattr(func, "__name__", "unknown_tool")
        safe_args = args if isinstance(args, dict) else {}

        required_scope = getattr(tool, "__required_clearance_scope__", None) or getattr(
            func, "__required_clearance_scope__", None
        )
        if required_scope is not None:
            active_scope = resolve_effective_clearance_scope(
                safe_args.get("clearance_scope"),
                tool_context=tool_context,
                agent_scope=resolved_agent_scope,
            )
            if not clearance_satisfies(active_scope, required_scope):
                msg = (
                    f"Tool {tool_name!r} requires ClearanceScope.{normalize_clearance_scope(required_scope).name} "
                    f"(denied under ClearanceScope.{active_scope.name})."
                )
                raise ClearanceViolationError(msg)

        requires_hitl = bool(
            getattr(tool, "__hitl_confirmation_required__", False)
            or getattr(func, "__hitl_confirmation_required__", False)
            or getattr(tool, "_require_confirmation", False)
        )
        if not requires_hitl:
            return None

        if (
            safe_args.get("hitl_confirmed") is True
            or HITL_CONFIRMED_VAR.get() is True
            or _is_tool_context_confirmed(tool_name, tool_context)
        ):
            return None

        reason = (
            getattr(tool, "__hitl_reason__", None)
            or getattr(func, "__hitl_reason__", None)
            or f"Human-in-the-loop confirmation required before executing {tool_name!r}."
        )
        action_label = (
            getattr(tool, "__hitl_action_label__", None)
            or getattr(func, "__hitl_action_label__", None)
            or tool_name
        )
        return _build_hitl_checkpoint_payload(
            tool_name,
            reason=reason,
            action_label=action_label,
            tool_context=tool_context,
        )

    _security_before_tool_callback.__agent_clearance_scope__ = resolved_agent_scope  # type: ignore[attr-defined]
    return _security_before_tool_callback


def hitl_before_tool_callback(
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
) -> dict[str, Any] | None:
    """ADK 2.16 `before_tool_callback` enforcing RBAC clearance scopes and HITL checkpoints."""
    return make_adk_security_before_tool_callback(None)(tool, args, tool_context)


def get_agent_clearance_scope(agent: Any) -> ClearanceScope:
    """Introspect the enforced `ClearanceScope` on an ADK LlmAgent, Agno Agent, or CianchosaintAgentBase."""
    if agent is None:
        return ClearanceScope.PUBLIC
    direct = getattr(agent, "clearance_scope", None)
    if direct is not None:
        return normalize_clearance_scope(direct)
    meta = getattr(agent, "metadata", None)
    if isinstance(meta, dict) and meta.get("clearance_scope") is not None:
        return normalize_clearance_scope(meta["clearance_scope"])
    cb = getattr(agent, "before_tool_callback", None)
    cb_scope = getattr(cb, "__agent_clearance_scope__", None)
    if cb_scope is not None:
        return normalize_clearance_scope(cb_scope)
    return ClearanceScope.PUBLIC


__all__ = [
    "CLEARANCE_RANK",
    "CLEARANCE_SCOPE_VAR",
    "ClearancePolicy",
    "ClearanceScope",
    "ClearanceViolationError",
    "HITLConfirmationRequiredError",
    "HITL_CONFIRMED_VAR",
    "LOCAL_TIER3_GEMMA4_MODELS",
    "clearance_context",
    "clearance_satisfies",
    "enforce_minimum_clearance",
    "get_agent_clearance_scope",
    "get_clearance_policy",
    "hitl_approved",
    "hitl_before_tool_callback",
    "is_local_unsloth_endpoint",
    "make_adk_security_before_tool_callback",
    "make_agno_clearance_guard",
    "make_agno_tool_guard",
    "make_clearance_scoped_agno_agent",
    "min_clearance_scope",
    "normalize_clearance_scope",
    "require_clearance_scope",
    "require_hitl_confirmation",
    "resolve_agno_model_for_clearance",
    "resolve_effective_clearance_scope",
    "resolve_model_for_clearance",
    "select_tools_for_clearance",
    "validate_model_for_clearance",
    "wrap_adk_hitl_tool",
]
