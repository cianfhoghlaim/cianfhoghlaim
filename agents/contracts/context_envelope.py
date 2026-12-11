"""Cross-agent context envelope protocol.

Defines the canonical handoff envelope that the agent surfaces
(``antigravity``, ``paseo``, ``adk``, ``agno``, plus ``ocr-router`` and
legacy aliases) use to hand context to each other.

The Pydantic v2 model ``ContextEnvelope`` is the single source of truth
for the envelope shape, paired with the shared ``receive_envelope``
unpacker.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

AgentSurface = Literal[
    "antigravity",
    "paseo",
    "adk",
    "agno",
    "ocr-router",
    # Back-compat surface aliases retained after retiring legacy handler modules
    "openclaw",
    "openchamber",
    "hermes",
]

LEGACY_SURFACE_ALIASES: dict[str, AgentSurface] = {
    "openclaw": "antigravity",
    "openchamber": "paseo",
    "hermes": "adk",
}


class ContextEnvelope(BaseModel):
    """Canonical cross-agent context envelope.

    Every handoff from one agent surface to another MUST use this shape.
    """

    # --- Routing ---
    sender: AgentSurface = Field(
        ...,
        description="The surface that produced this envelope (e.g. antigravity, paseo, adk, agno).",
    )
    recipient: AgentSurface = Field(
        ...,
        description="The surface that should receive this envelope.",
    )

    # --- Correlation ---
    agent_run_id: str = Field(
        default_factory=lambda: f"run_{uuid.uuid4().hex[:12]}",
        description="Run-level correlation id. Multiple envelopes from the same logical workflow share the same id.",
    )
    parent_trace_id: str = Field(
        default="0",
        description="The OpenTelemetry trace id of the sender's parent span. The receiving surface attaches this as a span attribute on every downstream call so the trace correlates across surfaces.",
    )

    # --- Content ---
    context_payload: dict[str, Any] = Field(
        default_factory=dict,
        description="Content-agnostic payload. Each surface decides what to put here (channel metadata, IDE session state, agent run params).",
    )

    # --- Identity ---
    mtls_subject: str = Field(
        default="dev-no-mtls",
        description="The mTLS client cert subject (CN) of the sender. In dev this is a plain string ('dev-no-mtls'); in prod it's the CN of the sender's client cert.",
    )

    # --- Time-bounding ---
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="When the sender created the envelope (UTC).",
    )
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(minutes=15),
        description="When the envelope expires (UTC). Receiving surfaces MUST reject envelopes where expires_at < now().",
    )

    # --- Optional metadata ---
    description: str | None = Field(
        default=None,
        description="Human-readable description of what the envelope contains. Used for log traces + the Langfuse span metadata.",
    )

    @field_validator("expires_at")
    @classmethod
    def _expires_after_created(cls, v: datetime, info: Any) -> datetime:
        """Reject envelopes that expire before they were created."""
        created = info.data.get("created_at")
        if created is not None and v <= created:
            raise ValueError(f"expires_at ({v}) must be after created_at ({created})")
        return v

    @field_validator("agent_run_id")
    @classmethod
    def _agent_run_id_format(cls, v: str) -> str:
        """Validate the agent_run_id format (must start with `run_`)."""
        if not v.startswith("run_"):
            raise ValueError(f"agent_run_id must start with 'run_'; got {v!r}")
        if len(v) < 8:
            raise ValueError(f"agent_run_id too short: {v!r}")
        return v

    def is_expired(self, now: datetime | None = None) -> bool:
        """Return True if the envelope has expired."""
        now = now or datetime.now(timezone.utc)
        return self.expires_at <= now

    def to_header(self) -> dict[str, str]:
        """Serialize as HTTP headers (for use with `requests` or `httpx`)."""
        return {
            "X-Agent-Sender": self.sender,
            "X-Agent-Recipient": self.recipient,
            "X-Agent-Run-Id": self.agent_run_id,
            "X-Agent-Trace-Id": self.parent_trace_id,
            "X-Agent-Expires-At": self.expires_at.isoformat(),
            "Content-Type": "application/json",
        }

    def to_json(self) -> str:
        """Serialize the envelope to a UTF-8 JSON string.

        The canonical wire format for cross-surface handoff. The recipient
        calls `ContextEnvelope.from_json(json_str)` to rehydrate.

        Example::

            payload = envelope.to_json()
            # → '{"sender":"antigravity","recipient":"paseo",...}'

            # Rehydrate on the receiving surface:
            envelope = ContextEnvelope.from_json(payload)
        """
        # `model_dump_json()` is the Pydantic v2 built-in; we wrap it for
        # the canonical method name.
        return self.model_dump_json()

    @classmethod
    def from_json(cls, json_str: str | bytes) -> "ContextEnvelope":
        """Rehydrate an envelope from its JSON wire form.

        Inverse of `to_json()`. Raises `pydantic.ValidationError` if the
        payload is malformed or fails any field-level validator (e.g.
        `expires_at < created_at`).
        """
        if isinstance(json_str, bytes):
            json_str = json_str.decode("utf-8")
        return cls.model_validate_json(json_str)


def receive_envelope(
    envelope: ContextEnvelope,
    expected_recipient: AgentSurface,
) -> dict[str, Any]:
    """Validate recipient + expiry and unpack ``envelope`` for ``expected_recipient``."""
    canonical_recipient = LEGACY_SURFACE_ALIASES.get(envelope.recipient, envelope.recipient)
    canonical_expected = LEGACY_SURFACE_ALIASES.get(expected_recipient, expected_recipient)
    if canonical_recipient != canonical_expected:
        return {
            "status": "rejected",
            "recipient": expected_recipient,
            "agent_run_id": envelope.agent_run_id,
            "parent_trace_id": envelope.parent_trace_id,
            "reason": f"wrong_recipient: envelope.addressed_to={envelope.recipient}",
        }
    if envelope.is_expired(datetime.now(timezone.utc)):
        return {
            "status": "expired",
            "recipient": expected_recipient,
            "agent_run_id": envelope.agent_run_id,
            "parent_trace_id": envelope.parent_trace_id,
            "reason": f"expired_at={envelope.expires_at.isoformat()}",
        }
    return {
        "status": "received",
        "recipient": expected_recipient,
        "agent_run_id": envelope.agent_run_id,
        "parent_trace_id": envelope.parent_trace_id,
        "run_scope": {
            "run_id": envelope.agent_run_id,
            "parent_trace_id": envelope.parent_trace_id,
            "sender": envelope.sender,
            "context": dict(envelope.context_payload),
            "received_at": datetime.now(timezone.utc).isoformat(),
        },
    }


__all__ = [
    "AgentSurface",
    "ContextEnvelope",
    "LEGACY_SURFACE_ALIASES",
    "receive_envelope",
]