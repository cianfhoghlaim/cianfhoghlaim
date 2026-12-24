"""Offline unit tests for dlt_sources.instagram_profile_case_study."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import dlt
import pytest

from dlt_sources.instagram_profile_case_study import (
    DEFAULT_ALLOWLIST_PATH,
    compute_file_sha256,
    instagram_profile_case_study_source,
    load_party_allowlist,
    normalize_ig_username,
    normalize_profile_manifest,
    validate_discourse_record,
)


def test_load_party_allowlist_includes_snp_and_plaid_cymru() -> None:
    targets = load_party_allowlist(DEFAULT_ALLOWLIST_PATH)
    by_handle = {t.ig_username: t for t in targets}

    assert "thesnp" in by_handle
    assert by_handle["thesnp"].jurisdiction == "SC"
    assert by_handle["thesnp"].party_name == "Scottish National Party"
    assert by_handle["thesnp"].is_allowlisted is True

    assert "plaidcymruwales" in by_handle
    assert by_handle["plaidcymruwales"].jurisdiction == "CY"
    assert "Plaid Cymru" in by_handle["plaidcymruwales"].party_name
    assert by_handle["plaidcymruwales"].is_allowlisted is True

    assert "labourparty" in by_handle
    assert by_handle["labourparty"].jurisdiction == "UK"


def test_load_party_allowlist_filters_and_extra_handles() -> None:
    filtered = load_party_allowlist(
        DEFAULT_ALLOWLIST_PATH,
        handles=["@TheSNP", "plaidcymruwales"],
        extra_handles=["@custom_observer"],
    )
    handles = [t.ig_username for t in filtered]
    assert handles == ["thesnp", "plaidcymruwales", "custom_observer"]
    assert filtered[-1].is_allowlisted is False
    assert filtered[-1].jurisdiction == "unknown"

    sc_only = load_party_allowlist(DEFAULT_ALLOWLIST_PATH, jurisdictions=["sc"])
    assert {t.ig_username for t in sc_only} >= {"thesnp", "scottishgreens"}
    assert all(t.jurisdiction == "SC" for t in sc_only)


def test_normalize_ig_username_rejects_empty() -> None:
    assert normalize_ig_username("  @Plaid_Cymru/ ") == "plaid_cymru"
    with pytest.raises(ValueError, match="empty Instagram handle"):
        normalize_ig_username("   @  ")


def test_manifest_normalization_computes_media_sha256(tmp_path: Path) -> None:
    img_path = tmp_path / "slide1.png"
    img_bytes = b"deterministic-slide-bytes"
    img_path.write_bytes(img_bytes)
    expected_sha = hashlib.sha256(img_bytes).hexdigest()

    targets = load_party_allowlist(handles=["thesnp"])
    allowlist_map = {t.ig_username: t for t in targets}

    manifest = {
        "ig_username": "@TheSNP",
        "collector_tier": "offline_fixture",
        "access_status": "public_partial",
        "observed_at": "2026-12-24T12:00:00Z",
        "gate_note": "Public header visible; full grid requires login.",
        "posts": [
            {
                "shortcode": "ABC123xyz",
                "posted_at": "2026-12-20T09:30:00Z",
                "caption_text": "Energy policy briefing.",
                "media_type": "carousel",
                "language": "en",
                "media_items": [
                    {
                        "slide_index": 1,
                        "media_type": "image",
                        "local_path": str(img_path),
                        "visual_description": "Graphic with headline text on renewable energy grid investment.",
                    }
                ],
            }
        ],
        "discourse_records": [
            {
                "source_url": "https://www.instagram.com/p/ABC123xyz/",
                "posted_at": "2026-12-20T09:30:00Z",
                "quoted_text": "Public investment in grid capacity.",
                "policy_topic": "energy",
                "constitutional_claim_type": "policy_critique",
                "mentioned_entities": ["Scottish Government", "Ofgem"],
                "language": "en",
                "attribution_note": "Direct quote from post caption; topic assigned from text.",
            }
        ],
    }

    profile, posts, media_items, run, discourse = normalize_profile_manifest(
        manifest, allowlist_map=allowlist_map
    )

    assert profile.ig_username == "thesnp"
    assert profile.party_name == "Scottish National Party"
    assert profile.jurisdiction == "SC"
    assert profile.access_status == "public_partial"

    assert len(posts) == 1
    assert posts[0].source_url == "https://www.instagram.com/p/ABC123xyz/"

    assert len(media_items) == 1
    assert media_items[0].sha256_hash == expected_sha
    assert compute_file_sha256(img_path) == expected_sha

    assert run.collector_tier == "offline_fixture"
    assert run.access_status == "public_partial"
    assert run.posts_captured == 1
    assert run.media_items_captured == 1
    assert run.gate_note == "Public header visible; full grid requires login."

    assert len(discourse) == 1
    assert discourse[0].policy_topic == "energy"
    assert discourse[0].constitutional_claim_type == "policy_critique"
    row = discourse[0].to_dlt_row()
    assert json.loads(row["mentioned_entities_json"]) == ["Scottish Government", "Ofgem"]


def test_login_gated_manifest_records_zero_posts_cleanly() -> None:
    manifest = {
        "ig_username": "plaid_cymru",
        "collector_tier": "browser_public_dom",
        "access_status": "login_gated",
        "observed_at": "2026-12-24T13:00:00Z",
        "gate_note": "Instagram login modal blocked unauthenticated profile grid.",
        "posts": [],
    }
    profile, posts, media_items, run, discourse = normalize_profile_manifest(manifest)

    assert profile.access_status == "login_gated"
    assert posts == []
    assert media_items == []
    assert discourse == []
    assert run.access_status == "login_gated"
    assert run.posts_captured == 0
    assert run.media_items_captured == 0


def test_validate_discourse_record_rejects_invalid_fields() -> None:
    base = {
        "source_url": "https://www.instagram.com/p/XYZ/",
        "ig_username": "plaid_cymru",
        "quoted_text": "Statement about health funding.",
        "policy_topic": "health",
        "constitutional_claim_type": "devolution_expansion",
        "language": "cy",
        "attribution_note": "Quoted verbatim from public post caption.",
    }
    rec = validate_discourse_record(base)
    assert rec.language == "cy"

    with pytest.raises(ValueError, match="policy_topic"):
        validate_discourse_record({**base, "policy_topic": "propaganda"})

    with pytest.raises(ValueError, match="constitutional_claim_type"):
        validate_discourse_record({**base, "constitutional_claim_type": "threat"})

    with pytest.raises(ValueError, match="language"):
        validate_discourse_record({**base, "language": "xx"})

    with pytest.raises(ValueError, match="attribution_note"):
        validate_discourse_record({**base, "attribution_note": ""})


def test_dlt_source_idempotent_merge_keys(tmp_path: Path) -> None:
    manifest_file = tmp_path / "snp.json"
    manifest = {
        "ig_username": "snp",
        "collector_tier": "offline_fixture",
        "access_status": "public_complete",
        "observed_at": "2026-12-24T12:00:00Z",
        "posts": [
            {
                "shortcode": "POST001",
                "posted_at": "2026-12-21T10:00:00Z",
                "caption_text": "Healthcare update.",
                "media_type": "image",
                "language": "en",
                "media_items": [
                    {
                        "slide_index": 1,
                        "media_type": "image",
                        "sha256_hash": "a" * 64,
                        "visual_description": "Single photo of press briefing podium.",
                    }
                ],
            }
        ],
        "discourse_records": [
            {
                "source_url": "https://www.instagram.com/p/POST001/",
                "posted_at": "2026-12-21T10:00:00Z",
                "quoted_text": "NHS waiting times statement.",
                "policy_topic": "health",
                "constitutional_claim_type": "neutral_info",
                "mentioned_entities": ["NHS Scotland"],
                "language": "en",
                "attribution_note": "Direct caption excerpt.",
            }
        ],
    }
    manifest_file.write_text(json.dumps(manifest), encoding="utf-8")

    db_path = tmp_path / "case_study.duckdb"
    pipeline = dlt.pipeline(
        pipeline_name="test_ig_case_study",
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name="ig_case_study",
        pipelines_dir=str(tmp_path / "dlt_state"),
    )

    source_a = instagram_profile_case_study_source(manifest_dir=tmp_path)
    pipeline.run(source_a)
    source_b = instagram_profile_case_study_source(manifest_dir=tmp_path)
    pipeline.run(source_b)

    with pipeline.sql_client() as client:
        for table in ("profiles", "posts", "media_items", "ingestion_runs", "discourse_records"):
            row = client.execute_sql(f"SELECT COUNT(*) FROM {table}")[0]
            assert row[0] == 1, f"Expected idempotent row count 1 for {table}, got {row[0]}"
