# CIANCHOSAINT — Apple Police Field Devices: NCSC Supervised MDM & Gemma 4 Edge Manifest.
#
# Closes the iOS/iPadOS MDM gap noted in `docs/source-catalogue/16-uk-ncsc-device-security.md`
# while targeting real British Isles policing mobility fleets (iPhone 15/16/17 Pro,
# iPhone 16e, iPad Pro M-series) with zero-egress local Gemma 4 E2B/E4B manifests.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""NCSC-aligned Apple iOS/iPadOS police MDM evaluator, plist generator & Gemma 4 edge manifest."""

from __future__ import annotations

import plistlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from ..crypto_custody.canonical_cbor import compute_custody_sha256

AppleFieldPlatform = Literal["ios", "ipados", "macos"]

# Known sovereign / private-LAN host suffixes permitted for Managed App Config.
_LOCAL_OR_SOVEREIGN_SUFFIXES: tuple[str, ...] = (
    ".local",
    ".internal",
    ".police.uk",
    ".garda.ie",
    ".gov.uk",
    ".gov.ie",
    ".cianfhoghlaim.ie",
)


@dataclass(frozen=True)
class ApplePoliceMDMPolicy:
    """NCSC-aligned Supervised MDM security baseline for British Isles police Apple devices."""

    org_id: str = "psni"
    platform: AppleFieldPlatform = "ios"
    min_os_major: int = 18
    min_passcode_length: int = 8
    max_inactivity_seconds: int = 120
    require_supervised: bool = True
    require_usb_restricted_mode: bool = True
    require_data_protection_complete: bool = True
    require_per_app_vpn: bool = True
    disable_unmanaged_airdrop: bool = True
    disable_icloud_backup: bool = True
    lockdown_mode_eligible: bool = True
    managed_app_allowed_hosts: tuple[str, ...] = ("localhost", "datasite.internal")
    profile_identifier: str = "uk.police.cianchosaint.ncsc.mdm.v1"
    profile_uuid: str = "A71E3B20-9F5C-4D2B-B4E1-202612280001"
    extra_notes: tuple[str, ...] = field(default_factory=tuple)


def _is_sovereign_host(host: str) -> bool:
    clean = host.strip().lower()
    if clean in {"localhost", "127.0.0.1", "::1"}:
        return True
    return any(clean.endswith(sfx) for sfx in _LOCAL_OR_SOVEREIGN_SUFFIXES)


def evaluate_apple_police_device_posture(
    device_report: Mapping[str, Any],
    *,
    policy: ApplePoliceMDMPolicy | None = None,
) -> dict[str, Any]:
    """Evaluate an iOS/iPadOS/macOS police device snapshot into schema-compatible `NCSCConfigStatus`."""
    pol = policy or ApplePoliceMDMPolicy(
        platform=str(device_report.get("platform", "ios")).strip().lower()  # type: ignore[arg-type]
    )
    platform = str(device_report.get("platform", pol.platform)).strip().lower()
    if platform not in {"ios", "ipados", "macos"}:
        platform = "ios"

    passed: list[str] = []
    failed: list[str] = []
    recommendations: list[str] = []

    def _check(name: str, ok: bool, rec: str) -> None:
        if ok:
            passed.append(name)
        else:
            failed.append(name)
            recommendations.append(rec)

    os_major = int(device_report.get("os_major", 0))
    _check(
        "os_version_currency",
        os_major >= pol.min_os_major,
        f"Upgrade {platform} device from major v{os_major} to >= v{pol.min_os_major}.",
    )
    _check(
        "mdm_supervised_mode",
        bool(device_report.get("supervised", False)) == pol.require_supervised,
        "Enroll handset via Apple Business Manager / Automated Device Enrollment (Supervised mode).",
    )
    _check(
        "passcode_length_compliant",
        int(device_report.get("passcode_length", 0)) >= pol.min_passcode_length,
        f"Enforce alphanumeric passcode >= {pol.min_passcode_length} characters.",
    )
    _check(
        "auto_lock_timeout_compliant",
        0 < int(device_report.get("max_inactivity_seconds", 9999)) <= pol.max_inactivity_seconds,
        f"Set maxInactivitySeconds <= {pol.max_inactivity_seconds}s.",
    )
    _check(
        "file_protection_complete",
        str(device_report.get("data_protection_class", "")) == "NSFileProtectionComplete",
        "Require NSFileProtectionComplete backed by Apple Secure Enclave hardware keys.",
    )
    _check(
        "usb_restricted_mode",
        bool(device_report.get("usb_restricted_mode", False)) or not pol.require_usb_restricted_mode,
        "Enable USB Restricted Mode (disable USB accessories while locked).",
    )
    _check(
        "per_app_vpn_enabled",
        bool(device_report.get("per_app_vpn_enabled", False)) or not pol.require_per_app_vpn,
        "Bind operational policing apps to Force Per-App VPN with mTLS client certificates.",
    )
    _check(
        "unmanaged_airdrop_and_icloud_blocked",
        (not bool(device_report.get("unmanaged_airdrop_allowed", True)))
        and (not bool(device_report.get("icloud_backup_allowed", True))),
        "Block unmanaged AirDrop and iCloud backups via MDM Restrictions payload.",
    )
    cloud_llm = bool(device_report.get("external_cloud_llm_enabled", False))
    _check(
        "zero_cloud_llm_egress",
        not cloud_llm,
        "Disable external cloud LLM endpoints; lock INTERNAL/RESTRICTED inference to on-device Gemma 4.",
    )
    configured_hosts = [str(h) for h in device_report.get("managed_app_hosts", ())]
    hosts_ok = all(_is_sovereign_host(h) for h in configured_hosts)
    _check(
        "sovereign_datasite_host_pinning",
        hosts_ok,
        "Pin Managed App Config endpoints strictly to sovereign British Isles or local/LAN hosts.",
    )

    status = "compliant" if not failed else "non_compliant"
    return {
        "platform": platform,
        "org_id": pol.org_id,
        "status": status,
        "checks_passed": passed,
        "checks_failed": failed,
        "recommendations": recommendations,
        "last_verified": datetime.now(UTC).isoformat(),
        "licence_posture": "BUSL-1.1 v2 (British-Isles-only)",
        "osint_ceiling_enforced": True,
        "analyst_review_required": True,
    }


def render_police_mobileconfig_plist(policy: ApplePoliceMDMPolicy | None = None) -> bytes:
    """Render a deterministic XML `.mobileconfig` configuration profile via stdlib `plistlib`."""
    pol = policy or ApplePoliceMDMPolicy()
    payload: dict[str, Any] = {
        "PayloadDisplayName": f"CIANCHOSAINT NCSC Police Baseline ({pol.org_id.upper()} / {pol.platform})",
        "PayloadIdentifier": pol.profile_identifier,
        "PayloadOrganization": f"British Isles Public-Sector Mobility ({pol.org_id.upper()})",
        "PayloadRemovalDisallowed": True,
        "PayloadType": "Configuration",
        "PayloadUUID": pol.profile_uuid,
        "PayloadVersion": 1,
        "PayloadContent": [
            {
                "PayloadType": "com.apple.mobiledevice.passwordpolicy",
                "PayloadIdentifier": f"{pol.profile_identifier}.passcode",
                "PayloadUUID": "A71E3B20-9F5C-4D2B-B4E1-202612280002",
                "PayloadVersion": 1,
                "forcePIN": True,
                "minLength": pol.min_passcode_length,
                "maxInactivity": max(1, pol.max_inactivity_seconds // 60),
                "requireAlphanumeric": True,
            },
            {
                "PayloadType": "com.apple.applicationaccess",
                "PayloadIdentifier": f"{pol.profile_identifier}.restrictions",
                "PayloadUUID": "A71E3B20-9F5C-4D2B-B4E1-202612280003",
                "PayloadVersion": 1,
                "allowCloudBackup": not pol.disable_icloud_backup,
                "allowAirDrop": not pol.disable_unmanaged_airdrop,
                "allowUSBRestrictedMode": pol.require_usb_restricted_mode,
                "allowDiagnosticSubmission": False,
                "forceEncryptedBackup": True,
            },
            {
                "PayloadType": "com.apple.app.managed.configuration",
                "PayloadIdentifier": f"{pol.profile_identifier}.managed_app",
                "PayloadUUID": "A71E3B20-9F5C-4D2B-B4E1-202612280004",
                "PayloadVersion": 1,
                "SovereignDatasiteAllowedHosts": list(pol.managed_app_allowed_hosts),
                "AllowCloudLLMEgress": False,
                "OnDevicePrimaryModel": "gemma-4-e2b" if pol.platform == "ios" else "gemma-4-e4b",
                "DataProtectionClass": "NSFileProtectionComplete",
                "LockdownModeEligible": pol.lockdown_mode_eligible,
            },
        ],
    }
    return plistlib.dumps(payload, fmt=plistlib.FMT_XML, sort_keys=True)


def build_apple_gemma4_edge_manifest(
    *,
    org_id: str,
    platform: AppleFieldPlatform = "ios",
) -> dict[str, Any]:
    """Build a GCHQ Bailo v2 Edge Model Manifest targeting Apple CoreML/MLX/ExecuTorch."""
    is_phone = platform == "ios"
    primary_model = "gemma-4-e2b" if is_phone else "gemma-4-e4b"
    runtime_stack = (
        ["ExecuTorch (.pte INT8/INT4 QAT)", "MLX 4-bit", "Apple Foundation Models fallback"]
        if is_phone
        else ["MLX 4-bit (M-series Neural Engine)", "Core ML", "ExecuTorch (.pte)"]
    )
    manifest: dict[str, Any] = {
        "schemaId": "hmgcc-bailo-model-card-v2",
        "kind": "appleEdgeFieldModel",
        "orgId": org_id.strip().lower(),
        "platform": platform,
        "primaryModel": primary_model,
        "secondaryModel": "gemma-4-e4b" if is_phone else "gemma-4-e2b",
        "swiftAbstraction": "AnyLanguageModel (local-only provider lock)",
        "runtimes": runtime_stack,
        "allowCloudEgress": False,
        "hardwareTrustAnchor": "Apple Secure Enclave (ECDSA P-256)",
        "useCases": [
            "offline_x509_and_wifi_evil_twin_triage",
            "offline_ble_mac_oui_spoofing_explanation",
            "offline_synthetic_image_audio_triage_summary",
            "field_statutory_reference_lookup",
        ],
        "osintCeilingEnforced": True,
        "analystReviewRequired": True,
        "generatedAt": datetime.now(UTC).isoformat(),
    }
    manifest["manifestSha256"] = compute_custody_sha256(manifest)
    return manifest
