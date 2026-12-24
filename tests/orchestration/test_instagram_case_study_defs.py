"""Offline unit tests for orchestration.defs.1_ingestion.instagram_case_study."""
from __future__ import annotations

import importlib
import json
from pathlib import Path

import dagster as dg
import duckdb
import pytest

from dlt_sources.instagram_profile_case_study import _load_manifests

_ig_defs = importlib.import_module(
    "orchestration.defs.1_ingestion.instagram_case_study"
)
DATASET_NAME = _ig_defs.DATASET_NAME
discover_manifest_paths = _ig_defs.discover_manifest_paths
instagram_case_study_duckdb = _ig_defs.instagram_case_study_duckdb
instagram_case_study_weekly_schedule = _ig_defs.instagram_case_study_weekly_schedule
instagram_discourse_attribution_check = _ig_defs.instagram_discourse_attribution_check
instagram_manifest_sensor = _ig_defs.instagram_manifest_sensor
instagram_party_allowlist = _ig_defs.instagram_party_allowlist
instagram_profile_manifests = _ig_defs.instagram_profile_manifests


def _write_manifest(path: Path, ig_username: str, shortcode: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "ig_username": ig_username,
        "collector_tier": "offline_fixture",
        "access_status": "public_partial",
        "observed_at": "2026-12-24T12:00:00Z",
        "posts": [
            {
                "shortcode": shortcode,
                "posted_at": "2026-12-20T09:00:00Z",
                "caption_text": "Public policy update.",
                "media_type": "image",
                "language": "en",
                "media_items": [
                    {
                        "slide_index": 1,
                        "media_type": "image",
                        "local_path": None,
                        "sha256_hash": None,
                        "visual_description": "Single text card with policy summary.",
                    }
                ],
            }
        ],
        "discourse_records": [
            {
                "source_url": f"https://www.instagram.com/p/{shortcode}/",
                "posted_at": "2026-12-20T09:00:00Z",
                "quoted_text": "Public policy update.",
                "policy_topic": "economy",
                "constitutional_claim_type": "neutral_info",
                "mentioned_entities": ["Senedd"],
                "language": "en",
                "attribution_note": "Direct caption excerpt.",
            }
        ],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_allowlist_asset_loads_verified_parties() -> None:
    ctx = dg.build_asset_context()
    result = instagram_party_allowlist(ctx)
    handles = {t["ig_username"] for t in result["targets"]}
    assert result["count"] >= 20
    assert {"thesnp", "plaidcymruwales", "labourparty"} <= handles


def test_recursive_manifest_discovery_deduplicates_and_sorts(tmp_path: Path) -> None:
    top_level = tmp_path / "snp.json"
    nested = tmp_path / "plaid_cymru" / "manifest.json"
    ignored = tmp_path / "plaid_cymru" / "notes.json"

    _write_manifest(top_level, "snp", "TOP001")
    _write_manifest(nested, "plaid_cymru", "NEST001")
    ignored.write_text("{}", encoding="utf-8")

    found = discover_manifest_paths(tmp_path)
    assert found == sorted([nested, top_level], key=lambda p: str(p))

    loaded = _load_manifests(manifest_dir=tmp_path)
    assert {m["ig_username"] for m in loaded} == {"snp", "plaid_cymru"}


def test_duckdb_asset_merge_and_explicit_nullable_media_columns(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    media_dir = tmp_path / "media"
    db_path = tmp_path / "case_study.duckdb"
    _write_manifest(media_dir / "snp.json", "snp", "SNP001")
    _write_manifest(media_dir / "plaid_cymru" / "manifest.json", "plaid_cymru", "PC001")

    monkeypatch.setenv("OIDEACHAIS_IG_MEDIA_DIR", str(media_dir))
    monkeypatch.setenv("OIDEACHAIS_IG_DUCKDB_PATH", str(db_path))

    manifests_meta = instagram_profile_manifests(dg.build_asset_context())
    assert manifests_meta["count"] == 2

    first = instagram_case_study_duckdb(dg.build_asset_context())
    second = instagram_case_study_duckdb(dg.build_asset_context())
    assert first["counts"]["profiles"] == 2
    assert second["counts"]["profiles"] == 2
    assert second["counts"]["posts"] == 2
    assert second["counts"]["media_items"] == 2
    assert second["counts"]["discourse_records"] == 2

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        cols = {
            row[0]
            for row in con.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = ? AND table_name = 'media_items'
                """,
                [DATASET_NAME],
            ).fetchall()
        }
    finally:
        con.close()

    assert "local_path" in cols
    assert "sha256_hash" in cols


def test_discourse_attribution_check_passes_and_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    media_dir = tmp_path / "media"
    db_path = tmp_path / "case_study.duckdb"
    _write_manifest(media_dir / "snp.json", "snp", "SNP001")

    monkeypatch.setenv("OIDEACHAIS_IG_MEDIA_DIR", str(media_dir))
    monkeypatch.setenv("OIDEACHAIS_IG_DUCKDB_PATH", str(db_path))

    # Missing DB warns cleanly
    missing_res = instagram_discourse_attribution_check()
    assert missing_res.passed is True
    assert missing_res.severity == dg.AssetCheckSeverity.WARN

    # Valid data passes
    instagram_case_study_duckdb(dg.build_asset_context())
    ok_res = instagram_discourse_attribution_check()
    assert ok_res.passed is True
    assert ok_res.metadata["invalid_rows"].value == 0

    # Corrupt one attribution_note -> check fails
    con = duckdb.connect(str(db_path))
    try:
        con.execute(f"UPDATE {DATASET_NAME}.discourse_records SET attribution_note = '   '")
    finally:
        con.close()

    fail_res = instagram_discourse_attribution_check()
    assert fail_res.passed is False
    assert fail_res.severity == dg.AssetCheckSeverity.ERROR
    assert fail_res.metadata["invalid_rows"].value == 1


def test_sensor_cursor_and_schedule_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    monkeypatch.setenv("OIDEACHAIS_IG_MEDIA_DIR", str(media_dir))

    assert instagram_manifest_sensor.default_status == dg.DefaultSensorStatus.STOPPED
    assert instagram_case_study_weekly_schedule.default_status == dg.DefaultScheduleStatus.STOPPED
    assert instagram_case_study_weekly_schedule.cron_schedule == "0 6 * * 1"

    # Empty dir skips
    ctx_empty = dg.build_sensor_context()
    assert isinstance(instagram_manifest_sensor(ctx_empty), dg.SkipReason)

    # First manifest triggers RunRequest and sets cursor
    manifest_file = media_dir / "snp" / "manifest.json"
    _write_manifest(manifest_file, "snp", "SNP001")
    ctx_first = dg.build_sensor_context()
    res_first = instagram_manifest_sensor(ctx_first)
    assert isinstance(res_first, dg.RunRequest)
    first_cursor = ctx_first.cursor
    assert first_cursor

    # Unchanged manifest skips
    ctx_same = dg.build_sensor_context(cursor=first_cursor)
    assert isinstance(instagram_manifest_sensor(ctx_same), dg.SkipReason)

    # Changed manifest triggers again with new cursor
    _write_manifest(manifest_file, "snp", "SNP002")
    ctx_changed = dg.build_sensor_context(cursor=first_cursor)
    res_changed = instagram_manifest_sensor(ctx_changed)
    assert isinstance(res_changed, dg.RunRequest)
    assert ctx_changed.cursor != first_cursor
