"""UK Companies House + Irish Companies Registration Office (CRO) lookup."""

from __future__ import annotations

import os
from typing import Any, Literal

import httpx
from pydantic import BaseModel, Field

CorporateJurisdiction = Literal["uk", "ie"]

UK_COMPANIES_HOUSE_URL = "https://api.company-information.service.gov.uk/search/companies"
IE_CRO_URL = "https://services.cro.ie/cws/companies"

DEFAULT_USER_AGENT = "cianfhoghlaim-civic-resolver/0.4.0 (+https://cianfhoghlaim.ie)"
CORPORATE_HEADERS = {
    "Accept": "application/json",
    "User-Agent": DEFAULT_USER_AGENT,
}


class CompanyRecord(BaseModel):
    """Normalized corporate registry entry across UK Companies House and Irish CRO."""

    company_number: str
    name: str
    jurisdiction: CorporateJurisdiction
    status: str | None = None
    company_type: str | None = None
    incorporated_on: str | None = None
    address: str | None = None
    source_url: str


class CompanyLookupResult(BaseModel):
    """Search result wrapper for corporate registry lookups."""

    query: str
    jurisdiction: CorporateJurisdiction
    total_results: int = 0
    companies: list[CompanyRecord] = Field(default_factory=list)
    cached: bool = False


def _validate_jurisdiction(jurisdiction: str) -> CorporateJurisdiction:
    normalized = jurisdiction.strip().lower()
    if normalized not in ("uk", "ie"):
        msg = f"Unsupported corporate jurisdiction: {jurisdiction!r} (expected 'uk' or 'ie')"
        raise ValueError(msg)
    return normalized  # type: ignore[return-value]


def _build_request(
    name: str,
    jurisdiction: CorporateJurisdiction,
    *,
    limit: int,
    api_key: str | None,
) -> tuple[str, dict[str, str], tuple[str, str] | None]:
    clamped = max(1, min(limit, 50))
    if jurisdiction == "uk":
        key = api_key or os.environ.get("COMPANIES_HOUSE_API_KEY")
        auth = (key, "") if key else None
        return (
            UK_COMPANIES_HOUSE_URL,
            {"q": name, "items_per_page": str(clamped)},
            auth,
        )

    # Irish CRO Open Services
    email = os.environ.get("CRO_API_EMAIL", "")
    key = api_key or os.environ.get("CRO_API_KEY")
    auth = (email, key) if key else None
    return (
        IE_CRO_URL,
        {
            "company_name": name,
            "company_bus_ind": "c",
            "max_results": str(clamped),
        },
        auth,
    )


def _parse_uk_payload(query: str, payload: dict[str, Any]) -> CompanyLookupResult:
    items = payload.get("items") or []
    companies: list[CompanyRecord] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        number = str(item.get("company_number") or "")
        companies.append(
            CompanyRecord(
                company_number=number,
                name=str(item.get("title") or ""),
                jurisdiction="uk",
                status=item.get("company_status"),
                company_type=item.get("company_type"),
                incorporated_on=item.get("date_of_creation"),
                address=item.get("address_snippet"),
                source_url=f"https://find-and-update.company-information.service.gov.uk/company/{number}",
            )
        )
    return CompanyLookupResult(
        query=query,
        jurisdiction="uk",
        total_results=int(payload.get("total_results") or len(companies)),
        companies=companies,
    )


def _parse_ie_payload(query: str, payload: Any) -> CompanyLookupResult:
    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict):
        items = payload.get("companies") or payload.get("items") or []
    else:
        items = []

    companies: list[CompanyRecord] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        number = str(item.get("company_num") or item.get("company_number") or "")
        addr_parts = [
            str(item[k]).strip()
            for k in ("company_addr_1", "company_addr_2", "company_addr_3", "company_addr_4")
            if item.get(k)
        ]
        address = ", ".join(addr_parts) if addr_parts else item.get("address")
        companies.append(
            CompanyRecord(
                company_number=number,
                name=str(item.get("company_name") or item.get("name") or ""),
                jurisdiction="ie",
                status=item.get("company_status_desc") or item.get("status"),
                company_type=item.get("comp_type_desc") or item.get("company_type"),
                incorporated_on=item.get("company_reg_date") or item.get("incorporated_on"),
                address=address,
                source_url=f"https://core.cro.ie/e-commerce/company/search?companyNumber={number}",
            )
        )

    return CompanyLookupResult(
        query=query,
        jurisdiction="ie",
        total_results=len(companies),
        companies=companies,
    )


def lookup_company(
    name: str,
    jurisdiction: CorporateJurisdiction = "ie",
    *,
    limit: int = 5,
    api_key: str | None = None,
    client: httpx.Client | None = None,
    timeout: float = 10.0,
) -> CompanyLookupResult:
    """Look up a company in UK Companies House (``uk``) or Irish CRO (``ie``) (sync)."""
    cleaned = name.strip()
    if not cleaned:
        msg = "Company name must not be empty"
        raise ValueError(msg)
    valid_jur = _validate_jurisdiction(jurisdiction)
    url, params, auth = _build_request(cleaned, valid_jur, limit=limit, api_key=api_key)

    owns_client = client is None
    http = client or httpx.Client(timeout=timeout, follow_redirects=True)
    try:
        resp = http.get(url, params=params, headers=CORPORATE_HEADERS, auth=auth)
        resp.raise_for_status()
        payload = resp.json()
    finally:
        if owns_client:
            http.close()

    if valid_jur == "uk":
        return _parse_uk_payload(cleaned, payload)
    return _parse_ie_payload(cleaned, payload)


async def alookup_company(
    name: str,
    jurisdiction: CorporateJurisdiction = "ie",
    *,
    limit: int = 5,
    api_key: str | None = None,
    client: httpx.AsyncClient | None = None,
    timeout: float = 10.0,
) -> CompanyLookupResult:
    """Look up a company in UK Companies House (``uk``) or Irish CRO (``ie``) (async)."""
    cleaned = name.strip()
    if not cleaned:
        msg = "Company name must not be empty"
        raise ValueError(msg)
    valid_jur = _validate_jurisdiction(jurisdiction)
    url, params, auth = _build_request(cleaned, valid_jur, limit=limit, api_key=api_key)

    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=timeout, follow_redirects=True)
    try:
        resp = await http.get(url, params=params, headers=CORPORATE_HEADERS, auth=auth)
        resp.raise_for_status()
        payload = resp.json()
    finally:
        if owns_client:
            await http.aclose()

    if valid_jur == "uk":
        return _parse_uk_payload(cleaned, payload)
    return _parse_ie_payload(cleaned, payload)
