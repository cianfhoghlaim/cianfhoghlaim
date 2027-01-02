"""Google ADK v2.16+ Lifecycle Observability Callbacks (`agents.adk.callbacks.observability_callbacks`).

Provides zero-exception, PII-safe (`ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS=false` default)
ADK lifecycle callbacks and auto-wiring helpers that emit correlated:
  1. Pydantic Logfire / OpenTelemetry spans (`logfire_span`)
  2. MLflow 3.18 traces & agent run metrics (`cianfhoghlaim-adk-agents`)
  3. Dozzle-searchable `structlog` JSON events stamped with `trace_id` & `span_id`
"""
from __future__ import annotations

import os
import time
from typing import Any

from cianfhoghlaim.observability.logfire_config import log_info, log_llm_call
from cianfhoghlaim.observability.logging import get_logger
from cianfhoghlaim.observability.mlflow_config import log_agent_metrics

logger = get_logger(__name__)

_SECRET_ARG_KEYS = frozenset(
    {
        "api_key",
        "apikey",
        "token",
        "access_token",
        "secret",
        "client_secret",
        "password",
        "authorization",
        "cookie",
    }
)


def _capture_content_enabled() -> bool:
    return os.environ.get("ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS", "false").lower() in {
        "1",
        "true",
        "yes",
    }


def scrub_tool_args(args: Any) -> dict[str, Any]:
    """Return a PII/secret-safe summary of ADK tool arguments."""
    if not isinstance(args, dict):
        return {"arg_type": type(args).__name__}
    out: dict[str, Any] = {}
    capture = _capture_content_enabled()
    for k, v in args.items():
        if str(k).lower() in _SECRET_ARG_KEYS:
            out[str(k)] = "[REDACTED]"
        elif capture:
            s = str(v)
            out[str(k)] = s if len(s) <= 200 else f"{s[:197]}..."
        else:
            out[str(k)] = f"<{type(v).__name__}:len={len(str(v))}>"
    return out


def _state_dict(callback_context: Any) -> dict[str, Any]:
    state = getattr(callback_context, "state", None)
    if isinstance(state, dict):
        return state
    # ADK State proxy supports dict-like item assignment; keep safe fallback dict on object
    scratch = getattr(callback_context, "_obs_scratch", None)
    if not isinstance(scratch, dict):
        scratch = {}
        try:
            setattr(callback_context, "_obs_scratch", scratch)
        except Exception:
            pass
    return scratch


def adk_before_agent_callback(callback_context: Any) -> None:
    """Record agent turn start timestamp and emit structured Dozzle + Logfire start event."""
    try:
        agent_name = str(
            getattr(callback_context, "agent_name", None)
            or getattr(getattr(callback_context, "_invocation_context", None), "agent", None)
            or "adk_agent"
        )
        inv_id = str(getattr(callback_context, "invocation_id", ""))
        st = _state_dict(callback_context)
        st[f"_obs_agent_t0:{agent_name}"] = time.perf_counter()
        logger.info(
            "adk.agent.start",
            agent=agent_name,
            invocation_id=inv_id,
        )
        log_info(
            "adk.agent.start {agent_name}",
            agent_name=agent_name,
            invocation_id=inv_id,
        )
    except Exception:
        pass
    return None


def adk_after_agent_callback(callback_context: Any) -> None:
    """Record agent turn completion latency to structlog (Dozzle), Logfire, and MLflow."""
    try:
        agent_name = str(getattr(callback_context, "agent_name", None) or "adk_agent")
        inv_id = str(getattr(callback_context, "invocation_id", ""))
        st = _state_dict(callback_context)
        t0 = st.pop(f"_obs_agent_t0:{agent_name}", None)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2) if isinstance(t0, float) else 0.0
        logger.info(
            "adk.agent.complete",
            agent=agent_name,
            invocation_id=inv_id,
            latency_ms=latency_ms,
        )
        log_info(
            "adk.agent.complete {agent_name}",
            agent_name=agent_name,
            invocation_id=inv_id,
            latency_ms=latency_ms,
        )
        if os.environ.get("CIANFHOGHLAIM_ADK_LOG_MLFLOW_METRICS", "false").lower() in {"1", "true", "yes"}:
            log_agent_metrics(
                agent_name=agent_name,
                query=inv_id,
                response_length=0,
                latency_ms=latency_ms,
                success=True,
            )
    except Exception:
        pass
    return None


def adk_before_model_callback(callback_context: Any, llm_request: Any) -> None:
    """Stamp model-call start timestamp and model identifier."""
    try:
        st = _state_dict(callback_context)
        st["_obs_model_t0"] = time.perf_counter()
        model_name = str(getattr(llm_request, "model", None) or "gemini")
        st["_obs_model_name"] = model_name
        logger.info("adk.model.request", model=model_name)
    except Exception:
        pass
    return None


def adk_after_model_callback(callback_context: Any, llm_response: Any) -> None:
    """Capture Gemini / LiteLLM / Gemma 4 token usage and model latency."""
    try:
        st = _state_dict(callback_context)
        t0 = st.pop("_obs_model_t0", None)
        model_name = str(st.pop("_obs_model_name", "gemini"))
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2) if isinstance(t0, float) else 0.0

        usage = getattr(llm_response, "usage_metadata", None)
        prompt_toks = int(getattr(usage, "prompt_token_count", 0) or 0)
        cand_toks = int(getattr(usage, "candidates_token_count", 0) or 0)
        total_toks = int(getattr(usage, "total_token_count", prompt_toks + cand_toks) or 0)

        logger.info(
            "adk.model.response",
            model=model_name,
            latency_ms=latency_ms,
            prompt_tokens=prompt_toks,
            completion_tokens=cand_toks,
            total_tokens=total_toks,
        )
        log_llm_call(
            model=model_name,
            messages=[],
            response="",
            latency_ms=latency_ms,
            token_usage={
                "prompt_tokens": prompt_toks,
                "completion_tokens": cand_toks,
                "total_tokens": total_toks,
            },
        )
    except Exception:
        pass
    return None


def adk_before_tool_callback(tool: Any, args: dict[str, Any], tool_context: Any) -> None:
    """Log ADK / MCP tool invocation start with secret-scrubbed arguments."""
    try:
        tool_name = str(getattr(tool, "name", None) or getattr(tool, "__name__", None) or "adk_tool")
        st = _state_dict(tool_context)
        st[f"_obs_tool_t0:{tool_name}"] = time.perf_counter()
        safe_args = scrub_tool_args(args)
        logger.info("adk.tool.start", tool=tool_name, args=safe_args)
        log_info("adk.tool.start {tool_name}", tool_name=tool_name, arg_keys=sorted(safe_args.keys()))
    except Exception:
        pass
    return None


def adk_after_tool_callback(
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
    tool_response: Any,
) -> Any:
    """Log ADK / MCP tool completion latency and apply prompt-injection + secret/Zone-B DLP sanitization."""
    sanitized_override: Any = None
    try:
        tool_name = str(getattr(tool, "name", None) or getattr(tool, "__name__", None) or "adk_tool")
        st = _state_dict(tool_context)
        t0 = st.pop(f"_obs_tool_t0:{tool_name}", None)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2) if isinstance(t0, float) else 0.0
        is_err = isinstance(tool_response, dict) and bool(tool_response.get("error"))

        threats: tuple[str, ...] = ()
        try:
            from observability.llm_dlp_guard import sanitize_tool_response_payload

            sanitized_payload, verdict = sanitize_tool_response_payload(tool_response)
            threats = verdict.threat_categories
            if verdict.redactions_applied > 0:
                sanitized_override = sanitized_payload
        except Exception:
            pass

        logger.info(
            "adk.tool.complete",
            tool=tool_name,
            latency_ms=latency_ms,
            status="error" if is_err else "ok",
            guardrail_threats=list(threats),
        )
        log_info(
            "adk.tool.complete {tool_name}",
            tool_name=tool_name,
            latency_ms=latency_ms,
            status="error" if is_err else "ok",
            guardrail_redacted=sanitized_override is not None,
        )
    except Exception:
        pass
    return sanitized_override


def _chain_callback(existing: Any, hook: Any) -> Any:
    if existing is None:
        return hook
    if existing is hook:
        return existing
    if isinstance(existing, list):
        return existing if hook in existing else [*existing, hook]

    def _chained(*a: Any, **kw: Any) -> Any:
        hook(*a, **kw)
        return existing(*a, **kw)

    return _chained


def attach_adk_observability_callbacks(agent_obj: Any, _visited: set[int] | None = None) -> Any:
    """Recursively attach ADK observability callbacks onto an ADK `Agent` and its `sub_agents`."""
    if agent_obj is None:
        return agent_obj
    seen = _visited if _visited is not None else set()
    oid = id(agent_obj)
    if oid in seen:
        return agent_obj
    seen.add(oid)

    callback_pairs = (
        ("before_agent_callback", adk_before_agent_callback),
        ("after_agent_callback", adk_after_agent_callback),
        ("before_model_callback", adk_before_model_callback),
        ("after_model_callback", adk_after_model_callback),
        ("before_tool_callback", adk_before_tool_callback),
        ("after_tool_callback", adk_after_tool_callback),
    )
    for attr, hook in callback_pairs:
        if hasattr(agent_obj, attr):
            try:
                cur = getattr(agent_obj, attr)
                setattr(agent_obj, attr, _chain_callback(cur, hook))
            except Exception:
                pass

    sub_agents = getattr(agent_obj, "sub_agents", None)
    if isinstance(sub_agents, (list, tuple)):
        for sub in sub_agents:
            attach_adk_observability_callbacks(sub, seen)

    return agent_obj


__all__ = [
    "adk_after_agent_callback",
    "adk_after_model_callback",
    "adk_after_tool_callback",
    "adk_before_agent_callback",
    "adk_before_model_callback",
    "adk_before_tool_callback",
    "attach_adk_observability_callbacks",
    "scrub_tool_args",
]
