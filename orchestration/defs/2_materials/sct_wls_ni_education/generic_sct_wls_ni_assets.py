"""SCT + WLS + NI generic Dagster assets — RE-EXPORT SHIM.

Per the 2026-08-13-biep-v3-systematic-download-ireland-england-v1 change,
the 3 jurisdictions (Scotland + Wales + Northern Ireland) have been
**promoted to proper per-jurisdiction directories**. The canonical
Dagster assets for each jurisdiction are now in:
- `orchestration/defs/2_materials/scotland_education/scotland_assets.py`
- `orchestration/defs/2_materials/wales_education/wales_assets.py`
- `orchestration/defs/2_materials/northern_ireland_education/northern_ireland_assets.py`

This file is kept as a **re-export shim** for backward compatibility
with the BIEP v3 deferred openspec change
`2026-07-30-biep-v3-sct-wls-ni-v1/` and the BIEP v3 orchestration
assets that may still import the `sct_wls_ni_*` asset names.

Because Python doesn't allow numeric segments in module paths, the
canonical home uses a different import path. The 3 per-jurisdiction
Dagster assets are exposed via the BIEP v3 orchestration loaders
(which use a different import strategy — see the per-jurisdiction
asset files directly).

Reference: openspec/changes/2026-07-30-biep-v3-sct-wls-ni-v1/
Reference: openspec/changes/2026-08-13-biep-v3-systematic-download-ireland-england-v1/
"""
from __future__ import annotations

import importlib
import logging

logger = logging.getLogger(__name__)

# Re-export the 3 per-jurisdiction Dagster assets via the per-jurisdiction proper files
_scotland_module = importlib.import_module(
    "orchestration.defs.materials.scotland_education.scotland_assets".replace(
        "materials", "2_materials"
    )
)

_wales_module = importlib.import_module(
    "orchestration.defs.materials.wales_education.wales_assets".replace(
        "materials", "2_materials"
    )
)

_ni_module = importlib.import_module(
    "orchestration.defs.materials.northern_ireland_education.northern_ireland_assets".replace(
        "materials", "2_materials"
    )
)


# Backward-compat delegation helpers — kept as plain functions (not @asset-decorated)
# so dg.load_from_defs_folder does not collide with the per-jurisdiction asset keys.


def sct_wls_ni_documents_ingested() -> dict[str, object]:
    return {
        "status": "delegated_to_per_jurisdiction_assets",
        "jurisdictions": ("scotland", "wales", "northern_ireland"),
        "assets": (
            getattr(_scotland_module, "scotland_documents_ingested", None),
            getattr(_wales_module, "wales_documents_ingested", None),
            getattr(_ni_module, "northern_ireland_documents_ingested", None),
        ),
    }


def sct_wls_ni_extractions() -> dict[str, object]:
    return {
        "status": "delegated_to_per_jurisdiction_assets",
        "jurisdictions": ("scotland", "wales", "northern_ireland"),
        "assets": (
            getattr(_scotland_module, "scotland_extractions", None),
            getattr(_wales_module, "wales_extractions", None),
            getattr(_ni_module, "northern_ireland_extractions", None),
        ),
    }


def sct_wls_ni_embeddings() -> dict[str, object]:
    return {
        "status": "delegated_to_per_jurisdiction_assets",
        "jurisdictions": ("scotland", "wales", "northern_ireland"),
        "assets": (
            getattr(_scotland_module, "scotland_embeddings", None),
            getattr(_wales_module, "wales_embeddings", None),
            getattr(_ni_module, "northern_ireland_embeddings", None),
        ),
    }


def sct_wls_ni_extractions_ragas_check() -> dict[str, object]:
    return {
        "status": "delegated_to_per_jurisdiction_checks",
        "jurisdictions": ("scotland", "wales", "northern_ireland"),
    }


# Aliases REMOVED 2026-08-13. These re-exported the per-jurisdiction assets
# for backward compatibility, but `dg.load_defs()` auto-discovers the
# ORIGINALS directly from `2_materials/<jurisdiction>_education/`. Having
# both at module scope produced 18 duplicate asset keys, which made
# `Definitions.validate_loadable()` raise and the code location show ZERO
# assets. Import from the owning module instead.

__all__ = [
    "sct_wls_ni_documents_ingested",
    "sct_wls_ni_embeddings",
    "sct_wls_ni_extractions",
    "sct_wls_ni_extractions_ragas_check",
]
