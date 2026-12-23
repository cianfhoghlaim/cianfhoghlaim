"""End-to-end verification suite for the British Isles Curriculum & Data Plane consolidation."""
from __future__ import annotations

import json
from pathlib import Path

import cocoindex
import dagster as dg
import dlt
import lancedb
import polars as pl

from baml_client import b
from baml_client import types as baml_types
from cianfhoghlaim.dlt_common import (
    STANDARD_BI_SCHEMA_CONTRACT,
    UNIFIED_MANIFEST_PARQUET,
    read_manifest_rows,
)
from cianfhoghlaim.theming import CANONICAL_SUBNATION_SLUGS, list_theme_names
from dlt_sources.british_isles._cross.registry_loader import load_all_british_isles_subjects

REPO_ROOT = Path(__file__).resolve().parents[2]
CANONICAL_SUBNATION_DIRS = (
    "republic_of_ireland",
    "northern_ireland",
    "england",
    "scotland",
    "wales",
    "isle_of_man",
    "jersey",
    "guernsey",
)


def test_quarantine_and_root_hygiene_invariants() -> None:
    # 1. Non-BI trees quarantined in _dormant_international/ and absent from active baml_src/ & cocoindex_flows/
    dormant = REPO_ROOT / "_dormant_international"
    assert (dormant / "baml_src/european_nations").is_dir()
    assert (dormant / "dlt_sources/commonwealth").is_dir()
    for non_bi in ("european_nations", "commonwealth", "american_nations", "european_union"):
        assert not (REPO_ROOT / "baml_src" / non_bi).exists()
        assert not (REPO_ROOT / "cocoindex_flows" / non_bi).exists()

    # 2. Protected user & docs directories remain intact
    assert (REPO_ROOT / "cian_mac_an_déisigh_uí_liatháin").is_dir()
    for doc_dir in ("email-inbox", "ui-inspiration", "theses", "examples", "research/clones"):
        assert (REPO_ROOT / "docs" / doc_dir).is_dir(), f"Missing protected docs/{doc_dir}"

    # 3. Retired clutter & stubs removed
    for removed in (
        "instagram_output",
        "leaving_certificate",
        "dlthub-ai-workbench",
        "bonneagar/pyproject.toml",
        "baml_client/typescript",
    ):
        assert not (REPO_ROOT / removed).exists(), f"Retired path still exists: {removed}"

    # 4. Flattened 8-subnation downloads symlink & Polars Parquet manifest
    dl = REPO_ROOT / "downloads"
    assert dl.is_symlink()
    for sub in CANONICAL_SUBNATION_DIRS:
        assert (dl / "british_isles" / sub).is_dir()
    assert UNIFIED_MANIFEST_PARQUET.is_file()
    ie_rows = read_manifest_rows(subnation_slug="ie")
    eng_rows = read_manifest_rows(subnation_slug="eng")
    assert len(ie_rows) > 15_000
    assert len(eng_rows) > 500


def test_canonical_bi_registry_primary_secondary_and_vernaculars() -> None:
    rows = load_all_british_isles_subjects()
    assert len(rows) >= 600

    # Zero placeholder example.gov URLs
    bad_urls = [r for r in rows if not r.source_url or "example.gov" in r.source_url]
    assert not bad_urls

    by_jur = {r.jurisdiction for r in rows}
    assert by_jur == set(CANONICAL_SUBNATION_DIRS)

    # Verify Tier-1 English Primary & Secondary + Vernacular tracks (ga, gd, sco, uls)
    ie_stages = {r.stage for r in rows if r.jurisdiction == "republic_of_ireland"}
    assert {"early_years", "primary", "junior_cycle", "leaving_certificate"} <= ie_stages

    eng_stages = {r.stage for r in rows if r.jurisdiction == "england"}
    assert {"early_years", "ks1", "ks2", "ks3", "gcse", "a_level"} <= eng_stages

    ni_langs = {r.language for r in rows if r.jurisdiction == "northern_ireland"}
    ni_stages = {r.stage for r in rows if r.jurisdiction == "northern_ireland"}
    assert {"en", "ga", "uls"} <= ni_langs
    assert {"foundation", "ks1", "ks2", "ks3", "gcse", "a_level"} <= ni_stages

    sct_langs = {r.language for r in rows if r.jurisdiction == "scotland"}
    sct_stages = {r.stage for r in rows if r.jurisdiction == "scotland"}
    assert {"en", "gd", "sco"} <= sct_langs
    assert {"cfe_early_second_primary", "cfe_third_fourth_bge", "national_3", "national_4", "national_5", "higher", "advanced_higher"} <= sct_stages


def test_baml_primary_secondary_and_vernacular_schemas_compiled() -> None:
    assert hasattr(baml_types, "BritishIslesSubnation")
    assert hasattr(baml_types, "BritishIslesLanguage")
    assert hasattr(baml_types, "EducationPhase")

    expected_fns = (
        "ExtractIrelandPrimaryCurriculumSpec",
        "ExtractIrelandJCSyllabus",
        "ExtractIrelandJCCBADescriptor",
        "ExtractIrelandJCShortCourse",
        "ExtractIrelandJCExamPaper",
        "ExtractBiologyMarkingScheme",
        "ExtractEnglandPrimaryCurriculum",
        "ExtractEnglandKS3Curriculum",
        "ExtractEnglandCanonicalQualSpec",
        "ExtractNIPrimaryCurriculum",
        "ExtractNIKS3Curriculum",
        "ExtractCCEASyllabus",
        "ExtractNIGaeloideachasCurriculum",
        "ExtractNIUlsterScotsResource",
        "ExtractScotlandCfECurriculum",
        "ExtractScotlandSyllabus",
        "ExtractScotlandExamPaper",
        "ExtractScotlandMarkingInstructions",
        "ExtractScotlandGMECurriculum",
        "ExtractScotlandScotsLanguageSpec",
        "ExtractWalesCfWSpec",
        "ExtractCrossNationalUkrainianAssessment",
    )
    for fn_name in expected_fns:
        assert hasattr(b, fn_name), f"Missing compiled BAML function: b.{fn_name}"

    ts_types = (REPO_ROOT / "baml_client_ts/baml_client/types.ts").read_text(encoding="utf-8")
    assert "BritishIslesSubnation" in ts_types
    assert "EnglandPrimaryCurriculumSpec" in ts_types
    assert "ScotlandScotsLanguageSpec" in ts_types
    assert "NIUlsterScotsCurriculumResource" in ts_types


def test_modernized_data_engineering_packages_dlt_cocoindex_and_dagster() -> None:
    assert tuple(int(x) for x in dlt.__version__.split(".")[:2]) >= (1, 30)
    assert tuple(int(x) for x in cocoindex.__version__.split(".")[:2]) >= (1, 3)
    assert tuple(int(x) for x in lancedb.__version__.split(".")[:2]) >= (0, 42)
    assert tuple(int(x) for x in pl.__version__.split(".")[:1]) >= (2,)
    assert STANDARD_BI_SCHEMA_CONTRACT["data_type"] == "freeze"

    # Verify @dlt.source decorated Tier-1 Primary/Secondary/Vernacular DLT sources
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.england.education.national_curriculum import (
        national_curriculum_source,
    )
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.england.education.ncce_learning_graphs import (
        ncce_learning_graphs_source,
    )
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.ni_curriculum import (
        ni_curriculum_source,
    )
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.ulster_scots_ni import (
        ulster_scots_ni_source,
    )
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.scotland.education.curriculum_for_excellence import (
        curriculum_for_excellence_source,
    )
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.scotland.education.scots_curriculum import (
        scots_curriculum_source,
    )

    for src_fn in (
        national_curriculum_source,
        ncce_learning_graphs_source,
        ni_curriculum_source,
        ulster_scots_ni_source,
        curriculum_for_excellence_source,
        scots_curriculum_source,
    ):
        src_obj = src_fn()
        assert hasattr(src_obj, "resources"), f"{src_fn.__name__} did not return a @dlt.source DltSource!"

    # Verify CocoIndex 1.3.1 British Isles & Vernacular apps
    from cocoindex_flows.british_isles.england.education.primary_ks1_ks2_embedding import (
        app as eng_primary_app,
    )
    from cocoindex_flows.british_isles.northern_ireland.education.ulster_scots_embedding import (
        app as ni_uls_app,
    )
    from cocoindex_flows.british_isles.scotland.education.scots_language_embedding import (
        app as sct_sco_app,
    )
    from cocoindex_flows.ciancheiltis.vernacular_factory import VERNACULAR_CONFIG

    assert eng_primary_app is not None
    assert ni_uls_app is not None
    assert sct_sco_app is not None
    vern_slugs = {v.slug for v in VERNACULAR_CONFIG}
    assert {"ni_irish", "scottish_gaelic", "scots", "ulster_scots"} <= vern_slugs

    # Verify Dagster 1.13+ asset graph & Tier-1 RUNNING vs Tier-2 STOPPED schedules
    from orchestration.definitions import defs

    specs = list(defs.resolve_all_asset_specs())
    assert len(specs) >= 200
    sched_map = {s.name: s.default_status for s in (defs.schedules or [])}
    assert sched_map["biep_tier1_english_primary_secondary_daily"] == dg.DefaultScheduleStatus.RUNNING
    assert sched_map["biep_tier1_vernacular_daily"] == dg.DefaultScheduleStatus.RUNNING
    assert sched_map["biep_tier2_foundation_weekly_paused"] == dg.DefaultScheduleStatus.STOPPED


def test_hydrated_packages_and_web_workspace_consolidation() -> None:
    assert set(CANONICAL_SUBNATION_SLUGS.keys()) == {"ie", "eng", "ni", "sct", "wls", "im", "je", "gg"}
    assert len(list_theme_names()) >= 10

    a2ui_pkg = json.loads((REPO_ROOT / "web/packages/a2ui/package.json").read_text(encoding="utf-8"))
    assert a2ui_pkg["name"] == "@cianfhoghlaim/a2ui"

    i18n_pkg = json.loads((REPO_ROOT / "web/packages/ui-kit/i18n/package.json").read_text(encoding="utf-8"))
    assert i18n_pkg["name"] == "@cianfhoghlaim/i18n"

    art_types = (REPO_ROOT / "web/apps/cianfhoghlaim-nua/convex/lc/art.types.ts").read_text(encoding="utf-8")
    assert "baml_client_ts/baml_client/types" in art_types
    assert "baml_client/typescript" not in art_types
