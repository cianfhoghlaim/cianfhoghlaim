"""Offline deterministic tests for the Centralized Operator Hub & Interactive Workflows Registry."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from agents.adk.tools.operator_workflows import (
    check_ai_migration_readiness,
    inspect_workflow_readiness,
    list_operator_workflows,
    run_ai_migration_action,
    run_operator_workflow,
)
from dlt_sources.infrastructure.infra_catalog import collect_interactive_workflows
from dlt_sources.infrastructure.interactive_workflows import (
    INTERACTIVE_WORKFLOWS,
    check_workflow_readiness,
)


def _make_min_openai_zip(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    conversations = [
        {
            "id": "conv-1",
            "title": "Test",
            "create_time": 1730000000.0,
            "update_time": 1730000100.0,
            "current_node": "n2",
            "mapping": {
                "n1": {
                    "id": "n1",
                    "parent": None,
                    "message": {
                        "id": "m1",
                        "author": {"role": "user"},
                        "create_time": 1730000001.0,
                        "content": {"parts": ["Hello"]},
                    },
                },
                "n2": {
                    "id": "n2",
                    "parent": "n1",
                    "message": {
                        "id": "m2",
                        "author": {"role": "assistant"},
                        "create_time": 1730000005.0,
                        "content": {"parts": ["Hi there"]},
                    },
                },
            },
        }
    ]
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("conversations.json", json.dumps(conversations))
    return path


def test_registry_has_12_unique_workflows() -> None:
    assert len(INTERACTIVE_WORKFLOWS) == 12
    ids = [w.workflow_id for w in INTERACTIVE_WORKFLOWS]
    assert len(ids) == len(set(ids))
    assert "ai_provider_migration" in ids
    assert "google_takeout" in ids
    assert "apple_photos_airgapped" in ids
    assert "email_inbox_triage" in ids
    assert "gemini_deep_research" in ids

    catalog_rows = collect_interactive_workflows(check_services=False)
    assert len(catalog_rows) == 12


def test_readiness_never_leaks_secret_values(monkeypatch: pytest.MonkeyPatch) -> None:
    secret_openai = "sk-super-secret-openai-token-999999"
    secret_anthropic = "sk-ant-super-secret-token-888888"
    monkeypatch.setenv("OPENAI_API_KEY", secret_openai)
    monkeypatch.setenv("ANTHROPIC_API_KEY", secret_anthropic)

    status = check_workflow_readiness("ai_provider_migration", check_services=False)
    serialized = json.dumps(status)

    assert status["optional_env"]["OPENAI_API_KEY"]["present"] is True
    assert status["optional_env"]["ANTHROPIC_API_KEY"]["present"] is True
    assert secret_openai not in serialized
    assert secret_anthropic not in serialized

    ai_dash = check_ai_migration_readiness()
    dash_serialized = json.dumps(ai_dash)
    assert ai_dash["providers"]["openai"]["api_key_present"] is True
    assert secret_openai not in dash_serialized
    assert secret_anthropic not in dash_serialized


def test_operator_tools_list_and_filter() -> None:
    all_wfs = list_operator_workflows()
    assert all_wfs["total"] == 12

    vault_wfs = list_operator_workflows(privacy_tier="zero_egress_vault")
    assert vault_wfs["total"] >= 6
    assert all(w["privacy_tier"] == "zero_egress_vault" for w in vault_wfs["workflows"])

    unknown = inspect_workflow_readiness("does_not_exist", check_services=False)
    assert unknown["found"] is False


def test_run_ai_migration_action_ingest_dry_run_and_blocks_live_delete(tmp_path: Path) -> None:
    root = tmp_path / "exports"
    db_path = tmp_path / "lakehouse" / "ai_provider_vault.duckdb"
    _make_min_openai_zip(root / "openai" / "2026-12-14" / "chatgpt.zip")

    # Live delete MUST be blocked from the agent tool
    blocked = run_ai_migration_action(
        "confirm-delete",
        provider="openai",
        account_email="cian@example.ie",
        exports_root=str(root),
        duckdb_path=str(db_path),
    )
    assert blocked["ok"] is False
    assert blocked["blocked_by_safety_gate"] is True
    assert "--confirm-delete" in blocked["manual_command"]

    # Ingest succeeds against temp DuckDB
    ing = run_ai_migration_action(
        "ingest",
        exports_root=str(root),
        duckdb_path=str(db_path),
    )
    assert ing["ok"] is True
    assert db_path.exists()

    # Dry-run erasure passes gate and produces GDPR Art. 17 packet
    dry = run_ai_migration_action(
        "erase-dry-run",
        provider="openai",
        account_email="cian@example.ie",
        exports_root=str(root),
        duckdb_path=str(db_path),
    )
    assert dry["ok"] is True
    assert dry["gate_verified"] is True
    assert Path(dry["gdpr_packet_path"]).exists()


def test_run_operator_workflow_rejects_unlisted_action() -> None:
    res = run_operator_workflow("google_takeout", action="delete-everything", dry_run=True)
    assert res["ok"] is False
    assert "allowlisted" in res["error"]


def test_adk_web_apps_expose_root_agent() -> None:
    from agents.adk.apps.dev_env.agent import root_agent as dev_env_root
    from agents.adk.apps.email_triage.agent import root_agent as email_root
    from agents.adk.apps.infra_orchestrator.agent import root_agent as infra_root
    from agents.adk.apps.operator_hub.agent import root_agent as hub_root
    from agents.adk.apps.personal_archive.agent import root_agent as archive_root

    assert hub_root is not None
    assert infra_root is not None
    assert dev_env_root is not None
    assert email_root is not None
    assert archive_root is not None
