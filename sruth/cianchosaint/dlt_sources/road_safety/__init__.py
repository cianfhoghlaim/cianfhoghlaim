"""CIANCHOSAINT Road-Safety, License-Plate & Vehicle-Lighting Intelligence Pipeline."""
from __future__ import annotations

from .kinematics import (
    BurstClusterItem,
    PinholeVelocityEstimate,
    cluster_media_into_bursts,
    compute_pinhole_receding_kinematics,
    extract_live_photo_keyframes,
    measure_emissive_lamp_regions,
)
from .photo_ingest_adapters import (
    DEFAULT_IMAGE_CAPTURE_DIR,
    GoogleDriveFolderAdapter,
    ImageCaptureLocalAdapter,
    MediaBundleRecord,
    PhotoSourceAdapter,
    render_image_to_jpeg_bytes,
)
from .solar_and_jurisdiction import (
    JurisdictionMatch,
    SolarLightingContext,
    compute_solar_lighting_context,
    resolve_british_isles_jurisdiction,
)

__all__ = [
    "BurstClusterItem",
    "DEFAULT_IMAGE_CAPTURE_DIR",
    "GoogleDriveFolderAdapter",
    "ImageCaptureLocalAdapter",
    "JurisdictionMatch",
    "MediaBundleRecord",
    "PhotoSourceAdapter",
    "PinholeVelocityEstimate",
    "SolarLightingContext",
    "cluster_media_into_bursts",
    "compute_pinhole_receding_kinematics",
    "compute_solar_lighting_context",
    "extract_live_photo_keyframes",
    "measure_emissive_lamp_regions",
    "render_image_to_jpeg_bytes",
    "resolve_british_isles_jurisdiction",
]
