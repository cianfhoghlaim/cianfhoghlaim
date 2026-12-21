"""Shared AG-UI 1.0 protocol models, event translator, session manager, and FastAPI SSE streaming bridge."""
from __future__ import annotations

from typing import Any

from .event_translator import AgentEvent, EventTranslator, translate_agent_events
from .protocol import (
    EVENT_TYPE_MAP,
    AGUIEvent,
    AGUIEventEmitter,
    AGUIEventType,
    CustomEvent,
    DagsterProgressState,
    GenerativeUIEvent,
    MessagesSnapshotEvent,
    RawEvent,
    RunErrorEvent,
    RunFinishedEvent,
    RunStartedEvent,
    StateDeltaEvent,
    StateSnapshotEvent,
    StepFinishedEvent,
    StepStartedEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
    ToolCallArgsEvent,
    ToolCallEndEvent,
    ToolCallStartEvent,
    ToolResultEvent,
    parse_agui_event,
    stream_agui_events,
)
from .session_manager import Message, Session, SessionManager

_STREAMING_EXPORTS = frozenset(
    {
        "AGUIMessage",
        "AGUIRequest",
        "AGUIStateRequest",
        "AGUIStreamingAgent",
        "AgentCallable",
        "add_agui_endpoint",
        "create_agui_app",
        "encode_sse_event",
    }
)


def __getattr__(name: str) -> Any:
    if name in _STREAMING_EXPORTS:
        from . import streaming

        return getattr(streaming, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "EVENT_TYPE_MAP",
    "AGUIEvent",
    "AGUIEventEmitter",
    "AGUIEventType",
    "AGUIMessage",
    "AGUIRequest",
    "AGUIStateRequest",
    "AGUIStreamingAgent",
    "AgentCallable",
    "AgentEvent",
    "CustomEvent",
    "DagsterProgressState",
    "EventTranslator",
    "GenerativeUIEvent",
    "Message",
    "MessagesSnapshotEvent",
    "RawEvent",
    "RunErrorEvent",
    "RunFinishedEvent",
    "RunStartedEvent",
    "Session",
    "SessionManager",
    "StateDeltaEvent",
    "StateSnapshotEvent",
    "StepFinishedEvent",
    "StepStartedEvent",
    "TextMessageContentEvent",
    "TextMessageEndEvent",
    "TextMessageStartEvent",
    "ToolCallArgsEvent",
    "ToolCallEndEvent",
    "ToolCallStartEvent",
    "ToolResultEvent",
    "add_agui_endpoint",
    "create_agui_app",
    "encode_sse_event",
    "parse_agui_event",
    "stream_agui_events",
    "translate_agent_events",
]
