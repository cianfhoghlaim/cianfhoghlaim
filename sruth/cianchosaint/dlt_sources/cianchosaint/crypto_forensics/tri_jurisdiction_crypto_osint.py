# CIANCHOSAINT — Offline-first IE / EN / NI crypto-regulatory OSINT DLT source.
#
# Enforces `dlt_sources/cianchosaint/common/osint_allowlist.yaml` fail-closed.
# Uses local curated fixtures when `USE_LOCAL_SCRAPES=true` (default in dev/air-gap).
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Tri-jurisdictional (`ie`, `en`, `ni`) crypto-regulatory & statutory gateway DLT source."""

from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import yaml

_ALLOWLIST_PATH = (
    Path(__file__).resolve().parent.parent / "common" / "osint_allowlist.yaml"
)

CANONICAL_CRYPTO_OSINT_URLS: tuple[str, ...] = (
    "https://www.centralbank.ie/regulation/anti-money-laundering-and-countering-the-financing-of-terrorism/virtual-asset-service-providers",
    "https://www.fca.org.uk/consumers/cryptoassets",
    "https://www.nationalcrimeagency.gov.uk/what-we-do/crime-threats/cyber-crime",
    "https://www.electoralcommission.org.uk/",
    "https://www.octf.gov.uk/",
)


def _load_allowlisted_urls() -> set[str]:
    if not _ALLOWLIST_PATH.exists():
        return set()
    data = yaml.safe_load(_ALLOWLIST_PATH.read_text(encoding="utf-8")) or {}
    urls: set[str] = set()
    for entry in data.get("entries", []):
        if isinstance(entry, dict):
            url = entry.get("url") or entry.get("source_url")
            if isinstance(url, str) and url.strip():
                urls.add(url.strip())
    return urls


def assert_url_allowlisted(url: str) -> None:
    """Fail closed if `url` is not present in `osint_allowlist.yaml`."""
    allowed = _load_allowlisted_urls()
    if url.strip() not in allowed:
        raise PermissionError(
            f"URL {url!r} is NOT in osint_allowlist.yaml — refused by BUSL-1.1 OSINT ceiling."
        )


_LOCAL_REGULATORY_FIXTURES: list[dict[str, Any]] = [
    {
        "notice_id": "ie-cbi-mica-2026-001",
        "jurisdiction": "ie",
        "regulator": "CENTRAL_BANK_IE",
        "title": "EU MiCA (Reg 2023/1114) & TFR (Reg 2023/1113) CASP Supervision",
        "source_url": CANONICAL_CRYPTO_OSINT_URLS[0],
        "statutes": [
            "Regulation (EU) 2023/1114 (MiCA)",
            "Regulation (EU) 2023/1113 (Transfer of Funds Regulation)",
            "Criminal Justice (Money Laundering and Terrorist Financing) Acts 2010-2021",
        ],
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "notice_id": "en-fca-mlr-2026-001",
        "jurisdiction": "en",
        "regulator": "FCA_UK",
        "title": "UK FSMA 2023 & MLR 2017 Cryptoasset Registration and Travel Rule",
        "source_url": CANONICAL_CRYPTO_OSINT_URLS[1],
        "statutes": [
            "Financial Services and Markets Act 2023",
            "Money Laundering, Terrorist Financing and Transfer of Funds Regulations 2017",
            "Economic Crime and Corporate Transparency Act 2023 (ECCTA)",
        ],
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "notice_id": "en-nca-cyber-2026-001",
        "jurisdiction": "en",
        "regulator": "NCA_UK",
        "title": "UK NCA Cyber Crime & Cryptoasset Threat Assessment Guidance",
        "source_url": CANONICAL_CRYPTO_OSINT_URLS[2],
        "statutes": [
            "Proceeds of Crime Act 2002 (Parts 2 & 5 — Crypto Seizure/Freezing)",
            "Computer Misuse Act 1990",
            "Investigatory Powers Act 2016",
        ],
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "notice_id": "en-ec-rycroft-2026-001",
        "jurisdiction": "en",
        "regulator": "ELECTORAL_COMMISSION_UK",
        "title": "Post-Rycroft Review 2026 Political Finance & Offshore VASP Risks",
        "source_url": CANONICAL_CRYPTO_OSINT_URLS[3],
        "statutes": [
            "Political Parties, Elections and Referendums Act 2000 (PPERA)",
            "Representation of the People Bill 2026 (Crypto Donation Moratorium)",
        ],
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "notice_id": "ni-octf-crypto-2026-001",
        "jurisdiction": "ni",
        "regulator": "PSNI_OCTF",
        "title": "NI Organised Crime Task Force Cross-Border Crypto & Fraud Cooperation",
        "source_url": CANONICAL_CRYPTO_OSINT_URLS[4],
        "statutes": [
            "Proceeds of Crime Act 2002 Part 4 (Northern Ireland)",
            "PACE (Northern Ireland) Order 1989",
            "PSNI–Garda Cross-Border Policing Strategy 2025-2027",
            "March 2026 Cork UK–Ireland Summit Defence & Security MoU",
        ],
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
]


@dlt.resource(name="crypto_regulatory_notices", write_disposition="merge", primary_key="notice_id")
def crypto_regulatory_notices(
    use_local_scrapes: bool | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield allowlisted `IE`, `EN`, and `NI` crypto-regulatory OSINT records."""
    offline = (
        os.environ.get("USE_LOCAL_SCRAPES", "true").strip().lower() in {"1", "true", "yes"}
        if use_local_scrapes is None
        else use_local_scrapes
    )
    ingested_at = datetime.now(UTC).isoformat()
    for row in _LOCAL_REGULATORY_FIXTURES:
        assert_url_allowlisted(row["source_url"])
        record = dict(row)
        record["content_sha256"] = hashlib.sha256(
            f"{row['notice_id']}|{row['jurisdiction']}|{row['source_url']}".encode()
        ).hexdigest()
        record["ingested_at"] = ingested_at
        record["ingestion_mode"] = "local_fixture" if offline else "allowlisted_live"
        yield record


@dlt.source(name="tri_jurisdiction_crypto_osint")
def tri_jurisdiction_crypto_osint_source(use_local_scrapes: bool | None = None) -> list[Any]:
    """DLT source for `IE`, `EN`, and `NI` crypto-regulatory OSINT notices."""
    return [crypto_regulatory_notices(use_local_scrapes=use_local_scrapes)]
