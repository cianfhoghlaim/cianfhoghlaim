"""Unit tests for Phase 0 zero-egress hardening & Stage-0 forensic custody engine.

Strictly isolated: uses `tmp_path` DuckDB and synthetic temporary files only.
NEVER reads or touches anything inside `stedding/`.
"""
from __future__ import annotations

import importlib.util
import os
import re
import sys
from pathlib import Path

import duckdb
import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
CIANDLITHE_ROOT = REPO_ROOT / "sruth" / "ciandlithe"
# Keep REPO_ROOT before CIANDLITHE_ROOT so `dlt_sources.local` resolves from the monorepo.
if str(CIANDLITHE_ROOT) not in sys.path:
    sys.path.insert(0, str(CIANDLITHE_ROOT))
if str(REPO_ROOT) in sys.path:
    sys.path.remove(str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT))

from case_studies.private_case_engine import (
    PRUNED_DIR_NAMES,
    _SUPPORTED_EXTS,
    _classify_artifact_modality,
    _init_schema,
    _iter_case_files,
    _upsert_artifact_sighting,
    deduplicate_by_sha256,
    reconcile_stale_sightings,
    record_custody_event,
)

_NAMED_DEST_PATH = CIANDLITHE_ROOT / "dlt_sources" / "common" / "named_destinations.py"
_nd_spec = importlib.util.spec_from_file_location(
    "ciandlithe_named_destinations", _NAMED_DEST_PATH
)
assert _nd_spec and _nd_spec.loader
_nd_mod = importlib.util.module_from_spec(_nd_spec)
_nd_spec.loader.exec_module(_nd_mod)
ZeroEgressViolationError = _nd_mod.ZeroEgressViolationError
assert_airgapped_endpoint = _nd_mod.assert_airgapped_endpoint
enforce_private_vault_destination_firewall = (
    _nd_mod.enforce_private_vault_destination_firewall
)

BAML_ROOT = REPO_ROOT / "baml_src"
VAULT_BAML_FILES = (
    BAML_ROOT / "sruth" / "ciandlithe" / "private_case_and_email_chronology.baml",
    BAML_ROOT / "sruth" / "ciandlithe" / "ni_roi_civil_litigation_vault.baml",
)


class TestZeroEgressFirewall:
    @pytest.mark.parametrize(
        "target",
        [
            "md:cianfhoghlaim",
            "https://aws.connect.psdb.cloud/planetscale-db",
            "https://acct.r2.cloudflarestorage.com/vault",
            "https://happy-otter-123.convex.cloud",
        ],
    )
    def test_rejects_cloud_destinations(self, target: str) -> None:
        with pytest.raises(ZeroEgressViolationError):
            enforce_private_vault_destination_firewall(target, strip_env=False)

    def test_strips_cloud_secret_env_vars_without_leaking_values(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("MOTHERDUCK_TOKEN", "secret-md-value")
        monkeypatch.setenv("PLANETSCALE_DATABASE_URL", "mysql://secret-ps-value")
        monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "secret-cf-value")

        result = enforce_private_vault_destination_firewall(None, strip_env=True)

        assert set(result["stripped_keys"]) == {
            "MOTHERDUCK_TOKEN",
            "PLANETSCALE_DATABASE_URL",
            "CLOUDFLARE_API_TOKEN",
        }
        assert "secret-md-value" not in repr(result)
        assert "secret-ps-value" not in repr(result)
        assert "secret-cf-value" not in repr(result)
        assert "MOTHERDUCK_TOKEN" not in os.environ
        assert "PLANETSCALE_DATABASE_URL" not in os.environ
        assert "CLOUDFLARE_API_TOKEN" not in os.environ

    @pytest.mark.parametrize(
        "url",
        [
            "http://127.0.0.1:8888/v1",
            "http://localhost:8888/v1",
            "http://[::1]:8888/v1",
            "https://ai-vault.cianfhoghlaim.ie/v1",
        ],
    )
    def test_assert_airgapped_endpoint_allows_loopback_and_private_host(
        self, url: str
    ) -> None:
        assert assert_airgapped_endpoint(url) == url

    @pytest.mark.parametrize(
        "url",
        [
            "https://api.openai.com/v1/chat/completions",
            "https://generativelanguage.googleapis.com/v1beta",
            "https://api.anthropic.com/v1/messages",
            "",
        ],
    )
    def test_assert_airgapped_endpoint_rejects_external_hosts(self, url: str) -> None:
        with pytest.raises(ZeroEgressViolationError):
            assert_airgapped_endpoint(url)


class TestPrivateCaseEngineCustody:
    def test_prunes_noise_dirs_and_expands_supported_exts(
        self, tmp_path: Path
    ) -> None:
        for d in (".venv", "__pycache__", "node_modules"):
            noise = tmp_path / d
            noise.mkdir()
            (noise / "ignored.pdf").write_bytes(b"%PDF-noise")

        expected_exts = {
            ".html",
            ".mp4",
            ".m4a",
            ".webp",
            ".gif",
            ".odt",
            ".csv",
            ".xlsx",
            ".json",
            ".jsonl",
            ".parquet",
        }
        assert expected_exts.issubset(_SUPPORTED_EXTS)
        assert {".venv", "__pycache__", "node_modules"}.issubset(PRUNED_DIR_NAMES)

        kept_files = [
            tmp_path / "capture.html",
            tmp_path / "clip.mp4",
            tmp_path / "note.m4a",
            tmp_path / "shot.webp",
            tmp_path / "anim.gif",
            tmp_path / "doc.odt",
            tmp_path / "rows.csv",
            tmp_path / "sheet.xlsx",
            tmp_path / "meta.json",
            tmp_path / "log.jsonl",
            tmp_path / "table.parquet",
        ]
        for f in kept_files:
            f.write_bytes(b"synthetic")

        found = {p.name for p, _sub in _iter_case_files([tmp_path])}
        assert "ignored.pdf" not in found
        assert found == {f.name for f in kept_files}

        assert _classify_artifact_modality(tmp_path / "capture.html") == "html_capture"
        assert _classify_artifact_modality(tmp_path / "rows.csv") == "structured_data"
        assert _classify_artifact_modality(tmp_path / "clip.mp4") == "visual_av_exhibit"

    def test_custody_ledger_hash_chain_dedup_and_stale_reconciliation(
        self, tmp_path: Path
    ) -> None:
        db_path = tmp_path / "test_vault.duckdb"
        con = duckdb.connect(str(db_path))
        try:
            _init_schema(con)

            tables = {
                row[0]
                for row in con.execute(
                    """
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'ciandlithe_private'
                    """
                ).fetchall()
            }
            assert "case_custody_ledger" in tables
            assert "case_artifact_sightings" in tables

            # Hash-chained custody events: GENESIS -> e1 -> e2
            e1 = record_custody_event(
                con,
                artifact_id="art_1",
                sha256="a" * 64,
                event_type="INGESTED",
                source_relpath="doc1.pdf",
                size_bytes=123,
                recorded_at_utc="2026-12-26T10:00:00+00:00",
            )
            e2 = record_custody_event(
                con,
                artifact_id="art_2",
                sha256="b" * 64,
                event_type="INGESTED",
                source_relpath="doc2.pdf",
                size_bytes=456,
                recorded_at_utc="2026-12-26T10:01:00+00:00",
            )
            assert e1["prev_entry_hash"] == "GENESIS"
            assert e2["prev_entry_hash"] == e1["entry_hash"]
            assert len(e1["entry_hash"]) == 64
            assert len(e2["entry_hash"]) == 64

            # Upsert two identical-content sightings + one unique sighting
            dup_hash = "c" * 64
            _upsert_artifact_sighting(
                con,
                artifact_id="art_dup_a",
                sha256=dup_hash,
                case_id="case_test",
                sub_folder="folder_a",
                source_path="/fake/folder_a/img.jpg",
                file_size_bytes=100,
                mtime_utc="2026-12-26T09:00:00+00:00",
                seen_at_utc="2026-12-26T10:00:00+00:00",
            )
            _upsert_artifact_sighting(
                con,
                artifact_id="art_dup_b",
                sha256=dup_hash,
                case_id="case_test",
                sub_folder="folder_b",
                source_path="/fake/folder_b/img_copy.jpg",
                file_size_bytes=100,
                mtime_utc="2026-12-26T09:00:00+00:00",
                seen_at_utc="2026-12-26T10:01:00+00:00",
            )
            _upsert_artifact_sighting(
                con,
                artifact_id="art_unique",
                sha256="d" * 64,
                case_id="case_test",
                sub_folder="folder_c",
                source_path="/fake/folder_c/stale.pdf",
                file_size_bytes=200,
                mtime_utc="2026-12-26T09:00:00+00:00",
                seen_at_utc="2026-12-26T10:02:00+00:00",
            )

            dedup = deduplicate_by_sha256(con, case_id="case_test")
            assert dedup["unique_hashes"] == 2
            assert dedup["canonical_sightings"] == 2
            assert dedup["duplicate_sightings_marked"] == 1

            dup_rows = dict(
                con.execute(
                    """
                    SELECT source_path, is_duplicate_content
                    FROM ciandlithe_private.case_artifact_sightings
                    """
                ).fetchall()
            )
            assert dup_rows["/fake/folder_a/img.jpg"] is False
            assert dup_rows["/fake/folder_b/img_copy.jpg"] is True

            rec = reconcile_stale_sightings(
                con,
                live_source_paths={
                    "/fake/folder_a/img.jpg",
                    "/fake/folder_b/img_copy.jpg",
                },
                case_id="case_test",
                recorded_at_utc="2026-12-26T10:05:00+00:00",
            )
            assert rec["reconciled_count"] == 1

            live_rows = dict(
                con.execute(
                    """
                    SELECT source_path, is_live_on_disk
                    FROM ciandlithe_private.case_artifact_sightings
                    """
                ).fetchall()
            )
            assert live_rows["/fake/folder_c/stale.pdf"] is False
            assert live_rows["/fake/folder_a/img.jpg"] is True

            last_event = con.execute(
                """
                SELECT event_type, prev_entry_hash
                FROM ciandlithe_private.case_custody_ledger
                ORDER BY recorded_at_utc DESC, rowid DESC
                LIMIT 1
                """
            ).fetchone()
            assert last_event == ("STALE_PATH_RECONCILED", e2["entry_hash"])
        finally:
            con.close()


class TestBamlZeroEgressPinning:
    @staticmethod
    def _strip_comments(text: str) -> str:
        return "\n".join(line.split("//", 1)[0] for line in text.splitlines())

    def test_unsloth_vault_only_declared_once_across_baml_src(self) -> None:
        decl_re = re.compile(r"\bclient\s*<llm>\s+UnslothVaultOnly\b")
        declarations = [
            p
            for p in sorted(BAML_ROOT.rglob("*.baml"))
            if decl_re.search(self._strip_comments(p.read_text(encoding="utf-8")))
        ]
        assert len(declarations) == 1, f"Expected 1 declaration, got {declarations}"
        assert declarations[0] == BAML_ROOT / "clients" / "ciandlithe_vault.baml"

    @pytest.mark.parametrize("baml_path", VAULT_BAML_FILES)
    def test_vault_baml_files_have_no_cloud_client_refs(self, baml_path: Path) -> None:
        text = self._strip_comments(baml_path.read_text(encoding="utf-8"))
        assert "client Primary" not in text
        forbidden = re.findall(
            r"\bclient\s+(Primary|Fallback|Gemini\w*|OpenAI\w*|Anthropic\w*|Claude\w*|GPT\w*|Cloud\w*)\b",
            text,
        )
        assert forbidden == [], f"{baml_path.name} references cloud client(s): {forbidden}"
        assert "client UnslothVaultOnly" in text
