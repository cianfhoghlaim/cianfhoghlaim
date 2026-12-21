"""Canonical NUI Federation vertical pipeline bridge re-exporting L1 tertiary assets."""
from __future__ import annotations

import importlib

_l1 = importlib.import_module("orchestration.defs.1_ingestion.tertiary.nui_federation_assets")

nui_archive_ingest = _l1.nui_archive_ingest
nui_constituents_scrape = _l1.nui_constituents_scrape
nui_federation_audit = _l1.nui_federation_audit

__all__ = [
    "nui_archive_ingest",
    "nui_constituents_scrape",
    "nui_federation_audit",
]
