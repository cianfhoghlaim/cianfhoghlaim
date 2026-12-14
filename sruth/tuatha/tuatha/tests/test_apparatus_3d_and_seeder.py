"""Tests for parametric glTF 2.0 (.glb) Chemistry labware and SpacetimeDB static-data seeder."""

from __future__ import annotations

import struct
from pathlib import Path

from tuatha.asset_generation.apparatus_3d.parametric_gltf import build_chemistry_labware_glbs
from tuatha.stdb_sync.publish_syllabus_static_data import (
    build_chemistry_seed_bundle,
    publish_static_data_bundle,
)


def test_parametric_gltf_writes_valid_glb_headers(tmp_path: Path) -> None:
    glbs = build_chemistry_labware_glbs(tmp_path)
    assert set(glbs.keys()) == {
        "chem.burette_50ml",
        "chem.conical_flask_250ml",
        "chem.pipette_25ml",
        "chem.clamp_stand",
        "chem.white_tile",
    }
    for path in glbs.values():
        raw = path.read_bytes()
        magic, version, total_len = struct.unpack("<III", raw[:12])
        assert magic == 0x46546C67  # b"glTF"
        assert version == 2
        assert total_len == len(raw)


def test_chemistry_seed_bundle_satisfies_gate_g7_and_fk_integrity(tmp_path: Path) -> None:
    manifest_out = tmp_path / "asset_manifest.json"
    bundle = build_chemistry_seed_bundle(
        public_assets_dir=tmp_path,
        manifest_output_path=manifest_out,
    )
    assert manifest_out.exists()

    asset_keys = {row["asset_key"] for row in bundle["asset_manifest_desc"]}
    unit_ids = {row["id"] for row in bundle["syllabus_unit_desc"]}
    chamber_ids = {row["id"] for row in bundle["formative_chamber_desc"]}
    recipe_ids = {row["id"] for row in bundle["experiment_recipe_desc"]}

    for table in ("syllabus_unit_desc", "asset_manifest_desc", "formative_chamber_desc", "apparatus_desc", "experiment_recipe_desc"):
        for row in bundle[table]:
            sha = row["provenance_sha256"]
            assert len(sha) == 64 and all(c in "0123456789abcdef" for c in sha.lower())

    for ap in bundle["apparatus_desc"]:
        assert ap["model_asset_key"] in asset_keys
    for ch in bundle["formative_chamber_desc"]:
        assert ch["syllabus_unit_id"] in unit_ids
    for rec in bundle["experiment_recipe_desc"]:
        assert rec["chamber_id"] in chamber_ids
    for step in bundle["experiment_step_desc"]:
        assert step["recipe_id"] in recipe_ids

    counts = publish_static_data_bundle(bundle, dry_run=True)
    assert counts["apparatus_desc"] == 5
    assert counts["experiment_step_desc"] == 4
