"""Tests for devolved/oversight DLT sources and intranet_airgap_bootstrap.py CLI."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from sruth.cianchosaint.dlt_sources.cianchosaint.oversight_and_devolved.british_isles_oversight_and_devolved_sources import (
    devolved_and_specialist_forces_resource,
    statutory_oversight_bodies_resource,
    uk_roi_asymmetric_cyber_and_osa_seams_resource,
)
from sruth.cianchosaint.scripts.intranet_airgap_bootstrap import (
    export_bundle_manifest,
    scaffold_tangent,
    validate_overlay,
    verify_airgap,
)


def test_oversight_and_devolved_dlt_sources_close_documented_gaps() -> None:
    forces = list(devolved_and_specialist_forces_resource(use_local_scrapes=True))
    force_ids = {f["source_id"] for f in forces}
    assert {"police_scotland", "mod_police_mdp", "crown_deps_cta_reciprocal"} <= force_ids

    oversight = list(statutory_oversight_bodies_resource(use_local_scrapes=True))
    oversight_ids = {o["source_id"] for o in oversight}
    assert {"fiosru_garda_ombudsman", "poni_ni", "iopc_ew", "npcc_osint_guidance", "jio_cabinet_office"} <= oversight_ids

    seams = list(uk_roi_asymmetric_cyber_and_osa_seams_resource(use_local_scrapes=True))
    assert len(seams) == 3


def test_verify_airgap_and_sha256_manifest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("INTRANET_AIRGAP_MODE", "1")
    monkeypatch.delenv("MOTHERDUCK_TOKEN", raising=False)

    wheelhouse = tmp_path / "wheelhouse"
    wheelhouse.mkdir()
    (wheelhouse / "demo-1.0.0-py3-none-any.whl").write_bytes(b"whl")

    model_file = tmp_path / "gemma-4-test.gguf"
    model_file.write_bytes(b"weights")
    sha = hashlib.sha256(b"weights").hexdigest()
    manifest = tmp_path / "models.json"
    manifest.write_text(json.dumps({"models": [{"filename": model_file.name, "sha256": sha}]}), encoding="utf-8")

    res = verify_airgap(wheelhouse_dir=str(wheelhouse), models_manifest=str(manifest))
    assert res["ready_for_airgap"] is True
    assert res["checks"]["bailo_cloud_model_blocked_in_airgap"] is True


def test_scaffold_tangent_and_validate_overlay(tmp_path: Path) -> None:
    out_dir = tmp_path / "psni_tangent"
    res = scaffold_tangent(
        agency="psni",
        tangent_name="spo_multilocus_triage",
        jurisdiction="NI",
        clearance="RESTRICTED",
        output_dir=out_dir,
    )
    assert len(res["files_created"]) == 8
    overlay_file = out_dir / "intranet_sources_overlay.example.yaml"
    assert overlay_file.is_file()

    validation = validate_overlay(overlay_file)
    assert validation["valid"] is True
    assert validation["agency_slug"] == "psni"

    bom_path = tmp_path / "bom.json"
    bom = export_bundle_manifest(bom_path)
    assert "motherduck" in bom["excluded_cloud_saas"]
    assert bom_path.is_file()
