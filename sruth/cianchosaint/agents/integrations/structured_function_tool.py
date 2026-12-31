# CIANCHOSAINT — canonical StructuredFunctionTool wrapper.
#
# Wholesale-adapted from cianfhoghlaim's
# `agents/integrations/structured_function_tool.py`.
#
# Per `openspec/changes/cianchosaint-agent-registry-runtime-v1/specs/cianchosaint-agent-registry-runtime/spec.md`.
#
# Licence: BUSL-1.1 (per LICENSE.md)

"""cianchosaint.agents.integrations.structured_function_tool — Structured Extractor → ADK FunctionTool.

Wraps any `@structured_extractor` function from `schemas_src.extractors` as a
Google ADK `FunctionTool`. The helper auto-detects the extractor from
`schemas_src.extractors` and exposes it as a tool with the right schema
(parameter names, types, descriptions).

Usage::

    from agents.integrations.structured_function_tool import StructuredFunctionTool

    tool = StructuredFunctionTool("ExtractPoliticianFromWebPage")
    agent = LlmAgent(
        name="politician_resolver",
        model=MODEL_REGISTRY.resolve("text_llm", "default"),
        tools=[tool],
    )
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


try:
    from schemas_src import extractors as _extractors  # type: ignore

    _HAS_SCHEMAS = True
except ImportError:  # pragma: no cover
    _HAS_SCHEMAS = False
    _extractors = None  # type: ignore

try:
    from google.adk.tools import FunctionTool

    _HAS_ADK_TOOLS = True
except ImportError:  # pragma: no cover
    _HAS_ADK_TOOLS = False
    FunctionTool = None  # type: ignore


class StructuredFunctionTool:
    """Canonical wrapper turning a `schemas_src.extractors` callable into an ADK FunctionTool."""

    def __init__(self, function_name: str, **kwargs: Any) -> None:
        self.function_name = function_name
        self._fn = None
        self._tool = None
        if _HAS_SCHEMAS and _extractors is not None:
            self._fn = getattr(_extractors, function_name, None)
            if self._fn is None:
                logger.warning(
                    "StructuredFunctionTool(%s): function not found in schemas_src.extractors",
                    function_name,
                )
            elif _HAS_ADK_TOOLS:
                try:
                    def _invoke(**call_kwargs: Any) -> Any:
                        return self._fn(**call_kwargs)  # type: ignore[misc]

                    _invoke.__name__ = function_name
                    _invoke.__doc__ = getattr(self._fn, "__doc__", None) or f"Structured extractor `{function_name}`."
                    self._tool = FunctionTool(func=_invoke)
                except Exception as exc:  # noqa: BLE001
                    logger.warning(
                        "StructuredFunctionTool(%s): FunctionTool construction failed: %s",
                        function_name,
                        exc,
                    )
        else:
            logger.debug(
                "StructuredFunctionTool(%s): schemas_src.extractors not available; tool is a stub",
                function_name,
            )

    @property
    def name(self) -> str:
        if self._tool is not None and hasattr(self._tool, "name"):
            return self._tool.name
        return self.function_name

    @property
    def description(self) -> str:
        if self._fn is not None and getattr(self._fn, "__doc__", None):
            return self._fn.__doc__
        if self._tool is not None and hasattr(self._tool, "description"):
            return self._tool.description
        return ""

    def __getattr__(self, name: str) -> Any:
        return getattr(self._tool, name)

    def __repr__(self) -> str:
        status = "wrapped" if self._tool is not None else "stub"
        return f"<StructuredFunctionTool {self.function_name!r} ({status})>"


__all__ = ["StructuredFunctionTool"]
