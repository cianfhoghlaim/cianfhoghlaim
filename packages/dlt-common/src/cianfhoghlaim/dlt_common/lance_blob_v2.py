"""LanceDB 0.39 / Lance Format v2.2 Blob V2 multimodal column helpers (`epic-03` / `epic-14`).

Stores binary multimodal payloads (PDF page crops, pronunciation audio clips,
syllabus diagrams) as out-of-line Blob V2 columns so vector + metadata scans stay
sub-10 ms while lazy blob reads fetch only the requested rows.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

BLOB_V2_METADATA_KEY = b"lance-encoding:blob"
BLOB_V2_METADATA_VAL = b"true"


@dataclass(frozen=True)
class BlobRecord:
    """Typed multimodal blob payload with deterministic SHA-256 provenance."""

    blob_id: str
    mime_type: str
    byte_size: int
    sha256: str
    data: bytes
    source_path: str = ""

    @classmethod
    def from_file(cls, path: Path, *, mime_type: str = "application/octet-stream") -> BlobRecord:
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        return cls(
            blob_id=digest[:24],
            mime_type=mime_type,
            byte_size=len(raw),
            sha256=digest,
            data=raw,
            source_path=path.as_posix(),
        )


def make_blob_v2_field(name: str = "blob_data") -> Any:
    """Return a PyArrow `large_binary` field annotated for Lance Format v2.2 Blob V2."""
    import pyarrow as pa

    return pa.field(
        name,
        pa.large_binary(),
        nullable=True,
        metadata={BLOB_V2_METADATA_KEY: BLOB_V2_METADATA_VAL},
    )


def make_multimodal_blob_schema(extra_fields: list[Any] | None = None) -> Any:
    """Build a canonical PyArrow schema with a Lance Blob V2 column."""
    import pyarrow as pa

    fields = [
        pa.field("blob_id", pa.string(), nullable=False),
        pa.field("mime_type", pa.string(), nullable=False),
        pa.field("byte_size", pa.int64(), nullable=False),
        pa.field("sha256", pa.string(), nullable=False),
        pa.field("source_path", pa.string(), nullable=True),
        make_blob_v2_field("blob_data"),
    ]
    if extra_fields:
        fields.extend(extra_fields)
    return pa.schema(fields)


__all__ = [
    "BLOB_V2_METADATA_KEY",
    "BLOB_V2_METADATA_VAL",
    "BlobRecord",
    "make_blob_v2_field",
    "make_multimodal_blob_schema",
]
