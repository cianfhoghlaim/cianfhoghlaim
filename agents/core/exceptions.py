"""Canonical exceptions, retry decorator, and graceful degradation for the agent fleet."""
from __future__ import annotations

import asyncio
import functools
import logging
from collections.abc import Awaitable, Callable
from contextlib import contextmanager
from typing import Any, ParamSpec, TypeVar

logger = logging.getLogger(__name__)


class AgentError(Exception):
    """Base class for all agent-fleet exceptions."""

    def __init__(self, message: str, *, agent_name: str | None = None) -> None:
        super().__init__(message)
        self.agent_name = agent_name


class AgentConfigError(AgentError):
    """Configuration error (missing dependency, invalid path, etc.)."""


class AgentRuntimeError(AgentError):
    """Runtime error during agent execution."""


class AgentTimeoutError(AgentError):
    """Agent execution timed out."""


class AgentMemoryError(AgentError):
    """Memory backend error (Cognee/Graphiti/LanceDB/FalkorDB/Memgraph)."""


class AgentObservabilityError(AgentError):
    """Observability backend error (Langfuse/Logfire/MLflow/RAGAS/structlog)."""


class AgentDependencyMissingError(AgentConfigError):
    """Required optional dependency is missing; handled at wire boundary."""


P = ParamSpec("P")
T = TypeVar("T")


def with_retry(
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 5.0,
    exceptions: tuple[type[BaseException], ...] = (AgentRuntimeError,),
) -> Callable[[Callable[P, Awaitable[T]]], Callable[P, Awaitable[T]]]:
    """Retry async functions with capped exponential backoff."""

    def decorator(func: Callable[P, Awaitable[T]]) -> Callable[P, Awaitable[T]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            delay = base_delay
            last_exc: BaseException | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as exc:
                    last_exc = exc
                    if attempt == max_attempts:
                        logger.warning(
                            "with_retry(%s): exhausted %d attempts: %s",
                            getattr(func, "__name__", "?"),
                            max_attempts,
                            exc,
                        )
                        break
                    logger.debug(
                        "with_retry(%s): attempt %d/%d failed (%s); sleeping %.2fs",
                        getattr(func, "__name__", "?"),
                        attempt,
                        max_attempts,
                        exc,
                        delay,
                    )
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, max_delay)
            assert last_exc is not None
            raise last_exc

        return wrapper

    return decorator


@contextmanager
def graceful_degradation(
    *,
    on_missing: Callable[[Exception], Any] | None = None,
    fallback: Any = None,
):
    """Context manager that swallows optional-dependency import failures cleanly."""
    missing_exc: Exception | None = None

    class _Ctx:
        def set_missing(self, exc: Exception) -> None:
            nonlocal missing_exc
            missing_exc = exc

    ctx = _Ctx()
    try:
        yield ctx
    except (ImportError, ModuleNotFoundError) as exc:
        missing_exc = exc
        logger.debug("graceful_degradation(): swallowed %s: %s", type(exc).__name__, exc)
    except Exception as exc:
        if on_missing is not None:
            return on_missing(exc)
        raise

    if missing_exc is not None:
        if on_missing is not None:
            return on_missing(missing_exc)
        return fallback


__all__ = [
    "AgentConfigError",
    "AgentDependencyMissingError",
    "AgentError",
    "AgentMemoryError",
    "AgentObservabilityError",
    "AgentRuntimeError",
    "AgentTimeoutError",
    "graceful_degradation",
    "with_retry",
]
