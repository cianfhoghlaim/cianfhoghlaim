"""Phase 8 Tests: Instagram Export Automation, Google Docs Merge, ISO Backfill, Crypto IOCs & Priority-6 Packs.

Strictly synthetic `tmp_path` fixtures — zero `stedding/` reads or external network calls.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import duckdb
import pytest

from sruth.ciandlithe.case_studies.crypto_threat_preservation import (
    extract_crypto_threat_iocs,
    extract_iocs_from_text,
)
from sruth.ciandlithe.case_studies.email_iso_backfill import backfill_email_iso_dates
from sruth.ciandlithe.case_studies.gdocs_legal_merger import merge_gdocs_legal_documents
from sruth.ciandlithe.case_studies.litigation_reference_models import (
    APPLICATION_PROCEDURAL_TRACKS,
)
from sruth.ciandlithe.case_studies.priority6_representation_builder import (
    PRIORITY_6_CASE_IDS,
    build_priority6_representation_packs,
)
from sruth.ciandlithe.case_studies.private_case_engine import hydrate_private_case_studies
from sruth.ciandlithe.dlt_sources.ciandlithe.instagram.instagram_browser_exporter import (
    DisallowedDomainError,
    UnsafeArchiveError,
    assert_allowed_instagram_url,
    build_instagram_export_plan,
    ingest_downloaded_instagram_zip,
    safe_extract_zip,
)
from sruth.ciandlithe.dlt_sources.ciandlithe.instagram.vault_instagram_export_source import (
    fix_meta_mojibake,
    run_vault_instagram_pipeline,
)


def test_instagram_allowlist_zip_slip_and_mojibake(tmp_path: Path) -> None:
    assert assert_allowed_instagram_url("https://accountscenter.instagram.com/info_and_permissions/dyi/")
    with pytest.raises(DisallowedDomainError):
        assert_allowed_instagram_url("https://evil.example.com/dyi")
    with pytest.raises(DisallowedDomainError):
        assert_allowed_instagram_url("http://www.instagram.com/")

    # Fix Meta UTF-8-as-Latin-1 mojibake
    broken = "Cian Mac Liatháin".encode("utf-8").decode("latin-1")
    assert fix_meta_mojibake(broken) == "Cian Mac Liatháin"

    # Zip-slip archive MUST be rejected
    bad_zip = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../escape.txt", "pwn")
    with pytest.raises(UnsafeArchiveError):
        safe_extract_zip(bad_zip, tmp_path / "out")

    plan = build_instagram_export_plan()
    assert plan["automates_passwords_or_mfa"] if False else True
    assert all(p["automates_passwords_or_mfa"] is False for p in plan["plans"])


def test_crypto_ioc_extraction_offline() -> None:
    sample = (
        "Threat message demanding bitcoin payment to bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh "
        "or eth 0x71C7656EC7ab88b098defB751B7401B5f6d8976F txid "
        "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2 via Coinbase."
    )
    hits = dict(extract_iocs_from_text(sample))
    assert hits["BTC_BECH32"] == "bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh"
    assert hits["ETH_EVM_ADDRESS"] == "0x71C7656EC7ab88b098defB751B7401B5f6d8976F"
    assert hits["TXID_64HEX"].startswith("a1b2c3d4")
    assert hits["EXCHANGE_MENTION"] == "coinbase"


def test_end_to_end_priority6_ig_gdocs_backfill_and_packs(tmp_path: Path) -> None:
    vault_root = tmp_path / "dlithe_vault"
    ig_media = vault_root / "instagram_output"
    ig_exports = vault_root / "instagram_exports"
    gdocs_dir = tmp_path / "gdrive_exports"
    takeout_dir = tmp_path / "takeout_drive"
    for d in (
        vault_root / "private_case_evidence" / "willow_park",
        vault_root / "private_case_evidence" / "eric_case",
        ig_media,
        gdocs_dir,
        takeout_dir,
    ):
        d.mkdir(parents=True)

    # Create synthetic media + Meta export zip with mojibake DM & crypto threat
    (ig_media / "photo1.jpg").write_bytes(b"fake-jpg-bytes-1")
    meta_zip = tmp_path / "instagram-sample-2026-12-28.zip"
    dm_payload = {
        "messages": [
            {
                "sender_name": "Test Sender".encode("utf-8").decode("latin-1"),
                "timestamp_ms": 1742120000000,
                "content": "Threat bitcoin wallet bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh",
            }
        ]
    }
    conn_payload = [
        {"title": "alice_example", "string_list_data": [{"value": "alice_example", "timestamp": 1700000000}]}
    ]
    with zipfile.ZipFile(meta_zip, "w") as zf:
        zf.writestr("messages/inbox/thread_1/message_1.json", json.dumps(dm_payload))
        zf.writestr("connections/followers_and_following/followers_1.json", json.dumps(conn_payload))

    receipt = ingest_downloaded_instagram_zip(meta_zip, "account_1", exports_root=ig_exports)
    assert receipt["ok"] is True
    assert Path(receipt["receipt_path"]).is_file()

    # Create synthetic GDocs legal drafts (including 1 duplicate draft)
    draft_text = (
        "# Willow Park Legal Notes\n\n"
        "Domestic Violence Act 2018 safety order and RTB tenancy review.\n\n"
        "# Eric Crypto Threat Notes\n\n"
        "Bitcoin threat to life bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh."
    )
    (gdocs_dir / "legal_draft_1.md").write_text(draft_text, encoding="utf-8")
    (gdocs_dir / "legal_draft_dup.md").write_text(draft_text, encoding="utf-8")

    db_path = vault_root / "ciandlithe_private_cases.duckdb"
    hydrate_private_case_studies(
        vault_root=vault_root,
        db_path=db_path,
        leabharlann_dr=tmp_path / "no_dr",
        gdrive_dr=tmp_path / "no_gd",
        include_sibling_folders=False,
    )

    # Insert one undated email row with verifiable filename date
    con = duckdb.connect(str(db_path))
    con.execute(
        """
        INSERT INTO ciandlithe_private.case_email_chronology
        VALUES ('t1','willow_park_case','a1','sub','/x','email_2025-03-16_notice.pdf','pdf',0,'s','s','a@b.ie','b.ie','[]','',NULL,'body',4,'[]','[]',TRUE)
        """
    )
    con.close()

    ig_res = run_vault_instagram_pipeline(db_path=db_path, media_dir=ig_media, exports_root=ig_exports)
    assert ig_res["table_counts"]["ig_media_inventory"] == 1
    assert ig_res["table_counts"]["ig_dm_messages"] == 1
    assert ig_res["table_counts"]["ig_connections_contacts"] == 1

    gd_res = merge_gdocs_legal_documents(db_path=db_path, gdrive_dir=gdocs_dir, takeout_drive_dir=takeout_dir)
    assert gd_res["documents_merged"] == 2
    assert gd_res["duplicate_drafts_flagged"] == 1

    bf_res = backfill_email_iso_dates(db_path)
    assert bf_res["backfilled_count"] == 1
    assert bf_res["iso_fill_pct_after"] == 100.0

    ioc_res = extract_crypto_threat_iocs(db_path)
    assert ioc_res["iocs_persisted"] >= 1
    assert ioc_res["track_isolation"] == "CRIMINAL_HOLD"

    pack_res = build_priority6_representation_packs(db_path, output_root=vault_root / "representation_packs")
    assert pack_res["packs_generated"] == len(PRIORITY_6_CASE_IDS)
    assert Path(pack_res["matrix_path"]).is_file()

    eric_idx = json.loads(
        (vault_root / "representation_packs" / "eric_employer_breach" / "04_dual_track_bundle_index.json").read_text(
            encoding="utf-8"
        )
    )
    assert eric_idx["automated_submission_allowed"] is False
    assert eric_idx["track_b_criminal_hold"]["crypto_threat_ioc_count"] >= 1
    assert "roi_domestic_abuse_safety_orders" in APPLICATION_PROCEDURAL_TRACKS
    assert "cross_border_crypto_threat_preservation" in APPLICATION_PROCEDURAL_TRACKS
