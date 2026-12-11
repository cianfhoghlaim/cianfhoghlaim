"""dlt_sources.education.tertiary.nui_federation — NUI Federation.

Delegating re-export of the canonical source at
`dlt_sources.british_isles.republic_of_ireland.education.university.official_docs.nui_federation_source`.
"""
from __future__ import annotations

from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs.nui_federation_source import (
    nui_federation_source,
    NUI_CURRENT_CONSTITUENTS,
    NUI_HISTORICAL_MEMBERS,
    NUI_PORTAL_URLS,
    create_nui_federation_pipeline,
    nui_archive,
    nui_constituent_circulars,
    nui_members,
    run_nui_federation_pipeline,
)

__all__ = [
    "NUI_CURRENT_CONSTITUENTS",
    "NUI_HISTORICAL_MEMBERS",
    "NUI_PORTAL_URLS",
    "create_nui_federation_pipeline",
    "nui_archive",
    "nui_constituent_circulars",
    "nui_federation_source",
    "nui_members",
    "run_nui_federation_pipeline",
]
