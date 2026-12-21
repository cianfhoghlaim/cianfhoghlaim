"""MeaisínFhoghlaim Fleet Registry Adapter (`agents.meaisinfhoghlaim.registry`).

Bridges the canonical 25-entry `agents.core.registry.AGENT_REGISTRY` to external
`scripts/meaisin_v3_status.py` and `scripts/meaisin_ocr_htr_tests/agent_*_extract.py`
callers expecting `from agents.meaisinfhoghlaim.registry import AGENTS` with both
mapping access (`len(AGENTS)`, `AGENTS.keys()`) and runnable `.run(query)` handles.
"""
from __future__ import annotations

import asyncio
from typing import Any

from agents.core.dispatchers import ResearchQuery, dispatch_deep_research
from agents.core.registry import AGENT_REGISTRY
from agents.core.wiring import AgentFleetWiring


class MeaisinAgentHandle:
    """Runnable handle wrapping an `AgentFleetWiring` entry with `.run(query)`."""

    def __init__(self, wiring: AgentFleetWiring) -> None:
        self._wiring = wiring

    @property
    def wiring(self) -> AgentFleetWiring:
        return self._wiring

    def __getattr__(self, item: str) -> Any:
        return getattr(self._wiring, item)

    def run(self, query: str, **kwargs: Any) -> dict[str, Any]:
        """Synchronously dispatch `query` to this fleet specialist."""
        coro = self.arun(query, **kwargs)
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)
        from agents.tools._sync import run_async

        return run_async(coro)

    async def arun(self, query: str, **kwargs: Any) -> dict[str, Any]:
        """Asynchronously dispatch `query` to this fleet specialist."""
        req = ResearchQuery(
            domain=self._wiring.domain,
            question=query,
            max_results=int(kwargs.pop("max_results", 10)),
            metadata={"agent_name": self._wiring.agent_name, **kwargs},
        )
        return await dispatch_deep_research(req)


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
