"""
Structured logging configuration for cianfhoghlaim.

Provides consistent, structured logging across all modules using structlog.
Integrates with Dagster, Datadog, and other observability tools.

Usage:
    from cianfhoghlaim.observability.logging import get_logger

    logger = get_logger(__name__)
    logger.info("processing_started", source="ncca", batch_size=100)

Post-Phase-4 (2026-06-30): the legacy `from settings import settings` (a
top-level package import that no longer resolves) was replaced with
direct `os.environ` reads. The three settings used here map to:
- settings.env           → CIANFHOGHLAIM_ENV / DD_ENV
- settings.is_production → CIANFHOGHLAIM_ENV == "production"
- settings.debug         → CIANFHOGHLAIM_LOG_LEVEL == "DEBUG"
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Any

import structlog
from structlog.types import Processor


def _settings_env() -> str:
    """Return the environment name (development / staging / production)."""
    return os.environ.get("CIANFHOGHLAIM_ENV") or os.environ.get("DD_ENV") or "development"


def _settings_is_production() -> bool:
    return _settings_env().lower() == "production"


def _settings_debug() -> bool:
    return os.environ.get("CIANFHOGHLAIM_LOG_LEVEL", "").upper() == "DEBUG"


# Public alias preserved for back-compat (Phase 2 will remove all usages)
class _SettingsProxy:
    """Lightweight stand-in for the legacy `settings` object.

    Reads env vars at access time. Replaces the deleted top-level
    `sruth.oideachais.settings` module.
    """

    @property
    def env(self) -> str:
        return _settings_env()

    @property
    def is_production(self) -> bool:
        return _settings_is_production()

    @property
    def debug(self) -> bool:
        return _settings_debug()


settings = _SettingsProxy()


def add_environment(
    logger: logging.Logger,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Add environment, service, and OpenTelemetry trace_id/span_id for Dozzle<->Logfire<->MLflow correlation."""
    event_dict.setdefault("environment", settings.env)
    event_dict.setdefault("service", os.environ.get("OTEL_SERVICE_NAME", "cianfhoghlaim"))
    event_dict.setdefault("host", os.environ.get("HOSTNAME", "local"))
    try:
        from opentelemetry import trace

        span = trace.get_current_span()
        ctx = span.get_span_context() if span is not None else None
        if ctx is not None and getattr(ctx, "is_valid", False):
            event_dict.setdefault("trace_id", f"{ctx.trace_id:032x}")
            event_dict.setdefault("span_id", f"{ctx.span_id:016x}")
    except Exception:
        pass
    return event_dict


def add_caller_info(
    logger: logging.Logger,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Add caller module and function info."""
    # structlog already handles this, but we can customize
    return event_dict


def configure_logging(
    level: str = "INFO",
    json_output: bool | None = None,
    add_timestamp: bool = True,
) -> None:
    """
    Configure structured logging for the application.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
        json_output: Force JSON output (default: True in production)
        add_timestamp: Add ISO timestamp to logs
    """
    # Determine output format (honor CIANFHOGHLAIM_LOG_JSON=true for Dozzle JSON indexing)
    if json_output is None:
        env_json = os.environ.get("CIANFHOGHLAIM_LOG_JSON", "").lower()
        if env_json in {"1", "true", "yes"}:
            json_output = True
        elif env_json in {"0", "false", "no"}:
            json_output = False
        else:
            json_output = settings.is_production or os.environ.get("IN_DOCKER") == "1"

    # Build processor chain
    processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        add_environment,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]

    if add_timestamp:
        processors.insert(0, structlog.processors.TimeStamper(fmt="iso"))

    # Add format-specific processors
    if json_output:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(
            structlog.dev.ConsoleRenderer(
                colors=True,
                exception_formatter=structlog.dev.rich_traceback,
            )
        )

    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure stdlib logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper()),
    )

    # Reduce noise from third-party libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Get a structured logger for a module.

    Args:
        name: Module name (typically __name__)

    Returns:
        Configured structlog logger
    """
    return structlog.get_logger(name)


class LogContext:
    """
    Context manager for adding temporary context to logs.

    Usage:
        with LogContext(request_id="abc123", user_id="user1"):
            logger.info("processing_request")
            # All logs within this block will have request_id and user_id
    """

    def __init__(self, **context: Any):
        self.context = context
        self._token: Any = None

    def __enter__(self) -> LogContext:
        self._token = structlog.contextvars.bind_contextvars(**self.context)
        return self

    def __exit__(self, *args: Any) -> None:
        if self._token:
            structlog.contextvars.unbind_contextvars(*self.context.keys())


def log_operation(
    operation: str,
    **kwargs: Any,
) -> Any:
    """
    Decorator for logging function entry/exit.

    Usage:
        @log_operation("fetch_curriculum")
        async def fetch_curriculum(url: str):
            ...
    """
    import functools
    import time

    def decorator(fn: Any) -> Any:
        @functools.wraps(fn)
        async def async_wrapper(*args: Any, **fn_kwargs: Any) -> Any:
            logger = get_logger(fn.__module__)
            start_time = time.time()

            logger.info(
                f"{operation}_started",
                function=fn.__name__,
                **kwargs,
            )

            try:
                result = await fn(*args, **fn_kwargs)
                duration = time.time() - start_time

                logger.info(
                    f"{operation}_completed",
                    function=fn.__name__,
                    duration_seconds=round(duration, 3),
                    **kwargs,
                )
                return result

            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"{operation}_failed",
                    function=fn.__name__,
                    duration_seconds=round(duration, 3),
                    error=str(e),
                    error_type=type(e).__name__,
                    **kwargs,
                )
                raise

        @functools.wraps(fn)
        def sync_wrapper(*args: Any, **fn_kwargs: Any) -> Any:
            logger = get_logger(fn.__module__)
            start_time = time.time()

            logger.info(
                f"{operation}_started",
                function=fn.__name__,
                **kwargs,
            )

            try:
                result = fn(*args, **fn_kwargs)
                duration = time.time() - start_time

                logger.info(
                    f"{operation}_completed",
                    function=fn.__name__,
                    duration_seconds=round(duration, 3),
                    **kwargs,
                )
                return result

            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"{operation}_failed",
                    function=fn.__name__,
                    duration_seconds=round(duration, 3),
                    error=str(e),
                    error_type=type(e).__name__,
                    **kwargs,
                )
                raise

        import asyncio
        if asyncio.iscoroutinefunction(fn):
            return async_wrapper
        return sync_wrapper

    return decorator


# Initialize logging on import (can be reconfigured later)
configure_logging(
    level="DEBUG" if settings.debug else "INFO",
)
