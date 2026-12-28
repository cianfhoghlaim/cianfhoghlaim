# CIANCHOSAINT — Nearby Device X.509 Certificate, Wi-Fi Evil-Twin, BLE & MAC/OUI Spoofing Analyzer.
#
# Tailored to real British Isles policing mobility fleets:
#   - Apple iPhone 15/16/17 Pro / iPhone 16e / iPad Pro (Supervised MDM + Secure Enclave)
#   - Samsung Galaxy Knox peers (An Garda Síochána Mobility App / Police Scotland)
#   - Axon Body 3/4 & Motorola VB400 Body-Worn Video (BWV)
#   - Motorola TETRA (Airwave / NDRS) & Cradlepoint/Peplink ESN vehicle routers
#   - Encountered rogue / counterfeit / stalking rigs (Flipper/ESP32 BLE spam, Wi-Fi Pineapples)
#
# Accepts native iOS CoreBluetooth/NetworkExtension JSON snapshots and paired vehicle
# router telemetry streams. Strictly local/offline (zero cloud egress).
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Offline X.509 certificate, Wi-Fi Evil-Twin, Bluetooth/BLE, and MAC/OUI spoofing analyzer."""

from __future__ import annotations

import hashlib
import ipaddress
import re
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa

from ..crypto_custody.canonical_cbor import compute_custody_sha256

_MAC_RE = re.compile(r"^[0-9a-fA-F]{2}([:\-][0-9a-fA-F]{2}){5}$")

# Curated IEEE OUI prefixes for typical British Isles policing & threat-reference hardware.
# (Informational reference list — always verify against current IEEE MA-L registry.)
KNOWN_FLEET_OUIS: dict[str, str] = {
    "00:25:DF": "Axon Enterprise (Body-Worn Video / Fleet)",
    "00:0E:57": "Motorola Solutions (TETRA / VB400)",
    "00:30:44": "Cradlepoint (ESN / Vehicle 4G/5G Router)",
    "00:1A:DD": "Peplink (Vehicle Multi-SIM Router)",
    "F0:9F:C2": "Ubiquiti / Enterprise AP",
}

SUSPICIOUS_PROTOTYPE_OUIS: dict[str, str] = {
    "24:0A:C4": "Espressif ESP32 (common DIY BLE/Wi-Fi spoofing rig)",
    "30:AE:A4": "Espressif ESP32 (common DIY BLE/Wi-Fi spoofing rig)",
    "A4:CF:12": "Espressif ESP32 (common DIY BLE/Wi-Fi spoofing rig)",
    "80:E1:26": "Flipper Devices Inc. (RF/BLE testing hardware)",
}


def parse_mac_info(mac: str) -> dict[str, Any]:
    """Parse an IEEE 802 MAC address into OUI, U/L (locally administered), and I/G bits."""
    clean = str(mac or "").strip().upper().replace("-", ":")
    if not _MAC_RE.match(clean):
        raise ValueError(f"Invalid MAC address format: {mac!r}")
    first_octet = int(clean[:2], 16)
    is_multicast = bool(first_octet & 0x01)
    is_locally_administered = bool(first_octet & 0x02)
    oui = clean[:8]
    return {
        "mac": clean,
        "oui": oui,
        "is_locally_administered": is_locally_administered,
        "is_multicast": is_multicast,
        "known_fleet_vendor": KNOWN_FLEET_OUIS.get(oui),
        "suspicious_prototype_vendor": SUSPICIOUS_PROTOTYPE_OUIS.get(oui),
    }


def analyze_peer_x509_certificate(
    cert_bytes: bytes,
    *,
    expected_hostname: str | None = None,
    trusted_issuer_cns: Sequence[str] = (),
    now_dt: datetime | None = None,
) -> dict[str, Any]:
    """Inspect a nearby AP / vehicle router / BWV offload / TLS peer X.509 certificate."""
    raw = bytes(cert_bytes)
    try:
        if raw.lstrip().startswith(b"-----BEGIN CERTIFICATE-----"):
            cert = x509.load_pem_x509_certificate(raw)
        else:
            cert = x509.load_der_x509_certificate(raw)
    except Exception as exc:
        raise ValueError(f"Unable to parse X.509 certificate: {exc}") from exc

    current = datetime.now(UTC) if now_dt is None else now_dt
    findings: list[dict[str, str]] = []

    def _add(code: str, severity: str, detail: str) -> None:
        findings.append({"code": code, "severity": severity, "detail": detail})

    fp_sha256 = cert.fingerprint(hashes.SHA256()).hex()
    subject_cn = _extract_cn(cert.subject)
    issuer_cn = _extract_cn(cert.issuer)
    is_self_signed = cert.subject == cert.issuer

    if is_self_signed:
        _add("SELF_SIGNED_CERT", "CRITICAL", f"Certificate {subject_cn!r} is self-signed (possible Evil-Twin/MITM).")

    if trusted_issuer_cns and issuer_cn not in set(trusted_issuer_cns):
        _add(
            "UNTRUSTED_ISSUER_CA",
            "CRITICAL",
            f"Issuer CN {issuer_cn!r} is not in pinned trusted CA list {list(trusted_issuer_cns)}.",
        )

    not_before = cert.not_valid_before_utc
    not_after = cert.not_valid_after_utc
    if current < not_before:
        _add("CERT_NOT_YET_VALID", "HIGH", f"Certificate not valid until {not_before.isoformat()}.")
    if current > not_after:
        _add("CERT_EXPIRED", "HIGH", f"Certificate expired at {not_after.isoformat()}.")

    sig_hash = cert.signature_hash_algorithm
    sig_hash_name = sig_hash.name.lower() if sig_hash is not None else "unknown"
    if sig_hash_name in {"md5", "sha1"}:
        _add("WEAK_SIGNATURE_HASH", "CRITICAL", f"Weak signature hash algorithm: {sig_hash_name.upper()}.")

    pub_key = cert.public_key()
    key_desc = type(pub_key).__name__
    if isinstance(pub_key, rsa.RSAPublicKey):
        key_desc = f"RSA-{pub_key.key_size}"
        if pub_key.key_size < 2048:
            _add("WEAK_RSA_KEY", "CRITICAL", f"RSA key size {pub_key.key_size} < 2048 bits.")
    elif isinstance(pub_key, ec.EllipticCurvePublicKey):
        key_desc = f"EC-{pub_key.curve.name}"
        if pub_key.curve.name.lower() not in {"secp256r1", "secp384r1", "secp521r1"}:
            _add("NON_STANDARD_EC_CURVE", "MEDIUM", f"Unexpected EC curve {pub_key.curve.name!r}.")
    elif isinstance(pub_key, ed25519.Ed25519PublicKey):
        key_desc = "Ed25519"

    if expected_hostname:
        target = expected_hostname.strip().lower()
        sans: list[str] = []
        try:
            san_ext = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            sans.extend(d.lower() for d in san_ext.get_values_for_type(x509.DNSName))
            sans.extend(str(ip).lower() for ip in san_ext.get_values_for_type(x509.IPAddress))
        except x509.ExtensionNotFound:
            pass
        if not sans and subject_cn:
            sans.append(subject_cn.lower())
        if not _hostname_matches_sans(target, sans):
            _add(
                "HOSTNAME_SAN_MISMATCH",
                "HIGH",
                f"Expected hostname {target!r} does not match certificate SANs/CN {sans}.",
            )

    risk_level = (
        "CRITICAL"
        if any(f["severity"] == "CRITICAL" for f in findings)
        else "HIGH"
        if any(f["severity"] == "HIGH" for f in findings)
        else "MEDIUM"
        if any(f["severity"] == "MEDIUM" for f in findings)
        else "LOW"
    )
    return {
        "fingerprint_sha256": fp_sha256,
        "subject_cn": subject_cn,
        "issuer_cn": issuer_cn,
        "key_algorithm": key_desc,
        "signature_hash": sig_hash_name,
        "is_self_signed": is_self_signed,
        "risk_level": risk_level,
        "findings": findings,
        "pqc_migration_note": "Classical cert — hybrid ML-DSA-65 readiness tracked in custody layer.",
        "analyst_review_required": True,
    }


def _extract_cn(name: x509.Name) -> str:
    attrs = name.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
    return str(attrs[0].value) if attrs else ""


def _hostname_matches_sans(target: str, sans: Sequence[str]) -> bool:
    try:
        target_ip = ipaddress.ip_address(target)
        for s in sans:
            try:
                if ipaddress.ip_address(s) == target_ip:
                    return True
            except ValueError:
                continue
        return False
    except ValueError:
        pass
    for s in sans:
        if s == target:
            return True
        if s.startswith("*.") and target.endswith(s[1:]):
            return True
    return False


def detect_wifi_spoofing(
    observed_aps: Sequence[Mapping[str, Any]],
    *,
    protected_ssids: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Detect Wi-Fi Evil-Twin APs, security downgrades, and cert/OUI mismatches on protected SSIDs."""
    findings: list[dict[str, Any]] = []
    for ap in observed_aps:
        ssid = str(ap.get("ssid", "")).strip()
        if ssid not in protected_ssids:
            continue
        baseline = protected_ssids[ssid]
        bssid = str(ap.get("bssid", "")).strip().upper()
        sec_mode = str(ap.get("security_mode", "")).strip().upper()
        expected_sec = str(baseline.get("expected_security", "WPA3-ENTERPRISE")).strip().upper()
        cert_fp = str(ap.get("cert_fingerprint_sha256", "")).strip().lower()
        allowed_fps = {str(x).strip().lower() for x in baseline.get("pinned_cert_sha256", ())}
        allowed_ouis = {str(x).strip().upper() for x in baseline.get("allowed_ouis", ())}

        mac_meta = parse_mac_info(bssid) if _MAC_RE.match(bssid) else None
        if sec_mode != expected_sec and sec_mode in {"OPEN", "WEP", "WPA2-PSK", "PSK"}:
            findings.append(
                {
                    "code": "WIFI_SECURITY_DOWNGRADE",
                    "severity": "CRITICAL",
                    "ssid": ssid,
                    "bssid": bssid,
                    "detail": f"Protected SSID {ssid!r} downgraded from {expected_sec} to {sec_mode}.",
                }
            )
        if allowed_fps and cert_fp and cert_fp not in allowed_fps:
            findings.append(
                {
                    "code": "WIFI_EVIL_TWIN_CERT_MISMATCH",
                    "severity": "CRITICAL",
                    "ssid": ssid,
                    "bssid": bssid,
                    "detail": f"AP {bssid} on {ssid!r} presented unpinned X.509 certificate fingerprint.",
                }
            )
        if allowed_ouis and mac_meta and mac_meta["oui"] not in allowed_ouis:
            findings.append(
                {
                    "code": "WIFI_BSSID_OUI_MISMATCH",
                    "severity": "HIGH",
                    "ssid": ssid,
                    "bssid": bssid,
                    "detail": f"AP {bssid} OUI {mac_meta['oui']} is not in approved fleet OUIs for {ssid!r}.",
                }
            )

    return {
        "observed_ap_count": len(observed_aps),
        "finding_count": len(findings),
        "spoofing_detected": bool(findings),
        "findings": findings,
        "analyst_review_required": True,
    }


def detect_ble_and_mac_anomalies(
    advertisements: Sequence[Mapping[str, Any]],
    *,
    spam_burst_threshold: int = 8,
) -> dict[str, Any]:
    """Analyze CoreBluetooth/vehicle-router BLE & MAC advertisements for spoofing or floods."""
    findings: list[dict[str, Any]] = []
    seen_uuids_by_window: dict[str, int] = {}

    for adv in advertisements:
        mac = str(adv.get("mac", "")).strip()
        claimed_class = str(adv.get("claimed_device_class", "unknown")).strip().lower()
        mfg_id = str(adv.get("manufacturer_id", "")).strip().upper()
        rssi = adv.get("rssi_dbm")
        tx_power = adv.get("tx_power_dbm")
        window_key = str(adv.get("time_window", "default"))
        seen_uuids_by_window[window_key] = seen_uuids_by_window.get(window_key, 0) + 1

        mac_info = parse_mac_info(mac) if mac and _MAC_RE.match(mac.replace("-", ":")) else None

        # Fixed fleet equipment MUST NOT advertise from a locally-administered MAC or prototype OUI.
        if claimed_class in {"axon_bwv", "tetra_radio", "cradlepoint_esn", "station_ap"}:
            if mac_info and mac_info["is_locally_administered"]:
                findings.append(
                    {
                        "code": "MAC_OUI_SPOOFING",
                        "severity": "HIGH",
                        "mac": mac_info["mac"],
                        "hmgcc_category_hint": "rf_miniature_ble_wifi_implant",
                        "detail": (
                            f"Locally-administered MAC ({mac_info['mac']}, U/L=1) claims fixed fleet "
                            f"hardware class {claimed_class!r}."
                        ),
                    }
                )
            elif mac_info and mac_info["suspicious_prototype_vendor"]:
                findings.append(
                    {
                        "code": "PROTOTYPE_OUI_IMPERSONATION",
                        "severity": "CRITICAL",
                        "mac": mac_info["mac"],
                        "hmgcc_category_hint": "rf_miniature_ble_wifi_implant",
                        "detail": (
                            f"Prototype OUI {mac_info['oui']} ({mac_info['suspicious_prototype_vendor']}) "
                            f"impersonating {claimed_class!r}."
                        ),
                    }
                )
        elif mac_info and mac_info["suspicious_prototype_vendor"]:
            findings.append(
                {
                    "code": "SUSPICIOUS_RF_RIG_DETECTED",
                    "severity": "MEDIUM",
                    "mac": mac_info["mac"],
                    "hmgcc_category_hint": "rf_miniature_ble_wifi_implant",
                    "detail": f"Detected {mac_info['suspicious_prototype_vendor']} ({mac_info['mac']}).",
                }
            )

        # Physical RSSI vs TX-power implausibility (received stronger than plausible TX + 15 dB).
        if isinstance(rssi, (int, float)) and isinstance(tx_power, (int, float)):
            if float(rssi) > float(tx_power) + 15.0:
                findings.append(
                    {
                        "code": "BLE_TX_RSSI_IMPLAUSIBLE",
                        "severity": "HIGH",
                        "mac": mac_info["mac"] if mac_info else mac,
                        "detail": (
                            f"Measured RSSI ({rssi} dBm) exceeds declared TX power ({tx_power} dBm) "
                            "by > 15 dB (possible high-gain spoofing/relay)."
                        ),
                    }
                )

        # Apple Continuity (0x004C) payload length sanity check.
        raw_mfg_hex = str(adv.get("manufacturer_payload_hex", "")).strip()
        if mfg_id == "0X004C" and len(raw_mfg_hex) < 4:
            findings.append(
                {
                    "code": "BLE_CONTINUITY_MALFORMED",
                    "severity": "MEDIUM",
                    "mac": mac_info["mac"] if mac_info else mac,
                    "detail": "Truncated Apple Continuity (0x004C) BLE manufacturer payload.",
                }
            )

    for window_key, count in seen_uuids_by_window.items():
        if count >= spam_burst_threshold:
            findings.append(
                {
                    "code": "BLE_ADVERTISEMENT_FLOOD",
                    "severity": "HIGH",
                    "time_window": window_key,
                    "detail": (
                        f"Observed {count} BLE advertisements in window {window_key!r} "
                        f"(>= threshold {spam_burst_threshold}; possible Flipper/ESP32 BLE spam)."
                    ),
                }
            )

    return {
        "advertisement_count": len(advertisements),
        "finding_count": len(findings),
        "anomaly_detected": bool(findings),
        "findings": findings,
        "telemetry_sha256": compute_custody_sha256(
            {"count": len(advertisements), "findings": len(findings)}
        ),
        "analyst_review_required": True,
    }


def fingerprint_cert_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
