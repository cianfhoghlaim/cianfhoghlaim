"""Canonical media_intel vertical pipeline bridge re-exporting 5-layer L1-L5 assets."""
from __future__ import annotations

import importlib

_l1 = importlib.import_module("orchestration.defs.1_ingestion.media_intel.assets")
_l2 = importlib.import_module("orchestration.defs.2_materials.media_intel.assets")
_l3 = importlib.import_module("orchestration.defs.3_model_lifecycle.media_intel.assets")
_l4 = importlib.import_module("orchestration.defs.4_asset_generation.media_intel.assets")
_l5 = importlib.import_module("orchestration.defs.5_agent_ops.media_intel.assets")

avatar_animation_l1 = _l1.avatar_animation_l1
crown_dependencies_government_l1 = _l1.crown_dependencies_government_l1
gameplay_capture_l1 = _l1.gameplay_capture_l1
ie_departments_l1 = _l1.ie_departments_l1
ie_government_l1 = _l1.ie_government_l1
marvel_hickman_comics_l1 = _l1.marvel_hickman_comics_l1
ncca_sec_dfe_sqa_wjec_desc_l1 = _l1.ncca_sec_dfe_sqa_wjec_desc_l1
ni_departments_l1 = _l1.ni_departments_l1
sct_departments_l1 = _l1.sct_departments_l1
uk_departments_l1 = _l1.uk_departments_l1
uk_government_l1 = _l1.uk_government_l1
wheel_of_time_prose_l1 = _l1.wheel_of_time_prose_l1
wls_departments_l1 = _l1.wls_departments_l1

animation_descriptor_l2 = _l2.animation_descriptor_l2
comic_descriptor_l2 = _l2.comic_descriptor_l2
gameplay_descriptor_l2 = _l2.gameplay_descriptor_l2
official_document_descriptor_l2 = _l2.official_document_descriptor_l2
prose_descriptor_l2 = _l2.prose_descriptor_l2

cross_medium_compare_embedding = _l3.cross_medium_compare_embedding
media_descriptor_coverage = _l3.media_descriptor_coverage
media_descriptors_embedding = _l3.media_descriptors_embedding

media_intel_explorer_cross_medium_notebook = _l4.media_intel_explorer_cross_medium_notebook
media_intel_explorer_per_medium_notebook = _l4.media_intel_explorer_per_medium_notebook

media_descriptor_agent_run = _l5.media_descriptor_agent_run
media_intel_daily = _l5.media_intel_daily
media_intel_job = _l5.media_intel_job

__all__ = [
    "animation_descriptor_l2",
    "avatar_animation_l1",
    "comic_descriptor_l2",
    "cross_medium_compare_embedding",
    "crown_dependencies_government_l1",
    "gameplay_capture_l1",
    "gameplay_descriptor_l2",
    "ie_departments_l1",
    "ie_government_l1",
    "marvel_hickman_comics_l1",
    "media_descriptor_agent_run",
    "media_descriptor_coverage",
    "media_descriptors_embedding",
    "media_intel_daily",
    "media_intel_explorer_cross_medium_notebook",
    "media_intel_explorer_per_medium_notebook",
    "media_intel_job",
    "ncca_sec_dfe_sqa_wjec_desc_l1",
    "ni_departments_l1",
    "official_document_descriptor_l2",
    "prose_descriptor_l2",
    "sct_departments_l1",
    "uk_departments_l1",
    "uk_government_l1",
    "wheel_of_time_prose_l1",
    "wls_departments_l1",
]
