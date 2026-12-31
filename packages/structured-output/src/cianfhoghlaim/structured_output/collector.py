"""Observability collector for structured extraction telemetry and token usage."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ExtractionUsage:
    """Normalized token usage metrics for Langfuse / Logfire billing spans."""

    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass(slots=True)
class ExtractionCallRecord:
    """Single LLM or local HF `transformers` call captured by `ExtractionCollector`."""

    extractor_name: str
    model_id: str
    backend: str
    usage: ExtractionUsage = field(default_factory=ExtractionUsage)
    reasoning_content: str | None = None
    raw_llm_response: str = ""
    http_response: str | None = None
    duration_ms: float = 0.0
    error: str | None = None
    timestamp: float = field(default_factory=time.time)


class ExtractionCollector:
    """Telemetry collector for `@structured_extractor` invocations.

    Captures `last.usage`, `last.raw_llm_response`, `last.reasoning_content`,
    and `last.calls` for downstream DuckLake provenance and Langfuse/MLflow hooks.
    """

    def __init__(self, name: str = "structured_extraction") -> None:
        self.name = name
        self.calls: list[ExtractionCallRecord] = []
        self.tags: dict[str, str] = {}

    def record(self, call: ExtractionCallRecord) -> None:
        self.calls.append(call)

    @property
    def last(self) -> ExtractionCallRecord | None:
        return self.calls[-1] if self.calls else None

    @property
    def usage(self) -> ExtractionUsage:
        return ExtractionUsage(
            input_tokens=sum(c.usage.input_tokens for c in self.calls),
            output_tokens=sum(c.usage.output_tokens for c in self.calls),
        )

    @property
    def raw_llm_response(self) -> str:
        return self.last.raw_llm_response if self.last else ""

    @property
    def reasoning_content(self) -> str | None:
        return self.last.reasoning_content if self.last else None

    def http_responses(self) -> list[str]:
        return [c.http_response for c in self.calls if c.http_response]

    def to_metadata_dict(self) -> dict[str, Any]:
        return {
            "collector": self.name,
            "call_count": len(self.calls),
            "input_tokens": self.usage.input_tokens,
            "output_tokens": self.usage.output_tokens,
            "total_tokens": self.usage.total_tokens,
            "last_model": self.last.model_id if self.last else None,
            "last_backend": self.last.backend if self.last else None,
            "has_reasoning": bool(self.reasoning_content),
            "tags": dict(self.tags),
        }


__all__ = ["ExtractionCallRecord", "ExtractionCollector", "ExtractionUsage"]
