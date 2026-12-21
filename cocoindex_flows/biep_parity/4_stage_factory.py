"""Legacy re-export shim for `cocoindex_flows.curriculum.four_stage_factory`.

Delegates `@coco.fn(memo=True)` and `coco.App(...)` execution to
`cocoindex_flows.curriculum.four_stage_factory`, wiring `lc_extract_chunk`,
`gcse_extract_chunk`, and `alevel_extract_chunk`.
"""
# not-a-flow: legacy re-export shim

from __future__ import annotations

__canonical_module__ = "cocoindex_flows.curriculum.four_stage_factory"

from baml_client import b  # noqa: F401
from cocoindex_flows._shared._lifespan import (  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows.curriculum.four_stage_factory import *  # noqa: F403
from cocoindex_flows.curriculum.four_stage_factory import (  # noqa: F401
    A_LEVEL_SUBJECT_CONFIG,
    GCSE_SUBJECT_CONFIG,
    JC_SUBJECT_CONFIG,
    LC_SUBJECT_CONFIG,
    BIEPALevelPrioritySubjectConfig,
    BIEPGCSEPrioritySubjectConfig,
    BIEPJuniorCycleSubjectConfig,
    BIEPLeavingCycleSubjectConfig,
    _build_a_level_chunk_class,
    _build_a_level_process_fn,
    _build_gcse_chunk_class,
    _build_gcse_process_fn,
    _build_jc_app_main,
    _build_jc_chunk_class,
    _build_jc_process_fn,
    _build_lc_chunk_class,
    _build_lc_process_fn,
)

from . import four_stage_extraction  # noqa: F401
