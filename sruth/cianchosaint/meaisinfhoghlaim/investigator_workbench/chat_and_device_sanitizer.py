# CIANCHOSAINT — Suspect chat-export XSS/CVE sanitizer & counterfeit/implanted
# device triage helper (pure Python, 100% offline).
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Offline forensic sanitization for HTML chat exports and counterfeit device triage."""

from __future__ import annotations

import hashlib
import html
import re
from typing import Any

_SCRIPT_TAG_RE = re.compile(r"<\s*(script|iframe|object|embed|svg)\b[^>]*>.*?<\s*/\s*\1\s*>", re.I | re.S)
_SELF_CLOSING_DANGEROUS_RE = re.compile(r"<\s*(iframe|object|embed|link|meta)\b[^>]*>", re.I)
_EVENT_HANDLER_RE = re.compile(r"\bon[a-z]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", re.I)
_JAVASCRIPT_URI_RE = re.compile(r"(?:javascript|vbscript|data:text/html)\s*:", re.I)
_TELEGRAM_SESSION_URI_RE = re.compile(
    r"(?:tg://(?:login|proxy|settings|resolve\?domain=)|cve-2026-107181|session_takeover)",
    re.I,
)
_EXTERNAL_URL_RE = re.compile(r"https?://[^\s\"'<>)]+", re.I)


def sanitize_suspect_chat_export(
    raw_content: str | bytes,
    *,
    filename: str = "messages.html",
) -> dict[str, Any]:
    """Defang raw Telegram/Discord/WhatsApp HTML or text exports before analyst viewing.

    Strips `<script>`, `<iframe>`, `<object>`, `<embed>`, inline `on*=` event handlers,
    and `javascript:` URIs, while flagging suspicious `tg://` / `CVE-2026-107181` session
    or proxy takeover links. Preserves SHA-256 hash of the unmodified original exhibit.
    """
    raw_bytes = raw_content.encode("utf-8", errors="replace") if isinstance(raw_content, str) else raw_content
    original_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    text = raw_bytes.decode("utf-8", errors="replace")

    findings: list[str] = []
    if _SCRIPT_TAG_RE.search(text):
        findings.append("stripped_active_html_tag_block")
    if _SELF_CLOSING_DANGEROUS_RE.search(text):
        findings.append("stripped_embedded_or_meta_tag")
    if _EVENT_HANDLER_RE.search(text):
        findings.append("stripped_inline_event_handler")
    if _JAVASCRIPT_URI_RE.search(text):
        findings.append("defanged_script_uri")

    suspicious_uris = sorted(set(_TELEGRAM_SESSION_URI_RE.findall(text)))
    if suspicious_uris:
        findings.append("flagged_suspicious_telegram_or_session_uri_cve_2026_107181")

    sanitized = _SCRIPT_TAG_RE.sub("[STRIPPED_ACTIVE_TAG]", text)
    sanitized = _SELF_CLOSING_DANGEROUS_RE.sub("[STRIPPED_TAG]", sanitized)
    sanitized = _EVENT_HANDLER_RE.sub('data-stripped-handler="1"', sanitized)
    sanitized = _JAVASCRIPT_URI_RE.sub("defanged-uri:", sanitized)

    external_urls = sorted(set(_EXTERNAL_URL_RE.findall(sanitized)))[:25]
    sanitized_safe_preview = html.escape(sanitized[:2000], quote=True)

    risk_level = "HIGH" if suspicious_uris or "stripped_active_html_tag_block" in findings else (
        "MEDIUM" if findings else "LOW"
    )

    return {
        "filename": filename,
        "original_sha256": original_sha256,
        "sanitized_sha256": hashlib.sha256(sanitized.encode("utf-8")).hexdigest(),
        "risk_level": risk_level,
        "findings": findings,
        "suspicious_session_uris": suspicious_uris,
        "external_url_sample_count": len(external_urls),
        "external_urls_defanged": [u.replace("http://", "hxxp://").replace("https://", "hxxps://") for u in external_urls],
        "sanitized_text_preview": sanitized_safe_preview,
        "safe_for_direct_browser_open": False,
        "analyst_warning": "Always inspect suspect HTML chat exports inside an isolated offline viewer.",
    }


def triage_counterfeit_or_implanted_device(telemetry: dict[str, Any]) -> dict[str, Any]:
    """Offline custody/field hardware triage for Huaqiangbei clones & BADBOX 2.0 indicators.

    Compares observed SoC, haptic actuator, spatial-audio latency, Secure Enclave /
    signing posture, and system-partition integrity indicators.
    """
    indicators: list[dict[str, str]] = []
    claimed_brand = str(telemetry.get("claimed_brand", "")).strip().lower()
    soc_vendor = str(telemetry.get("soc_vendor", "")).strip().lower()
    secure_enclave_attested = bool(telemetry.get("secure_enclave_attested", False))
    haptic_actuator = str(telemetry.get("haptic_actuator", "")).strip().lower()
    spatial_audio_latency_ms = telemetry.get("spatial_audio_latency_ms")
    unexpected_play_store = bool(telemetry.get("unexpected_play_store_on_ios_skin", False))
    dummy_camera_lenses = int(telemetry.get("dummy_camera_lenses", 0))
    unsigned_system_partition = bool(telemetry.get("unsigned_system_partition", False))
    badbox_indicators = bool(telemetry.get("badbox_2_firmware_ioc", False))
    uv_qr_verified = telemetry.get("uv_packaging_qr_verified")

    if claimed_brand == "apple":
        if soc_vendor in {"mediatek", "airoha", "jl", "jerry", "bestear", "unisoc"}:
            indicators.append({"code": "CLONE_SOC_MISMATCH", "severity": "HIGH", "detail": f"Claimed Apple hardware reports {soc_vendor} silicon."})
        if not secure_enclave_attested:
            indicators.append({"code": "MISSING_SEP_ATTESTATION", "severity": "HIGH", "detail": "No FIPS 140-3 Secure Enclave hardware attestation present."})
        if haptic_actuator == "erm":
            indicators.append({"code": "ERM_HAPTIC_SUBSTITUTE", "severity": "MEDIUM", "detail": "ERM motor detected instead of closed-loop wideband LRA Taptic Engine."})
        if unexpected_play_store:
            indicators.append({"code": "ANDROID_SKIN_AS_IOS", "severity": "HIGH", "detail": "Google Play Store detected behind iOS-skinned interface."})
        if dummy_camera_lenses > 0:
            indicators.append({"code": "DUMMY_OPTICS", "severity": "HIGH", "detail": f"{dummy_camera_lenses} non-functional dummy camera lens(es) observed."})
        if spatial_audio_latency_ms is not None and float(spatial_audio_latency_ms) > 100.0:
            indicators.append({"code": "HIGH_AUDIO_LATENCY_CLONE", "severity": "MEDIUM", "detail": f"Spatial head-tracking latency {spatial_audio_latency_ms}ms exceeds genuine H2 (<20ms)."})
        if uv_qr_verified is False:
            indicators.append({"code": "FAILED_UV_QR", "severity": "MEDIUM", "detail": "Covert UV packaging QR verification failed."})

    if badbox_indicators or unsigned_system_partition:
        indicators.append({
            "code": "FIRMWARE_BACKDOOR_RISK",
            "severity": "CRITICAL" if badbox_indicators else "HIGH",
            "detail": "Factory-implanted firmware backdoor (BADBOX 2.0 class) or unsigned system partition detected.",
        })

    severities = {i["severity"] for i in indicators}
    if "CRITICAL" in severities or len([i for i in indicators if i["severity"] == "HIGH"]) >= 2:
        verdict = "LIKELY_COUNTERFEIT_OR_COMPROMISED"
    elif indicators:
        verdict = "SUSPICIOUS_FURTHER_XRAY_REQUIRED"
    else:
        verdict = "NO_OBVIOUS_CLONE_INDICATORS"

    return {
        "claimed_brand": claimed_brand or "unknown",
        "verdict": verdict,
        "indicator_count": len(indicators),
        "indicators": indicators,
        "recommended_action": (
            "Isolate device in Faraday bag; escalate to HMGCC PHOTON-TOPO X-ray / lab teardown."
            if verdict != "NO_OBVIOUS_CLONE_INDICATORS"
            else "Proceed with standard MDM / NCSC baseline verification."
        ),
        "offline_local_triage": True,
        "human_review_required": True,
    }


__all__ = [
    "sanitize_suspect_chat_export",
    "triage_counterfeit_or_implanted_device",
]
