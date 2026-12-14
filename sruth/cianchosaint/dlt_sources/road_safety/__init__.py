"""CIANCHOSAINT Road-Safety, License-Plate & Vehicle-Lighting Intelligence Pipeline."""
from __future__ import annotations

from .citizen_intake import ingest_single_citizen_photo_incident
from .kinematics import (
    BurstClusterItem,
    PinholeVelocityEstimate,
    cluster_media_into_bursts,
    compute_pinhole_receding_kinematics,
    extract_live_photo_keyframes,
    measure_emissive_lamp_regions,
)
from .official_policy_scraper import (
    OFFICIAL_POLICY_ALLOWED_DOMAINS,
    OFFICIAL_STATUTORY_SOURCES,
    OfficialPolicySource,
    fetch_official_url_open_source,
    ingest_official_policing_policies,
    search_official_policing_policies,
    validate_official_policy_url,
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
from .statutory_investigation_chain import (
    SERIOUS_ESCALATION_OFFENCES,
    StatutoryStage,
    build_statutory_investigation_roadmap,
    classify_witness_description_offences,
)

__all__ = [
    "BurstClusterItem",
    "DEFAULT_IMAGE_CAPTURE_DIR",
    "GoogleDriveFolderAdapter",
    "ImageCaptureLocalAdapter",
    "JurisdictionMatch",
    "MediaBundleRecord",
    "OFFICIAL_POLICY_ALLOWED_DOMAINS",
    "OFFICIAL_STATUTORY_SOURCES",
    "OfficialPolicySource",
    "PhotoSourceAdapter",
    "PinholeVelocityEstimate",
    "SERIOUS_ESCALATION_OFFENCES",
    "SolarLightingContext",
    "StatutoryStage",
    "build_statutory_investigation_roadmap",
    "classify_witness_description_offences",
    "cluster_media_into_bursts",
    "compute_pinhole_receding_kinematics",
    "compute_solar_lighting_context",
    "extract_live_photo_keyframes",
    "fetch_official_url_open_source",
    "ingest_official_policing_policies",
    "ingest_single_citizen_photo_incident",
    "measure_emissive_lamp_regions",
    "render_image_to_jpeg_bytes",
    "resolve_british_isles_jurisdiction",
    "search_official_policing_policies",
    "validate_official_policy_url",
]
