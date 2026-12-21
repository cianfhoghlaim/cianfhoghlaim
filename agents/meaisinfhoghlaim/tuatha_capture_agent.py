"""tuatha_capture_agent — ADK agent owning the Tuatha local capture control loop.

Drives the local macOS Swift capture daemon over a Unix domain socket
(`/tmp/tuatha-capture.sock`) via JSON-RPC (`start_run`, `stop_run`, `mark_event`).
Strictly description-only downstream (`shippable = False`); routed via `MODEL_REGISTRY`.
"""
from __future__ import annotations

import json
import os
import socket
import time
from typing import Any

import structlog
from google.adk.agents import LlmAgent

from agents.adk.litellm_agent import litellm_model
from cianfhoghlaim.model_registry import model_for

log = structlog.get_logger("tuatha_capture_agent")

CAPTURE_AUTOMATION_ENABLED = (
    os.environ.get("TUATHA_CAPTURE_AUTOMATION_ENABLED", "false").lower() == "true"
)


def _rpc_call(req_id: int, method: str, params: dict[str, Any], timeout: float = 5.0) -> dict[str, Any]:
    sock_path = os.environ.get("TUATHA_CAPTURE_SOCKET", "/tmp/tuatha-capture.sock")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        sock.connect(sock_path)
        payload = json.dumps({"id": req_id, "method": method, "params": params}) + "\n"
        sock.sendall(payload.encode("utf-8"))
        resp = json.loads(sock.recv(8192).decode("utf-8").splitlines()[-1])
    return dict(resp.get("result", {"error": resp.get("error", "unknown")}))


def tuatha_capture_start(window_title: str = "Hades") -> dict[str, Any]:
    """Send a JSON-RPC `start_run` command to the local Swift capture daemon."""
    run_id = time.strftime("%Y-%m-%dT%H%M%S")
    return _rpc_call(
        1,
        "start_run",
        {"window_title": window_title, "run_id": run_id},
        timeout=15.0,
    )


def tuatha_capture_stop() -> dict[str, Any]:
    """Send a JSON-RPC `stop_run` command to the local Swift capture daemon."""
    return _rpc_call(2, "stop_run", {}, timeout=5.0)


def tuatha_capture_mark_event(name: str) -> dict[str, Any]:
    """Record a temporal event marker in the active capture manifest."""
    return _rpc_call(3, "mark_event", {"name": name}, timeout=5.0)


ADK_MODEL_KEY = model_for("text_llm", "default")

_STATUS_LABEL = (
    "phase_2 (automated capture enabled)"
    if CAPTURE_AUTOMATION_ENABLED
    else "phase_1 (manual capture)"
)

INSTRUCTION = (
    "You are the `tuatha_capture_agent` for the British Isles Formative Assessment MMO "
    "media-intel capture pipeline. In Phase 1 (manual capture), return `{\"status\": \"phase_1\"}` "
    "unless automated capture is explicitly enabled (`TUATHA_CAPTURE_AUTOMATION_ENABLED=true`), "
    "in which case use `tuatha_capture_start`, `tuatha_capture_mark_event`, and "
    f"`tuatha_capture_stop`. Current status: {_STATUS_LABEL}."
)


def build_agent() -> LlmAgent:
    """Build the `tuatha_capture_agent` Google ADK `LlmAgent`."""
    return LlmAgent(
        name="tuatha_capture_agent",
        model=litellm_model(),
        description=(
            "Owns the local capture daemon control loop for the Tuatha media-intel "
            "pipeline over Unix-socket JSON-RPC."
        ),
        instruction=INSTRUCTION,
        tools=[
            tuatha_capture_start,
            tuatha_capture_stop,
            tuatha_capture_mark_event,
        ],
    )


tuatha_capture_agent = build_agent()

__all__ = [
    "ADK_MODEL_KEY",
    "CAPTURE_AUTOMATION_ENABLED",
    "INSTRUCTION",
    "build_agent",
    "tuatha_capture_agent",
    "tuatha_capture_mark_event",
    "tuatha_capture_start",
    "tuatha_capture_stop",
]
