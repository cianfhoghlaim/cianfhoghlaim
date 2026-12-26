# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Isolated Phase 4 verification suite (OpenSpec Tasks 5.1, 5.2, 5.3).

Covers:
- 5.1: All 5 `sruth/ciandlithe/orchestration/defs/*` layers + root
  `orchestration/defs/1_ingestion/law/ni/`, plus PASS and FAIL cases for all
  4 mandatory Dagster `@asset_check` functions using synthetic `tmp_path`
  DuckDB files and env mappings.
- 5.2: `LITIGATION_AGENT_REGISTRY` in `sruth/ciandlithe/agents/adk/agent_registry.py`
  (all 4 required agents, strict zero-egress policy fields, `DDA 1995`
  reference on `ni_civil_pleading_analyst`, and `ZeroEgressViolationError`).
- 5.3: All 3 Marimo audit notebooks (`py_compile`, `marimo.App`, `@app.cell`,
  zero cloud URLs / PII) and `sruth/ciandlithe/mise.toml` (`tomllib` parse +
  `ciandlithe:vault:*` tasks).
"""

from __future__ import annotations

import importlib
import importlib.util
import py_compile
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

import duckdb
import pytest

_CIANDLITHE_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _CIANDLITHE_ROOT.parents[1]

for _p in (str(_REPO_ROOT), str(_CIANDLITHE_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _load_module_from_path(module_name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    assert spec is not None and spec.loader is not None, f"Could not load spec for {path}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# Task 5.1 — Dagster 5-layer orchestration & mandatory @asset_check tests
# ---------------------------------------------------------------------------

_DEF_LAYERS = (
    "1_ingestion",
    "2_materials",
    "3_model_lifecycle",
    "4_asset_generation",
    "5_agent_ops",
)


@pytest.mark.parametrize("layer", _DEF_LAYERS)
def test_5_1_sruth_orchestration_layer_exists_and_imports(layer: str) -> None:
    layer_dir = _CIANDLITHE_ROOT / "orchestration" / "defs" / layer
    assert layer_dir.is_dir(), f"Missing orchestration layer: {layer_dir}"
    assert (layer_dir / "__init__.py").is_file(), f"Missing __init__.py in {layer_dir}"
    assert (layer_dir / "assets.py").is_file(), f"Missing assets.py in {layer_dir}"

    mod = importlib.import_module(f"sruth.ciandlithe.orchestration.defs.{layer}")
    assert mod is not None


def test_5_1_root_ni_law_orchestration_exists_and_imports() -> None:
    ni_dir = _REPO_ROOT / "orchestration" / "defs" / "1_ingestion" / "law" / "ni"
    assert ni_dir.is_dir(), f"Missing root NI law orchestration dir: {ni_dir}"
    assert (ni_dir / "__init__.py").is_file()
    assert (ni_dir / "assets.py").is_file()

    mod = importlib.import_module("orchestration.defs.1_ingestion.law.ni")
    assert hasattr(mod, "defs")
    repo_def = mod.defs.get_repository_def()
    asset_keys = list(repo_def.assets_defs_by_key.keys())
    assert len(asset_keys) == 6, f"Expected 6 NI public-law assets, got {len(asset_keys)}"


def _load_checks_module() -> Any:
    return importlib.import_module("sruth.ciandlithe.orchestration.defs.2_materials.checks")


def test_5_1_check_zero_cloud_egress_env_pass_and_fail() -> None:
    checks = _load_checks_module()

    ok = checks.check_zero_cloud_egress_env(env={})
    assert ok.passed is True

    ok_blank = checks.check_zero_cloud_egress_env(
        env={
            "MOTHERDUCK_TOKEN": "   ",
            "PLANETSCALE_DATABASE_URL": "",
            "CLOUDFLARE_API_TOKEN": "",
            "OCR_WEBHOOK_URL": "",
        }
    )
    assert ok_blank.passed is True

    for forbidden_key in (
        "MOTHERDUCK_TOKEN",
        "PLANETSCALE_DATABASE_URL",
        "CLOUDFLARE_API_TOKEN",
        "OCR_WEBHOOK_URL",
    ):
        fail = checks.check_zero_cloud_egress_env(env={forbidden_key: "secret-or-url"})
        assert fail.passed is False, f"Expected FAIL when {forbidden_key} is set"


def test_5_1_check_custody_hash_chain_continuity_pass_and_fail(tmp_path: Path) -> None:
    checks = _load_checks_module()
    db_path = tmp_path / "custody.duckdb"
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA ciandlithe_private")
        con.execute(
            """
            CREATE TABLE ciandlithe_private.case_custody_ledger (
                artifact_id VARCHAR,
                sha256 VARCHAR,
                event_type VARCHAR,
                source_relpath VARCHAR,
                size_bytes BIGINT,
                prev_entry_hash VARCHAR,
                entry_hash VARCHAR,
                recorded_at_utc VARCHAR,
                actor_or_tool VARCHAR
            )
            """
        )

        # Build a valid 2-entry chain starting at GENESIS.
        h1 = checks._compute_custody_entry_hash(
            prev_entry_hash="GENESIS",
            artifact_id="art-001",
            sha256="a" * 64,
            event_type="INGEST",
            source_relpath="exhibits/ex1.pdf",
            size_bytes=1024,
            recorded_at_utc="2026-12-26T10:00:00Z",
            actor_or_tool="test_suite",
        )
        h2 = checks._compute_custody_entry_hash(
            prev_entry_hash=h1,
            artifact_id="art-002",
            sha256="b" * 64,
            event_type="OCR",
            source_relpath="exhibits/ex2.png",
            size_bytes=2048,
            recorded_at_utc="2026-12-26T10:01:00Z",
            actor_or_tool="test_suite",
        )
        con.execute(
            "INSERT INTO ciandlithe_private.case_custody_ledger VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ["art-001", "a" * 64, "INGEST", "exhibits/ex1.pdf", 1024, "GENESIS", h1, "2026-12-26T10:00:00Z", "test_suite"],
        )
        con.execute(
            "INSERT INTO ciandlithe_private.case_custody_ledger VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ["art-002", "b" * 64, "OCR", "exhibits/ex2.png", 2048, h1, h2, "2026-12-26T10:01:00Z", "test_suite"],
        )

        passed = checks.check_custody_hash_chain_continuity(con=con)
        assert passed.passed is True

        # Tamper with prev_entry_hash to break chain continuity.
        con.execute(
            "UPDATE ciandlithe_private.case_custody_ledger SET prev_entry_hash = ? WHERE artifact_id = 'art-002'",
            ["c" * 64],
        )
        failed = checks.check_custody_hash_chain_continuity(con=con)
        assert failed.passed is False
    finally:
        con.close()


def test_5_1_check_criminal_hold_civil_bundle_isolation_pass_and_fail(tmp_path: Path) -> None:
    checks = _load_checks_module()
    db_path = tmp_path / "isolation.duckdb"
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA ciandlithe_private")
        con.execute(
            """
            CREATE TABLE ciandlithe_private.case_deadlines_and_bundles (
                exhibit_id VARCHAR,
                track_isolation VARCHAR,
                bundle_part VARCHAR
            )
            """
        )
        con.execute(
            """
            INSERT INTO ciandlithe_private.case_deadlines_and_bundles VALUES
                ('ex-1', 'CIVIL_PRIMARY', 'CIVIL_PART_I'),
                ('ex-2', 'CIVIL_PRIMARY', 'CIVIL_PART_II'),
                ('ex-3', 'CRIMINAL_HOLD', 'CRIMINAL_SEALED_PACK')
            """
        )
        passed = checks.check_criminal_hold_civil_bundle_isolation(con=con)
        assert passed.passed is True

        # Contaminate civil Part I with a CRIMINAL_HOLD row.
        con.execute(
            "INSERT INTO ciandlithe_private.case_deadlines_and_bundles VALUES ('ex-4', 'CRIMINAL_HOLD', 'CIVIL_PART_I')"
        )
        failed = checks.check_criminal_hold_civil_bundle_isolation(con=con)
        assert failed.passed is False
    finally:
        con.close()


def test_5_1_check_email_iso_timestamp_coverage_pass_and_fail(tmp_path: Path) -> None:
    checks = _load_checks_module()
    db_path = tmp_path / "email_cov.duckdb"
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA ciandlithe_private")
        con.execute(
            """
            CREATE TABLE ciandlithe_private.case_email_chronology (
                message_id VARCHAR,
                sent_at_iso VARCHAR
            )
            """
        )
        # 20 rows, 19 filled = 95.0% -> PASS.
        rows = [(f"m-{i}", "2026-06-01T12:00:00Z" if i < 19 else None) for i in range(20)]
        con.executemany("INSERT INTO ciandlithe_private.case_email_chronology VALUES (?, ?)", rows)
        passed = checks.check_email_iso_timestamp_coverage(con=con)
        assert passed.passed is True

        # Drop another timestamp -> 18/20 = 90.0% -> FAIL.
        con.execute("UPDATE ciandlithe_private.case_email_chronology SET sent_at_iso = NULL WHERE message_id = 'm-0'")
        failed = checks.check_email_iso_timestamp_coverage(con=con)
        assert failed.passed is False
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Task 5.2 — Local Tier-3 litigation ADK agent registry
# ---------------------------------------------------------------------------

_REQUIRED_AGENTS = (
    "ni_civil_pleading_analyst",
    "disability_causation_auditor",
    "chronology_contradiction_hunter",
    "track_isolation_redaction_guard",
)


def test_5_2_litigation_agent_registry_policy_and_statutes() -> None:
    mod = _load_module_from_path(
        "ciandlithe_agent_registry_test_mod",
        _CIANDLITHE_ROOT / "agents" / "adk" / "agent_registry.py",
    )

    registry = mod.LITIGATION_AGENT_REGISTRY
    assert set(_REQUIRED_AGENTS).issubset(registry.keys())
    assert len(mod.list_litigation_agents()) == len(registry)

    for name in _REQUIRED_AGENTS:
        spec = mod.get_litigation_agent(name)
        assert spec.client == "UnslothVaultOnly"
        assert spec.endpoint == "http://127.0.0.1:8888/v1"
        assert spec.zero_egress is True
        assert spec.analyst_review_required is True
        assert spec.auto_submit_enabled is False
        assert spec.clearance_zone == "PRIVATE_VAULT"

    pleading = mod.get_litigation_agent("ni_civil_pleading_analyst")
    combined_text = " ".join([pleading.description, pleading.instruction, *pleading.statutes_and_rules])
    assert "DDA 1995" in combined_text or "Disability Discrimination Act 1995" in combined_text

    with pytest.raises(mod.ZeroEgressViolationError):
        mod.LitigationAgentSpec(
            name="bad_cloud_agent",
            role="Invalid",
            description="Should fail",
            instruction="Should fail",
            endpoint="https://api.openai.com/v1",
        )


# ---------------------------------------------------------------------------
# Task 5.3 — Marimo audit notebooks & mise.toml tasks
# ---------------------------------------------------------------------------

_MARIMO_NOTEBOOKS = (
    "01_vault_intake_and_backlog_audit.py",
    "02_ni_roi_chronology_and_contradictions.py",
    "03_disability_causation_and_damages_calculator.py",
)

_FORBIDDEN_CLOUD_URL_RE = re.compile(
    r"https?://(?:api\.openai\.com|api\.anthropic\.com|generativelanguage\.googleapis\.com|"
    r"api\.motherduck\.com|openrouter\.ai|api\.firecrawl\.dev)",
    re.IGNORECASE,
)

_EMAIL_PII_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


@pytest.mark.parametrize("filename", _MARIMO_NOTEBOOKS)
def test_5_3_marimo_notebook_syntax_structure_and_zero_egress(filename: str) -> None:
    nb_path = _CIANDLITHE_ROOT / "notebooks" / filename
    assert nb_path.is_file(), f"Missing Marimo notebook: {nb_path}"

    py_compile.compile(str(nb_path), doraise=True)

    text = nb_path.read_text(encoding="utf-8")
    assert "marimo.App" in text, f"{filename} missing marimo.App"
    assert "@app.cell" in text, f"{filename} missing @app.cell"
    assert not _FORBIDDEN_CLOUD_URL_RE.search(text), f"{filename} contains forbidden cloud URL"
    assert not _EMAIL_PII_RE.search(text), f"{filename} contains possible hardcoded email PII"


def test_5_3_mise_toml_parses_and_defines_vault_tasks() -> None:
    mise_path = _CIANDLITHE_ROOT / "mise.toml"
    assert mise_path.is_file(), f"Missing mise.toml: {mise_path}"

    data = tomllib.loads(mise_path.read_text(encoding="utf-8"))
    tasks = data.get("tasks", {})
    expected_tasks = (
        "ciandlithe:vault:audit",
        "ciandlithe:vault:notebook:intake",
        "ciandlithe:vault:notebook:chronology",
        "ciandlithe:vault:notebook:damages",
    )
    for task_name in expected_tasks:
        assert task_name in tasks, f"Missing mise task: {task_name}"
