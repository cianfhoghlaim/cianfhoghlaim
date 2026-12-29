"""Phase 6 Tests: Multi-Provider Email Ingestion, NLP Discovery Loop & Statistical Case Planner.

Strictly synthetic `tmp_path` fixtures — never reads or mutates `stedding/dlithe_vault/`
and performs zero external network calls.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import duckdb
import pytest

from sruth.ciandlithe.case_studies.case_statistical_planner import (
    compute_case_statistical_estimates,
)
from sruth.ciandlithe.case_studies.email_evidence_loop import (
    run_email_evidence_discovery_loop,
)
from sruth.ciandlithe.case_studies.evidence_nlp_lexicon import (
    build_case_search_lexicon,
)
from sruth.ciandlithe.case_studies.litigation_reference_models import (
    APPLICATION_PROCEDURAL_TRACKS,
)
from sruth.ciandlithe.case_studies.private_case_engine import (
    CURATED_CASE_PROFILES,
    hydrate_private_case_studies,
)
from sruth.ciandlithe.case_studies.vault_cli import STAGES, main as vault_cli_main
from sruth.ciandlithe.case_studies.vault_labeler import compute_limitation_deadlines
from sruth.ciandlithe.cocoindex_flows.ciandlithe.vault.dlithe_vault_exhibits_flow import (
    EMAILS_TABLE_NAME,
    build_vault_emails_flow_spec,
)
from sruth.ciandlithe.dlt_sources.ciandlithe.email.email_browser_exporter import (
    DisallowedDomainError,
    assert_allowed_email_url,
    build_browser_export_plan,
)
from sruth.ciandlithe.dlt_sources.ciandlithe.email.vault_email_accounts_source import (
    ZeroEgressViolationError,
    run_vault_email_pipeline,
)


def _write_synthetic_eml(
    path: Path,
    *,
    subject: str,
    from_addr: str,
    to_addr: str,
    date_hdr: str,
    message_id: str,
    body: str,
    status: str = "",
) -> None:
    headers = [
        f"From: {from_addr}",
        f"To: {to_addr}",
        f"Subject: {subject}",
        f"Date: {date_hdr}",
        f"Message-ID: {message_id}",
        "MIME-Version: 1.0",
        "Content-Type: text/plain; charset=utf-8",
    ]
    if status:
        headers.append(f"Status: {status}")
    path.write_text("\n".join(headers) + "\n\n" + body + "\n", encoding="utf-8")


def _write_synthetic_emlx(path: Path, *, raw_rfc822: bytes, flags: int = 0) -> None:
    plist = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<plist version="1.0"><dict><key>flags</key>'
        f"<integer>{flags}</integer></dict></plist>"
    ).encode("utf-8")
    path.write_bytes(f"{len(raw_rfc822)}\n".encode("ascii") + raw_rfc822 + plist)


def test_curated_case_profiles_cover_all_15_roots_and_fix_qub_path() -> None:
    assert CURATED_CASE_PROFILES["qub_equality_act_nipso"]["rel_roots"] == [
        "private_case_evidence/belfast/qub_disability_advisor_equality_act_breach"
    ]
    required = {
        "belfast_earlscourt_deposit_lockout_psni",
        "qub_equality_act_nipso",
        "belfast_nihe_homelessness_intimidation",
        "belfast_dufferin_avenue",
        "belfast_castle_park",
        "belfast_bangor_repo_tracked",
        "eric_employer_breach",
        "little_collins_case",
        "uog_dean_of_students_and_mgo",
        "ombudsman_ireland_standalone",
        "ucl_dbs_statutory_deadlines",
        "willow_park_case",
        "fleetops_portershed_discriminatory_dismissal",
        "bakersfield_met_police",
        "personal_disability_medical_dossier",
    }
    from sruth.ciandlithe.case_studies.private_case_engine import resolve_case_id_alias

    resolved_required = {resolve_case_id_alias(cid) for cid in required}
    assert resolved_required.issubset(CURATED_CASE_PROFILES.keys())


def test_zero_egress_firewall_and_browser_allowlist(tmp_path: Path) -> None:
    with pytest.raises(ZeroEgressViolationError):
        run_vault_email_pipeline(
            db_path=Path("md:ciandlithe"),
            exports_root=tmp_path / "exports",
        )

    assert assert_allowed_email_url("https://takeout.google.com/settings/takeout/custom/gmail")
    with pytest.raises(DisallowedDomainError):
        assert_allowed_email_url("https://evil.example.com/phish")
    with pytest.raises(DisallowedDomainError):
        assert_allowed_email_url("http://mail.google.com/insecure")

    plan = build_browser_export_plan("gmail", "gmail_personal", compiled_queries=["NI31001306"])
    assert plan["automates_passwords_or_mfa"] is False
    assert plan["hitl_sign_in_required"] is True


def test_end_to_end_tds_ni31001306_discovery_loop_and_stats(tmp_path: Path) -> None:
    vault_root = tmp_path / "dlithe_vault"
    earlscourt_dir = vault_root / "private_case_evidence" / "belfast" / "earlscourt_street"
    qub_dir = vault_root / "private_case_evidence" / "belfast" / "qub_disability_advisor_equality_act_breach"
    earlscourt_dir.mkdir(parents=True)
    qub_dir.mkdir(parents=True)

    # Seed documentary context (without mentioning NI31001306 yet — Pass 1 must discover it!)
    (earlscourt_dir / "incident_note.md").write_text(
        "56 Earlscourt Street, Belfast BT12 7AS. Assault and head injury in September 2024 "
        "treated at Royal Victoria Hospital (RVH). Landlord refused to give the keys to hospital staff. "
        "PSNI issued threat to life notice confirming severe risk in the area.",
        encoding="utf-8",
    )
    (qub_dir / "nipso_status.md").write_text(
        "NIPSO review ongoing regarding QUB disability advisor handling.",
        encoding="utf-8",
    )

    exports_root = vault_root / "email_exports"
    hotmail_dir = exports_root / "hotmail_personal"
    icloud_dir = exports_root / "icloud_personal"
    hotmail_dir.mkdir(parents=True)
    icloud_dir.mkdir(parents=True)

    # Unseen 16 March 2025 TDS NI notice arriving during RVH TBI recovery window (>2000-char body test too)
    long_tail = " " + ("Tenancy escrow dispute record retained. " * 70)
    _write_synthetic_eml(
        hotmail_dir / "tds_2025_03_16.eml",
        subject="Reference: NI31001306 Information about your deposit protection",
        from_addr="TDS Northern Ireland <info@tdsnorthernireland.com>",
        to_addr="Cian Mac Liatháin (Lyons) <cian@hotmail.example>",
        date_hdr="Sun, 16 Mar 2025 10:15:00 +0000",
        message_id="<tds-end-20250316@tdsnorthernireland.com>",
        body=(
            "16 March 2025\nDear Mr Cian Mac Liatháin\n"
            "Deposit Account Number: NI31001306\n"
            "Property Address: 56 Earlscourt Street, Belfast BT12 7AS\n"
            "According to the details provided when the deposit for this tenancy was registered, "
            "the tenancy has now ended. This means that the deposit is no longer protected with TDS Northern Ireland."
            + long_tail
        ),
    )

    # Earlier registration email mentioning ONLY NI31001306 (must be discovered in Pass 2 after harvesting NI31001306!)
    _write_synthetic_eml(
        hotmail_dir / "tds_2024_01_10.eml",
        subject="Your deposit account confirmation",
        from_addr="noreply@example-agent.co.uk",
        to_addr="cian@hotmail.example",
        date_hdr="Wed, 10 Jan 2024 09:00:00 +0000",
        message_id="<tds-reg-20240110@example-agent.co.uk>",
        body="Confirmation certificate generated for account NI31001306. Retain for your records.",
        status="R",
    )

    # Apple Mail .emlx unread message
    emlx_rfc = (
        b"From: housing@belfast.example\r\n"
        b"To: cian@icloud.example\r\n"
        b"Subject: Unrelated newsletter\r\n"
        b"Date: Mon, 01 Apr 2024 08:00:00 +0000\r\n"
        b"Message-ID: <news-1@belfast.example>\r\n\r\n"
        b"Weekly coffee specials in Belfast.\r\n"
    )
    _write_synthetic_emlx(icloud_dir / "12345.emlx", raw_rfc822=emlx_rfc, flags=0)

    # Synthetic iOS SMS SQLite backup (Apple Cocoa ns timestamp for 2025-03-16)
    ios_db = tmp_path / "sms.db"
    scon = sqlite3.connect(str(ios_db))
    scon.execute("CREATE TABLE handle (ROWID INTEGER PRIMARY KEY, id TEXT)")
    scon.execute(
        "CREATE TABLE message (ROWID INTEGER PRIMARY KEY, guid TEXT, text TEXT, date INTEGER, is_from_me INTEGER, service TEXT, handle_id INTEGER)"
    )
    scon.execute("INSERT INTO handle VALUES (1, '+447700900123')")
    # Approx 2025-03-16 in Cocoa seconds (24 yrs + ~74 days) * 1e9
    scon.execute(
        "INSERT INTO message VALUES (1, 'guid-1', 'Still no keys returned for Earlscourt St', ?, 1, 'iMessage', 1)",
        [int(763814400 * 1_000_000_000)],
    )
    scon.commit()
    scon.close()

    db_path = vault_root / "ciandlithe_private_cases.duckdb"
    hydrate_res = hydrate_private_case_studies(
        vault_root=vault_root,
        db_path=db_path,
        leabharlann_dr=tmp_path / "no_dr",
        gdrive_dr=tmp_path / "no_gd",
        include_sibling_folders=False,
    )
    assert hydrate_res["ok"] is True

    email_res = run_vault_email_pipeline(
        db_path=db_path,
        exports_root=exports_root,
        attachments_dir=vault_root / "email_attachments",
        ios_backup_path=ios_db,
        persist_attachments=False,
    )
    assert email_res["ok"] is True

    # Verify full body (>2000 chars) preserved in DuckDB
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        max_len = con.execute(
            "SELECT MAX(body_chars) FROM ciandlithe_private_email.email_messages"
        ).fetchone()[0]
        assert int(max_len) > 2000
    finally:
        con.close()

    lex_res = build_case_search_lexicon(db_path)
    assert lex_res["entities_upserted"] > 10
    assert lex_res["queries_compiled"] > 0

    disc_res = run_email_evidence_discovery_loop(
        db_path,
        case_id="belfast_earlscourt_deposit_lockout_psni",
        max_passes=3,
    )
    assert disc_res["ok"] is True
    assert disc_res["total_hits"] >= 2
    assert disc_res["auto_staged_count"] >= 2
    assert disc_res["incapacity_window_unseen_hits"] >= 1

    # Verify Pass 2 harvested NI31001306 and picked up the earlier registration email
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        subjs = {
            r[0]
            for r in con.execute(
                "SELECT raw_subject FROM ciandlithe_private.email_discovery_hits WHERE case_id = 'belfast_earlscourt_deposit_lockout_psni'"
            ).fetchall()
        }
        assert any("NI31001306" in s for s in subjs)
        assert "Your deposit account confirmation" in subjs
    finally:
        con.close()

    # Verify statistical planner + NIPSO non-stay warning + currency lock
    stats_res = compute_case_statistical_estimates(db_path)
    assert stats_res["ok"] is True
    assert stats_res["reference_only"] is True
    assert stats_res["automated_submission_allowed"] is False
    earl_est = next(
        e for e in stats_res["estimates"] if e["case_id"] == "belfast_earlscourt_deposit_lockout_psni"
    )
    assert earl_est["currency"] == "GBP"
    assert earl_est["track_id"] == "ni_tenancy_deposit_and_unlawful_eviction"
    assert earl_est["nipso_non_stay_warning"] is True
    assert earl_est["discovered_email_hits"] >= 2
    assert earl_est["unseen_incapacity_hits"] >= 1


def test_ni_tenancy_models_limitation_tolling_and_lance_email_spec() -> None:
    assert "ni_tenancy_deposit_and_unlawful_eviction" in APPLICATION_PROCEDURAL_TRACKS
    lim = compute_limitation_deadlines(
        "NI",
        "2024-09-15",
        cause_type="tenancy_deposit",
        date_of_knowledge_iso="2026-12-28",
        incapacity_window_start_iso="2024-09-01",
        incapacity_window_end_iso="2025-06-30",
        nipso_review_active=True,
    )
    assert lim["nipso_non_stay_warning"] is True
    assert "Arts. 48-50" in (lim["incapacity_tolling_note"] or "")
    assert "NON-STAY" in (lim["stop_clock_note"] or "")

    spec = build_vault_emails_flow_spec()
    assert spec["table_name"] == EMAILS_TABLE_NAME
    assert spec["zero_egress_enforced"] is True


def test_vault_cli_new_stages_dry_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for stage in ("email-sync", "extract-lexicon", "discover-emails", "case-stats"):
        assert stage in STAGES
    rc = vault_cli_main(
        [
            "--stage",
            "discover-emails",
            "--vault-root",
            str(tmp_path),
            "--db-path",
            str(tmp_path / "test.duckdb"),
            "--dry-run",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["dry_run"] is True
    assert payload["results"]["discover-emails"]["status"] == "dry_run"
