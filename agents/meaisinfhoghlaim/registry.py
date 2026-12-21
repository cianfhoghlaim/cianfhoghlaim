"""MeaisínFhoghlaim Fleet Registry Adapter (`agents.meaisinfhoghlaim.registry`).

Bridges the canonical 25-entry `agents.core.registry.AGENT_REGISTRY` to external
`scripts/meaisin_v3_status.py` and `scripts/meaisin_ocr_htr_tests/agent_*_extract.py`
callers expecting `from agents.meaisinfhoghlaim.registry import AGENTS` with both
mapping access (`len(AGENTS)`, `AGENTS.keys()`) and runnable `.run(query)` handles.
"""
from __future__ import annotations

import asyncio
from typing import Any

from agents.core.dispatchers import dispatch_agent_query
from agents.core.registry import AGENT_REGISTRY, AgentWiring


class MeaisinAgentHandle:
    """Runnable handle wrapping an `AgentWiring` entry with `.run(query)`."""

    def __init__(self, wiring: AgentWiring) -> None:
        self._wiring = wiring

    @property
    def wiring(self) -> AgentWiring:
        return self._wiring

    def __getattr__(self, item: str) -> Any:
        return getattr(self._wiring, item)

    def run(self, query: str, **kwargs: Any) -> dict[str, Any]:
        """Synchronously dispatch `query` to this fleet specialist."""
        coro = dispatch_agent_query(self._wiring.agent_name, query, context=kwargs or None)
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)
        from agents.tools._sync import run_async

        return run_async(coro)

    async def arun(self, query: str, **kwargs: Any) -> dict[str, Any]:
        """Asynchronously dispatch `query` to this fleet specialist."""
        return await dispatch_agent_query(self._wiring.agent_name, query, context=kwargs or None)


AGENTS: dict[str, MeaisinAgentHandle] = {
    name: MeaisinAgentHandle(wiring) for name, wiring in AGENT_REGISTRY.items()
}


def get_agent(name: str) -> MeaisinAgentHandle | None:
    """Look up a runnable `MeaisinAgentHandle` by fleet key."""
    return AGENTS.get(name)


__all__ = [
    "AGENTS",
    "AGENT_REGISTRY",
    "MeaisinAgentHandle",
    "get_agent",
]
