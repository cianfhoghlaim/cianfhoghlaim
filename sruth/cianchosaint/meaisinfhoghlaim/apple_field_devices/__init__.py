"""Apple police field devices: NCSC MDM, Gemma 4 edge manifests & cert/RF spoofing detection."""

from .apple_dec2026_cve_and_sovereign_roi import (
    PATCHED_FLOORS_BY_BRANCH,
    audit_apple_dec2026_cve_exposure,
    compute_public_sector_sovereign_roi,
)
from .mdm_and_edge_llm import (
    ApplePoliceMDMPolicy,
    build_apple_gemma4_edge_manifest,
    evaluate_apple_police_device_posture,
    render_police_mobileconfig_plist,
)
from .nearby_cert_rf_analyzer import (
    KNOWN_FLEET_OUIS,
    SUSPICIOUS_PROTOTYPE_OUIS,
    analyze_peer_x509_certificate,
    detect_ble_and_mac_anomalies,
    detect_wifi_spoofing,
    parse_mac_info,
)
from .terrestrial_5g_mast_and_jammer_analyzer import (
    APPROVED_BRITISH_ISLES_MCCS,
    analyze_terrestrial_5g_mast_and_jamming,
)

__all__ = [
    "APPROVED_BRITISH_ISLES_MCCS",
    "ApplePoliceMDMPolicy",
    "KNOWN_FLEET_OUIS",
    "PATCHED_FLOORS_BY_BRANCH",
    "SUSPICIOUS_PROTOTYPE_OUIS",
    "analyze_peer_x509_certificate",
    "analyze_terrestrial_5g_mast_and_jamming",
    "audit_apple_dec2026_cve_exposure",
    "build_apple_gemma4_edge_manifest",
    "compute_public_sector_sovereign_roi",
    "detect_ble_and_mac_anomalies",
    "detect_wifi_spoofing",
    "evaluate_apple_police_device_posture",
    "parse_mac_info",
    "render_police_mobileconfig_plist",
]
