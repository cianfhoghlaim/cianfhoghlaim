"""Tests for Apple Dec 2026 CVE patch-floor auditor & GBP/EUR sovereign ROI calculator."""

from __future__ import annotations

import pytest

from sruth.cianchosaint.meaisinfhoghlaim.apple_field_devices import (
    audit_apple_dec2026_cve_exposure,
    compute_public_sector_sovereign_roi,
)


def test_apple_dec2026_cve_audit_patched_and_backports() -> None:
    assert audit_apple_dec2026_cve_exposure({"platform": "ios", "os_version": "27.3.1"})["status"] == "patched"
    assert audit_apple_dec2026_cve_exposure({"platform": "ios", "os_version": "18.7.13"})["status"] == "patched"
    assert audit_apple_dec2026_cve_exposure({"platform": "ipados", "os_version": "17.7.12"})["status"] == "patched"
    assert (
        audit_apple_dec2026_cve_exposure(
            {"platform": "macos", "os_version": "15.8.5", "safari_version": "27.3.1"}
        )["status"]
        == "patched"
    )


def test_apple_dec2026_cve_audit_flags_unpatched_and_peer_token() -> None:
    unpatched = audit_apple_dec2026_cve_exposure(
        {
            "platform": "ios",
            "os_version": "27.3.0",
            "airdrop_mode": "contacts_only",
            "icloud_backup_allowed": True,
            "sibling_unpatched_within_30d": True,
        }
    )
    assert unpatched["status"] == "exposed"
    cve_ids = {c["cve_id"] for c in unpatched["exposed_cves"]}
    assert {"CVE-2026-114015", "CVE-2026-145459", "CVE-2026-145443", "CVE-2026-114015-PEER-TOKEN"} <= cve_ids

    safari_old = audit_apple_dec2026_cve_exposure(
        {"platform": "macos", "os_version": "15.8.5", "safari_version": "26.1.0"}
    )
    assert safari_old["status"] == "exposed"
    assert safari_old["exposed_cves"][0]["cve_id"] == "CVE-2026-145443-SAFARI"


def test_sovereign_roi_matches_gbp_and_eur_doc_benchmarks() -> None:
    ni_c2k = compute_public_sector_sovereign_roi(
        currency="GBP",
        subscription_tier="ai_pro",
        hardware_tier="m4_air_16gb",
        hours_saved_per_week=10.0,
        hourly_rate=30.0,
    )
    assert ni_c2k["subscription_net_monthly"] == pytest.approx(11.18, abs=0.01)
    assert ni_c2k["roi_vs_subscription_gross_x"] == pytest.approx(68.46, abs=0.2)

    ie_ultra = compute_public_sector_sovereign_roi(
        currency="EUR",
        subscription_tier="ai_ultra_5x",
        hardware_tier="m4_max_128gb_refurb",
        hours_saved_per_week=4.0,
        hourly_rate=38.0,
    )
    assert ie_ultra["subscription_net_monthly"] == pytest.approx(62.62, abs=0.01)
    assert ie_ultra["total_net_foundry_monthly"] == pytest.approx(117.61, abs=0.01)
    assert ie_ultra["downstream_clone_runtime_cost"] == 0.0
