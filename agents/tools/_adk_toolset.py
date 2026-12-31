"""Shared Google ADK 2.16+ `BaseToolset` base class for Lakehouse toolkits (`agents.tools._adk_toolset`).

Replaces legacy third-party `Toolkit` wrappers with native Google ADK
`BaseToolset` + `FunctionTool` discovery so every Lakehouse toolset can be
passed directly to `LlmAgent(tools=[CurriculumSearchTools(), ...])`.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

try:
    from google.adk.tools.base_tool import BaseTool
    from google.adk.tools.base_toolset import BaseToolset
    from google.adk.tools.function_tool import FunctionTool

    _HAS_ADK_TOOLSET = True
except ImportError:  # pragma: no cover
    _HAS_ADK_TOOLSET = False
    BaseTool = Any  # type: ignore[assignment,misc]
    FunctionTool = None  # type: ignore[assignment,misc]

    class BaseToolset:  # type: ignore[no-redef]
        def __init__(self, tool_name_prefix: str | None = None, **_kwargs: Any) -> None:
            self.tool_name_prefix = tool_name_prefix

        async def get_tools(self, readonly_context: Any = None) -> list[Any]:
            return []

        async def close(self) -> None:
            return None


class CelticAdkToolset(BaseToolset):
    """Native Google ADK `BaseToolset` base class preserving direct Python method calls."""

    def __init__(self, name: str, **_ignored: Any) -> None:
        super().__init__(tool_name_prefix=None)
        self.name = name
        self._registered_callables: list[Callable[..., Any]] = []

    def register(self, func: Callable[..., Any]) -> Callable[..., Any]:
        """Register a method/callable to be exposed as an ADK `FunctionTool`."""
        if func not in self._registered_callables:
            self._registered_callables.append(func)
        return func

    @property
    def functions(self) -> dict[str, Callable[..., Any]]:
        """Mapping of tool name -> callable (for inspection & direct dispatch)."""
        return {fn.__name__: fn for fn in self._registered_callables}

    async def get_tools(self, readonly_context: Any = None) -> list[BaseTool]:
        """Return registered callables wrapped as native Google ADK `FunctionTool` instances."""
        _ = readonly_context
        if not _HAS_ADK_TOOLSET or FunctionTool is None:
            return list(self._registered_callables)  # type: ignore[return-value]
        return [FunctionTool(func=fn) for fn in self._registered_callables]

    async def close(self) -> None:
        return None


__all__ = ["CelticAdkToolset"]
