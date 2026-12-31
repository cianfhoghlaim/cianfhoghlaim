"""Sprint 3 tests: DuckLake schema materialization + structured road_forensics_ontology checks."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import duckdb

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

_ROAD_SAFETY_DIR = Path(__file__).resolve().parents[1] / "dlt_sources" / "road_safety"


def _load_ducklake_schemas():
    mod_name = "cianchosaint_road_ducklake_schemas"
    spec = importlib.util.spec_from_file_location(mod_name, _ROAD_SAFETY_DIR / "ducklake_schemas.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


_dl = _load_ducklake_schemas()


def test_materialize_road_risk_duckdb_offline_end_to_end(tmp_path: Path) -> None:
    db_file = tmp_path / "road_risk_test.duckdb"
    summary = _dl.materialize_road_risk_duckdb(
        db_file,
        local_only=True,
        valid_ts="2026-12-20T21:00:00Z",
    )

    assert summary.namespaces == ("ie", "ni", "eng", "bi_shared")
    assert summary.entity_scope == "H3_HEXAGON"
    assert summary.pii_columns_present is False
    assert summary.counts_by_table[_dl.TABLE_IE] >= 1
    assert summary.counts_by_table[_dl.TABLE_NI] >= 1
    assert summary.counts_by_table[_dl.TABLE_ENG] >= 1
    assert summary.counts_by_table[_dl.TABLE_BI_SHARED] == 3

    con = duckdb.connect(str(db_file), read_only=True)
    try:
        rows = con.execute(
            f"""
            SELECT jurisdiction, native_crs_epsg, elevation_mask_applied,
                   signal_phasing_mode, entity_scope, risk_band
            FROM {_dl.TABLE_BI_SHARED}
            ORDER BY jurisdiction
            """
        ).fetchall()
    finally:
        con.close()

    by_jur = {r[0]: r for r in rows}
    assert by_jur["IE"][1] == 2157
    assert by_jur["IE"][3] == "ROI_DIRECT_RED_TO_GREEN"
    assert by_jur["NI"][1] == 29903
    assert by_jur["NI"][3] == "UK_NI_RED_AMBER_2S"
    assert by_jur["ENG"][1] == 27700
    assert by_jur["ENG"][2] is True  # bridge deck masked
    assert all(r[4] == "H3_HEXAGON" for r in rows)
    assert all(r[5] in {"LOW", "MODERATE", "HIGH", "CRITICAL"} for r in rows)


def test_road_forensics_ontology_structured_schema_contains_optional_fields() -> None:
    from schemas_src import extractors, types

    assert hasattr(types, "SignalPhasingMode")
    assert hasattr(types, "RoadHarmRiskBand")
    obs_cls = getattr(types, "RoadForensicsObservation", None)
    assert obs_cls is not None
    fields = obs_cls.model_fields
    for field_name in (
        "h3_res9_cell",
        "native_crs_epsg",
        "structural_mask_applied",
        "signal_phasing_mode",
        "road_harm_risk_band",
    ):
        assert field_name in fields, f"Missing expected field on RoadForensicsObservation: {field_name}"

    assert hasattr(extractors, "ExtractRoadForensicsObservation")
