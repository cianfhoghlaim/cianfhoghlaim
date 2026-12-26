"""Phase 5 verification tests: Dual-Track Bundle Exporters (6.3) & Full-Stack Contracts (6.1, 6.2).

Strictly offline, isolated in-memory DuckDB + tmp_path tests. Zero stedding/ access.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import pytest

from sruth.ciandlithe.case_studies.bundle_exporters import (
    export_ni_order24_bundle,
    export_sealed_criminal_referral_pack,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def _build_fixture_db() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:")
    con.execute("CREATE SCHEMA ciandlithe_private")
    con.execute(
        """
        CREATE TABLE ciandlithe_private.case_evidence_artifacts (
            artifact_id VARCHAR,
            case_id VARCHAR,
            sub_folder VARCHAR,
            file_name VARCHAR,
            source_path VARCHAR,
            sha256 VARCHAR,
            modality VARCHAR,
            file_ext VARCHAR,
            file_size_bytes BIGINT,
            page_count INTEGER,
            legacy_label VARCHAR,
            origin_source VARCHAR,
            indexed_at_utc VARCHAR
        )
        """
    )
    con.execute(
        """
        CREATE TABLE ciandlithe_private.case_local_llm_analyses (
            analysis_id VARCHAR,
            case_id VARCHAR,
            artifact_id VARCHAR,
            track_isolation VARCHAR,
            privilege_class VARCHAR,
            safety_hold BOOLEAN,
            poi_redaction_tier VARCHAR,
            asserted_event_date_iso VARCHAR,
            origin_source VARCHAR,
            analyzed_at_utc VARCHAR
        )
        """
    )
    con.execute(
        """
        CREATE TABLE ciandlithe_private.case_custody_ledger (
            custody_id VARCHAR,
            artifact_id VARCHAR,
            sha256 VARCHAR,
            prev_entry_hash VARCHAR,
            entry_hash VARCHAR,
            recorded_at_utc VARCHAR
        )
        """
    )

    artifacts = [
        ("art-disc-1", "CASE-1", "medical", "gp_letter_2024.pdf", "/v/gp.pdf", "aaa111", "pdf", ".pdf", 1024, 2, "", "own_record", "2026-01-01T00:00:00Z"),
        ("art-disc-2", "CASE-1", "emails", "hr_email_2024.html", "/v/hr.html", "bbb222", "email", ".html", 512, 1, "", "own_record", "2026-01-01T00:00:00Z"),
        ("art-lpp-1", "CASE-1", "legal", "counsel_advice_secret.pdf", "/v/lpp.pdf", "ccc333", "pdf", ".pdf", 2048, 5, "", "own_record", "2026-01-01T00:00:00Z"),
        ("art-lit-1", "CASE-1", "legal", "expert_draft_litigation.pdf", "/v/lit.pdf", "ddd444", "pdf", ".pdf", 2048, 4, "", "own_record", "2026-01-01T00:00:00Z"),
        ("art-wp-1", "CASE-1", "legal", "settlement_without_prejudice.pdf", "/v/wp.pdf", "eee555", "pdf", ".pdf", 1024, 2, "", "own_record", "2026-01-01T00:00:00Z"),
        ("art-crim-1", "CASE-1", "criminal", "secret_police_statement.opus", "/v/crim.opus", "fff666", "audio", ".opus", 4096, 0, "", "own_record", "2026-01-01T00:00:00Z"),
        ("art-safe-1", "CASE-1", "safety", "safeguarding_hold_note.pdf", "/v/safe.pdf", "ggg777", "pdf", ".pdf", 512, 1, "", "own_record", "2026-01-01T00:00:00Z"),
        ("art-opp-1", "CASE-1", "discovery", "opponent_order24_disclosed.pdf", "/v/opp.pdf", "hhh888", "pdf", ".pdf", 3072, 10, "OPPONENT_DISCOVERY", "OPPONENT_DISCOVERY", "2026-01-01T00:00:00Z"),
    ]
    con.executemany(
        "INSERT INTO ciandlithe_private.case_evidence_artifacts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        artifacts,
    )

    analyses = [
        ("an-1", "CASE-1", "art-disc-1", "SHARED_FACT", "NONE", False, "STANDARD", "2024-01-10", "own_record", "2026-01-02T00:00:00Z"),
        ("an-2", "CASE-1", "art-disc-2", "CIVIL_ONLY", "NONE", False, "STANDARD", "2024-02-15", "own_record", "2026-01-02T00:00:00Z"),
        ("an-3", "CASE-1", "art-lpp-1", "CIVIL_ONLY", "LPP", False, "HIGH", "2024-03-01", "own_record", "2026-01-02T00:00:00Z"),
        ("an-4", "CASE-1", "art-lit-1", "CIVIL_ONLY", "LITIGATION", False, "HIGH", "2024-03-05", "own_record", "2026-01-02T00:00:00Z"),
        ("an-5", "CASE-1", "art-wp-1", "CIVIL_ONLY", "WITHOUT_PREJUDICE", False, "HIGH", "2024-03-10", "own_record", "2026-01-02T00:00:00Z"),
        ("an-6", "CASE-1", "art-crim-1", "CRIMINAL_HOLD", "NONE", False, "HIGH", "2024-04-01", "own_record", "2026-01-02T00:00:00Z"),
        ("an-7", "CASE-1", "art-safe-1", "SHARED_FACT", "NONE", True, "HIGH", "2024-04-02", "own_record", "2026-01-02T00:00:00Z"),
        ("an-8", "CASE-1", "art-opp-1", "OPPONENT_DISCOVERY", "NONE", False, "STANDARD", "2024-04-05", "OPPONENT_DISCOVERY", "2026-01-02T00:00:00Z"),
    ]
    con.executemany(
        "INSERT INTO ciandlithe_private.case_local_llm_analyses VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        analyses,
    )

    custody = [
        ("c-1", "art-disc-1", "aaa111", "0" * 64, "h1" * 32, "2026-01-01T00:00:01Z"),
        ("c-2", "art-crim-1", "fff666", "h1" * 32, "h2" * 32, "2026-01-01T00:00:02Z"),
    ]
    con.executemany(
        "INSERT INTO ciandlithe_private.case_custody_ledger VALUES (?, ?, ?, ?, ?, ?)",
        custody,
    )
    return con


# ── Task 6.3: Dual-Track Bundle Exporters ────────────────────────────────────


def test_order24_bundle_separation_bates_and_criminal_exclusion(tmp_path: Path) -> None:
    con = _build_fixture_db()
    receipt = export_ni_order24_bundle(con, "CASE-1", tmp_path / "order24", bates_prefix="CL-NI-")

    assert receipt.ok is True
    assert receipt.auto_submitted is False
    assert receipt.analyst_review_required is True
    assert receipt.implied_undertaking_notice is True
    assert receipt.part1_count == 3  # art-disc-1, art-disc-2, art-opp-1
    assert receipt.part2_count == 3  # art-lpp-1, art-lit-1, art-wp-1
    assert receipt.excluded_criminal_hold_count == 1  # art-crim-1
    assert receipt.excluded_safety_hold_count == 1  # art-safe-1
    assert len(receipt.manifest_sha256) == 64

    manifest_text = Path(receipt.manifest_path).read_text(encoding="utf-8")
    md_text = Path(receipt.markdown_path).read_text(encoding="utf-8")
    manifest = json.loads(manifest_text)

    assert manifest["auto_submitted"] is False
    assert manifest["analyst_review_required"] is True
    assert manifest["implied_undertaking_notice"] is True

    # Deterministic sequential Bates numbering on Part I
    bates = [item["bates_number"] for item in manifest["part1_disclosed"]]
    assert bates == ["CL-NI-0001", "CL-NI-0002", "CL-NI-0003"]

    # Part II contains only privileged classes
    part2_classes = {item["privilege_class"] for item in manifest["part2_privileged"]}
    assert part2_classes == {"LPP", "LITIGATION", "WITHOUT_PREJUDICE"}

    # Zero leakage of CRIMINAL_HOLD or safety_hold items into manifest or markdown
    for forbidden in ("art-crim-1", "secret_police_statement.opus", "fff666", "art-safe-1", "safeguarding_hold_note.pdf", "ggg777"):
        assert forbidden not in manifest_text
        assert forbidden not in md_text


def test_order24_bundle_withhold_part2_descriptions(tmp_path: Path) -> None:
    con = _build_fixture_db()
    receipt = export_ni_order24_bundle(
        con,
        "CASE-1",
        tmp_path / "order24_redacted",
        include_part2_descriptions=False,
    )
    manifest = json.loads(Path(receipt.manifest_path).read_text(encoding="utf-8"))
    for item in manifest["part2_privileged"]:
        assert item["description"] == "[DESCRIPTION WITHHELD — PRIVILEGED]"


def test_sealed_criminal_referral_pack_isolation_and_custody(tmp_path: Path) -> None:
    con = _build_fixture_db()
    receipt = export_sealed_criminal_referral_pack(con, "CASE-1", tmp_path / "criminal")

    assert receipt.ok is True
    assert receipt.auto_submitted is False
    assert receipt.analyst_review_required is True
    assert receipt.implied_undertaking_notice is True
    assert receipt.included_count == 3  # art-disc-1 (SHARED_FACT), art-crim-1 (CRIMINAL_HOLD), art-safe-1 (SHARED_FACT)
    assert receipt.excluded_opponent_discovery_count == 1  # art-opp-1
    assert receipt.excluded_privileged_count == 3  # art-lpp-1, art-lit-1, art-wp-1
    assert receipt.excluded_other_count == 1  # art-disc-2 (CIVIL_ONLY)

    manifest_text = Path(receipt.manifest_path).read_text(encoding="utf-8")
    md_text = Path(receipt.markdown_path).read_text(encoding="utf-8")
    manifest = json.loads(manifest_text)

    assert manifest["one_way_sealed"] is True
    assert manifest["auto_submitted"] is False
    assert manifest["implied_undertaking_notice"] is True
    assert manifest["custody_verification"]["status"] == "verified"
    assert manifest["custody_verification"]["chain_links_valid"] is True
    assert manifest["custody_verification"]["broken_links"] == 0

    included_tracks = {item["track_isolation"] for item in manifest["items"]}
    assert included_tracks.issubset({"CRIMINAL_HOLD", "SHARED_FACT"})

    # Zero leakage of OPPONENT_DISCOVERY or privileged civil strategy
    for forbidden in (
        "art-opp-1",
        "opponent_order24_disclosed.pdf",
        "hhh888",
        "art-lpp-1",
        "counsel_advice_secret.pdf",
        "ccc333",
        "art-lit-1",
        "expert_draft_litigation.pdf",
        "ddd444",
        "art-wp-1",
        "settlement_without_prejudice.pdf",
        "eee555",
    ):
        assert forbidden not in manifest_text
        assert forbidden not in md_text


# ── Tasks 6.1 & 6.2: Full-Stack Contracts ────────────────────────────────────


def test_task_6_1_codegen_a2ui_and_convex_schema_contracts() -> None:
    codegen = (REPO_ROOT / "scripts/schema-codegen/index.ts").read_text(encoding="utf-8")
    assert '"ciandlithe"' in codegen or "'ciandlithe'" in codegen
    assert "--domain" in codegen

    a2ui_index = (REPO_ROOT / "web/packages/a2ui/src/index.ts").read_text(encoding="utf-8")
    for card in (
        "ClaimElementCard",
        "DisabilityHarmCard",
        "DamagesBracketCard",
        "LimitationCountdownCard",
        "CustodyManifestCard",
    ):
        assert card in a2ui_index, f"Missing A2UI card export: {card}"

    convex_schema = (REPO_ROOT / "web/packages/db/convex/schema.ts").read_text(encoding="utf-8")
    assert "ciandlithePublicStatutes" in convex_schema
    assert "ciandlitheDamagesBrackets" in convex_schema
    # Ensure NO table definitions for private_vault or dlithe_vault exist in defineTable(...)
    table_defs = re.findall(r"^\s*([a-zA-Z0-9_]+)\s*:\s*defineTable\(", convex_schema, flags=re.MULTILINE)
    lowered_tables = {t.lower() for t in table_defs}
    assert "private_vault" not in lowered_tables
    assert "dlithe_vault" not in lowered_tables
    assert not any("private_vault" in t or "dlithe_vault" in t for t in lowered_tables)


def test_task_6_2_routes_and_hono_endpoints() -> None:
    researcher_dir = REPO_ROOT / "web/apps/cianfhoghlaim-nua/src/routes/(researcher)"
    assert not (researcher_dir / "ciandlithe.tsx").exists(), "Legacy leaf route must be removed to avoid collision"

    ciandlithe_dir = researcher_dir / "ciandlithe"
    assert (ciandlithe_dir / "index.tsx").is_file()
    assert (ciandlithe_dir / "workbench.tsx").is_file()

    for persona in ("self-rep", "wrc", "health-complain", "piab", "coroner", "inquest", "legal-aid"):
        assert (ciandlithe_dir / f"{persona}.tsx").is_file(), f"Missing persona route: {persona}.tsx"

    hono_sruth = (REPO_ROOT / "web/hono-api/src/routes/sruth/index.ts").read_text(encoding="utf-8")
    for endpoint in (
        "/ciandlithe/artifacts",
        "/ciandlithe/export-order24",
        "/ciandlithe/export-criminal-pack",
    ):
        assert endpoint in hono_sruth, f"Missing Hono endpoint: {endpoint}"
