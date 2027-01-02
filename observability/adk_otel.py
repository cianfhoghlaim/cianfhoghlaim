"""Unified ADK OTLP, AG-UI trace middleware, secrets scrubbing, and @trace_agent.

Promotes the 2026 ADK OTLP 6-env-var contract and allow-list URL/env hygiene
from ``sruth/gemini_hackathon`` alongside the ``@trace_agent`` decorator from
``sruth/tuatha`` into the canonical ``cianfhoghlaim.observability`` surface.
"""
from __future__ import annotations

import functools
import logging
import os
import re
from collections.abc import Callable
from typing import Any, TypeVar
from urllib.parse import urlsplit, urlunsplit

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])

SAFE_ENV_KEYS: frozenset[str] = frozenset(
    {
        "MODEL_PROFILE",
        "CIANFHOGHLAIM_ENV",
        "CIANFHOGHLAIM_LITELLM_URL",
        "CIANFHOGHLAIM_LANGFUSE_URL",
        "CIANFHOGHLAIM_MLFLOW_URL",
        "CIANFHOGHLAIM_LANCEDB_URL",
        "CIANFHOGHLAIM_FALKORDB_URL",
        "OTEL_SERVICE_NAME",
        "OTEL_SEMCONV_STABILITY_OPT_IN",
        "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT",
        "ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS",
        "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY",
        "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
        "USE_LOCAL_SCRAPES",
    }
)

_SECRET_QUERY_RE = re.compile(r"(api_?key|token|secret|password|sig)=[^&]+", re.IGNORECASE)


def scrub_url(url: str) -> str:
    """Strip credentials and secret query params from a URL before logging."""
    if not url:
        return url
    parts = urlsplit(url)
    netloc = parts.hostname or ""
    if parts.port:
        netloc = f"{netloc}:{parts.port}"
    query = _SECRET_QUERY_RE.sub(r"\1=REDACTED", parts.query)
    return urlunsplit((parts.scheme, netloc, parts.path, query, ""))


def safe_env_snapshot() -> dict[str, str]:
    """Return an allow-listed snapshot of non-secret runtime env vars."""
    return {
        k: scrub_url(v) if "URL" in k or "ENDPOINT" in k else v
        for k, v in os.environ.items()
        if k in SAFE_ENV_KEYS
    }


def init_adk_otel(
    service_name: str = "cianfhoghlaim-agents",
    *,
    otlp_endpoint: str | None = None,
) -> dict[str, Any] | None:
    """Configure the 2026 ADK OTLP 6-env-var contract & optional OpenInference hook.

    Degrades gracefully to ``None`` when OpenTelemetry or OpenInference packages
    are not installed or when running offline without an OTLP endpoint.
    """
    os.environ.setdefault("OTEL_SERVICE_NAME", service_name)
    os.environ.setdefault("OTEL_SEMCONV_STABILITY_OPT_IN", "gen_ai_latest_experimental")
    os.environ.setdefault("OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", "EVENT_ONLY")
    os.environ.setdefault("ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS", "false")
    os.environ.setdefault("GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY", "true")

    endpoint = otlp_endpoint or os.environ.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")
    if not endpoint:
        logger.debug("adk_otel: no OTEL_EXPORTER_OTLP_TRACES_ENDPOINT set; offline no-op")
        return None

    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
        exporter = OTLPSpanExporter(endpoint=endpoint)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)
    except Exception as exc:  # noqa: BLE001
        logger.debug("adk_otel: OTel SDK init skipped (%s)", exc)
        return None

    instrumentor: Any = None
    try:
        from openinference.instrumentation.google_adk import GoogleADKInstrumentor

        instrumentor = GoogleADKInstrumentor()
        instrumentor.instrument()
    except Exception as exc:  # noqa: BLE001
        logger.debug("adk_otel: OpenInference GoogleADKInstrumentor skipped (%s)", exc)

    # Also invoke Logfire's native Google ADK + google-genai instrumentors and MLflow autolog
    try:
        from .logfire_config import instrument_google_adk

        instrument_google_adk()
    except Exception as exc:  # noqa: BLE001
        logger.debug("adk_otel: logfire instrument_google_adk skipped (%s)", exc)

    try:
        import mlflow  # type: ignore[import-untyped]

        for mod_name in ("gemini", "litellm"):
            sub = getattr(mlflow, mod_name, None)
            autolog_fn = getattr(sub, "autolog", None)
            if callable(autolog_fn):
                autolog_fn(silent=True)
    except Exception:
        pass

    return {
        "tracer_provider": provider,
        "exporter": exporter,
        "instrumentor": instrumentor,
    }


_ADK_FULL_OBS_READY = False


def init_adk_full_observability(service_name: str = "cianfhoghlaim-adk") -> dict[str, bool]:
    """Idempotent one-shot initializer for Google ADK v2.16 + Logfire + MLflow + structlog JSON."""
    global _ADK_FULL_OBS_READY
    if _ADK_FULL_OBS_READY:
        return {"adk_otel": True, "logfire": True, "mlflow": True, "structlog": True}

    status = {"adk_otel": False, "logfire": False, "mlflow": False, "structlog": False}
    try:
        from .logging import configure_logging

        configure_logging(level=os.environ.get("CIANFHOGHLAIM_LOG_LEVEL", "INFO"))
        status["structlog"] = True
    except Exception:
        pass

    try:
        from .logfire_config import ensure_initialized, instrument_google_adk

        status["logfire"] = bool(ensure_initialized())
        instrument_google_adk()
    except Exception:
        pass

    try:
        status["adk_otel"] = init_adk_otel(service_name=service_name) is not None
    except Exception:
        pass

    try:
        from .mlflow_config import init_mlflow

        if os.environ.get("MLFLOW_TRACKING_URI") or os.environ.get("CIANFHOGHLAIM_MLFLOW_URL"):
            status["mlflow"] = bool(init_mlflow(experiment_name="cianfhoghlaim-adk-agents"))
    except Exception:
        pass

    _ADK_FULL_OBS_READY = True
    return status


def trace_agent(subject: str, *, as_type: str = "generation") -> Callable[[F], F]:
    """Decorator tracing an agent function via Langfuse v4/v3 ``@observe`` with offline fallback."""

    def decorator(fn: F) -> F:
        span_name = f"agent.{subject}.{fn.__name__}"
        try:
            from langfuse import observe as _lf_observe  # type: ignore[import-untyped]

            wrapped = _lf_observe(name=span_name, as_type=as_type)(fn)
            return wrapped  # type: ignore[return-value]
        except Exception:  # noqa: BLE001
            @functools.wraps(fn)
            def _passthrough(*args: Any, **kwargs: Any) -> Any:
                return fn(*args, **kwargs)

            return _passthrough  # type: ignore[return-value]

    return decorator


class AguiTraceMiddleware:
    """Lightweight ASGI middleware stamping AG-UI requests with trace correlation headers."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        from .platform_tracer import get_tracer

        tracer = get_tracer()
        path = scope.get("path", "/")
        with tracer.span(f"agui.http:{path}"):
            await self.app(scope, receive, send)


__all__ = [
    "AguiTraceMiddleware",
    "SAFE_ENV_KEYS",
    "init_adk_full_observability",
    "init_adk_otel",
    "safe_env_snapshot",
    "scrub_url",
    "trace_agent",
]
