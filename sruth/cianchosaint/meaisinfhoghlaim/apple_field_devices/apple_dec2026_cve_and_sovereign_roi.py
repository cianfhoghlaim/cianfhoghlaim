# CIANCHOSAINT — Apple Dec 2026 CVE Patch-Floor Auditor & Public-Sector Sovereign ROI Calculator.
#
# Operationalizes the December 2026 Apple emergency security releases (Dec 14 `27.3`
# & Dec 21 `27.3.1` + legacy `18.7.13` / `17.7.12` / `26.7.5` / `15.8.5` / `14.8.10`
# backports for CVE-2026-114015, CVE-2026-145459, and CVE-2026-145443) alongside the
# GBP/EUR sovereign TCO & ROI model documented in `docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Apple Dec 2026 CVE exposure auditor and GBP/EUR sovereign ROI calculator."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Literal

from ..crypto_custody.canonical_cbor import compute_custody_sha256

CurrencyCode = Literal["GBP", "EUR"]
HardwareTier = Literal["m4_max_128gb_refurb", "m4_max_128gb_retail", "m4_air_16gb"]
SubscriptionTier = Literal["ai_plus", "ai_pro", "ai_ultra_5x", "ai_ultra_20x"]

# Minimum patched versions per OS family & major branch (Dec 21, 2026 emergency sweep).
PATCHED_FLOORS_BY_BRANCH: dict[str, dict[int, tuple[int, int, int]]] = {
    "ios": {
        27: (27, 3, 1),
        26: (26, 7, 5),
        18: (18, 7, 13),
    },
    "ipados": {
        27: (27, 3, 1),
        26: (26, 7, 5),
        18: (18, 7, 13),
        17: (17, 7, 12),
    },
    "macos": {
        27: (27, 3, 1),
        26: (26, 7, 5),
        15: (15, 8, 5),
        14: (14, 8, 10),
    },
}


def _parse_version(raw: str) -> tuple[int, int, int]:
    parts = [p.strip() for p in str(raw or "0.0.0").split(".")]
    nums: list[int] = []
    for p in parts[:3]:
        digits = "".join(ch for ch in p if ch.isdigit())
        nums.append(int(digits) if digits else 0)
    while len(nums) < 3:
        nums.append(0)
    return (nums[0], nums[1], nums[2])


def audit_apple_dec2026_cve_exposure(device_state: Mapping[str, Any]) -> dict[str, Any]:
    """Audit an Apple police/household device against Dec 14 & Dec 21, 2026 CVE patch floors."""
    platform = str(device_state.get("platform", "ios")).strip().lower()
    if platform not in PATCHED_FLOORS_BY_BRANCH:
        raise ValueError(
            f"Unsupported platform {platform!r}; expected one of {sorted(PATCHED_FLOORS_BY_BRANCH)}"
        )
    os_ver_str = str(device_state.get("os_version", "0.0.0")).strip()
    os_ver = _parse_version(os_ver_str)
    major = os_ver[0]
    airdrop_mode = str(device_state.get("airdrop_mode", "contacts_only")).strip().lower()
    sibling_unpatched_within_30d = bool(device_state.get("sibling_unpatched_within_30d", False))
    icloud_backup_allowed = bool(device_state.get("icloud_backup_allowed", False))
    safari_ver = _parse_version(str(device_state.get("safari_version", os_ver_str)))

    branch_floors = PATCHED_FLOORS_BY_BRANCH[platform]
    min_floor = branch_floors.get(major)
    os_patched = (min_floor is not None) and (os_ver >= min_floor)

    exposed_cves: list[dict[str, str]] = []
    recommendations: list[str] = []

    if not os_patched:
        floor_label = ".".join(str(x) for x in min_floor) if min_floor else "27.3.1 (upgrade branch)"
        exposed_cves.append(
            {
                "cve_id": "CVE-2026-114015",
                "cvss": "8.1",
                "vector": "BoringSSL TLS validation flaw / 0-click proximity AirDrop PDF takeover",
                "required_floor": floor_label,
            }
        )
        exposed_cves.append(
            {
                "cve_id": "CVE-2026-145459",
                "cvss": "7.0",
                "vector": "MobileBackup SQLite actively exploited zero-day (CISA KEV BOD 26-04)",
                "required_floor": floor_label,
            }
        )
        exposed_cves.append(
            {
                "cve_id": "CVE-2026-145443",
                "cvss": "6.5",
                "vector": "WebKit iCloud Private Relay IP-leak regression",
                "required_floor": floor_label,
            }
        )
        if airdrop_mode != "receiving_off":
            recommendations.append(
                "Immediately set AirDrop to 'receiving_off' until OS is patched to mitigate CVE-2026-114015."
            )
        if icloud_backup_allowed:
            recommendations.append(
                "Disable unmanaged backups via MDM Restrictions to reduce CVE-2026-145459 exposure."
            )
        recommendations.append(
            f"Patch {platform} {os_ver_str} to >= {floor_label} (Dec 21, 2026 emergency release)."
        )

    if sibling_unpatched_within_30d:
        exposed_cves.append(
            {
                "cve_id": "CVE-2026-114015-PEER-TOKEN",
                "cvss": "8.1",
                "vector": "30-day cached AirDrop TLS validation token from unpatched sibling Apple Account device",
                "required_floor": "rotate_peer_tokens_after_patching_all_devices",
            }
        )
        recommendations.append(
            "An unpatched sibling device shared the Apple Account within 30 days: patch all sibling "
            "devices and rotate AirDrop/account trust tokens."
        )

    if platform == "macos" and major in {15, 26} and safari_ver < (27, 3, 1):
        exposed_cves.append(
            {
                "cve_id": "CVE-2026-145443-SAFARI",
                "cvss": "6.5",
                "vector": "Standalone Safari on macOS 15/26 requires >= 27.3.1",
                "required_floor": "27.3.1",
            }
        )
        recommendations.append("Update standalone Safari to >= 27.3.1 on macOS Sequoia/Tahoe.")

    status = "patched" if not exposed_cves else "exposed"
    return {
        "platform": platform,
        "os_version": os_ver_str,
        "os_major": major,
        "required_floor": ".".join(str(x) for x in min_floor) if min_floor else "27.3.1",
        "os_patched": os_patched,
        "status": status,
        "exposed_cves": exposed_cves,
        "recommendations": recommendations,
        "audit_sha256": compute_custody_sha256(
            {"platform": platform, "os_version": os_ver_str, "status": status}
        ),
        "analyst_review_required": True,
    }


_SUBSCRIPTION_PRICING: dict[SubscriptionTier, dict[str, float]] = {
    "ai_plus": {"GBP": 4.49, "EUR": 4.99, "credit_gbp": 0.0, "credit_eur": 0.0},
    "ai_pro": {"GBP": 18.99, "EUR": 21.99, "credit_gbp": 7.81, "credit_eur": 9.34},
    "ai_ultra_5x": {"GBP": 79.99, "EUR": 99.99, "credit_gbp": 31.26, "credit_eur": 37.37},
    "ai_ultra_20x": {"GBP": 189.99, "EUR": 219.99, "credit_gbp": 78.15, "credit_eur": 93.42},
}

_HARDWARE_NET_60MO: dict[HardwareTier, dict[str, float]] = {
    "m4_max_128gb_refurb": {"GBP": 45.56, "EUR": 54.99},
    "m4_max_128gb_retail": {"GBP": 61.24, "EUR": 72.49},
    "m4_air_16gb": {"GBP": 12.49, "EUR": 14.99},
}


def compute_public_sector_sovereign_roi(
    *,
    currency: CurrencyCode = "GBP",
    subscription_tier: SubscriptionTier = "ai_ultra_5x",
    hardware_tier: HardwareTier = "m4_max_128gb_refurb",
    hours_saved_per_week: float = 10.0,
    hourly_rate: float = 30.0,
    displaced_saas_monthly: float = 0.0,
) -> dict[str, Any]:
    """Compute net monthly sovereign foundry cost and ROI multiplier (GBP or EUR)."""
    sub = _SUBSCRIPTION_PRICING[subscription_tier]
    hw_net = _HARDWARE_NET_60MO[hardware_tier][currency]
    sub_gross = sub[currency]
    credit = sub["credit_gbp" if currency == "GBP" else "credit_eur"]
    sub_net = round(max(0.0, sub_gross - credit), 2)
    total_net_monthly = round(sub_net + hw_net, 2)

    monthly_hours_saved = float(hours_saved_per_week) * (52.0 / 12.0)
    monthly_value_created = round(monthly_hours_saved * float(hourly_rate) + float(displaced_saas_monthly), 2)
    roi_vs_sub_gross = round(monthly_value_created / sub_gross, 2) if sub_gross > 0 else 0.0
    roi_vs_total_net = round(monthly_value_created / total_net_monthly, 2) if total_net_monthly > 0 else 0.0

    return {
        "currency": currency,
        "subscription_tier": subscription_tier,
        "hardware_tier": hardware_tier,
        "subscription_gross_monthly": sub_gross,
        "cloud_api_credit_offset_monthly": credit,
        "subscription_net_monthly": sub_net,
        "hardware_net_60mo_monthly": hw_net,
        "total_net_foundry_monthly": total_net_monthly,
        "monthly_hours_saved": round(monthly_hours_saved, 1),
        "monthly_value_created": monthly_value_created,
        "roi_vs_subscription_gross_x": roi_vs_sub_gross,
        "roi_vs_total_net_foundry_x": roi_vs_total_net,
        "downstream_clone_runtime_cost": 0.0,
    }
