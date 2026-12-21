"""BAML -> CocoIndex 1.4 extraction decorator & runtime metrics bridge."""

from __future__ import annotations

import functools
import inspect
import logging
import time
from collections.abc import Callable
from typing import Any, TypeVar

from .._shared.cocoindex_query_api import get_search
from .four_stage_extraction import extract_chunk

logger = logging.getLogger(__name__)

try:
    from baml_client import b
except ImportError:
    b = None  # type: ignore[assignment]

F = TypeVar("F", bound=Callable[..., Any])


def baml_extraction_flow(
    function_name: str,
    *,
    stage: str = "lc",
    description: str | None = None,
) -> Callable[[F], F]:
    """Decorator marking a CocoIndex `@coco.fn` as a BAML extraction flow."""

    def decorator(fn: F) -> F:
        baml_fn = getattr(b, function_name, None) if b is not None else None
        doc = description or (
            f"CocoIndex flow that calls BAML function `{function_name}` "
            f"(stage={stage}). Wraps the BAML function as a CocoIndex @coco.fn."
        )
        fn._baml_function = baml_fn  # type: ignore[attr-defined]
        fn._baml_function_name = function_name  # type: ignore[attr-defined]
        fn._baml_stage = stage  # type: ignore[attr-defined]
        fn.__doc__ = doc

        @functools.wraps(fn)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            if baml_fn is None:
                return {
                    "baml_function": function_name,
                    "stage": stage,
                    "error": "baml-py not installed",
                }
            try:
                return baml_fn(*args, **kwargs)
            except Exception as exc:
                return {
                    "baml_function": function_name,
                    "stage": stage,
                    "error": str(exc),
                }

        wrapper._baml_function = baml_fn  # type: ignore[attr-defined]
        wrapper._baml_function_name = function_name  # type: ignore[attr-defined]
        wrapper._baml_stage = stage  # type: ignore[attr-defined]
        wrapper.__doc__ = doc
        return wrapper  # type: ignore[return-value]

    return decorator


def baml_extraction_input(
    name: str,
    type_: type,
    *,
    description: str | None = None,
) -> Any:
    """Declare an explicit BAML extraction input parameter."""
    _ = description
    return inspect.Parameter(
        name=name,
        kind=inspect.Parameter.POSITIONAL_OR_KEYWORD,
        annotation=type_,
        default=inspect.Parameter.empty,
    )


def discover_baml_flows(module: Any) -> list[dict[str, Any]]:
    """Discover all `@baml_extraction_flow` decorated functions in a module."""
    flows: list[dict[str, Any]] = []
    for name in dir(module):
        attr = getattr(module, name, None)
        if callable(attr) and hasattr(attr, "_baml_function_name"):
            flows.append(
                {
                    "function_name": attr._baml_function_name,
                    "stage": getattr(attr, "_baml_stage", "lc"),
                    "wrapper": attr,
                }
            )
    return flows


_METRICS: dict[str, dict[str, float]] = {}


def _record_metric(stage: str, latency_ms: float) -> None:
    if stage not in _METRICS:
        _METRICS[stage] = {"call_count": 0.0, "total_latency_ms": 0.0}
    _METRICS[stage]["call_count"] += 1.0
    _METRICS[stage]["total_latency_ms"] += latency_ms


def get_search_closure_for_stage(
    stage: str,
    subject: str,
    *,
    embedder: str = "google/embeddinggemma-2",
    top_k: int = 5,
) -> Callable[..., list[dict[str, Any]]] | None:
    """Return a hybrid RRF `search()` closure for `(stage, subject)`."""
    stage_app_prefix = {
        "lc": "ireland_lc",
        "jc": "ireland_jc",
        "alevel": "ireland_lc",
        "gcse": "ireland_lc",
    }
    prefix = stage_app_prefix.get(stage.lower(), "ireland_lc")
    app_name = f"{prefix}_{subject}_embedding"
    try:
        return get_search(app_name, embedder=embedder, top_k=top_k)
    except Exception as exc:
        logger.debug("get_search failed for %s: %s", app_name, exc)
        return None


async def run_stage_extraction(
    stage: str,
    chunk_text: str,
    subject: str,
    **kwargs: Any,
) -> dict[str, Any]:
    """Dispatch a chunk to the canonical 4-stage extraction function and record metrics."""
    start = time.time()
    stage_key = stage.lower()
    try:
        result = await extract_chunk(stage, chunk_text, subject, **kwargs)
    except Exception as exc:
        _record_metric(stage_key, (time.time() - start) * 1000.0)
        return {"error": str(exc), "stage": stage_key, "subject": subject}
    _record_metric(stage_key, (time.time() - start) * 1000.0)
    return result


def get_extraction_metrics(stage: str | None = None) -> dict[str, Any]:
    """Return runtime call counts and latencies for 4-stage extraction."""
    if stage is not None:
        stage_key = stage.lower()
        m = _METRICS.get(stage_key, {"call_count": 0.0, "total_latency_ms": 0.0})
        avg = m["total_latency_ms"] / m["call_count"] if m["call_count"] > 0 else 0.0
        return {
            "stage": stage_key,
            "call_count": int(m["call_count"]),
            "total_latency_ms": float(m["total_latency_ms"]),
            "avg_latency_ms": float(avg),
        }
    return {s: get_extraction_metrics(s) for s in ("lc", "jc", "alevel", "gcse")}


def reset_extraction_metrics() -> None:
    """Reset runtime metrics."""
    _METRICS.clear()


__all__ = [
    "baml_extraction_flow",
    "baml_extraction_input",
    "discover_baml_flows",
    "get_extraction_metrics",
    "get_search_closure_for_stage",
    "reset_extraction_metrics",
    "run_stage_extraction",
]
