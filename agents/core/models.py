"""Standardized Pydantic v2 base models for the Cianfhoghlaim agent fleet."""
from __future__ import annotations

from typing import Any

try:
    from pydantic import BaseModel, ConfigDict, Field
except ImportError:
    BaseModel = object  # type: ignore[assignment,misc]
    ConfigDict = dict  # type: ignore[assignment,misc]

    def Field(*args: Any, **kwargs: Any) -> Any:  # type: ignore[no-redef]
        return None


class AgentRequest(BaseModel):
    """Standard request envelope for any agent invocation."""

    if BaseModel is not object:
        model_config = ConfigDict(extra="allow")  # type: ignore[arg-type]

    query: str = Field(..., description="The user query")
    agent_name: str | None = Field(None, description="The target agent name")
    context: dict[str, Any] | None = Field(None, description="Optional per-invocation context")
    metadata: dict[str, Any] | None = Field(None, description="Arbitrary additional metadata")


class AgentResponse(BaseModel):
    """Standard response envelope for any agent invocation."""

    if BaseModel is not object:
        model_config = ConfigDict(extra="allow")  # type: ignore[arg-type]

    response: str = Field(..., description="The agent's text response")
    agent_name: str | None = Field(None, description="The agent that produced the response")
    success: bool = Field(True, description="Whether the invocation succeeded")
    error: str | None = Field(None, description="Optional error message")
    metadata: dict[str, Any] | None = Field(None, description="Citations, sources, etc.")


class AgentContext(BaseModel):
    """Per-invocation context (memory, observability, framework)."""

    if BaseModel is not object:
        model_config = ConfigDict(extra="allow")  # type: ignore[arg-type]

    session_id: str | None = Field(None, description="The conversation session ID")
    user_id: str | None = Field(None, description="The user ID")
    memory_layer_kind: str | None = Field(None, description="Which memory backend is in use")
    observability_wired: bool = Field(
        False,
        description="Whether the 5-layer observability is wired",
    )
    framework: str | None = Field(None, description="Which agent framework is in use")


class AgentTrace(BaseModel):
    """Canonical trace envelope across the 5-layer observability stack."""

    if BaseModel is not object:
        model_config = ConfigDict(extra="allow")  # type: ignore[arg-type]

    trace_id: str | None = Field(None, description="The canonical trace ID")
    agent_name: str | None = Field(None, description="The agent that produced the trace")
    span_name: str | None = Field(None, description="The canonical span name")
    mlflow_run_id: str | None = Field(None, description="The MLflow run ID")
    ragas_score: float | None = Field(None, description="The RAGAS faithfulness score (0..1)")
    started_at: str | None = Field(None, description="The trace start time (ISO 8601)")
    ended_at: str | None = Field(None, description="The trace end time (ISO 8601)")


__all__ = [
    "AgentContext",
    "AgentRequest",
    "AgentResponse",
    "AgentTrace",
]
