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

    def get(self, key: str, default: Any = None) -> Any:
        """Backward-compatible dict-style `.get()` helper for callers migrating from untyped dicts."""
        return getattr(self, key, default)

    def __getitem__(self, key: str) -> Any:
        """Backward-compatible dict-style subscript helper for callers migrating from untyped dicts."""
        if hasattr(self, key):
            return getattr(self, key)
        raise KeyError(key)

    def __contains__(self, key: object) -> bool:
        return isinstance(key, str) and hasattr(self, key)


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

    @classmethod
    def from_path(cls, path: str | Any, media_type: str | None = None) -> BinaryMediaInput:
        from pathlib import Path

        p = Path(path)
        inferred = media_type or (
            "application/pdf"
            if p.suffix.lower() == ".pdf"
            else "image/png"
            if p.suffix.lower() == ".png"
            else "image/jpeg"
            if p.suffix.lower() in {".jpg", ".jpeg"}
            else "application/octet-stream"
        )
        return cls(media_type=inferred, data=p.read_bytes(), source_url=None)

    def raw_bytes(self) -> bytes:
        import base64

        if isinstance(self.data, bytes):
            return self.data
        return base64.b64decode(self.data)

    def to_genai_part(self) -> Any:
        """Convert to a `google.genai.types.Part` for native multimodal extraction."""
        from google.genai import types  # type: ignore[import-not-found]

        if self.source_url:
            return types.Part.from_uri(file_uri=self.source_url, mime_type=self.media_type)
        return types.Part.from_bytes(data=self.raw_bytes(), mime_type=self.media_type)

    def to_openai_content_parts(self, *, max_pages: int = 6, dpi: int = 150) -> list[dict[str, Any]]:
        """Convert image or PDF into OpenAI-compatible `image_url` blocks (for Gemma 4 Vision `:8888`)."""
        import base64

        if self.source_url and self.media_type.startswith("image/"):
            return [{"type": "image_url", "image_url": {"url": self.source_url}}]

        raw = self.raw_bytes()
        if not raw:
            return []

        if self.media_type == "application/pdf":
            try:
                import fitz  # PyMuPDF

                doc = fitz.open(stream=raw, filetype="pdf")
                parts: list[dict[str, Any]] = []
                for idx in range(min(len(doc), max_pages)):
                    pix = doc[idx].get_pixmap(dpi=dpi)
                    b64 = base64.b64encode(pix.tobytes("png")).decode("ascii")
                    parts.append(
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}
                    )
                doc.close()
                return parts
            except Exception:
                return []

        if self.media_type.startswith("image/"):
            b64 = base64.b64encode(raw).decode("ascii")
            return [{"type": "image_url", "image_url": {"url": f"data:{self.media_type};base64,{b64}"}}]

        return []

    def to_pil_images(self, *, max_pages: int = 6, dpi: int = 150) -> list[Any]:
        """Convert image or PDF pages to PIL Images for Hugging Face `AutoProcessor` VLM backends."""
        import io

        raw = self.raw_bytes()
        if not raw:
            return []
        try:
            from PIL import Image  # type: ignore[import-not-found]
        except ImportError:
            return []

        if self.media_type == "application/pdf":
            try:
                import fitz

                doc = fitz.open(stream=raw, filetype="pdf")
                imgs: list[Any] = []
                for idx in range(min(len(doc), max_pages)):
                    pix = doc[idx].get_pixmap(dpi=dpi)
                    imgs.append(Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB"))
                doc.close()
                return imgs
            except Exception:
                return []
        if self.media_type.startswith("image/"):
            return [Image.open(io.BytesIO(raw)).convert("RGB")]
        return []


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
