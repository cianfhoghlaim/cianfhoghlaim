"""CocoIndex 1.4 <-> `schemas_src.extractors` structured extraction bridge & runtime metrics."""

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
    from schemas_src import extractors as _extractors
except ImportError:
    _extractors = None  # type: ignore[assignment]

F = TypeVar("F", bound=Callable[..., Any])


def structured_extraction_flow(
    function_name: str,
    *,
    stage: str = "lc",
    description: str | None = None,
) -> Callable[[F], F]:
    """Decorator marking a CocoIndex `@coco.fn` as a structured extraction flow."""

    def decorator(fn: F) -> F:
        ext_fn = getattr(_extractors, function_name, None) if _extractors is not None else None
        doc = description or (
            f"CocoIndex flow that calls structured extractor `{function_name}` "
            f"(stage={stage}). Wraps the extractor as a CocoIndex @coco.fn."
        )
        fn._structured_function = ext_fn  # type: ignore[attr-defined]
        fn._structured_function_name = function_name  # type: ignore[attr-defined]
        fn._structured_stage = stage  # type: ignore[attr-defined]
        fn.__doc__ = doc

        @functools.wraps(fn)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            if ext_fn is None:
                return {
                    "extractor_function": function_name,
                    "stage": stage,
                    "error": "schemas_src.extractors not available",
                }
            try:
                return ext_fn(*args, **kwargs)
            except Exception as exc:
                return {
                    "extractor_function": function_name,
                    "stage": stage,
                    "error": str(exc),
                }

        wrapper._structured_function = ext_fn  # type: ignore[attr-defined]
        wrapper._structured_function_name = function_name  # type: ignore[attr-defined]
        wrapper._structured_stage = stage  # type: ignore[attr-defined]
        wrapper.__doc__ = doc
        return wrapper  # type: ignore[return-value]

    return decorator


def structured_extraction_input(
    name: str,
    type_: type,
    *,
    description: str | None = None,
) -> Any:
    """Declare an explicit structured extraction input parameter."""
    _ = description
    return inspect.Parameter(
        name=name,
        kind=inspect.Parameter.POSITIONAL_OR_KEYWORD,
        annotation=type_,
        default=inspect.Parameter.empty,
    )


def discover_structured_flows(module: Any) -> list[dict[str, Any]]:
    """Discover all `@structured_extraction_flow` decorated functions in a module."""
    flows: list[dict[str, Any]] = []
    for name in dir(module):
        attr = getattr(module, name, None)
        if callable(attr) and hasattr(attr, "_structured_function_name"):
            flows.append(
                {
                    "function_name": attr._structured_function_name,
                    "stage": getattr(attr, "_structured_stage", "lc"),
                    "wrapper": attr,
                }
            )
    return flows


_METRICS: dict[str, dict[str, Any]] = {}


def _ensure_stage_metrics(stage: str) -> dict[str, Any]:
    if stage not in _METRICS:
        _METRICS[stage] = {
            "call_count": 0.0,
            "total_latency_ms": 0.0,
            "skipped_by_system1_count": 0,
            "escalated_count": 0,
            "jev_backend": "",
        }
    return _METRICS[stage]


def _record_metric(
    stage: str,
    latency_ms: float,
    *,
    skipped_by_system1: bool = False,
    escalated: bool = False,
    jev_backend: str = "",
) -> None:
    entry = _ensure_stage_metrics(stage)
    entry["call_count"] += 1.0
    entry["total_latency_ms"] += latency_ms
    if skipped_by_system1:
        entry["skipped_by_system1_count"] += 1
    if escalated:
        entry["escalated_count"] += 1
    if jev_backend:
        entry["jev_backend"] = jev_backend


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
    *,
    system1_gate: bool = False,
    source_path: str | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Dispatch a chunk to the canonical 4-stage extraction function and record metrics.

    When ``system1_gate=True``, runs ``System1DecisionTriage`` before calling the
    System-2 structured extractor and records ``skipped_by_system1_count``,
    ``escalated_count``, and ``jev_backend`` in ``_METRICS``.
    """
    start = time.time()
    stage_key = stage.lower()
    jev_backend = ""
    escalated = False

    if system1_gate:
        try:
            from cianfhoghlaim.dlt_common.system1_decision_triage import (
                System1DecisionTriage,
            )

            triage = System1DecisionTriage()
            decisions = triage.triage_rows(
                [{"id": f"{stage_key}:{subject}", "text": chunk_text}],
                id_field="id",
                text_field="text",
                prompt=f"Does this {stage_key} {subject} chunk contain substantive curriculum content?",
                mode="noul",
                source_path=source_path,
            )
            if decisions:
                d = decisions[0]
                jev_backend = str(getattr(d, "jev_backend", getattr(d, "backend", "")))
                escalated = bool(
                    getattr(d, "escalated_to_system2", getattr(d, "escalate_to_system2", False))
                )
                decision_val = getattr(d, "decision", True)
                if decision_val is False and not escalated:
                    _record_metric(
                        stage_key,
                        (time.time() - start) * 1000.0,
                        skipped_by_system1=True,
                        escalated=False,
                        jev_backend=jev_backend,
                    )
                    return {
                        "skipped_by_system1": True,
                        "stage": stage_key,
                        "subject": subject,
                        "jev_backend": jev_backend,
                    }
        except Exception as exc:
            logger.debug("system1_gate fallback for %s/%s: %s", stage_key, subject, exc)

    try:
        result = await extract_chunk(stage, chunk_text, subject, **kwargs)
    except Exception as exc:
        _record_metric(
            stage_key,
            (time.time() - start) * 1000.0,
            escalated=escalated,
            jev_backend=jev_backend,
        )
        return {"error": str(exc), "stage": stage_key, "subject": subject}
    _record_metric(
        stage_key,
        (time.time() - start) * 1000.0,
        escalated=escalated,
        jev_backend=jev_backend,
    )
    return result


def get_extraction_metrics(stage: str | None = None) -> dict[str, Any]:
    """Return runtime call counts and latencies for 4-stage extraction."""
    if stage is not None:
        stage_key = stage.lower()
        m = _METRICS.get(
            stage_key,
            {
                "call_count": 0.0,
                "total_latency_ms": 0.0,
                "skipped_by_system1_count": 0,
                "escalated_count": 0,
                "jev_backend": "",
            },
        )
        avg = m["total_latency_ms"] / m["call_count"] if m["call_count"] > 0 else 0.0
        return {
            "stage": stage_key,
            "call_count": int(m["call_count"]),
            "total_latency_ms": float(m["total_latency_ms"]),
            "avg_latency_ms": float(avg),
            "skipped_by_system1_count": int(m.get("skipped_by_system1_count", 0)),
            "escalated_count": int(m.get("escalated_count", 0)),
            "jev_backend": str(m.get("jev_backend", "")),
        }
    return {s: get_extraction_metrics(s) for s in ("lc", "jc", "alevel", "gcse")}


def reset_extraction_metrics() -> None:
    """Reset runtime metrics."""
    _METRICS.clear()


__all__ = [
    "discover_structured_flows",
    "get_extraction_metrics",
    "get_search_closure_for_stage",
    "reset_extraction_metrics",
    "run_stage_extraction",
    "structured_extraction_flow",
    "structured_extraction_input",
]
