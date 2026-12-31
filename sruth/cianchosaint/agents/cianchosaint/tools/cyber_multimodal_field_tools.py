# CIANCHOSAINT — Google ADK Tools for British Isles Cyber Defence, Apple RF/Cert Spoofing
# & Multimodal Authenticity / Regulated Cryptographic Sharing.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Intranational cyber-defence, Apple RF/cert spoofing, and multimodal verification tools."""

from __future__ import annotations

import base64
from typing import Any

try:
    from ....dlt_sources.cianchosaint.cyber_defence.british_isles_cyber_incidents import (
        audit_spreadsheet_or_csv_for_hidden_pii,
        british_isles_cyber_lessons,
    )
    from ....meaisinfhoghlaim.apple_field_devices.mdm_and_edge_llm import (
        build_apple_gemma4_edge_manifest,
    )
    from ....meaisinfhoghlaim.apple_field_devices.nearby_cert_rf_analyzer import (
        analyze_peer_x509_certificate,
        detect_ble_and_mac_anomalies,
        detect_wifi_spoofing,
    )
    from ....meaisinfhoghlaim.multimodal_forensics.synthetic_media_verifier import (
        verify_audio_authenticity,
        verify_image_authenticity,
    )
except ImportError:  # pragma: no cover - when sruth/cianchosaint is top-level on sys.path
    from sruth.cianchosaint.dlt_sources.cianchosaint.cyber_defence.british_isles_cyber_incidents import (
        audit_spreadsheet_or_csv_for_hidden_pii,
        british_isles_cyber_lessons,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.apple_field_devices.mdm_and_edge_llm import (
        build_apple_gemma4_edge_manifest,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.apple_field_devices.nearby_cert_rf_analyzer import (
        analyze_peer_x509_certificate,
        detect_ble_and_mac_anomalies,
        detect_wifi_spoofing,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.multimodal_forensics.synthetic_media_verifier import (
        verify_audio_authenticity,
        verify_image_authenticity,
    )

from ..security import (
    ClearanceScope,
    require_clearance_scope,
    require_hitl_confirmation,
    wrap_adk_hitl_tool,
)


def query_british_isles_cyber_lessons(
    subnation: str | None = None,
    platform: str | None = None,
) -> dict[str, Any]:
    """Query allowlisted intranational British Isles cyber-incident lessons and controls."""
    rows = list(british_isles_cyber_lessons(use_local_scrapes=True))
    if subnation:
        sub = subnation.strip().lower()
        rows = [r for r in rows if r.get("subnation") == sub]
    if platform:
        plat = platform.strip().lower()
        rows = [r for r in rows if plat in r.get("affected_platforms", [])]
    return {
        "count": len(rows),
        "lessons": rows,
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    }


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Audit Spreadsheet for Hidden PII (PSNI-2023 Prevention)",
    reason="Pre-release inspection for hidden/veryHidden worksheets and personnel roster fields.",
)
def scrub_release_spreadsheet(
    payload_b64: str,
    filename: str,
) -> dict[str, Any]:
    """Inspect a base64-encoded `.xlsx` or `.csv` release artefact for hidden PII."""
    return audit_spreadsheet_or_csv_for_hidden_pii(base64.b64decode(payload_b64), filename)


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Analyze Nearby Device X.509 Certificate & RF Spoofing",
    reason=(
        "Evaluates nearby AP/router X.509 certificates, Wi-Fi Evil-Twin downgrades, BLE floods, "
        "and MAC/OUI spoofing locally on Apple police devices (zero cloud egress)."
    ),
)
def analyze_nearby_device_certs_and_rf(
    cert_pem_or_der_b64: str | None = None,
    expected_hostname: str | None = None,
    trusted_issuer_cns: list[str] | None = None,
    observed_wifi_aps: list[dict[str, Any]] | None = None,
    protected_ssids: dict[str, dict[str, Any]] | None = None,
    ble_advertisements: list[dict[str, Any]] | None = None,
    platform: str = "ios",
) -> dict[str, Any]:
    """Run offline X.509 cert, Wi-Fi Evil-Twin, and BLE/MAC spoofing analysis."""
    cert_res = None
    if cert_pem_or_der_b64:
        cert_res = analyze_peer_x509_certificate(
            base64.b64decode(cert_pem_or_der_b64),
            expected_hostname=expected_hostname,
            trusted_issuer_cns=trusted_issuer_cns or (),
        )
    wifi_res = (
        detect_wifi_spoofing(observed_wifi_aps, protected_ssids=protected_ssids or {})
        if observed_wifi_aps
        else None
    )
    ble_res = detect_ble_and_mac_anomalies(ble_advertisements) if ble_advertisements else None
    edge = build_apple_gemma4_edge_manifest(
        org_id="psni",
        platform="ipados" if platform == "ipados" else "ios",
    )
    return {
        "certificate_analysis": cert_res,
        "wifi_spoofing_analysis": wifi_res,
        "ble_mac_analysis": ble_res,
        "recommended_edge_model": edge["primaryModel"],
        "allow_cloud_egress": False,
        "analyst_review_required": True,
    }


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Verify Multimodal Media Authenticity (Offline Triage)",
    reason=(
        "Checks C2PA JUMBF declarations, image 2D-FFT/ELA, or WAV STFT vocoder artifacts "
        "strictly locally as triage indicators (not standalone courtroom proof)."
    ),
)
def verify_multimodal_media_authenticity(
    media_b64: str,
    modality: str = "image",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Offline AI-generated image or WAV audio verification triage."""
    raw = base64.b64decode(media_b64)
    mod = modality.strip().lower()
    if mod == "image":
        return verify_image_authenticity(raw, exif_meta=metadata)
    if mod == "audio":
        return verify_audio_authenticity(raw, metadata=metadata)
    raise ValueError(f"Unsupported modality={modality!r}; expected 'image' or 'audio'")


def _wrap_internal(fn: Any) -> Any:
    try:
        return wrap_adk_hitl_tool(fn, clearance_scope=ClearanceScope.INTERNAL)
    except Exception:  # pragma: no cover
        return fn


def _wrap_public(fn: Any) -> Any:
    try:
        from google.adk.tools import FunctionTool

        return FunctionTool(func=fn)
    except Exception:  # pragma: no cover
        return fn


query_british_isles_cyber_lessons_tool = _wrap_public(query_british_isles_cyber_lessons)
scrub_release_spreadsheet_tool = _wrap_internal(scrub_release_spreadsheet)
analyze_nearby_device_certs_and_rf_tool = _wrap_internal(analyze_nearby_device_certs_and_rf)
verify_multimodal_media_authenticity_tool = _wrap_internal(verify_multimodal_media_authenticity)

__all__ = [
    "analyze_nearby_device_certs_and_rf",
    "analyze_nearby_device_certs_and_rf_tool",
    "query_british_isles_cyber_lessons",
    "query_british_isles_cyber_lessons_tool",
    "scrub_release_spreadsheet",
    "scrub_release_spreadsheet_tool",
    "verify_multimodal_media_authenticity",
    "verify_multimodal_media_authenticity_tool",
]
