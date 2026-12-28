"""Apple police field devices: NCSC MDM, Gemma 4 edge manifests & cert/RF spoofing detection."""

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

__all__ = [
    "ApplePoliceMDMPolicy",
    "KNOWN_FLEET_OUIS",
    "SUSPICIOUS_PROTOTYPE_OUIS",
    "analyze_peer_x509_certificate",
    "build_apple_gemma4_edge_manifest",
    "detect_ble_and_mac_anomalies",
    "detect_wifi_spoofing",
    "evaluate_apple_police_device_posture",
    "parse_mac_info",
    "render_police_mobileconfig_plist",
]
