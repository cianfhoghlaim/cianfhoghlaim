"""AG-UI Event Translator.

Converts internal agent events to AG-UI 1.0 protocol events for SSE streaming.
Supports all AG-UI event types defined in `.protocol`.
"""
from __future__ import annotations

import json
import logging
import uuid
from collections.abc import AsyncGenerator
from dataclasses import asdict, dataclass
from typing import Any

from .protocol import (
    AGUIEventEmitter,
    AGUIEventType,
    RawEvent,
    ToolCallArgsEvent,
    ToolCallEndEvent,
    ToolCallStartEvent,
    ToolResultEvent,
)

logger = logging.getLogger(__name__)


@dataclass
class AgentEvent:
    """Internal agent event representation."""

    type: str
    data: dict[str, Any] | None = None

    # Text events
    content: str | None = None
    delta: str | None = None
    message_id: str | None = None

    # Tool events
    tool_call_id: str | None = None
    tool_name: str | None = None
    tool_args: dict[str, Any] | str | None = None
    tool_result: Any | None = None
    is_error: bool = False

    # State events
    state: dict[str, Any] | None = None
    state_delta: dict[str, Any] | None = None


class EventTranslator:
    """Translates internal agent events to AG-UI protocol events."""

    def __init__(
        self,
        thread_id: str | None = None,
        run_id: str | None = None,
        agent_name: str = "cianfhoghlaim",
    ) -> None:
        self.thread_id = thread_id or str(uuid.uuid4())
        self.run_id = run_id or str(uuid.uuid4())
        self.agent_name = agent_name

        self._current_message_id: str | None = None
        self._message_content = ""
        self._is_streaming_text = False
        self._active_tool_calls: dict[str, dict[str, str]] = {}
        self._last_state: dict[str, Any] = {}
        self._emitter = AGUIEventEmitter(run_id=self.run_id, thread_id=self.thread_id)

    async def translate(
        self,
        event: AgentEvent,
    ) -> AsyncGenerator[dict[str, Any]]:
        """Translate an internal `AgentEvent` into one or more AG-UI protocol dicts."""
        event_type = event.type.upper()

        if event_type == "RUN_STARTED":
            yield self._create_run_started(input_message=event.content or "")

        elif event_type == "RUN_FINISHED":
            async for close_event in self._close_text_message():
                yield close_event
            yield self._create_run_finished()

        elif event_type == "RUN_ERROR":
            async for close_event in self._close_text_message():
                yield close_event
            yield self._create_run_error(
                message=event.content or "An error occurred",
                code=event.data.get("code") if event.data else None,
            )

        elif event_type in ("TEXT_START", "TEXT_MESSAGE_START"):
            yield self._create_text_message_start()

        elif event_type in ("TEXT_DELTA", "TEXT_CONTENT", "TEXT_MESSAGE_CONTENT"):
            delta = event.delta or event.content or ""
            if delta:
                if not self._is_streaming_text:
                    yield self._create_text_message_start()
                yield self._create_text_message_content(delta)

        elif event_type in ("TEXT_END", "TEXT_MESSAGE_END"):
            async for close_event in self._close_text_message():
                yield close_event

        elif event_type == "TOOL_CALL_START":
            async for close_event in self._close_text_message():
                yield close_event
            yield self._create_tool_call_start(
                tool_call_id=event.tool_call_id or str(uuid.uuid4()),
                name=event.tool_name or "unknown_tool",
            )

        elif event_type == "TOOL_CALL_ARGS":
            args = event.tool_args
            if isinstance(args, dict):
                args = json.dumps(args)
            yield self._create_tool_call_args(
                tool_call_id=event.tool_call_id or "",
                args=args or "",
            )

        elif event_type == "TOOL_CALL_END":
            yield self._create_tool_call_end(tool_call_id=event.tool_call_id or "")

        elif event_type in ("TOOL_RESULT", "TOOL_CALL_RESULT"):
            yield self._create_tool_result(
                tool_call_id=event.tool_call_id or "",
                result=event.tool_result,
                is_error=event.is_error,
            )

        elif event_type == "STATE_SNAPSHOT":
            if event.state is not None:
                yield self._create_state_snapshot(event.state)

        elif event_type == "STATE_DELTA":
            if event.state_delta is not None:
                yield self._create_state_delta(event.state_delta)

        elif event_type == "RAW":
            yield self._create_raw_event(event.data or {})

        else:
            logger.warning("Unknown AG-UI agent event type: %s", event_type)

    async def _close_text_message(self) -> AsyncGenerator[dict[str, Any]]:
        if self._is_streaming_text and self._current_message_id:
            yield self._create_text_message_end()
            self._is_streaming_text = False
            self._current_message_id = None
            self._message_content = ""

    def _create_run_started(self, input_message: str = "") -> dict[str, Any]:
        event = self._emitter.run_started(
            agent_name=self.agent_name,
            input_message=input_message,
        )
        return self._event_to_dict(event)

    def _create_run_finished(self) -> dict[str, Any]:
        event = self._emitter.run_finished(output=self._message_content or None)
        return self._event_to_dict(event)

    def _create_run_error(self, message: str, code: str | None = None) -> dict[str, Any]:
        event = self._emitter.run_error(error=message, error_code=code)
        payload = self._event_to_dict(event)
        payload.setdefault("message", message)
        return payload

    def _create_text_message_start(self) -> dict[str, Any]:
        event = self._emitter.text_message_start(role="assistant")
        self._current_message_id = event.message_id
        self._is_streaming_text = True
        self._message_content = ""
        return self._event_to_dict(event)

    def _create_text_message_content(self, delta: str) -> dict[str, Any]:
        if not self._is_streaming_text or not self._current_message_id:
            start_ev = self._emitter.text_message_start(role="assistant")
            self._current_message_id = start_ev.message_id
            self._is_streaming_text = True
            self._message_content = ""

        self._emitter._message_id = self._current_message_id
        self._message_content += delta
        event = self._emitter.text_message_content(delta=delta)
        return self._event_to_dict(event)

    def _create_text_message_end(self) -> dict[str, Any]:
        self._emitter._message_id = self._current_message_id or str(uuid.uuid4())
        event = self._emitter.text_message_end()
        return self._event_to_dict(event)

    def _create_tool_call_start(self, tool_call_id: str, name: str) -> dict[str, Any]:
        self._active_tool_calls[tool_call_id] = {"name": name, "args": ""}
        event = ToolCallStartEvent(
            run_id=self.run_id,
            thread_id=self.thread_id,
            tool_call_id=tool_call_id,
            tool_name=name,
        )
        return self._event_to_dict(event)

    def _create_tool_call_args(self, tool_call_id: str, args: str) -> dict[str, Any]:
        if tool_call_id in self._active_tool_calls:
            self._active_tool_calls[tool_call_id]["args"] += args
        event = ToolCallArgsEvent(
            run_id=self.run_id,
            thread_id=self.thread_id,
            tool_call_id=tool_call_id,
            args_delta=args,
        )
        return self._event_to_dict(event)

    def _create_tool_call_end(self, tool_call_id: str) -> dict[str, Any]:
        tool_info = self._active_tool_calls.get(tool_call_id, {})
        event = ToolCallEndEvent(
            run_id=self.run_id,
            thread_id=self.thread_id,
            tool_call_id=tool_call_id,
            tool_name=tool_info.get("name", "unknown"),
        )
        return self._event_to_dict(event)

    def _create_tool_result(
        self,
        tool_call_id: str,
        result: Any,
        is_error: bool = False,
    ) -> dict[str, Any]:
        tool_info = self._active_tool_calls.pop(tool_call_id, {})
        event = ToolResultEvent(
            type=AGUIEventType.TOOL_CALL_RESULT,
            run_id=self.run_id,
            thread_id=self.thread_id,
            tool_call_id=tool_call_id,
            tool_name=tool_info.get("name"),
            result=None if is_error else result,
            error=str(result) if is_error else None,
        )
        return self._event_to_dict(event)

    def _create_state_snapshot(self, state: dict[str, Any]) -> dict[str, Any]:
        self._last_state = state.copy()
        event = self._emitter.state_snapshot(state=state)
        return self._event_to_dict(event)

    def _create_state_delta(self, delta: dict[str, Any]) -> dict[str, Any]:
        self._last_state.update(delta)
        event = self._emitter.state_delta(delta=delta)
        return self._event_to_dict(event)

    def _create_raw_event(self, data: dict[str, Any]) -> dict[str, Any]:
        event = RawEvent(
            run_id=self.run_id,
            thread_id=self.thread_id,
            type=AGUIEventType.RAW,
            data=data,
        )
        return self._event_to_dict(event)

    @staticmethod
    def _event_to_dict(event: Any) -> dict[str, Any]:
        if hasattr(event, "to_dict"):
            return event.to_dict()
        if hasattr(event, "__dict__"):
            out: dict[str, Any] = {}
            for key, value in event.__dict__.items():
                if value is not None:
                    out[key] = value.value if hasattr(value, "value") else value
            return out
        return asdict(event)


async def translate_agent_events(
    events: AsyncGenerator[AgentEvent],
    thread_id: str | None = None,
    run_id: str | None = None,
) -> AsyncGenerator[dict[str, Any]]:
    """Translate a stream of internal `AgentEvent` objects into AG-UI protocol dicts."""
    translator = EventTranslator(thread_id=thread_id, run_id=run_id)
    async for event in events:
        async for ag_ui_event in translator.translate(event):
            yield ag_ui_event


__all__ = [
    "AgentEvent",
    "EventTranslator",
    "translate_agent_events",
]
