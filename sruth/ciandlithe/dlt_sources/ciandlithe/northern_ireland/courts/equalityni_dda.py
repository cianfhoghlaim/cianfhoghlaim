# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
# Cohort (BLIP v1): civil_litigation_forms | workplace_relations_wrc_et
# Ciandlithe constraints (per LICENSE.md §3.8 + §5.2):
#   - osint_ceiling_enforced = True (allowlisted public-sector OSINT only)
#   - analyst_review_required = True (every result requires manual review)
"""Equality Commission for Northern Ireland (ECNI) — DDA 1995 (NI) disability guidance DLT source.

Source: ``https://www.equalityni.org/``

IMPORTANT NI STATUTORY BOUNDARY:
Northern Ireland disability discrimination law is governed by the
**Disability Discrimination Act 1995 (as amended for Northern Ireland)** —
**NOT** the Great Britain Equality Act 2010. All records emitted by this
source carry ``statutory_framework="DDA 1995 (NI as amended)"`` and
``gb_equality_act_2010_excluded=True``.

Honours ``USE_LOCAL_SCRAPES=true`` offline fallback.
"""
from __future__ import annotations

import dlt

from ._crawl import crawl_ni_source

EQUALITYNI_BASE = "https://www.equalityni.org/"
STATUTORY_FRAMEWORK = "DDA 1995 (NI as amended)"

EQUALITYNI_CODES_PATHS = [
    "/Employers-Service-Providers/Disability/*",
    "/Publications/Codes-of-Practice/*",
]
EQUALITYNI_GUIDANCE_PATHS = [
    "/Individuals/I-have-a-problem-at-work/Disability/*",
    "/Individuals/I-have-a-problem-accessing-goods-services/Disability/*",
    "/ECNI/media/ECNI/Publications/*",
]

_DDA_EXTRA = {
    "statutory_framework": STATUTORY_FRAMEWORK,
    "gb_equality_act_2010_excluded": True,
}


@dlt.source(name="equalityni_dda")
def equalityni_dda_source(max_pages: int = 200):
    """DLT source for ECNI DDA 1995 (NI) disability codes and guidance.

    Returns 2 resources: ``codes_of_practice``, ``guidance``.
    """

    @dlt.resource(name="codes_of_practice", write_disposition="merge", primary_key=["url"])
    def codes_of_practice():
        yield from crawl_ni_source(
            source_name="equalityni_dda.codes_of_practice",
            base_url=EQUALITYNI_BASE,
            host_slug="equalityni.org",
            include_paths=EQUALITYNI_CODES_PATHS,
            entity="equalityni_dda",
            entity_type="code_of_practice",
            max_pages=max_pages,
            max_depth=3,
            extra=_DDA_EXTRA,
        )

    @dlt.resource(name="guidance", write_disposition="merge", primary_key=["url"])
    def guidance():
        yield from crawl_ni_source(
            source_name="equalityni_dda.guidance",
            base_url=EQUALITYNI_BASE,
            host_slug="equalityni.org",
            include_paths=EQUALITYNI_GUIDANCE_PATHS,
            entity="equalityni_dda",
            entity_type="guidance",
            max_pages=max_pages,
            max_depth=3,
            extra=_DDA_EXTRA,
        )

    return codes_of_practice, guidance


__all__ = ["EQUALITYNI_BASE", "STATUTORY_FRAMEWORK", "equalityni_dda_source"]
