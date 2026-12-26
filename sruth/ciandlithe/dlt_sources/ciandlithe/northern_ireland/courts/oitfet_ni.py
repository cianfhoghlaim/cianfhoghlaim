# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
# Cohort (BLIP v1): workplace_relations_wrc_et | court_judgments_tribunal_decisions
# Ciandlithe constraints (per LICENSE.md §3.8 + §5.2):
#   - osint_ceiling_enforced = True (allowlisted public-sector OSINT only)
#   - analyst_review_required = True (every result requires manual review)
"""Office of the Industrial Tribunals and the Fair Employment Tribunal (OITFET) NI DLT source.

Source: ``https://www.employmenttribunalsni.org.uk/`` — NI Industrial & Fair Employment Tribunals.
Honours ``USE_LOCAL_SCRAPES=true`` offline fallback.
"""
from __future__ import annotations

import dlt

from ._crawl import crawl_ni_source

OITFET_NI_BASE = "https://www.employmenttribunalsni.org.uk/"

OITFET_DECISION_PATHS = ["/decisions/*", "/publications/*"]
OITFET_GUIDANCE_PATHS = ["/guidance/*", "/procedures/*", "/about/*"]
OITFET_FORMS_PATHS = ["/forms/*", "/how-to-apply/*"]


@dlt.source(name="oitfet_ni")
def oitfet_ni_source(max_pages: int = 200):
    """DLT source for Industrial & Fair Employment Tribunals NI (OITFET).

    Returns 3 resources: ``decisions``, ``guidance``, ``forms``.
    """

    @dlt.resource(name="decisions", write_disposition="merge", primary_key=["url"])
    def decisions():
        yield from crawl_ni_source(
            source_name="oitfet_ni.decisions",
            base_url=OITFET_NI_BASE,
            host_slug="employmenttribunalsni.org.uk",
            include_paths=OITFET_DECISION_PATHS,
            entity="oitfet_ni",
            entity_type="decision",
            max_pages=max_pages,
            max_depth=3,
        )

    @dlt.resource(name="guidance", write_disposition="merge", primary_key=["url"])
    def guidance():
        yield from crawl_ni_source(
            source_name="oitfet_ni.guidance",
            base_url=OITFET_NI_BASE,
            host_slug="employmenttribunalsni.org.uk",
            include_paths=OITFET_GUIDANCE_PATHS,
            entity="oitfet_ni",
            entity_type="guidance",
            max_pages=max(1, max_pages // 2),
            max_depth=2,
        )

    @dlt.resource(name="forms", write_disposition="merge", primary_key=["url"])
    def forms():
        yield from crawl_ni_source(
            source_name="oitfet_ni.forms",
            base_url=OITFET_NI_BASE,
            host_slug="employmenttribunalsni.org.uk",
            include_paths=OITFET_FORMS_PATHS,
            entity="oitfet_ni",
            entity_type="form",
            max_pages=max(1, max_pages // 2),
            max_depth=2,
        )

    return decisions, guidance, forms


__all__ = ["OITFET_NI_BASE", "oitfet_ni_source"]
