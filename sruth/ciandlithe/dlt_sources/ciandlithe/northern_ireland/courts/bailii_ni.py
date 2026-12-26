# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
# Cohort (BLIP v1): court_judgments_tribunal_decisions
# Ciandlithe constraints (per LICENSE.md §3.8 + §5.2):
#   - osint_ceiling_enforced = True (allowlisted public-sector OSINT only)
#   - analyst_review_required = True (every result requires manual review)
"""BAILII Northern Ireland decisions DLT source (``[YYYY] NICA/NIHC/NIQB``).

Source: ``https://www.bailii.org/`` — NI Court of Appeal (``NICA``),
High Court (``NIHC``), and Queen's/King's Bench legacy archive (``NIQB``).
Honours ``USE_LOCAL_SCRAPES=true`` offline fallback.
"""
from __future__ import annotations

import re

import dlt

from ._crawl import crawl_ni_source

BAILII_NI_BASE = "https://www.bailii.org/"

BAILII_NI_PATHS = [
    "/nie/cases/NICA/*",
    "/nie/cases/NIHC/*",
    "/nie/cases/NIQB/*",
]

NI_NEUTRAL_CITATION_RE = re.compile(r"\[\d{4}\]\s+(?:NICA|NIHC|NIQB)\s+\d+")


def extract_ni_neutral_citations(text: str) -> list[str]:
    """Return deduplicated NI neutral citations (``[YYYY] NICA/NIHC/NIQB N``)."""
    seen: list[str] = []
    for match in NI_NEUTRAL_CITATION_RE.findall(text):
        normalized = " ".join(match.split())
        if normalized not in seen:
            seen.append(normalized)
    return seen


@dlt.source(name="bailii_ni")
def bailii_ni_source(max_pages: int = 200):
    """DLT source for BAILII Northern Ireland judgments (NICA/NIHC/NIQB)."""

    @dlt.resource(name="decisions", write_disposition="merge", primary_key=["url"])
    def decisions():
        for row in crawl_ni_source(
            source_name="bailii_ni.decisions",
            base_url=BAILII_NI_BASE,
            host_slug="bailii.org",
            include_paths=BAILII_NI_PATHS,
            entity="bailii_ni",
            entity_type="decision",
            max_pages=max_pages,
            max_depth=3,
            extra={"court_series": ["NICA", "NIHC", "NIQB"]},
        ):
            content = str(row.get("content", ""))
            citations = extract_ni_neutral_citations(content)
            if citations:
                row["neutral_citations"] = citations
            yield row

    return decisions


__all__ = [
    "BAILII_NI_BASE",
    "NI_NEUTRAL_CITATION_RE",
    "bailii_ni_source",
    "extract_ni_neutral_citations",
]
