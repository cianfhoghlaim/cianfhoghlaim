"""Letta persistent agent memory client (`agents.core.letta`).

Provides:
- Connection to Letta (self-hosted `letta.cianfhoghlaim.ie:8283` or Letta Cloud)
- `MemoryType` enum (`AGENT`, `USER`, `QUEST`) for cross-agent fleet state
- `ProjectArchitect` agent archival memory management routed via `MODEL_REGISTRY`
"""
from __future__ import annotations

import logging
import os
from enum import StrEnum
from functools import lru_cache
from typing import Any

logger = logging.getLogger(__name__)

_letta = None
_letta_available: bool | None = None


class MemoryType(StrEnum):
    """Canonical Letta memory scopes across the Cianfhoghlaim agent fleet."""

    AGENT = "agent"
    USER = "user"
    QUEST = "quest"


def _get_letta() -> Any:
    """Lazy-load Letta SDK without hard import failure."""
    global _letta, _letta_available
    if _letta_available is None:
        try:
            import importlib

            mod = importlib.import_module("letta_client")
            _letta = getattr(mod, "Letta", None)
            _letta_available = _letta is not None
        except ImportError:
            try:
                import importlib

                mod = importlib.import_module("letta")
                _letta = getattr(mod, "Letta", None)
                _letta_available = _letta is not None
            except ImportError:
                _letta_available = False
                logger.debug("Letta SDK not installed")
    return _letta if _letta_available else None


LETTA_API_KEY = os.getenv("LETTA_API_KEY", "")
LETTA_BASE_URL = os.getenv("LETTA_BASE_URL", "https://api.letta.ai/v1")
LETTA_DEFAULT_AGENT_ID = os.getenv("LETTA_DEFAULT_AGENT_ID", "")

PROJECT_ARCHITECT_SYSTEM = """You are ProjectArchitect, an expert on the Cianfhoghlaim education platform.

You have deep knowledge of:
- Infrastructure patterns (bonneagar/): Docker Compose stacks, Komodo deployments, Pangolin networking
- Data pipelines (dlt_sources/, schemas_src/, cocoindex_flows/, orchestration/): DLT -> Pydantic v2 -> DuckLake -> CocoIndex 1.4 -> LanceDB
- Agent systems (agents/): AG-UI 1.0 protocol, Google ADK 2.16+ routing, Agno teams, Paseo + Antigravity SDK
- Celtic languages: Irish, Welsh, Scottish Gaelic, Manx, Cornish, Breton NLP models
- Curriculum data: NCCA, SEC, UK & British Isles education boards

Always cite exact repository paths and technology contracts."""


@lru_cache(maxsize=1)
def get_letta_client() -> Any:
    """Return a configured Letta client instance, or None when unconfigured."""
    letta_cls = _get_letta()
    if letta_cls is None or not LETTA_API_KEY:
        return None
    try:
        return letta_cls(base_url=LETTA_BASE_URL, token=LETTA_API_KEY)
    except Exception as exc:
        logger.error("Failed to create Letta client: %s", exc)
        return None


def get_or_create_architect_agent(client: Any = None) -> Any:
    """Get or create the `ProjectArchitect` agent using `MODEL_REGISTRY`."""
    if client is None:
        client = get_letta_client()
    if client is None:
        return None

    try:
        for agent in client.agents.list():
            if agent.name == "ProjectArchitect":
                return agent

        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        llm_id = MODEL_REGISTRY.resolve("text_llm", "long_context")
        return client.agents.create(
            name="ProjectArchitect",
            system=PROJECT_ARCHITECT_SYSTEM,
            include_base_tools=True,
            llm=llm_id,
        )
    except Exception as exc:
        logger.error("Failed to get/create ProjectArchitect agent: %s", exc)
        return None


def archive_document(
    content: str,
    source: str,
    agent: Any = None,
    client: Any = None,
) -> bool:
    """Archive a document into `ProjectArchitect` archival memory."""
    if client is None:
        client = get_letta_client()
    if client is None:
        return False
    if agent is None:
        agent = get_or_create_architect_agent(client)
    if agent is None:
        return False
    try:
        client.agents.archival_memory.insert(
            agent_id=agent.id,
            text=f"# Source: {source}\n\n{content}",
        )
        return True
    except Exception as exc:
        logger.error("Failed to archive document %s: %s", source, exc)
        return False


def search_memory(
    query: str,
    agent: Any = None,
    client: Any = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search `ProjectArchitect` archival memory."""
    if client is None:
        client = get_letta_client()
    if client is None:
        return []
    if agent is None:
        agent = get_or_create_architect_agent(client)
    if agent is None:
        return []
    try:
        results = client.agents.archival_memory.search(
            agent_id=agent.id,
            query=query,
            limit=limit,
        )
        return [
            {
                "text": r.text,
                "score": getattr(r, "score", None),
                "created_at": getattr(r, "created_at", None),
            }
            for r in results
        ]
    except Exception as exc:
        logger.error("Failed to search Letta memory: %s", exc)
        return []


def ask_architect(question: str, agent: Any = None, client: Any = None) -> str | None:
    """Send a question to `ProjectArchitect` and return its assistant message."""
    if client is None:
        client = get_letta_client()
    if client is None:
        return None
    if agent is None:
        agent = get_or_create_architect_agent(client)
    if agent is None:
        return None
    try:
        response = client.agents.messages.create(
            agent_id=agent.id,
            messages=[{"role": "user", "content": question}],
        )
        for message in response.messages:
            if message.message_type == "assistant_message":
                return str(message.content)
        return None
    except Exception as exc:
        logger.error("Failed to ask architect: %s", exc)
        return None


def clear_archival_memory(agent: Any = None, client: Any = None) -> bool:
    """Delete all archival memories for `ProjectArchitect`."""
    if client is None:
        client = get_letta_client()
    if client is None:
        return False
    if agent is None:
        agent = get_or_create_architect_agent(client)
    if agent is None:
        return False
    try:
        memories = client.agents.archival_memory.list(agent_id=agent.id)
        for memory in memories:
            client.agents.archival_memory.delete(agent_id=agent.id, memory_id=memory.id)
        return True
    except Exception as exc:
        logger.error("Failed to clear archival memory: %s", exc)
        return False


def get_memory_stats(agent: Any = None, client: Any = None) -> dict[str, Any]:
    """Return statistics about `ProjectArchitect` archival memory."""
    if client is None:
        client = get_letta_client()
    if client is None:
        return {"available": False, "error": "Letta client unavailable"}
    if agent is None:
        agent = get_or_create_architect_agent(client)
    if agent is None:
        return {"available": False, "error": "Agent unavailable"}
    try:
        memories = client.agents.archival_memory.list(agent_id=agent.id)
        total_chars = sum(len(m.text) for m in memories)
        return {
            "available": True,
            "agent_id": agent.id,
            "agent_name": agent.name,
            "archival_count": len(memories),
            "total_characters": total_chars,
            "estimated_tokens": total_chars // 4,
        }
    except Exception as exc:
        return {"available": False, "error": str(exc)}


get_default_letta_client = get_letta_client


__all__ = [
    "LETTA_API_KEY",
    "LETTA_BASE_URL",
    "LETTA_DEFAULT_AGENT_ID",
    "PROJECT_ARCHITECT_SYSTEM",
    "MemoryType",
    "archive_document",
    "ask_architect",
    "clear_archival_memory",
    "get_default_letta_client",
    "get_letta_client",
    "get_memory_stats",
    "get_or_create_architect_agent",
    "search_memory",
]
