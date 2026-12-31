"""Cianfhoghlaim Dagster Layer — 5-Layer Component architecture.

Organised into numbered layers under `orchestration/defs/`:
- `0_foundation/`       : Canonical partitions & registry change-detection sensors
- `1_ingestion/`        : CelticIngestionComponent (DLT sources -> DuckLake)
- `2_materials/`        : CelticMaterialsComponent (Docling / Pydantic v2 typed extraction)
- `3_model_lifecycle/`  : CelticModelLifecycleComponent (CocoIndex 1.4 Apps & sync_health)
- `4_asset_generation/` : CelticAssetGenerationComponent (Marimo, thesis figures, web routes)
- `4_budget/` & `4_memory/` : Nightly budget & polyglot memory sync
- `5_agent_ops/`        : CelticAgentOpsComponent (12-agent fleet, ADK evals, media_intel agent)

Also installs a zero-clutter lazy `MetaPathFinder` so legacy import paths
(`orchestration.partitions_v2`, `orchestration.defs.sync_assets`,
`orchestration.defs.sensors*`, `orchestration.defs.uog_*`, etc.) continue
to resolve transparently without leaving root clutter files in `orchestration/defs/`.
"""
from __future__ import annotations

import importlib
import importlib.abc
import importlib.machinery
import sys
from collections.abc import Sequence
from types import ModuleType

_LEGACY_MODULE_REDIRECTS: dict[str, str] = {
    "orchestration.partitions_v2": "orchestration.partitions",
    "orchestration.defs.sync_assets": "orchestration.defs.3_model_lifecycle.sync_health.sync_assets",
    "orchestration.defs.sensors": "orchestration.defs.0_foundation.sensors",
    "orchestration.defs.uog_exam": "orchestration.pipelines.education.tertiary.uog.exam_papers",
    "orchestration.defs.uog_official_docs": "orchestration.pipelines.education.tertiary.uog.official_docs",
    "orchestration.defs.uog_personal_archive": "orchestration.pipelines.education.tertiary.uog.personal_archive",
    "orchestration.defs.uog_personal_archive_figures": "orchestration.pipelines.education.tertiary.uog.personal_archive.figures",
    "orchestration.defs.uog_students_union": "orchestration.pipelines.education.tertiary.uog.students_union",
    "orchestration.defs.nui_federation": "orchestration.pipelines.education.tertiary.nui_federation",
    "orchestration.defs.british_isles_tertiary": "orchestration.pipelines.education.tertiary.british_isles",
    "orchestration.defs.media_intel": "orchestration.pipelines.media_intel",
}


class _OrchestrationAliasLoader(importlib.abc.Loader):
    def __init__(self, target_name: str) -> None:
        self._target_name = target_name

    def create_module(self, spec: importlib.machinery.ModuleSpec) -> ModuleType:
        target_mod = importlib.import_module(self._target_name)
        sys.modules[spec.name] = target_mod
        return target_mod

    def exec_module(self, module: ModuleType) -> None:
        return None


class _OrchestrationAliasFinder(importlib.abc.MetaPathFinder):
    def find_spec(
        self,
        fullname: str,
        path: Sequence[str] | None,
        target: ModuleType | None = None,
    ) -> importlib.machinery.ModuleSpec | None:
        mapped = _LEGACY_MODULE_REDIRECTS.get(fullname)
        is_pkg = fullname == "orchestration.defs.sensors"
        if mapped is None and fullname.startswith("orchestration.defs.sensors."):
            suffix = fullname.removeprefix("orchestration.defs.sensors.")
            mapped = f"orchestration.defs.0_foundation.sensors.{suffix}"
        if mapped is None:
            return None
        return importlib.machinery.ModuleSpec(
            name=fullname,
            loader=_OrchestrationAliasLoader(mapped),
            is_package=is_pkg,
        )


if not any(isinstance(f, _OrchestrationAliasFinder) for f in sys.meta_path):
    sys.meta_path.insert(0, _OrchestrationAliasFinder())
