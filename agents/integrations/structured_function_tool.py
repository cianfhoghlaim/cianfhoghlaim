"""StructuredFunctionTool — wraps any `@structured_extractor` callable as a Google ADK `FunctionTool`.

Auto-discovers extractors from `schemas_src.extractors` (`EXTRACTORS`) and exposes
each as a `google.adk.tools.FunctionTool` with full parameter schema introspection
and Pydantic v2 `output_schema` attached from `schemas_src.types`.

Usage:
    from agents.integrations.structured_function_tool import StructuredFunctionTool
    tool = StructuredFunctionTool("ExtractCurriculumSyllabus")
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import functools
import inspect
import logging
from collections.abc import Callable
from typing import Any, get_type_hints

logger = logging.getLogger(__name__)

try:
    from google.adk.tools import FunctionTool, ToolContext
    from google.adk.tools.agent_tool import AgentTool

    _HAS_ADK = True
except ImportError:
    _HAS_ADK = False
    FunctionTool = None  # type: ignore[assignment,misc]
    ToolContext = None  # type: ignore[assignment,misc]
    AgentTool = None  # type: ignore[assignment,misc]

try:
    from schemas_src import extractors as _extractors, types as _schema_types

    _HAS_STRUCTURED_SCHEMAS = True
except ImportError:
    _HAS_STRUCTURED_SCHEMAS = False
    _extractors = None  # type: ignore[assignment]
    _schema_types = None  # type: ignore[assignment]


def _get_structured_function(name: str) -> Callable[..., Any]:
    """Look up a registered `@structured_extractor` callable on `schemas_src.extractors`."""
    if not _HAS_STRUCTURED_SCHEMAS or _extractors is None:
        raise ImportError(
            "schemas_src and cianfhoghlaim-structured-output are required to use StructuredFunctionTool."
        )
    registry = getattr(_extractors, "EXTRACTORS", None)
    fn = registry.get(name) if registry is not None and hasattr(registry, "get") else None
    if fn is None and hasattr(_extractors, name):
        fn = getattr(_extractors, name)
    if fn is None or not callable(fn):
        raise ValueError(
            f"Structured extractor `{name}` is not registered in `schemas_src.extractors`."
        )
    return fn


def _get_structured_return_type(fn: Callable[..., Any]) -> type[Any] | None:
    """Resolve the Pydantic v2 `output_type` / return annotation of a structured extractor."""
    explicit_output = getattr(fn, "output_type", None)
    if explicit_output is not None:
        return explicit_output
    target = getattr(fn, "_func", fn)
    sig = inspect.signature(target)
    if sig.return_annotation is inspect.Signature.empty:
        return None
    try:
        hints = get_type_hints(target, globalns=vars(_schema_types) if _schema_types else None)
        return hints.get("return")
    except Exception:
        return sig.return_annotation if isinstance(sig.return_annotation, type) else None


def _build_docstring(name: str, fn: Callable[..., Any]) -> str:
    """Build the `FunctionTool` docstring from the structured extractor signature."""
    if fn.__doc__:
        return fn.__doc__.strip()
    sig = inspect.signature(getattr(fn, "_func", fn))
    params = ", ".join(f"`{p}`" for p in sig.parameters)
    return f"Structured extractor `{name}({params})` (wrapped via StructuredFunctionTool)."


def StructuredFunctionTool(
    name: str,
    *,
    description: str | None = None,
    tool_context: bool = False,
) -> FunctionTool:
    """Wrap any `schemas_src.extractors` callable as a Google ADK `FunctionTool`.

    Args:
        name: Registered structured extractor name (e.g., `"ExtractCurriculumSyllabus"`).
        description: Optional override for the tool description.
        tool_context: Reserved flag for ADK `ToolContext`-aware wrappers.

    Returns:
        A `google.adk.tools.FunctionTool` instance exposing the extractor's typed
        parameters and Pydantic `output_schema`.
    """
    _ = tool_context
    if not _HAS_ADK or FunctionTool is None:
        raise ImportError(
            "google-adk is required to use StructuredFunctionTool. "
            "Install with `uv add google-adk litellm`."
        )

    fn = _get_structured_function(name)
    resolved_doc = description or _build_docstring(name, fn)
    return_type = _get_structured_return_type(fn)
    underlying = getattr(fn, "_func", fn)

    if inspect.iscoroutinefunction(fn):
        @functools.wraps(underlying)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                        return executor.submit(asyncio.run, fn(*args, **kwargs)).result()
                return loop.run_until_complete(fn(*args, **kwargs))
            except RuntimeError:
                return asyncio.run(fn(*args, **kwargs))

        tool_callable: Callable[..., Any] = sync_wrapper
    elif not inspect.isfunction(fn):
        @functools.wraps(underlying)
        def callable_wrapper(*args: Any, **kwargs: Any) -> Any:
            return fn(*args, **kwargs)

        callable_wrapper.__signature__ = inspect.signature(underlying)  # type: ignore[attr-defined]
        callable_wrapper.__annotations__ = dict(getattr(underlying, "__annotations__", {}))
        tool_callable = callable_wrapper
    else:
        tool_callable = fn

    tool_callable.__name__ = name
    tool_callable.__doc__ = resolved_doc
    tool = FunctionTool(func=tool_callable)
    tool.__doc__ = resolved_doc
    if return_type is not None:
        try:
            tool.output_schema = return_type  # type: ignore[attr-defined]
        except Exception:
            pass

    logger.debug(
        "StructuredFunctionTool: wrapped `%s` as FunctionTool (output_schema: %s)",
        name,
        getattr(return_type, "__name__", str(return_type)) if return_type else "unknown",
    )
    return tool


__all__ = [
    "StructuredFunctionTool",
    "_get_structured_function",
    "_get_structured_return_type",
]
