# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
# Cohort (BLIP v1): civil_litigation_forms | statutes_si_court_rules | court_judgments_tribunal_decisions
# Ciandlithe constraints (per LICENSE.md §3.8 + §5.2):
#   - osint_ceiling_enforced = True (allowlisted public-sector OSINT only)
#   - analyst_review_required = True (every result requires manual review)
"""Northern Ireland Courts and Tribunals Service (NICTS) DLT source.

Source: ``https://www.courtsni.gov.uk/`` — forms, fees, and court rules.
Honours ``USE_LOCAL_SCRAPES=true`` offline fallback.
"""
from __future__ import annotations

import dlt

from ._crawl import crawl_ni_source

COURTSNI_BASE = "https://www.courtsni.gov.uk/"

COURTSNI_FORMS_PATHS = ["/en-GB/Services/Forms/*", "/en-GB/Publications/*"]
COURTSNI_FEES_PATHS = ["/en-GB/Services/Fees/*", "/en-GB/AboutUs/*"]
COURTSNI_RULES_PATHS = ["/en-GB/Services/Rules/*", "/en-GB/JudicialDecisions/*"]


@dlt.source(name="courtsni")
def courtsni_source(max_pages: int = 200):
    """DLT source for NICTS (forms, fees, and rules).

    Returns 3 resources: ``forms``, ``fees``, ``rules``.
    """

    @dlt.resource(name="forms", write_disposition="merge", primary_key=["url"])
    def forms():
        yield from crawl_ni_source(
            source_name="courtsni.forms",
            base_url=COURTSNI_BASE,
            host_slug="courtsni.gov.uk",
            include_paths=COURTSNI_FORMS_PATHS,
            entity="courtsni",
            entity_type="form",
            max_pages=max_pages,
            max_depth=3,
        )

    @dlt.resource(name="fees", write_disposition="merge", primary_key=["url"])
    def fees():
        yield from crawl_ni_source(
            source_name="courtsni.fees",
            base_url=COURTSNI_BASE,
            host_slug="courtsni.gov.uk",
            include_paths=COURTSNI_FEES_PATHS,
            entity="courtsni",
            entity_type="fee",
            max_pages=max(1, max_pages // 2),
            max_depth=2,
        )

    @dlt.resource(name="rules", write_disposition="merge", primary_key=["url"])
    def rules():
        yield from crawl_ni_source(
            source_name="courtsni.rules",
            base_url=COURTSNI_BASE,
            host_slug="courtsni.gov.uk",
            include_paths=COURTSNI_RULES_PATHS,
            entity="courtsni",
            entity_type="rule",
            max_pages=max(1, max_pages // 2),
            max_depth=2,
        )

    return forms, fees, rules


__all__ = ["COURTSNI_BASE", "courtsni_source"]
