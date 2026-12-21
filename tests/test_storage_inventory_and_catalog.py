"""Tests for storage inventory, 6-subnation provenance catalog, corpus sync CLI, and Dagster factory."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from observability.storage_inventory_service import (
    get_storage_and_lakehouse_map,
    scan_subnation_disk,
)
from observability.syllabus_provenance_service import (
    get_british_isles_subject_catalog,
    get_syllabus_provenance,
)
from scripts.sync_british_isles_corpus_to_lakehouse import (
    scan_corpus_records,
    write_manifest_duckdb,
)


def _load_factory_module():
    path = Path(__file__).resolve().parents[1] / "orchestration" / "defs" / "2_materials" / "british_isles_subject_factory.py"
    spec = importlib.util.spec_from_file_location("british_isles_subject_factory", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_storage_inventory_and_sync_cli_on_synthetic_tree(tmp_path: Path) -> None:
    roi_chem = tmp_path / "republic_of_ireland" / "leaving_certificate" / "chemistry"
    roi_chem.mkdir(parents=True)
    (roi_chem / "lc_chemistry_syllabus_2025.pdf").write_bytes(b"%PDF-1.4 sample")

    ni_gcse = tmp_path / "northern_ireland" / "gcse" / "biology"
    ni_gcse.mkdir(parents=True)
    (ni_gcse / "ccea_gcse_biology_marking_scheme.pdf").write_bytes(b"%PDF-1.4 ms")

    disk = scan_subnation_disk("republic_of_ireland", root=tmp_path)
    assert disk["pdf_count"] == 1
    assert disk["subject_pdf_counts"]["chemistry"] == 1

    smap = get_storage_and_lakehouse_map(include_live_docker=False, downloads_dir=tmp_path)
    assert smap["totals"]["pdf_count"] == 2
    assert len(smap["subnations"]) == 6

    recs = scan_corpus_records(subnation="all", root=tmp_path, compute_hash=True)
    assert len(recs) == 2
    kinds = {r["filename"]: r["doc_kind"] for r in recs}
    assert kinds["lc_chemistry_syllabus_2025.pdf"] == "syllabus"
    assert kinds["ccea_gcse_biology_marking_scheme.pdf"] == "marking_scheme"

    db_file = write_manifest_duckdb(recs, db_path=tmp_path / "manifest.duckdb")
    assert db_file.exists()


def test_complete_six_subnation_catalog_and_cross_border_transfer(tmp_path: Path) -> None:
    cat = get_british_isles_subject_catalog(downloads_dir=tmp_path)
    codes = [s["code"] for s in cat["subnations"]]
    assert codes == ["ie", "ni", "en", "sc", "wl", "im"]

    # Check Tier 1 priority vs Tier 2 transfer
    tiers = {s["code"]: s["tier"] for s in cat["subnations"]}
    assert tiers["ie"] == "tier_1_priority"
    assert tiers["ni"] == "tier_1_priority"
    assert tiers["en"] == "tier_1_priority"
    assert tiers["sc"] == "tier_2_transfer"
    assert tiers["wl"] == "tier_2_transfer"
    assert tiers["im"] == "tier_2_transfer"

    # Cross-subnation provenance for NI A-Level Chemistry & Scotland Higher Chemistry
    ni_chem = get_syllabus_provenance("chemistry", subnation="ni", qualification="a_level")
    assert ni_chem["subnation"] == "ni"
    assert len(ni_chem["transfer_links"]) >= 4

    sc_chem = get_syllabus_provenance("chemistry", subnation="sc", qualification="higher")
    assert sc_chem["subnation"] == "sc"
    assert sc_chem["tile_5_downstream_secondary"]["optional_media_inspiration"]["shippable"] is False


def test_dagster_british_isles_factory_covers_all_six_subnations() -> None:
    keys = _load_factory_module().list_factory_asset_keys()
    assert len(keys) == 6
    assert [k["subnation"] for k in keys] == ["ie", "ni", "en", "sc", "wl", "im"]
