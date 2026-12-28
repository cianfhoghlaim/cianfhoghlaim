"""Allowlisted Northern Ireland Tenancy Deposit, Unlawful Eviction & NIHE OSINT Source (`sruth/ciandlithe`).

Covers official public guidance only (`osint_ceiling_enforced = True`, `USE_LOCAL_SCRAPES=true`
offline-first fallback):
  - Tenancy Deposit Schemes Regulations (NI) 2012 (`tdsnorthernireland.com`)
  - Private Tenancies (NI) Order 2006 / Private Tenancies Act (NI) 2022 (`legislation.gov.uk`, `nidirect.gov.uk`)
  - Rent (NI) Order 1978, Art. 54 unlawful eviction / harassment (`housingrights.org.uk`, `belfastcity.gov.uk`)
  - Housing (NI) Order 1988 homelessness & intimidation (`nihe.gov.uk`)
  - NIPSO non-stay rule for parallel private landlord claims (`nipso.org.uk`)
"""
from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt

ALLOWLISTED_NI_TENANCY_SOURCES: tuple[dict[str, str], ...] = (
    {
        "source_id": "tds_ni_scheme_rules",
        "url": "https://www.tdsnorthernireland.com/",
        "body": "Tenancy Deposit Scheme Northern Ireland (TDS NI)",
        "statute_ref": "Tenancy Deposit Schemes Regulations (NI) 2012",
        "topic": "deposit_protection_dispute_and_expiry",
    },
    {
        "source_id": "nidirect_private_tenancies_deposits",
        "url": "https://www.nidirect.gov.uk/",
        "body": "nidirect (NI Government Services)",
        "statute_ref": "Private Tenancies (NI) Order 2006 & Private Tenancies Act (NI) 2022",
        "topic": "tenancy_deposit_protection_and_notice_rules",
    },
    {
        "source_id": "housing_rights_ni_unlawful_eviction",
        "url": "https://www.housingrights.org.uk/",
        "body": "Housing Rights Northern Ireland",
        "statute_ref": "Rent (NI) Order 1978, Art. 54 (Unlawful Eviction & Harassment)",
        "topic": "unlawful_eviction_key_refusal_and_lockout",
    },
    {
        "source_id": "belfast_city_private_tenancy_enforcement",
        "url": "https://www.belfastcity.gov.uk/",
        "body": "Belfast City Council",
        "statute_ref": "Private Tenancies (NI) Order 2006 / Rent (NI) Order 1978",
        "topic": "council_private_landlord_enforcement",
    },
    {
        "source_id": "nihe_homelessness_intimidation",
        "url": "https://www.nihe.gov.uk/",
        "body": "Northern Ireland Housing Executive (NIHE)",
        "statute_ref": "Housing (NI) Order 1988 (Part II Homelessness & Intimidation)",
        "topic": "homelessness_threat_to_life_priority_need",
    },
    {
        "source_id": "nipso_jurisdiction_non_stay",
        "url": "https://www.nipso.org.uk/",
        "body": "Northern Ireland Public Services Ombudsman (NIPSO)",
        "statute_ref": "Public Services Ombudsman Act (NI) 2016",
        "topic": "public_body_review_non_stay_of_private_claims",
    },
)


@dlt.source(name="ni_tenancy_deposit_and_eviction")
def ni_tenancy_deposit_and_eviction_source():
    """Offline-first OSINT catalog source for NI tenancy deposit & eviction guidance."""
    use_local = os.environ.get("USE_LOCAL_SCRAPES", "true").lower() in {"1", "true", "yes"}
    fetched_at = datetime.now(UTC).isoformat()

    @dlt.resource(
        name="ni_tenancy_statutory_sources",
        write_disposition="merge",
        primary_key="source_id",
    )
    def ni_tenancy_statutory_sources() -> Iterator[dict[str, Any]]:
        for item in ALLOWLISTED_NI_TENANCY_SOURCES:
            yield {
                **item,
                "jurisdiction": "NI",
                "offline_cache_mode": use_local,
                "osint_ceiling_enforced": True,
                "analyst_review_required": True,
                "fetched_at_utc": fetched_at,
            }

    return ni_tenancy_statutory_sources


__all__ = [
    "ALLOWLISTED_NI_TENANCY_SOURCES",
    "ni_tenancy_deposit_and_eviction_source",
]
