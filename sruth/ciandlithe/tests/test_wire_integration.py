"""WIRE Track B integration verification tests.

Strictly offline, isolated tests using tmp_path and static contract checks.
Zero stedding/ access.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from sruth.ciandlithe.case_studies import vault_cli

REPO_ROOT = Path(__file__).resolve().parents[3]


# ── vault_cli.py ─────────────────────────────────────────────────────────────


def test_vault_cli_dry_run_all_stages_isolated(tmp_path: Path) -> None:
    vault_root = tmp_path / "vault"
    vault_root.mkdir()
    sample_html = vault_root / "notice.html"
    sample_pdf = vault_root / "exhibit.pdf"
    sample_png = vault_root / "scan.png"
    sample_opus = vault_root / "note.opus"
    sample_html.write_text("<html><body>Subject: Test</body></html>", encoding="utf-8")
    sample_pdf.write_bytes(b"%PDF-1.4\n%dry-run\n")
    sample_png.write_bytes(b"\x89PNG\r\n\x1a\n")
    sample_opus.write_bytes(b"OggS")

    before_snapshot = {
        p.name: p.read_bytes() for p in sorted(vault_root.iterdir())
    }
    db_path = tmp_path / "private_cases.duckdb"
    out_dir = tmp_path / "exports"

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "sruth/ciandlithe/case_studies/vault_cli.py"),
            "--stage",
            "all",
            "--vault-root",
            str(vault_root),
            "--db-path",
            str(db_path),
            "--case-id",
            "CASE-TEST-001",
            "--out-dir",
            str(out_dir),
            "--dry-run",
            "--limit",
            "5",
            "--max-pdfs",
            "2",
            "--no-diarization",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stderr={proc.stderr}\nstdout={proc.stdout}"
    payload = json.loads(proc.stdout)
    assert payload.get("ok") is True
    assert payload.get("dry_run") is True
    assert payload.get("zero_egress_firewall_active") is True
    assert not db_path.exists(), "--dry-run must not create db_path"
    assert not out_dir.exists(), "--dry-run must not create out_dir"
    after_snapshot = {
        p.name: p.read_bytes() for p in sorted(vault_root.iterdir())
    }
    assert after_snapshot == before_snapshot, "--dry-run must not modify vault files"


def test_enforce_private_vault_destination_firewall_runs_cleanly(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "vault.duckdb"
    vault_cli.enforce_private_vault_destination_firewall(
        str(db_path),
        strip_env=False,
    )


# ── CianfhoghlaimOS.tsx ──────────────────────────────────────────────────────


def test_cianfhoghlaim_os_is_vault_route_includes_ciandlithe() -> None:
    tsx = (
        REPO_ROOT
        / "web/apps/cianfhoghlaim-nua/src/components/CianfhoghlaimOS.tsx"
    ).read_text(encoding="utf-8")
    assert 'pathname.startsWith("/ciandlithe")' in tsx
    assert re.search(r"const\s+isVaultRoute\s*=", tsx)
    assert 'privacyTier: "vault_zero_egress"' in tsx


# ── Hono API & _sruth_bridge.py ──────────────────────────────────────────────


def test_hono_sruth_routes_wire_to_bridge_without_static_202() -> None:
    index_ts = (
        REPO_ROOT / "web/hono-api/src/routes/sruth/index.ts"
    ).read_text(encoding="utf-8")
    bridge_py = (
        REPO_ROOT / "web/hono-api/src/routes/sruth/_sruth_bridge.py"
    ).read_text(encoding="utf-8")

    # Export routes call bridge actions instead of static 202 stubs
    for route_path, bridge_cmd in [
        ('"/ciandlithe/export-order24"', '"ciandlithe-export-order24"'),
        ('"/ciandlithe/export-criminal-pack"', '"ciandlithe-export-criminal-pack"'),
        ('"/ciandlithe/artifacts"', '"ciandlithe-artifacts"'),
    ]:
        assert route_path in index_ts
        assert bridge_cmd in index_ts
        assert bridge_cmd in bridge_py

    # Ensure export-order24 / export-criminal-pack handlers do not return static 202
    order24_block = index_ts.split('"/ciandlithe/export-order24"', 1)[1].split(
        '"/ciandlithe/export-criminal-pack"', 1
    )[0]
    criminal_block = index_ts.split('"/ciandlithe/export-criminal-pack"', 1)[1].split(
        '"/tuatha/historical-atlas"', 1
    )[0]
    assert ", 202)" not in order24_block
    assert ", 202)" not in criminal_block
    assert "runSruthBridge" in order24_block
    assert "runSruthBridge" in criminal_block

    # ciandlithe-artifacts uses SQL keyset pagination in _sruth_bridge.py
    art_fn = bridge_py.split("def cmd_ciandlithe_artifacts(", 1)[1].split(
        "def cmd_ciandlithe_export_order24(", 1
    )[0]
    assert "artifact_id > ?" in art_fn
    assert "ORDER BY artifact_id ASC LIMIT ?" in re.sub(r"\s+", " ", art_fn)
    assert "ciandlithe_private.case_evidence_artifacts" in art_fn


# ── Garage v2 Admin API ──────────────────────────────────────────────────────


def test_garage_init_uses_v2_admin_api_only() -> None:
    src = (
        REPO_ROOT / "bonneagar/stacks/lakehouse/garage_init.py"
    ).read_text(encoding="utf-8")
    assert "/v1/" not in src, "garage_init.py must not reference legacy /v1/ endpoints"
    for endpoint in (
        "/v2/GetClusterStatus",
        "/v2/GetClusterLayout",
        "/v2/UpdateClusterLayout",
        "/v2/ApplyClusterLayout",
        "/v2/ListKeys",
        "/v2/CreateKey",
        "/v2/GetBucketInfo",
        "/v2/AllowBucketKey",
    ):
        assert endpoint in src, f"Missing expected Garage v2 endpoint: {endpoint}"


# ── Hygiene & root mise.toml ─────────────────────────────────────────────────


def test_structured_ds_store_files_absent_and_root_mise_defines_lint_license() -> None:
    assert not (REPO_ROOT / "schemas_src/.DS_Store").exists()
    assert not (REPO_ROOT / "schemas_src/sruth/.DS_Store").exists()

    mise_data = tomllib.loads((REPO_ROOT / "mise.toml").read_text(encoding="utf-8"))
    tasks = mise_data.get("tasks", {})
    assert "lint:license" in tasks
    assert "sruth/ciandlithe/scripts/lint_license.py" in tasks["lint:license"]["run"]
