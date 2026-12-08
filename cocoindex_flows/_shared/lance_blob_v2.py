"""Lance Blob V2 multimodal column configuration helpers for CocoIndex 1.3+ Apps.

Provides reusable column/table metadata configuration for out-of-line binary
blobs (PDF page renders, audio segments, video keyframes) stored in Lance v2.2
tables backed by Garage S3 (`s3://lance/`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

BlobModality = Literal["pdf_page", "image", "audio", "video_frame", "binary"]


@dataclass(frozen=True)
class LanceBlobV2ColumnConfig:
    """Configuration for a Lance Blob V2 multimodal column."""

    column_name: str
    modality: BlobModality = "binary"
    mime_type: str = "application/octet-stream"
    enable_blob_v2: bool = True
    data_storage_version: str = "2.2"
    max_inline_bytes: int = 65536
    s3_uri_prefix: str = "s3://lance/blobs/"
    extra_metadata: dict[str, str] = field(default_factory=dict)

    def to_field_metadata(self) -> dict[str, bytes]:
        """Return PyArrow-compatible field metadata bytes mapping for Lance Blob V2."""
        meta: dict[str, str] = {
            "lance-encoding:blob": "true" if self.enable_blob_v2 else "false",
            "lance-encoding:blob-version": "2",
            "cianfhoghlaim:modality": self.modality,
            "cianfhoghlaim:mime_type": self.mime_type,
            "cianfhoghlaim:max_inline_bytes": str(self.max_inline_bytes),
            "cianfhoghlaim:s3_uri_prefix": self.s3_uri_prefix,
            **self.extra_metadata,
        }
        return {k: v.encode("utf-8") for k, v in meta.items()}

    def to_dict(self) -> dict[str, Any]:
        return {
            "column_name": self.column_name,
            "modality": self.modality,
            "mime_type": self.mime_type,
            "enable_blob_v2": self.enable_blob_v2,
            "data_storage_version": self.data_storage_version,
            "max_inline_bytes": self.max_inline_bytes,
            "s3_uri_prefix": self.s3_uri_prefix,
            "extra_metadata": dict(self.extra_metadata),
        }


def build_multimodal_blob_v2_table_options(
    columns: list[LanceBlobV2ColumnConfig] | tuple[LanceBlobV2ColumnConfig, ...],
    *,
    data_storage_version: str = "2.2",
) -> dict[str, Any]:
    """Build LanceDB/CocoIndex table storage options enabling Blob V2 columns."""
    return {
        "data_storage_version": data_storage_version,
        "enable_v2_manifest_paths": True,
        "blob_v2_columns": {col.column_name: col.to_dict() for col in columns},
    }


DEFAULT_MULTIMODAL_BLOB_COLUMNS: tuple[LanceBlobV2ColumnConfig, ...] = (
    LanceBlobV2ColumnConfig(
        column_name="page_image_blob",
        modality="pdf_page",
        mime_type="image/png",
    ),
    LanceBlobV2ColumnConfig(
        column_name="audio_segment_blob",
        modality="audio",
        mime_type="audio/flac",
    ),
    LanceBlobV2ColumnConfig(
        column_name="frame_blob",
        modality="video_frame",
        mime_type="image/webp",
    ),
)

__all__ = [
    "BlobModality",
    "DEFAULT_MULTIMODAL_BLOB_COLUMNS",
    "LanceBlobV2ColumnConfig",
    "build_multimodal_blob_v2_table_options",
]
