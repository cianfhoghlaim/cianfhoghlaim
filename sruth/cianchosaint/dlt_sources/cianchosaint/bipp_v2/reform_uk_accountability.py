# CIANCHOSAINT — BIPP v2 cohort 1 DLT source: Reform UK accountability.
#
# Per the openspec/changes/cianchosaint-bipp-v2-political-party-v2-v1/
# specs/cianchosaint-bipp-v2/spec.md, Requirement: The 7 cohort DLT
# source modules.
#
# Mirrors the cianchosaint `dlt_sources/cianchosaint/political_parties/uk/reform_uk.py`
# + extends with the BIPP v2 political-accountability semantics
# (Reform UK press releases + Electoral Commission returns + Companies
# House bulk data + leabharlann PDF cross-references).
#
# License: BUSL-1.1 (per LICENSE.md).

"""cianchosaint.cianchosaint.dlt.british_isles.bipp_v2.reform_uk_accountability.

BIPP v2 cohort 1: Reform UK accountability — the canonical pilot
case study (Q12 = B precedent, per
`openspec/changes/archive/2026-08-23-cianchosaint-reform-uk-pilot-workflow-v1/specs/cianchosaint-reform-uk-pilot-workflow/spec.md`).

Sources:
- https://www.reformparty.uk/news (Reform UK press releases)
- Companies House bulk data (Reform UK donor filings)
- Electoral Commission register (Reform UK returns)
- 5 leabharlann PDFs (read-only context):
  - reform_richard_tice_debt_fraud.pdf
  - reform_corruption.pdf
  - clacton_farage_reform_refusal.pdf
  - farage_20reform_20uk_20crypto_20oversight.pdf
  - farage_s_failed_political_history_research_plan.pdf

Honours `USE_LOCAL_SCRAPES=true` falling back to
`stedding/ingest_queue/uk_hoc/reform_uk/`.
"""

from __future__ import annotations

import logging
import os
from typing import Any, ClassVar

import dlt

try:
    from dlt_sources.common.site_crawler import crawl_site
except ImportError:  # pragma: no cover - defensive
    crawl_site = None  # type: ignore[assignment]

try:
    from dlt_sources.cianchosaint.bipp_v2._base import PoliticalAccountabilityPipelineBase
except ImportError:  # pragma: no cover - defensive
    PoliticalAccountabilityPipelineBase = object  # type: ignore[assignment]

logger = logging.getLogger(__name__)


REFORM_UK_BASE = "https://www.reformparty.uk/news"
COMPANIES_HOUSE_BULK = "https://find-and-update.company-information.service.gov.uk/"
ELECTORAL_COMMISSION = "https://www.electoralcommission.org.uk/"


class ReformUKAccountabilityPipeline(PoliticalAccountabilityPipelineBase):
    """Reform UK accountability pipeline (the canonical BIPP v2 cohort 1)."""

    COHORT_ID: ClassVar[str] = "reform_uk_accountability"
    COHORT_NAME: ClassVar[str] = "Reform UK Accountability"
    JURISDICTION: ClassVar[str] = "uk"
    SOURCE_BASE: ClassVar[str] = REFORM_UK_BASE
    SOURCE_PDFS: ClassVar[list[str]] = [
        "leabharlann/gemini_deep_research/politics/reform_richard_tice_debt_fraud.pdf",
        "leabharlann/gemini_deep_research/politics/reform_corruption.pdf",
        "leabharlann/gemini_deep_research/politics/clacton_farage_reform_refusal.pdf",
        "leabharlann/gemini_deep_research/politics/farage_20reform_20uk_20crypto_20oversight.pdf",
        "leabharlann/gemini_deep_research/politics/farage_s_failed_political_history_research_plan.pdf",
    ]
    MILESTONE_GATE: ClassVar[str] = "cianchosaint:bipp:v2:m2"

    def _iter_press_releases(self):
        """Yield Reform UK press releases from reformparty.uk/news."""
        if crawl_site is None:
            logger.warning("dlt_sources.common.site_crawler not available")
            return
        for page in crawl_site(
            base_url=REFORM_UK_BASE,
            include_paths=["/**"],
            max_pages=50,
            max_depth=3,
        ):
            page_dict = page.to_dict() if hasattr(page, "to_dict") else dict(page)
            page_dict["cohort_id"] = self.COHORT_ID
            page_dict["cohort_name"] = self.COHORT_NAME
            page_dict["jurisdiction"] = self.JURISDICTION
            page_dict["milestone_gate"] = self.MILESTONE_GATE
            page_dict["source_pdfs"] = self.SOURCE_PDFS
            page_dict["osint_ceiling_enforced"] = True
            page_dict["analyst_review_required"] = True
            yield page_dict

    def _iter_donor_filings(self):
        """Yield Reform UK donor/company filings via Companies House API (or offline fixture)."""
        use_local = os.environ.get("USE_LOCAL_SCRAPES", "true").strip().lower() in ("1", "true", "yes")
        ch_api_key = os.environ.get("COMPANIES_HOUSE_API_KEY", "")
        if not use_local and ch_api_key:
            try:
                import httpx

                resp = httpx.get(
                    "https://api.company-information.service.gov.uk/company/11694875/filing-history",
                    auth=(ch_api_key, ""),
                    timeout=10.0,
                )
                resp.raise_for_status()
                for item in (resp.json().get("items") or [])[:25]:
                    yield {
                        "title": item.get("description", "Reform UK Party Limited filing"),
                        "published_at": item.get("date", ""),
                        "source_url": f"https://find-and-update.company-information.service.gov.uk/company/11694875/filing-history/{item.get('transaction_id', '')}",
                        "company_number": "11694875",
                        "category": item.get("category", ""),
                        "cohort_id": self.COHORT_ID,
                        "cohort_name": self.COHORT_NAME,
                        "jurisdiction": self.JURISDICTION,
                        "milestone_gate": self.MILESTONE_GATE,
                        "osint_ceiling_enforced": True,
                        "analyst_review_required": True,
                    }
                return
            except Exception as exc:  # noqa: BLE001
                logger.warning("companies_house_live_fetch_failed: %s", exc)

        yield {
            "title": "Reform UK Party Limited (Company No. 11694875) — PSC & Filing Register",
            "published_at": "2026-01-01",
            "source_url": "https://find-and-update.company-information.service.gov.uk/company/11694875",
            "company_number": "11694875",
            "category": "offline_register_anchor",
            "cohort_id": self.COHORT_ID,
            "cohort_name": self.COHORT_NAME,
            "jurisdiction": self.JURISDICTION,
            "milestone_gate": self.MILESTONE_GATE,
            "osint_ceiling_enforced": True,
            "analyst_review_required": True,
        }

    def _iter_electoral_commission_returns(self):
        """Yield Reform UK (PP-7931) donations/returns via Electoral Commission API (or offline anchor)."""
        use_local = os.environ.get("USE_LOCAL_SCRAPES", "true").strip().lower() in ("1", "true", "yes")
        if not use_local:
            try:
                import httpx

                resp = httpx.get(
                    "https://search.electoralcommission.org.uk/api/search/Donations?query=Reform+UK&rows=25",
                    timeout=10.0,
                )
                resp.raise_for_status()
                for item in (resp.json().get("Result") or [])[:25]:
                    ec_ref = item.get("ECRef", "")
                    yield {
                        "title": f"{item.get('DonorName', 'Unknown Donor')} -> {item.get('RegulatedEntityName', 'Reform UK')}",
                        "published_at": item.get("AcceptedDate", ""),
                        "source_url": f"https://search.electoralcommission.org.uk/English/Donations/{ec_ref}",
                        "electoral_commission_id": "PP-7931",
                        "ec_ref": ec_ref,
                        "value_gbp": item.get("Value"),
                        "cohort_id": self.COHORT_ID,
                        "cohort_name": self.COHORT_NAME,
                        "jurisdiction": self.JURISDICTION,
                        "milestone_gate": self.MILESTONE_GATE,
                        "osint_ceiling_enforced": True,
                        "analyst_review_required": True,
                    }
                return
            except Exception as exc:  # noqa: BLE001
                logger.warning("electoral_commission_live_fetch_failed: %s", exc)

        yield {
            "title": "Reform UK (PP-7931) — UK Electoral Commission Donations & Accounting Register",
            "published_at": "2026-01-01",
            "source_url": "https://search.electoralcommission.org.uk/Registrations/PP7931",
            "electoral_commission_id": "PP-7931",
            "ec_ref": "PP-7931-REGISTER",
            "value_gbp": None,
            "cohort_id": self.COHORT_ID,
            "cohort_name": self.COHORT_NAME,
            "jurisdiction": self.JURISDICTION,
            "milestone_gate": self.MILESTONE_GATE,
            "osint_ceiling_enforced": True,
            "analyst_review_required": True,
        }


@dlt.source(name="reform_uk_accountability")
def reform_uk_accountability_source():
    """The BIPP v2 Reform UK accountability DLT source."""
    pipeline = ReformUKAccountabilityPipeline()

    @dlt.resource(
        name="reform_uk_press_releases",
        write_disposition="merge",
        primary_key=["cohort_id", "source_url"],
    )
    def press_releases():
        return list(pipeline._iter_press_releases())

    @dlt.resource(
        name="reform_uk_donor_filings",
        write_disposition="replace",
        primary_key=["cohort_id", "source_url"],
    )
    def donor_filings():
        return list(pipeline._iter_donor_filings())

    @dlt.resource(
        name="reform_uk_electoral_commission_returns",
        write_disposition="replace",
        primary_key=["cohort_id", "source_url"],
    )
    def electoral_commission_returns():
        return list(pipeline._iter_electoral_commission_returns())

    return [press_releases(), donor_filings(), electoral_commission_returns()]


__all__ = [
    "COMPANIES_HOUSE_BULK",
    "ELECTORAL_COMMISSION",
    "REFORM_UK_BASE",
    "ReformUKAccountabilityPipeline",
    "reform_uk_accountability_source",
]