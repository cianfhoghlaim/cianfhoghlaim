"""Crown Dependencies generic Dagster assets — RE-EXPORT SHIM.

Per the 2026-08-13-biep-v3-systematic-download-ireland-england-v1 change,
the 3 Crown Dependencies (Jersey + Guernsey + Isle of Man) have been
**promoted to proper per-jurisdiction directories**. The canonical
Dagster assets for each Crown Dependency are now in:
- `orchestration/defs/2_materials/jersey_education/jersey_assets.py`
- `orchestration/defs/2_materials/guernsey_education/guernsey_assets.py`
- `orchestration/defs/2_materials/isle_of_man_education/isle_of_man_assets.py`

This file is kept as a **re-export shim** for backward compatibility
with the BIEP v3 deferred openspec change
`2026-07-31-biep-v3-crown-dependencies-v1/` and the BIEP v3
orchestration assets that may still import the
`crown_dependencies_*` asset names.

Reference: openspec/changes/2026-07-31-biep-v3-crown-dependencies-v1/
Reference: openspec/changes/2026-08-13-biep-v3-systematic-download-ireland-england-v1/
"""
from __future__ import annotations

import importlib
import logging

logger = logging.getLogger(__name__)

# Re-export the 3 per-jurisdiction Dagster assets via the per-jurisdiction proper files
_jersey_module = importlib.import_module(
    "orchestration.defs.materials.jersey_education.jersey_assets".replace(
        "materials", "2_materials"
    )
)

_guernsey_module = importlib.import_module(
    "orchestration.defs.materials.guernsey_education.guernsey_assets".replace(
        "materials", "2_materials"
    )
)

_iom_module = importlib.import_module(
    "orchestration.defs.materials.isle_of_man_education.isle_of_man_assets".replace(
        "materials", "2_materials"
    )
)


# Backward-compat delegation helpers — kept as plain functions (not @asset-decorated)
# so dg.load_from_defs_folder does not collide with the per-jurisdiction asset keys.


def crown_dependencies_documents_ingested() -> dict[str, object]:
    return {
        "status": "delegated_to_per_jurisdiction_assets",
        "jurisdictions": ("jersey", "guernsey", "isle_of_man"),
        "assets": (
            getattr(_jersey_module, "jersey_documents_ingested", None),
            getattr(_guernsey_module, "guernsey_documents_ingested", None),
            getattr(_iom_module, "isle_of_man_documents_ingested", None),
        ),
    }


def crown_dependencies_extractions() -> dict[str, object]:
    return {
        "status": "delegated_to_per_jurisdiction_assets",
        "jurisdictions": ("jersey", "guernsey", "isle_of_man"),
        "assets": (
            getattr(_jersey_module, "jersey_extractions", None),
            getattr(_guernsey_module, "guernsey_extractions", None),
            getattr(_iom_module, "isle_of_man_extractions", None),
        ),
    }


def crown_dependencies_embeddings() -> dict[str, object]:
    return {
        "status": "delegated_to_per_jurisdiction_assets",
        "jurisdictions": ("jersey", "guernsey", "isle_of_man"),
        "assets": (
            getattr(_jersey_module, "jersey_embeddings", None),
            getattr(_guernsey_module, "guernsey_embeddings", None),
            getattr(_iom_module, "isle_of_man_embeddings", None),
        ),
    }


def crown_dependencies_extractions_ragas_check() -> dict[str, object]:
    return {
        "status": "delegated_to_per_jurisdiction_checks",
        "jurisdictions": ("jersey", "guernsey", "isle_of_man"),
    }


# Aliases REMOVED 2026-08-13. These re-exported the per-jurisdiction assets
# for backward compatibility, but `dg.load_defs()` auto-discovers the
# ORIGINALS directly from `2_materials/<jurisdiction>_education/`. Having
# both at module scope produced 18 duplicate asset keys, which made
# `Definitions.validate_loadable()` raise and the code location show ZERO
# assets. Import from the owning module instead.

__all__ = [
    "crown_dependencies_documents_ingested",
    "crown_dependencies_embeddings",
    "crown_dependencies_extractions",
    "crown_dependencies_extractions_ragas_check",
]
