"""Offline tests for `orchestration.defs.2_materials.unified_party_evidence`."""

import importlib
import json
from pathlib import Path

import dagster as dg
import duckdb


def _load_mod():
    return importlib.import_module("orchestration.defs.2_materials.unified_party_evidence")


def test_unified_party_evidence_asset_and_check_offline(tmp_path: Path, monkeypatch) -> None:
    mod = _load_mod()
    media_dir = tmp_path / "instagram_media"
    snp_dir = media_dir / "thesnp"
    snp_dir.mkdir(parents=True)
    manifest = {
        "ig_username": "thesnp",
        "display_name": "The SNP",
        "observed_at": "2026-12-24T12:00:00Z",
        "posts": [
            {
                "post_id": "p1",
                "shortcode": "ABC123",
                "source_url": "https://www.instagram.com/p/ABC123/",
                "caption_text": "Scottish public services and renewable energy investment.",
                "posted_at": "2026-12-20T10:00:00Z",
                "language": "en",
            }
        ],
    }
    (snp_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    out_db = tmp_path / "unified_party_evidence.duckdb"
    monkeypatch.setenv("OIDEACHAIS_IG_MEDIA_DIR", str(media_dir))
    monkeypatch.setenv("OIDEACHAIS_DEEP_RESEARCH_DUCKDB_PATH", str(tmp_path / "missing.duckdb"))
    monkeypatch.setenv("OIDEACHAIS_PARTY_EVIDENCE_DUCKDB_PATH", str(out_db))

    ctx = dg.build_asset_context()
    result = mod.unified_party_evidence_duckdb(ctx)

    assert out_db.is_file()
    assert result["instagram_manifests_loaded"] == 1
    assert result["counts"]["party_registry"] >= 1
    assert result["counts"]["party_evidence_items"] >= 1
    assert result["views"] == [
        "party_evidence.v_party_subnation_coverage",
        "party_evidence.v_party_topic_distribution",
    ]

    check_result = mod.unified_party_evidence_clearance_check()
    assert check_result.passed is True

    conn = duckdb.connect(str(out_db), read_only=True)
    try:
        rows = conn.execute(
            "SELECT COUNT(*) FROM party_evidence.v_party_subnation_coverage"
        ).fetchone()
        assert rows is not None and int(rows[0]) >= 1
    finally:
        conn.close()
