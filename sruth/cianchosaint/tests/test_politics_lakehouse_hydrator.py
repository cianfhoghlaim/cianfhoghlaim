"""Unit tests for centralized tri-jurisdictional political DuckDB hydrator."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
from sruth.cianchosaint.dlt_sources.cianchosaint.politics_lakehouse_hydrator import (
    SCHEMA_NAME,
    hydrate_politics_lakehouse,
    infer_political_jurisdiction,
)


def test_infer_political_jurisdiction() -> None:
    assert infer_political_jurisdiction("galway_by_election_media_analysis.pdf") == "IE"
    assert infer_political_jurisdiction("gavin_robinson_dup_power_analysis.pdf") == "NI"
    assert infer_political_jurisdiction("clacton_farage_reform_refusal.pdf") == "ENG"
    assert infer_political_jurisdiction("sturgeon_political_history_research_plan.pdf") == "SC"
    assert infer_political_jurisdiction("british_isles_devolution.pdf") == "BI_SHARED"


def test_hydrate_politics_lakehouse_idempotent_and_readonly(tmp_path: Path) -> None:
    fake_lb = tmp_path / "leabharlann_politics"
    fake_lb.mkdir()
    (fake_lb / "galway_west_election.pdf").write_bytes(b"%PDF-1.4 galway")
    (fake_lb / "gavin_robinson_dup.pdf").write_bytes(b"%PDF-1.4 dup")
    (fake_lb / "clacton_farage_reform.pdf").write_bytes(b"%PDF-1.4 reform")
    (fake_lb / "british_isles_devolution.pdf").write_bytes(b"%PDF-1.4 bi")

    before_listing = sorted((p.name, p.read_bytes()) for p in fake_lb.iterdir())

    manifest = tmp_path / ".gdrive_manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "version": 1,
                "docs": {
                    "1f9kDjn8bZ5UH3MMxf_IDiZvJ9_mma37hKZvQ6_JMK3E": {
                        "doc_id": "1f9kDjn8bZ5UH3MMxf_IDiZvJ9_mma37hKZvQ6_JMK3E",
                        "title": "Northern Ireland Fiscal Devolution Case",
                        "modified_time": "2026-10-30T12:00:00Z",
                        "web_view_link": "https://docs.google.com/document/d/1f9kDjn8bZ5UH3MMxf_IDiZvJ9_mma37hKZvQ6_JMK3E/edit",
                        "local_path": "",
                        "sha256": "abc123",
                    },
                    "non_political_scratchpad": {
                        "doc_id": "non_political_scratchpad",
                        "title": "Grocery List",
                        "modified_time": "2026-12-01T12:00:00Z",
                    },
                },
            }
        ),
        encoding="utf-8",
    )

    db_path = tmp_path / "politics.duckdb"
    # Seed a pre-existing table to verify preservation
    with duckdb.connect(str(db_path)) as con:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA_NAME}")
        con.execute(f"CREATE TABLE {SCHEMA_NAME}.political_parties_master (party_id VARCHAR PRIMARY KEY)")
        con.execute(f"INSERT INTO {SCHEMA_NAME}.political_parties_master VALUES ('dup')")

    res1 = hydrate_politics_lakehouse(
        duckdb_path=db_path,
        leabharlann_dir=fake_lb,
        gdrive_manifest_path=manifest,
    )
    res2 = hydrate_politics_lakehouse(
        duckdb_path=db_path,
        leabharlann_dir=fake_lb,
        gdrive_manifest_path=manifest,
    )
    assert res1["counts"] == res2["counts"]
    assert res1["counts"]["political_parties_master"] == 1
    assert res1["counts"]["political_document_provenance"] == 5
    assert res1["counts"]["political_advisors"] == 4
    assert res1["counts"]["political_funders_and_interests"] == 9
    assert res1["counts"]["political_events_and_elections"] == 18

    # Assert valid cross-links in political_events_and_elections
    with duckdb.connect(str(db_path), read_only=True) as con:
        valid_ids = {
            r[0]
            for r in con.execute(
                f"SELECT doc_id FROM {SCHEMA_NAME}.political_document_provenance"
            ).fetchall()
        }
        linked_rows = con.execute(
            f"SELECT event_id, linked_doc_ids_json FROM {SCHEMA_NAME}.political_events_and_elections"
        ).fetchall()
        event_ids = {eid for eid, _ in linked_rows}
        assert "evt_1973_joint_eec_weighted_votes" in event_ids
        assert "evt_2011_uk_cameron_psn_vpn" in event_ids
        assert "evt_2026_galway_roi_cni_ransom_resilience" in event_ids
        assert "evt_2027_liverpool_council_election" in event_ids
        for _eid, raw in linked_rows:
            for did in json.loads(raw):
                assert did in valid_ids

    # Assert source directory completely untouched
    after_listing = sorted((p.name, p.read_bytes()) for p in fake_lb.iterdir())
    assert after_listing == before_listing
