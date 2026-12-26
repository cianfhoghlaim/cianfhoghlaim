# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
# Cohort (BLIP v1): civil_litigation_forms | court_judgments_tribunal_decisions
# Ciandlithe constraints (per LICENSE.md §3.8 + §5.2):
#   - osint_ceiling_enforced = True (allowlisted public-sector OSINT only)
#   - analyst_review_required = True (every result requires manual review)
"""Northern Ireland Public Services Ombudsman (NIPSO) DLT source.

Source: ``https://www.nipso.org.uk/`` — investigation reports and public guidance.
Honours ``USE_LOCAL_SCRAPES=true`` offline fallback.
"""
from __future__ import annotations

import dlt

from ._crawl import crawl_ni_source

NIPSO_NI_BASE = "https://www.nipso.org.uk/"

NIPSO_REPORT_PATHS = ["/investigation-reports/*", "/publications/*"]
NIPSO_GUIDANCE_PATHS = ["/making-a-complaint/*", "/guidance/*", "/resources/*"]


@dlt.source(name="nipso_ni")
def nipso_ni_source(max_pages: int = 200):
    """DLT source for the Northern Ireland Public Services Ombudsman (NIPSO).

    Returns 2 resources: ``investigation_reports``, ``guidance``.
    """

    @dlt.resource(name="investigation_reports", write_disposition="merge", primary_key=["url"])
    def investigation_reports():
        yield from crawl_ni_source(
            source_name="nipso_ni.investigation_reports",
            base_url=NIPSO_NI_BASE,
            host_slug="nipso.org.uk",
            include_paths=NIPSO_REPORT_PATHS,
            entity="nipso_ni",
            entity_type="investigation_report",
            max_pages=max_pages,
            max_depth=3,
        )

    @dlt.resource(name="guidance", write_disposition="merge", primary_key=["url"])
    def guidance():
        yield from crawl_ni_source(
            source_name="nipso_ni.guidance",
            base_url=NIPSO_NI_BASE,
            host_slug="nipso.org.uk",
            include_paths=NIPSO_GUIDANCE_PATHS,
            entity="nipso_ni",
            entity_type="guidance",
            max_pages=max(1, max_pages // 2),
            max_depth=2,
        )

    return investigation_reports, guidance


__all__ = ["NIPSO_NI_BASE", "nipso_ni_source"]
