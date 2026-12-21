"""Backward-compatibility re-export shim for `agents.core.letta`."""
from __future__ import annotations

from agents.core.letta import (
    LETTA_API_KEY,
    LETTA_BASE_URL,
    LETTA_DEFAULT_AGENT_ID,
    PROJECT_ARCHITECT_SYSTEM,
    MemoryType,
    archive_document,
    ask_architect,
    clear_archival_memory,
    get_letta_client,
    get_memory_stats,
    get_or_create_architect_agent,
    search_memory,
)

__all__ = [
    "LETTA_API_KEY",
    "LETTA_BASE_URL",
    "LETTA_DEFAULT_AGENT_ID",
    "PROJECT_ARCHITECT_SYSTEM",
    "MemoryType",
    "archive_document",
    "ask_architect",
    "clear_archival_memory",
    "get_letta_client",
    "get_memory_stats",
    "get_or_create_architect_agent",
    "search_memory",
]
