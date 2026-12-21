"""Thin backwards-compatibility re-export shim -> `dlt_sources.media_intel`."""
from __future__ import annotations

from ..media_intel import (
    CROSS_MEDIA_COMPARISONS,
    media_intel_source,
    tuatha_curriculum_media_bridge_source,
)

__all__ = [
    "CROSS_MEDIA_COMPARISONS",
    "media_intel_source",
    "tuatha_curriculum_media_bridge_source",
]
