"""Canonical Pydantic Logfire configuration for Cianfhoghlaim with Zone-B air-gap guard.

Strict ordering rules (per `logfire-instrumentation` skill):
  1. `logfire.configure(...)` is called **once per process** BEFORE any `instrument_*()` calls.
  2. Fail-closed **Zone-B Air-Gap Guard**: When `source_path` targets `stedding/` / private vaults,
     or when `USE_OFFLINE_ONLY=true` / `LOGFIRE_TOKEN` is unset, `send_to_logfire=False` is forced
     so zero private traces ever egress to cloud `logfire-api.pydantic.dev`. Local OTLP spans can
     still export to self-hosted `http://localhost:4318` (Logfire OTel / Langfuse ClickHouse).
  3. Structured `{key}` placeholders are used everywhere — never f-strings in Logfire messages.
"""
from __future__ import annotations

import logging
import os
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

logger = logging.getLogger(__name__)

_INIT_LOCK = threading.Lock()
_INITIALIZED = False
_CONFIGURED_AIRGAPPED = False
_LOGFIRE: Any = None

_ZONE_B_MARKERS = ("stedding/", "dlithe_vault", "chosaint_vault", "identity/", "personal_archive")


def _is_zone_b_or_offline(source_path: str | None = None) -> bool:
    env_offline = os.environ.get("USE_OFFLINE_ONLY", "").lower() in {"1", "true", "yes"}
    env_airgap = os.environ.get("LOGFIRE_AIRGAP", "").lower() in {"1", "true", "yes"}
    if env_offline or env_airgap:
        return True
    if source_path:
        low = source_path.replace("\\", "/").lower()
        if any(marker in low for marker in _ZONE_B_MARKERS):
            return True
    return False


def is_initialized() -> bool:
    """Return True if Logfire was initialized in this process."""
    return _INITIALIZED


def is_airgapped() -> bool:
    """Return True if cloud Logfire egress is disabled for this process."""
    return _CONFIGURED_AIRGAPPED


def ensure_initialized(
    *,
    service_name: str = "cianfhoghlaim",
    environment: str | None = None,
    source_path: str | None = None,
    instrument_libraries: bool = True,
) -> bool:
    """Configure Pydantic Logfire exactly once per process before instrumentors.

    Returns True when `logfire` is installed and configured, False otherwise.
    """
    global _INITIALIZED, _CONFIGURED_AIRGAPPED, _LOGFIRE

    if _INITIALIZED:
        return _LOGFIRE is not None

    with _INIT_LOCK:
        if _INITIALIZED:
            return _LOGFIRE is not None

        try:
            import logfire as _lf  # type: ignore[import-not-found]
        except ImportError:
            _INITIALIZED = True
            _CONFIGURED_AIRGAPPED = True
            logger.debug("logfire package not installed; using stdlib no-op spans")
            return False

        raw_token = (os.environ.get("LOGFIRE_TOKEN") or os.environ.get("LOGFIRE_WRITE_TOKEN") or "").strip()
        cloud_enabled = os.environ.get("LOGFIRE_CLOUD_ENABLED", "false").strip().lower() in {"1", "true", "yes"}
        token = (
            raw_token
            if (cloud_enabled and raw_token and not raw_token.startswith(("selfhosted-", "disabled-")))
            else ""
        )
        airgapped = _is_zone_b_or_offline(source_path) or not bool(token)
        env_name = environment or os.environ.get("LOGFIRE_ENVIRONMENT", "development")

        try:
            # 1. Configure FIRST — always before any instrument_*() call.
            _lf.configure(
                service_name=service_name,
                environment=env_name,
                send_to_logfire=not airgapped,
                token=None if airgapped else token,
                console=False,
            )

            # 1b. Attach self-hosted OTLP collector fan-out (logfire-otel -> MLflow 3.18 /v1/traces)
            #     if OTEL_EXPORTER_OTLP_ENDPOINT / OTEL_EXPORTER_OTLP_TRACES_ENDPOINT is local or Zone-A.
            _attach_selfhosted_otlp_exporter(service_name=service_name, airgapped=airgapped)

            # 2. Instrument installed libraries AFTER configure().
            if instrument_libraries:
                for instr_name, kwargs in (
                    ("instrument_google_adk", {}),
                    ("instrument_google_genai", {}),
                    ("instrument_httpx", {}),
                    ("instrument_litellm", {}),
                    ("instrument_pydantic", {"record": "failure"}),
                    ("instrument_sqlite3", {}),
                    ("instrument_psycopg", {}),
                    ("instrument_system_metrics", {}),
                ):
                    fn = getattr(_lf, instr_name, None)
                    if callable(fn):
                        try:
                            fn(**kwargs)
                        except Exception as exc:  # pragma: no cover - optional extras
                            logger.debug("Logfire %s skipped: %s", instr_name, exc)

            _LOGFIRE = _lf
            _CONFIGURED_AIRGAPPED = airgapped
            _INITIALIZED = True
            logger.debug(
                "Logfire initialized (service=%s, env=%s, airgapped=%s)",
                service_name,
                env_name,
                airgapped,
            )
            return True
        except Exception as exc:
            _INITIALIZED = True
            _CONFIGURED_AIRGAPPED = True
            logger.debug("Logfire configuration skipped: %s", exc)
            return False


def _is_local_otlp_endpoint(endpoint: str) -> bool:
    low = endpoint.lower()
    return any(
        host in low
        for host in (
            "127.0.0.1",
            "localhost",
            "logfire-otel",
            "cianfhoghlaim-logfire-otel",
            "mlflow",
            "host.docker.internal",
        )
    )


def _can_reach_endpoint_fast(endpoint: str) -> bool:
    """Fast 150 ms TCP reachability guard when running on host OS outside Docker."""
    if os.path.exists("/.dockerenv") or os.environ.get("IN_DOCKER") == "1":
        return True
    try:
        import socket
        from urllib.parse import urlparse

        parsed = urlparse(endpoint)
        host = parsed.hostname
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        if not host:
            return False
        with socket.create_connection((host, port), timeout=0.15):
            return True
    except OSError:
        return False


def _attach_selfhosted_otlp_exporter(*, service_name: str, airgapped: bool) -> bool:
    """Attach an additional OTLP/HTTP or OTLP/gRPC processor targeting self-hosted logfire-otel / MLflow."""
    from cianfhoghlaim.observability.env_config import normalize_host_url

    raw_endpoint = (
        os.environ.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")
        or os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
        or ""
    ).strip()
    endpoint = normalize_host_url(raw_endpoint)
    if not endpoint:
        return False
    if airgapped and not _is_local_otlp_endpoint(endpoint):
        logger.debug("Zone-B airgap blocked non-local OTLP endpoint: %s", endpoint)
        return False
    if not _can_reach_endpoint_fast(endpoint):
        logger.debug("Local OTLP collector unreachable at %s; skipping batch exporter", endpoint)
        return False
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider = trace.get_tracer_provider()
        add_proc = getattr(provider, "add_span_processor", None)
        if not callable(add_proc):
            return False

        if ":4317" in endpoint and not endpoint.endswith("/v1/traces"):
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

            exporter: Any = OTLPSpanExporter(endpoint=endpoint, insecure=True)
        else:
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
                OTLPSpanExporter as HttpOTLPSpanExporter,
            )

            traces_url = endpoint if endpoint.endswith("/v1/traces") else f"{endpoint.rstrip('/')}/v1/traces"
            exporter = HttpOTLPSpanExporter(endpoint=traces_url)

        add_proc(BatchSpanProcessor(exporter))
        logger.debug("Attached self-hosted OTLP exporter (%s) for %s", endpoint, service_name)
        return True
    except Exception as exc:  # pragma: no cover
        logger.debug("Self-hosted OTLP exporter skipped: %s", exc)
        return False


@contextmanager
def logfire_span(
    span_template: str,
    *,
    user_id: str | None = None,
    session_id: str | None = None,
    source_path: str | None = None,
    attributes: dict[str, Any] | None = None,
    **extra_attributes: Any,
) -> Iterator[Any]:
    """Structured Logfire span context manager (safe no-op if unavailable or cloud-air-gapped).

    Accepts both `attributes={...}` and arbitrary keyword attributes (`agent=...`, etc.).
    """
    merged: dict[str, Any] = {}
    if attributes:
        merged.update(attributes)
    if user_id is not None:
        merged["user_id"] = user_id
    if session_id is not None:
        merged["session_id"] = session_id
    if extra_attributes:
        merged.update(extra_attributes)

    if _is_zone_b_or_offline(source_path):
        merged["airgapped"] = True
        merged["sensitivity.tier"] = "vault"
        # Never egress Zone-B spans to cloud Logfire
        if not _CONFIGURED_AIRGAPPED:
            yield None
            return

    if not _INITIALIZED:
        ensure_initialized(source_path=source_path)

    if _LOGFIRE is None:
        yield None
        return

    with _LOGFIRE.span(span_template, **merged) as span:
        yield span


def log_llm_call(
    *,
    model: str,
    backend: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    duration_ms: float = 0.0,
    schema_name: str | None = None,
    thinking_enabled: bool = False,
    source_path: str | None = None,
    status: str = "ok",
) -> None:
    """Emit a structured LLM/extraction metric event using `{key}` attributes."""
    if _is_zone_b_or_offline(source_path):
        return
    if not _INITIALIZED:
        ensure_initialized(source_path=source_path)
    if _LOGFIRE is None:
        return
    _LOGFIRE.info(
        "llm.call {model} {backend} {status}",
        model=model,
        backend=backend,
        status=status,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        duration_ms=round(duration_ms, 2),
        schema_name=schema_name or "",
        thinking_enabled=thinking_enabled,
    )


__all__ = [
    "ensure_initialized",
    "is_airgapped",
    "is_initialized",
    "log_llm_call",
    "logfire_span",
]
