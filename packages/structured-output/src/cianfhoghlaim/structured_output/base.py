"""Core Pydantic v2 types, check envelopes, and multimodal inputs for structured extraction."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class StructuredModel(BaseModel):
    """Canonical base class for all extraction schemas.

    Provides lenient extra-key handling with strict Pydantic v2 validation and
    JSON Schema 2020-12 emission for `google-genai` `response_json_schema`,
    OpenAI-compatible strict `json_schema`, and `Transformers.js 4.4` / Python
    `transformers` (`llguidance` / `outlines-core`) constrained decoding.
    """

    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
        use_enum_values=False,
        arbitrary_types_allowed=True,
    )


class StructuredEnum(StrEnum):
    """String enum base carrying optional per-member descriptions."""

    @classmethod
    def describe(cls, member: StructuredEnum) -> str:
        descriptions: dict[str, str] = getattr(cls, "__descriptions__", {})
        return descriptions.get(member.value, member.name)


class CheckResult(StructuredModel):
    """Deterministic post-extraction validation check result."""

    name: str
    expression: str = ""
    status: str = "succeeded"


class Checked(StructuredModel, Generic[T]):
    """Envelope attaching deterministic check outcomes to a validated value."""

    value: T
    checks: dict[str, CheckResult] = {}

    def all_succeeded(self) -> bool:
        return all(check.status == "succeeded" for check in self.checks.values())


@dataclass(slots=True)
class BinaryMediaInput:
    """Multimodal input container for image, PDF, and audio payloads."""

    media_type: str
    data: bytes | str
    source_url: str | None = None

    @classmethod
    def from_base64(cls, media_type: str, b64_data: str) -> BinaryMediaInput:
        return cls(media_type=media_type, data=b64_data)

    @classmethod
    def from_url(cls, url: str, media_type: str = "application/octet-stream") -> BinaryMediaInput:
        return cls(media_type=media_type, data=b"", source_url=url)

    def to_genai_part(self) -> Any:
        """Convert to a `google.genai.types.Part` for native multimodal extraction."""
        import base64

        from google.genai import types  # type: ignore[import-not-found]

        if self.source_url:
            return types.Part.from_uri(file_uri=self.source_url, mime_type=self.media_type)
        raw = base64.b64decode(self.data) if isinstance(self.data, str) else self.data
        return types.Part.from_bytes(data=raw, mime_type=self.media_type)


class ImageInput(BinaryMediaInput):
    """Typed image input container for multimodal structured extractors."""


class PdfInput(BinaryMediaInput):
    """Typed PDF document input container for multimodal structured extractors."""


class AudioInput(BinaryMediaInput):
    """Typed audio input container for multimodal structured extractors."""


def get_checks(checks: dict[str, CheckResult]) -> list[CheckResult]:
    return list(checks.values())


def all_succeeded(checks: dict[str, CheckResult]) -> bool:
    return all(check.status == "succeeded" for check in checks.values())


__all__ = [
    "AudioInput",
    "BinaryMediaInput",
    "CheckResult",
    "Checked",
    "ImageInput",
    "PdfInput",
    "StructuredEnum",
    "StructuredModel",
    "all_succeeded",
    "get_checks",
]
