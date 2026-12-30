"""Phase 7 Tests: Duck Triad Control Pane, Visualiser, Guarded SQL Analyser & Marimo Suite.

Strictly synthetic `tmp_path` fixtures — never reads or mutates `stedding/dlithe_vault/`
and performs zero external network calls.
"""
from __future__ import annotations

import py_compile
from pathlib import Path

import pytest

from sruth.ciandlithe.case_studies.case_statistical_planner import (
    compute_case_statistical_estimates,
)
from sruth.ciandlithe.case_studies.ciandlithe_duck_triad import (
    ANALYSER_SQL_PRESETS,
    CIANDLITHE_MARIMO_NOTEBOOKS,
    GuardedSqlError,
    build_case_visualiser_payload,
    execute_guarded_vault_sql,
    get_control_pane_snapshot,
    run_private_self_healing_flight,
    validate_guarded_sql,
)
from sruth.ciandlithe.case_studies.evidence_nlp_lexicon import build_case_search_lexicon
from sruth.ciandlithe.case_studies.private_case_engine import hydrate_private_case_studies

REPO_ROOT = Path(__file__).resolve().parents[3]


def _seed_synthetic_vault(tmp_path: Path) -> Path:
    vault_root = tmp_path / "dlithe_vault"
    earl = vault_root / "private_case_evidence" / "belfast" / "earlscourt_street"
    qub = vault_root / "private_case_evidence" / "belfast" / "qub_disability_advisor_equality_act_breach"
    earl.mkdir(parents=True)
    qub.mkdir(parents=True)
    (earl / "note.md").write_text(
        "56 Earlscourt Street, Belfast BT12 7AS. NI31001306 deposit dispute. RVH TBI September 2024.",
        encoding="utf-8",
    )
    (qub / "nipso.md").write_text("NIPSO review regarding QUB disability advisor.", encoding="utf-8")

    db_path = vault_root / "ciandlithe_private_cases.duckdb"
    hydrate_private_case_studies(
        vault_root=vault_root,
        db_path=db_path,
        leabharlann_dr=tmp_path / "no_dr",
        gdrive_dr=tmp_path / "no_gd",
        include_sibling_folders=False,
    )
    build_case_search_lexicon(db_path)
    compute_case_statistical_estimates(db_path)
    return db_path


def test_guarded_sql_blocks_mutations_and_remote_uris() -> None:
    assert validate_guarded_sql("SELECT 1;") == "SELECT 1"
    for bad in (
        "DROP TABLE ciandlithe_private.case_studies_catalog",
        "ATTACH '/tmp/x.db' AS x",
        "COPY (SELECT 1) TO '/tmp/x.parquet'",
        "SELECT * FROM 's3://bucket/file.parquet'",
        "SELECT * FROM read_parquet('https://evil.example.com/a.parquet')",
        "SELECT * FROM md:cianfhoghlaim.main.foo",
        "SELECT 1; SELECT 2",
    ):
        with pytest.raises(GuardedSqlError):
            validate_guarded_sql(bad)


def test_self_healing_flight_control_pane_visualiser_and_sql(tmp_path: Path) -> None:
    db_path = _seed_synthetic_vault(tmp_path)
    snap_dir = tmp_path / "snaps"

    flight = run_private_self_healing_flight(
        db_path,
        heal=True,
        export_private_snapshots=True,
        snapshots_dir=snap_dir,
    )
    assert flight["ok"] is True
    assert flight["checks_total"] == 12
    assert flight["zero_egress_verified"] is True
    assert flight["cloud_calls"] == 0
    assert (snap_dir / "private-flight-explainer.v1.json").is_file()
    assert len(flight["exported_parquets"]) >= 4

    cp = get_control_pane_snapshot(db_path, snapshots_dir=snap_dir, skip_probe=True)
    assert cp["ok"] is True
    assert cp["custody_summary"]["status"] == "VERIFIED"
    assert cp["totals"]["cases"] >= 2
    assert len(cp["marimo_notebooks"]) >= 6

    vis = build_case_visualiser_payload(db_path, umbrella_group="belfast_ni_umbrella")
    assert vis["ok"] is True
    assert len(vis["graph_nodes"]) > 0
    assert len(vis["coverage_matrix"]) > 0

    sql_res = execute_guarded_vault_sql(db_path, ANALYSER_SQL_PRESETS[0]["sql"], max_rows=50)
    assert sql_res["ok"] is True
    assert sql_res["read_only"] is True
    assert sql_res["row_count"] >= 2

    join_res = execute_guarded_vault_sql(db_path, ANALYSER_SQL_PRESETS[1]["sql"], max_rows=50)
    assert join_res["ok"] is True
    assert "cohort_name" in join_res["columns"]


def test_all_6_ciandlithe_marimo_notebooks_compile() -> None:
    assert len(CIANDLITHE_MARIMO_NOTEBOOKS) >= 6
    for nb in CIANDLITHE_MARIMO_NOTEBOOKS:
        nb_path = REPO_ROOT / nb["rel_path"]
        assert nb_path.is_file(), f"Missing notebook: {nb_path}"
        py_compile.compile(str(nb_path), doraise=True)
