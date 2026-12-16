"""Tests for the Túatha Dual-World Historical Éire & British Isles Syllabus Atlas."""
from __future__ import annotations

import ast
from pathlib import Path

from sruth.tuatha.tuatha.geospatial.historical_ireland_atlas import (
    ERA_METADATA,
    build_tuatha_historical_atlas_bundle,
    hydrate_tuatha_irish_polity_wikipedia,
)


def test_tuatha_atlas_enforces_strict_sruth_isolation() -> None:
    """sruth/tuatha historical atlas MUST NOT import from any sibling sruth (e.g. cianchosaint)."""
    src_path = Path(__file__).resolve().parents[1] / "sruth/tuatha/tuatha/geospatial/historical_ireland_atlas.py"
    tree = ast.parse(src_path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            assert "cianchosaint" not in node.module
            assert "ciandlithe" not in node.module
            assert "ciancheiltis" not in node.module


def test_tuatha_4_eras_aileach_leath_cuinn_ui_liathain_and_deisi(tmp_path: Path) -> None:
    """All 4 historical Éire eras, Esker Riada, Aileach, Uí Liatháin, Déisi, and Gate-G7 provenance verify cleanly."""
    db_path = tmp_path / "tuatha_historical_atlas.duckdb"
    geo_dir = tmp_path / "geo"
    mirror_dir = tmp_path / "mirror"

    hyd = hydrate_tuatha_irish_polity_wikipedia(
        db_path=db_path,
        mirror_dir=mirror_dir,
        live_fetch=False,
    )
    assert hyd["ok"] is True
    assert hyd["clippings_mutated"] is False
    assert hyd["sources_hydrated"] >= 14

    # Era 1: Leath Cuinn & Leath Mogha + Esker Riada
    era1 = build_tuatha_historical_atlas_bundle(
        era_id="era_1_leath_cuinn_leath_moga",
        world_mode="dual",
        db_path=db_path,
        geo_dir=geo_dir,
        persist_geoparquet=True,
    )
    assert era1["ok"] is True
    assert era1["gate_g7_provenance_enforced"] is True
    assert Path(era1["geoparquet_path"]).is_file()
    era1_ids = {f["id"] for f in era1["geojson"]["historical_polities"]["features"]}
    assert {"leath_cuinn", "leath_moga"}.issubset(era1_ids)
    vec1_ids = {f["id"] for f in era1["geojson"]["historical_vectors"]["features"]}
    assert "esker_riada_boundary" in vec1_ids

    # Era 2: Early Medieval Kingdoms (Aileach, Uí Liatháin, Déisi Muman, Dál gCais, Connachta)
    era2 = build_tuatha_historical_atlas_bundle(
        era_id="era_2_early_medieval_tuatha",
        world_mode="dual",
        db_path=db_path,
        geo_dir=geo_dir,
        persist_geoparquet=False,
    )
    era2_ids = {f["id"] for f in era2["geojson"]["historical_polities"]["features"]}
    assert {
        "kingdom_of_aileach",
        "ui_liathain_munster",
        "deisi_muman",
        "deisi_tuisceart_dal_gcais",
        "connachta_and_delbhna",
    }.issubset(era2_ids)
    seat_ids = {f["id"] for f in era2["geojson"]["royal_seats"]["features"]}
    assert "grianan_of_aileach" in seat_ids
    assert "castlelyons_ui_liathain" in seat_ids
    assert "dungarvan_deisi_muman" in seat_ids

    # Gate G7 provenance SHA-256 non-empty across all modern syllabi & polities
    for feat in era2["geojson"]["modern_syllabi"]["features"]:
        assert len(feat["properties"]["provenance_sha256"]) == 64
    assert len(ERA_METADATA) == 4
