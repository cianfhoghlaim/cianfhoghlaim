"""Tests for Apple police MDM, Gemma 4 edge manifests & nearby X.509/BLE/Wi-Fi spoofing detection."""

from __future__ import annotations

import datetime
import plistlib

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509.oid import NameOID

from sruth.cianchosaint.meaisinfhoghlaim.apple_field_devices import (
    ApplePoliceMDMPolicy,
    analyze_peer_x509_certificate,
    build_apple_gemma4_edge_manifest,
    detect_ble_and_mac_anomalies,
    detect_wifi_spoofing,
    evaluate_apple_police_device_posture,
    parse_mac_info,
    render_police_mobileconfig_plist,
)


def _make_cert(
    *,
    cn: str,
    issuer_cn: str | None = None,
    weak_rsa: bool = False,
    expired: bool = False,
    san_dns: str | None = None,
) -> bytes:
    key = rsa.generate_private_key(public_exponent=65537, key_size=1024 if weak_rsa else 2048)
    if not weak_rsa and issuer_cn is not None:
        key = ec.generate_private_key(ec.SECP256R1())
    subj = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    iss = subj if issuer_cn is None else x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, issuer_cn)])
    now = datetime.datetime.now(datetime.UTC)
    nb = now - datetime.timedelta(days=400 if expired else 1)
    na = now - datetime.timedelta(days=10) if expired else now + datetime.timedelta(days=180)
    builder = (
        x509.CertificateBuilder()
        .subject_name(subj)
        .issuer_name(iss)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(nb)
        .not_valid_after(na)
    )
    if san_dns:
        builder = builder.add_extension(
            x509.SubjectAlternativeName([x509.DNSName(san_dns)]),
            critical=False,
        )
    cert = builder.sign(key, hashes.SHA256())
    return cert.public_bytes(serialization.Encoding.PEM)


def test_apple_mdm_posture_plist_and_gemma4_edge_manifest() -> None:
    pol = ApplePoliceMDMPolicy(org_id="psni", platform="ios")
    xml = render_police_mobileconfig_plist(pol)
    parsed = plistlib.loads(xml)
    assert parsed["PayloadType"] == "Configuration"
    assert len(parsed["PayloadContent"]) == 3

    good = evaluate_apple_police_device_posture(
        {
            "platform": "ios",
            "os_major": 18,
            "supervised": True,
            "passcode_length": 10,
            "max_inactivity_seconds": 120,
            "data_protection_class": "NSFileProtectionComplete",
            "usb_restricted_mode": True,
            "per_app_vpn_enabled": True,
            "unmanaged_airdrop_allowed": False,
            "icloud_backup_allowed": False,
            "external_cloud_llm_enabled": False,
            "managed_app_hosts": ["datasite.psni.police.uk"],
        },
        policy=pol,
    )
    assert good["status"] == "compliant"

    bad = evaluate_apple_police_device_posture(
        {
            "platform": "ios",
            "os_major": 16,
            "supervised": False,
            "passcode_length": 4,
            "external_cloud_llm_enabled": True,
            "managed_app_hosts": ["evil.example.com"],
        },
        policy=pol,
    )
    assert bad["status"] == "non_compliant"
    assert "zero_cloud_llm_egress" in bad["checks_failed"]
    assert "sovereign_datasite_host_pinning" in bad["checks_failed"]

    edge_phone = build_apple_gemma4_edge_manifest(org_id="psni", platform="ios")
    assert edge_phone["primaryModel"] == "gemma-4-e2b"
    assert edge_phone["allowCloudEgress"] is False
    edge_ipad = build_apple_gemma4_edge_manifest(org_id="ga", platform="ipados")
    assert edge_ipad["primaryModel"] == "gemma-4-e4b"


def test_x509_certificate_analysis_flags_evil_twin_and_weak_keys() -> None:
    valid_pem = _make_cert(cn="ap.psni.police.uk", issuer_cn="UK Gov Force CA", san_dns="ap.psni.police.uk")
    ok_res = analyze_peer_x509_certificate(
        valid_pem,
        expected_hostname="ap.psni.police.uk",
        trusted_issuer_cns=["UK Gov Force CA"],
    )
    assert ok_res["risk_level"] == "LOW"
    assert ok_res["findings"] == []

    evil_pem = _make_cert(cn="fake.local", issuer_cn=None, weak_rsa=True, expired=True, san_dns="other.local")
    bad_res = analyze_peer_x509_certificate(
        evil_pem,
        expected_hostname="ap.psni.police.uk",
        trusted_issuer_cns=["UK Gov Force CA"],
    )
    codes = {f["code"] for f in bad_res["findings"]}
    assert bad_res["risk_level"] == "CRITICAL"
    assert {"SELF_SIGNED_CERT", "UNTRUSTED_ISSUER_CA", "CERT_EXPIRED", "WEAK_RSA_KEY", "HOSTNAME_SAN_MISMATCH"} <= codes


def test_wifi_evil_twin_and_ble_mac_spoofing_detection() -> None:
    mac_meta = parse_mac_info("02:11:22:33:44:55")
    assert mac_meta["is_locally_administered"] is True

    wifi = detect_wifi_spoofing(
        [
            {
                "ssid": "ForceOffload",
                "bssid": "24:0A:C4:AA:BB:CC",
                "security_mode": "OPEN",
                "cert_fingerprint_sha256": "deadbeef",
            }
        ],
        protected_ssids={
            "ForceOffload": {
                "expected_security": "WPA3-ENTERPRISE",
                "pinned_cert_sha256": ["a" * 64],
                "allowed_ouis": ["00:30:44"],
            }
        },
    )
    w_codes = {f["code"] for f in wifi["findings"]}
    assert wifi["spoofing_detected"] is True
    assert {"WIFI_SECURITY_DOWNGRADE", "WIFI_EVIL_TWIN_CERT_MISMATCH", "WIFI_BSSID_OUI_MISMATCH"} == w_codes

    ble_advs = [
        {"mac": "02:AA:BB:CC:DD:EE", "claimed_device_class": "axon_bwv", "rssi_dbm": -30, "tx_power_dbm": -60, "time_window": "w1"},
        {"mac": "24:0A:C4:11:22:33", "claimed_device_class": "cradlepoint_esn", "time_window": "w1"},
    ]
    ble_res = detect_ble_and_mac_anomalies(ble_advs, spam_burst_threshold=2)
    b_codes = {f["code"] for f in ble_res["findings"]}
    assert ble_res["anomaly_detected"] is True
    assert {"MAC_OUI_SPOOFING", "PROTOTYPE_OUI_IMPERSONATION", "BLE_TX_RSSI_IMPLAUSIBLE", "BLE_ADVERTISEMENT_FLOOD"} <= b_codes
