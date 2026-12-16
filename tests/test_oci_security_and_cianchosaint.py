"""Verification tests for OCI Public Snapshot Exporter & Two-Zone Cianchosaint Provenance."""

from __future__ import annotations

from pathlib import Path

from observability.cianchosaint_provenance_service import (
    get_cianchosaint_provenance,
    get_cianchosaint_two_zone_storage,
    get_public_politics_overview,
)
from scripts.export_public_oci_snapshot import export_public_snapshot


def test_public_oci_snapshot_has_zero_vault_leaks(tmp_path: Path) -> None:
    res = export_public_snapshot(output_dir=tmp_path, include_public_osint=True)
    assert res["ok"] is True
    assert res["clearance_scope"] == "PUBLIC"
    assert res["vault_leak_check"].startswith("PASS")
    assert Path(res["duckdb_path"]).exists()
    assert Path(res["json_path"]).exists()
    assert res["catalog_subject_rows"] >= 100


def test_cianchosaint_five_subnation_provenance_and_two_zone_storage() -> None:
    for code in ("ie", "ni", "en", "sc", "wl"):
        prov = get_cianchosaint_provenance(code)
        assert prov["clearance_scope"] == "PUBLIC"
        assert prov["osint_ceiling_enforced"] is True
        assert prov["analyst_review_required"] is True
        assert len(prov["tile_1_source_page"]["regions"]) >= 3
        assert len(prov["tile_4_generated_artifacts"]["items"]) >= 2

    pol = get_public_politics_overview()
    assert pol["clearance_scope"] == "PUBLIC"

    zones = get_cianchosaint_two_zone_storage()
    assert zones["zone_a_public_osint"]["cloud_eligible"] is True
    assert zones["zone_b_airgapped_vault"]["cloud_eligible"] is False
    assert "DO NOT SYNC" in zones["zone_b_airgapped_vault"]["sync_policy"]
