# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
# Cohort (BLIP v1): court_judgments_tribunal_decisions | statutes_si_court_rules
# Ciandlithe constraints (per LICENSE.md §3.8 + §5.2):
#   - osint_ceiling_enforced = True (allowlisted public-sector OSINT only)
#   - analyst_review_required = True (every result requires manual review)
"""Judiciary Northern Ireland (Lady Chief Justice's Office) DLT source.

Source: ``https://www.judiciaryni.uk/`` — NI judgments and practice directions.
Honours ``USE_LOCAL_SCRAPES=true`` offline fallback.
"""
from __future__ import annotations

import dlt

from ._crawl import crawl_ni_source

JUDICIARYNI_BASE = "https://www.judiciaryni.uk/"

JUDICIARYNI_JUDGMENT_PATHS = ["/judicial-decisions/*", "/judgments/*"]
JUDICIARYNI_PRACTICE_PATHS = ["/practice-directions/*", "/practice-notes/*"]


@dlt.source(name="judiciaryni")
def judiciaryni_source(max_pages: int = 200):
    """DLT source for Judiciary Northern Ireland.

    Returns 2 resources: ``judgments``, ``practice_directions``.
    """

    @dlt.resource(name="judgments", write_disposition="merge", primary_key=["url"])
    def judgments():
        yield from crawl_ni_source(
            source_name="judiciaryni.judgments",
            base_url=JUDICIARYNI_BASE,
            host_slug="judiciaryni.uk",
            include_paths=JUDICIARYNI_JUDGMENT_PATHS,
            entity="judiciaryni",
            entity_type="judgment",
            max_pages=max_pages,
            max_depth=3,
        )

    @dlt.resource(name="practice_directions", write_disposition="merge", primary_key=["url"])
    def practice_directions():
        yield from crawl_ni_source(
            source_name="judiciaryni.practice_directions",
            base_url=JUDICIARYNI_BASE,
            host_slug="judiciaryni.uk",
            include_paths=JUDICIARYNI_PRACTICE_PATHS,
            entity="judiciaryni",
            entity_type="practice_direction",
            max_pages=max(1, max_pages // 2),
            max_depth=2,
        )

    return judgments, practice_directions


__all__ = ["JUDICIARYNI_BASE", "judiciaryni_source"]
