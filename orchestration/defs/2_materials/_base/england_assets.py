"""England jurisdiction Dagster assets — JurisdictionAssetsBase subclass.

Per the `centralized-model-registry` capability + the
`dagster-5-layer-component-architecture` spec. This module is a thin
subclass of `JurisdictionAssetsBase` that emits a single
``england_documents_ingested`` asset backed by the canonical
``england_jurisdiction_pipeline``.

The legacy `orchestration/defs/2_materials/england_education/generic_england_assets.py`
(519 LOC) contains the per-board-specific assets (AQA / OCR / Edexcel)
that are NOT yet migrated. This module complements the legacy file
by providing the canonical jurisdiction-level asset for the v3
generic pipeline.

Reference: openspec/changes/2026-08-15-centralized-model-schema-registry-and-deployment-control-panel-v1
"""
from __future__ import annotations

from .jurisdiction_assets_base import make_jurisdiction_assets


def _pipeline_factory():
    """Lazy-imported factory for the England jurisdiction pipeline."""
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.england.education.england_jurisdiction_pipeline import (
        england_jurisdiction_pipeline,
    )
    return england_jurisdiction_pipeline()


# DISABLED 2026-08-13 — was a module-level asset constant.
#
# `dg.load_defs()` auto-discovers every AssetsDefinition at module scope in
# the defs tree. This module defines the SAME asset key as the working
# definition in `2_materials/<jurisdiction>_education/`, so having both at
# module scope produced a duplicate key, which made
# `Definitions.validate_loadable()` raise and the code location show ZERO
# assets.
#
# This copy is also the broken one: `_pipeline_factory()` calls a pipeline
# INSTANCE, and `JurisdictionPipelineBase` defines no `__call__`, so the
# asset body raises `TypeError: object is not callable` on its first line.
#
# Kept as a builder FUNCTION so the factory shape survives for the Wave 1
# repair while staying invisible to auto-discovery.
def build_england_documents_ingested():
    return make_jurisdiction_assets(
        jurisdiction_name="england",
        pipeline_factory=_pipeline_factory,
    ).build_asset()
