# CIANCHOSAINT — Intranational British Isles Cyber Incidents & Hidden-PII Leak Scrubber.
#
# Offline-first DLT source covering public post-incident cyber lessons across the
# 8 British Isles subnations (IE, NI, EN, SC, WL, IM, JE, GG) strictly gated by
# `osint_allowlist.yaml` under BUSL-1.1. Includes a deterministic pre-release
# `.xlsx` / CSV hidden-worksheet & personnel-column scrubber directly preventing
# PSNI August 2023 FOI spreadsheet-style data breaches.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Intranational British Isles cyber-defence lessons DLT source & leak scrubber."""

from __future__ import annotations

import csv
import io
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import yaml

try:
    from ....meaisinfhoghlaim.crypto_custody.canonical_cbor import compute_custody_sha256
except ImportError:  # pragma: no cover - when sruth/cianchosaint is top-level on sys.path
    from sruth.cianchosaint.meaisinfhoghlaim.crypto_custody.canonical_cbor import (
        compute_custody_sha256,
    )

_ALLOWLIST_PATH = Path(__file__).resolve().parent.parent / "common" / "osint_allowlist.yaml"

_SENSITIVE_HEADER_RE = re.compile(
    r"\b(surname|forename|service[_\s-]?no|collar[_\s-]?no|warrant[_\s-]?no|badge[_\s-]?no|"
    r"pps[_\s-]?no|ni[_\s-]?number|dob|date[_\s-]?of[_\s-]?birth|home[_\s-]?address|"
    r"unit[_\s-]?location|callsign|rank|personnel[_\s-]?id|pay[_\s-]?grade)\b",
    re.IGNORECASE,
)

_BRITISH_ISLES_CYBER_INCIDENTS: list[dict[str, Any]] = [
    {
        "lesson_id": "bi-ni-psni-foi-2023",
        "subnation": "ni",
        "body": "PSNI / ICO / McCullough Review",
        "year": 2023,
        "attack_class": "accidental_data_exfiltration_hidden_sheet",
        "title": "PSNI August 2023 FOI Hidden-Worksheet Breach & Sept 2025 McCullough Review",
        "summary": (
            "Unredacted hidden spreadsheet tabs containing officer/staff names, ranks, and unit "
            "locations were published in response to an FOI request; led to ICO enforcement and "
            "McCullough Review centralization of NI digital intelligence governance."
        ),
        "preventive_control_ids": [
            "CTRL-XLSX-HIDDEN-SHEET-SCRUB",
            "CTRL-PRE-RELEASE-HITL-GATE",
            "CTRL-AIRGAP-INTERNAL-GEMMA4",
        ],
        "affected_platforms": ["macos", "windows", "ios", "ipados"],
        "source_url": "https://www.ico.org.uk/",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "lesson_id": "bi-ie-hse-conti-2021",
        "subnation": "ie",
        "body": "HSE Ireland / NCSC-IE",
        "year": 2021,
        "attack_class": "ransomware_phishing_lateral_movement",
        "title": "HSE Ireland Conti Ransomware & NCSC-IE NIS2 Resilience Lessons",
        "summary": (
            "Weaponized Excel attachment enabled lateral movement across legacy AD estates and "
            "encrypted clinical infrastructure. Reinforces offline backups, MFA, segmentation, "
            "and zero-trust store-and-forward exchange between IE and UK agencies."
        ),
        "preventive_control_ids": [
            "CTRL-STORE-FORWARD-DATASITE",
            "CTRL-OFFLINE-IMMUTABLE-BACKUP",
            "CTRL-MDM-PER-APP-VPN",
        ],
        "affected_platforms": ["windows", "macos", "ios", "ipados"],
        "source_url": "https://www.ncsc.gov.ie/",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "lesson_id": "bi-uk-ncsc-supply-chain-2024",
        "subnation": "en",
        "body": "NCSC-UK / Electoral Commission / Public Sector",
        "year": 2024,
        "attack_class": "third_party_supplier_and_edge_compromise",
        "title": "UK Public-Sector Supply-Chain, Electoral Commission & Zero-Trust Lessons",
        "summary": (
            "Compromises targeting Electoral Commission, British Library, NHS Synnovis, and MoD "
            "payroll contractors underscore hardware-backed X.509/P-256 identity, NCSC MDM device "
            "hygiene, and strict least-privilege Datasite ACLs."
        ),
        "preventive_control_ids": [
            "CTRL-X509-EAP-TLS-PINNING",
            "CTRL-SECURE-ENCLAVE-P256",
            "CTRL-DATASITE-LEAST-PRIVILEGE-ACL",
        ],
        "affected_platforms": ["ios", "ipados", "macos", "windows"],
        "source_url": "https://www.ncsc.gov.uk/",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "lesson_id": "bi-ni-nicsc-coordination-2026",
        "subnation": "ni",
        "body": "NICSC / Belfast Cyber Corridor",
        "year": 2026,
        "attack_class": "cross_border_telemetry_fragmentation",
        "title": "NICSC Cross-Border Cyber Coordination & Air-Gapped Oversight",
        "summary": (
            "Aligns NI public-sector cyber defence with NCSC-UK, NCSC-IE, and March 2026 Cork "
            "UK–Ireland Summit frameworks via hash-chained Stroom audit trails and Federated RAG."
        ),
        "preventive_control_ids": [
            "CTRL-STROOM-HASH-CHAIN-AUDIT",
            "CTRL-FEDRAG-CLEARANCE-LOCK",
            "CTRL-BYZANTINE-MULTI-KRUM-FL",
        ],
        "affected_platforms": ["ios", "ipados", "macos"],
        "source_url": "https://www.finance-ni.gov.uk/topics/northern-ireland-cyber-security-centre",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "lesson_id": "bi-sc-wls-resilience-2026",
        "subnation": "sc",
        "body": "Scottish Government Cyber Resilience",
        "year": 2026,
        "attack_class": "devolved_public_sector_ransomware_readiness",
        "title": "Devolved British Isles Public-Sector Cyber Resilience & Playbook Sharing",
        "summary": (
            "Standardizes machine-readable incident lessons across Scotland, Wales, and Crown "
            "Dependencies without pooling raw citizen or employee personal records."
        ),
        "preventive_control_ids": [
            "CTRL-DATASITE-IGNORE-VAULT",
            "CTRL-DP-GAUSSIAN-BUDGET-CAP",
        ],
        "affected_platforms": ["ios", "ipados", "macos", "windows"],
        "source_url": "https://www.gov.scot/",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
]


def _load_allowlisted_urls() -> set[str]:
    if not _ALLOWLIST_PATH.exists():
        return set()
    data = yaml.safe_load(_ALLOWLIST_PATH.read_text(encoding="utf-8")) or {}
    urls: set[str] = set()
    for entry in data.get("entries", []):
        if isinstance(entry, dict):
            u = entry.get("url") or entry.get("source_url")
            if isinstance(u, str) and u.strip():
                urls.add(u.strip())
    return urls


def assert_british_isles_url_allowlisted(url: str) -> None:
    """Fail closed if `url` is absent from the British-Isles `osint_allowlist.yaml`."""
    if url.strip() not in _load_allowlisted_urls():
        raise PermissionError(
            f"URL {url!r} is NOT in British Isles osint_allowlist.yaml — refused by BUSL-1.1."
        )


@dlt.resource(name="british_isles_cyber_lessons", write_disposition="merge", primary_key="lesson_id")
def british_isles_cyber_lessons(
    use_local_scrapes: bool | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield allowlisted intranational British Isles cyber-incident lessons."""
    offline = (
        os.environ.get("USE_LOCAL_SCRAPES", "true").strip().lower() in {"1", "true", "yes"}
        if use_local_scrapes is None
        else use_local_scrapes
    )
    ingested_at = datetime.now(UTC).isoformat()
    for item in _BRITISH_ISLES_CYBER_INCIDENTS:
        assert_british_isles_url_allowlisted(item["source_url"])
        row = dict(item)
        row["custody_sha256"] = compute_custody_sha256(item)
        row["ingested_at"] = ingested_at
        row["ingestion_mode"] = "local_fixture" if offline else "allowlisted_live"
        yield row


@dlt.source(name="british_isles_cyber_incidents")
def british_isles_cyber_incidents_source(use_local_scrapes: bool | None = None) -> list[Any]:
    """DLT source for intranational British Isles cyber-defence lessons."""
    return [british_isles_cyber_lessons(use_local_scrapes=use_local_scrapes)]


def audit_spreadsheet_or_csv_for_hidden_pii(
    payload_bytes: bytes,
    filename: str,
) -> dict[str, Any]:
    """Pre-release scrubber blocking PSNI-2023-style hidden-worksheet & roster PII leaks.

    Inspects `.xlsx` ZIP/XML archives (`workbook.xml` sheet `state`, embedded comments,
    and `sharedStrings.xml` / docProps) or UTF-8 CSV headers for sensitive personnel markers.
    """
    ext = Path(filename).suffix.lower()
    findings: list[dict[str, str]] = []
    hidden_sheets: list[str] = []

    if ext == ".xlsx":
        try:
            with zipfile.ZipFile(io.BytesIO(payload_bytes), "r") as zf:
                names = set(zf.namelist())
                if "xl/workbook.xml" in names:
                    wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
                    for elem in wb_root.iter():
                        if elem.tag.endswith("sheet"):
                            raw_state = elem.attrib.get("state") or "visible"
                            state = raw_state.lower()
                            sheet_name = elem.attrib.get("name") or "unknown"
                            if state in {"hidden", "veryhidden"}:
                                hidden_sheets.append(f"{sheet_name} ({raw_state})")
                                findings.append(
                                    {
                                        "code": "HIDDEN_WORKSHEET_DETECTED",
                                        "severity": "CRITICAL",
                                        "detail": f"Worksheet {sheet_name!r} has state={raw_state!r} and must be stripped before release.",
                                    }
                                )
                comment_files = sorted(n for n in names if "comments" in n.lower() and n.endswith(".xml"))
                if comment_files:
                    findings.append(
                        {
                            "code": "EMBEDDED_COMMENTS_PRESENT",
                            "severity": "HIGH",
                            "detail": f"Workbook contains {len(comment_files)} XML comment part(s).",
                        }
                    )
                for xml_name in ("xl/sharedStrings.xml", "docProps/core.xml"):
                    if xml_name in names:
                        raw_txt = zf.read(xml_name).decode("utf-8", errors="ignore")
                        hits = sorted(set(m.group(0).lower() for m in _SENSITIVE_HEADER_RE.finditer(raw_txt)))
                        if hits:
                            findings.append(
                                {
                                    "code": "SENSITIVE_PERSONNEL_MARKERS",
                                    "severity": "CRITICAL",
                                    "detail": f"Detected personnel/roster fields in {xml_name}: {hits[:8]}",
                                }
                            )
        except zipfile.BadZipFile as exc:
            findings.append(
                {
                    "code": "CORRUPT_XLSX_ARCHIVE",
                    "severity": "HIGH",
                    "detail": f"Cannot parse .xlsx ZIP archive fail-closed: {exc}",
                }
            )
    elif ext in {".csv", ".tsv"}:
        text = payload_bytes.decode("utf-8", errors="ignore")
        delim = "\t" if ext == ".tsv" else ","
        reader = csv.reader(io.StringIO(text), delimiter=delim)
        header = next(reader, [])
        joined = " | ".join(header)
        hits = sorted(set(m.group(0).lower() for m in _SENSITIVE_HEADER_RE.finditer(joined)))
        if hits:
            findings.append(
                {
                    "code": "SENSITIVE_CSV_HEADERS",
                    "severity": "CRITICAL",
                    "detail": f"Detected sensitive personnel header columns: {hits[:8]}",
                }
            )
    else:
        findings.append(
            {
                "code": "UNSUPPORTED_RELEASE_FORMAT",
                "severity": "MEDIUM",
                "detail": f"Extension {ext!r} requires manual analyst inspection prior to release.",
            }
        )

    has_blocking = any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings)
    return {
        "filename": filename,
        "safe_to_release": not has_blocking,
        "hidden_sheets": hidden_sheets,
        "finding_count": len(findings),
        "findings": findings,
        "custody_sha256": compute_custody_sha256(
            {"filename": filename, "bytes_len": len(payload_bytes), "safe": not has_blocking}
        ),
        "control_id": "CTRL-XLSX-HIDDEN-SHEET-SCRUB",
        "analyst_review_required": True,
    }
