"""Tests for the refactored 5-layer `orchestration/` architecture & zero-clutter layout."""
from __future__ import annotations

import importlib
from pathlib import Path

import dagster as dg

REPO_ROOT = Path(__file__).resolve().parents[2]
ORCHESTRATION_ROOT = REPO_ROOT / "orchestration"
DEFS_ROOT = ORCHESTRATION_ROOT / "defs"


def test_legacy_impls_and_defs_root_clutter_eliminated() -> None:
    """`orchestration/_legacy_impls/` and root `orchestration/defs/*.py` clutter are eliminated."""
    assert not (ORCHESTRATION_ROOT / "_legacy_impls").exists()
    assert not (ORCHESTRATION_ROOT / "partitions_v2.py").exists()
    assert not (DEFS_ROOT / "sensors").exists()

    root_py_files = sorted(p.name for p in DEFS_ROOT.glob("*.py"))
    assert root_py_files == ["__init__.py"], f"Unexpected root clutter in orchestration/defs: {root_py_files}"

    expected_layers = {
        "0_foundation",
        "1_ingestion",
        "2_materials",
        "3_model_lifecycle",
        "4_asset_generation",
        "4_budget",
        "4_memory",
        "5_agent_ops",
    }
    actual_dirs = {
        p.name for p in DEFS_ROOT.iterdir() if p.is_dir() and not p.name.startswith("__")
    }
    assert expected_layers == actual_dirs


def test_5_layer_migrated_tertiary_and_media_intel_modules_and_aliases() -> None:
    """All 8 migrated tertiary & media_intel modules load from 5-layer `defs/` and `pipelines/` + lazy aliases."""
    canonical_pipeline_modules = (
        "orchestration.pipelines.education.tertiary.uog.exam_papers",
        "orchestration.pipelines.education.tertiary.uog.official_docs",
        "orchestration.pipelines.education.tertiary.uog.personal_archive",
        "orchestration.pipelines.education.tertiary.uog.personal_archive.figures",
        "orchestration.pipelines.education.tertiary.uog.students_union",
        "orchestration.pipelines.education.tertiary.nui_federation",
        "orchestration.pipelines.education.tertiary.british_isles",
        "orchestration.pipelines.media_intel",
    )
    for mod_path in canonical_pipeline_modules:
        mod = importlib.import_module(mod_path)
        exported = getattr(mod, "__all__", [])
        assert len(exported) >= 2, f"{mod_path} has empty __all__"
        for sym in exported:
            assert hasattr(mod, sym), f"{mod_path} missing declared export {sym}"

    # Verify zero-clutter lazy MetaPathFinder backwards-compatibility redirects
    legacy_aliases = (
        "orchestration.partitions_v2",
        "orchestration.defs.sync_assets",
        "orchestration.defs.sensors",
        "orchestration.defs.sensors.ncca_registry_sensor",
        "orchestration.defs.uog_exam",
        "orchestration.defs.uog_official_docs",
        "orchestration.defs.uog_personal_archive",
        "orchestration.defs.uog_personal_archive_figures",
        "orchestration.defs.uog_students_union",
        "orchestration.defs.nui_federation",
        "orchestration.defs.british_isles_tertiary",
        "orchestration.defs.media_intel",
    )
    for alias in legacy_aliases:
        mod = importlib.import_module(alias)
        assert mod is not None


def test_consolidated_partitions_and_preserve_uncommitted_external_drives() -> None:
    """Consolidated `orchestration.partitions` exports v2 + foundation partitions and preserves external_drives."""
    from orchestration.partitions import (
        biep_v3_scope_year_partition,
        ireland_curriculum_partitions,
        nation_partitions,
        scope_partition_key,
    )

    assert ireland_curriculum_partitions.get_partition_keys() == [
        "early_childhood",
        "primary",
        "junior_cycle",
        "senior_cycle",
    ]
    assert len(nation_partitions.get_partition_keys()) == 8
    assert (
        scope_partition_key("ireland", "leaving_certificate", "mathematics", "sec", "higher", "ga")
        == "ireland__leaving_certificate__mathematics__sec__higher__ga"
    )
    assert biep_v3_scope_year_partition is not None

    # Uncommitted user work in external_drives must remain intact
    assert (DEFS_ROOT / "1_ingestion" / "external_drives" / "defs.yaml").is_file()


def test_dagster_definitions_canonical_1_13_loader() -> None:
    """`orchestration.definitions` loads via canonical `dg.load_from_defs_folder` with full asset graph."""
    import orchestration.definitions as od

    assert od._DEFS_AVAILABLE is True
    assert "dg.load_from_defs_folder" in od._DEFS_LOADED_VIA
    specs = list(od.defs.resolve_all_asset_specs())
    assert len(specs) >= 700
    assert len(list(od.defs.asset_checks or [])) >= 100
    assert len(list(od.defs.sensors or [])) >= 40

    sched_map = {s.name: s.default_status for s in (od.defs.schedules or [])}
    assert sched_map["biep_tier1_english_primary_secondary_daily"] == dg.DefaultScheduleStatus.RUNNING
    assert sched_map["biep_tier1_vernacular_daily"] == dg.DefaultScheduleStatus.RUNNING
    assert sched_map["biep_tier2_foundation_weekly_paused"] == dg.DefaultScheduleStatus.STOPPED
