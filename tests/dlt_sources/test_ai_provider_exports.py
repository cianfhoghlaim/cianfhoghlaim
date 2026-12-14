"""Offline deterministic tests for OpenAI & Anthropic export, Gemini handoff, and gated erasure."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import duckdb
import httpx
import pytest

from dlt_sources.raw_files import (
    ai_provider_exports_source,
    create_ai_provider_exports_pipeline,
    parse_anthropic_export,
    parse_openai_export,
    verify_export_archive,
)
from dlt_sources.raw_files._ai_memory_handoff import (
    CloudEgressViolationError,
    assert_airgapped_endpoint,
    generate_gdpr_erasure_packet,
    prepare_gemini_handoff,
)
from dlt_sources.raw_files._ai_provider_api import (
    ErasureGateError,
    assert_erasure_gate,
    delete_anthropic_api_resources,
    delete_openai_api_resources,
    export_anthropic_api_resources,
    export_openai_api_resources,
)
from dlt_sources.raw_files._ai_provider_browser import (
    DisallowedDomainError,
    assert_allowed_url,
    assist_consumer_deletion,
)


def _make_openai_zip(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    conversations = [
        {
            "id": "conv-openai-1",
            "title": "Irish Curriculum Architecture",
            "create_time": 1730000000.0,
            "update_time": 1730000500.0,
            "default_model_slug": "gpt-4o",
            "current_node": "node-3",
            "mapping": {
                "node-root": {
                    "id": "node-root",
                    "parent": None,
                    "message": None,
                },
                "node-1": {
                    "id": "node-1",
                    "parent": "node-root",
                    "message": {
                        "id": "msg-sys",
                        "author": {"role": "system"},
                        "create_time": 1730000001.0,
                        "content": {"parts": ["Context"]},
                        "metadata": {
                            "user_context_message_data": {
                                "about_user_message": "Irish software engineer building cianfhoghlaim."
                            }
                        },
                    },
                },
                "node-2": {
                    "id": "node-2",
                    "parent": "node-1",
                    "message": {
                        "id": "msg-u1",
                        "author": {"role": "user"},
                        "create_time": 1730000010.0,
                        "content": {"parts": ["How should I structure DuckLake tables?"]},
                        "metadata": {},
                    },
                },
                "node-2-edited-out": {
                    "id": "node-2-edited-out",
                    "parent": "node-1",
                    "message": {
                        "id": "msg-u1-old",
                        "author": {"role": "user"},
                        "create_time": 1730000005.0,
                        "content": {"parts": ["Abandoned branch"]},
                        "metadata": {},
                    },
                },
                "node-3": {
                    "id": "node-3",
                    "parent": "node-2",
                    "message": {
                        "id": "msg-a1",
                        "author": {"role": "assistant"},
                        "create_time": 1730000020.0,
                        "content": {"parts": ["Use merge disposition with deterministic primary keys."]},
                        "metadata": {"model_slug": "gpt-4o"},
                    },
                },
            },
        }
    ]
    user_json = {"id": "user-123", "email": "cian@example.ie"}
    memories_json = [{"id": "mem-1", "content": "Prefers Python 3.13 + uv + DuckDB.", "created_at": 1730000000}]

    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("conversations.json", json.dumps(conversations))
        zf.writestr("user.json", json.dumps(user_json))
        zf.writestr("memories.json", json.dumps(memories_json))
    return path


def _make_anthropic_zip(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    conversations = [
        {
            "uuid": "conv-claude-1",
            "name": "BAML Schema Review",
            "created_at": "2026-06-01T10:00:00Z",
            "updated_at": "2026-06-01T10:15:00Z",
            "chat_messages": [
                {
                    "uuid": "cmsg-1",
                    "sender": "human",
                    "text": "Review this BAML extractor.",
                    "content": [{"type": "text", "text": "Review this BAML extractor."}],
                    "attachments": [{"file_name": "syllabus.baml"}],
                    "created_at": "2026-06-01T10:00:01Z",
                },
                {
                    "uuid": "cmsg-2",
                    "sender": "assistant",
                    "text": "Looks solid—add a retry policy.",
                    "content": [{"type": "text", "text": "Looks solid—add a retry policy."}],
                    "attachments": [],
                    "created_at": "2026-06-01T10:00:15Z",
                },
            ],
        }
    ]
    projects = [
        {
            "uuid": "proj-1",
            "name": "Cianfhoghlaim Monorepo",
            "description": "Education & civic lakehouse",
            "prompt_template": "Always use dignified Python.",
            "docs": [{"filename": "AGENTS.md"}],
            "created_at": "2026-05-15T09:00:00Z",
        }
    ]
    users = [{"uuid": "u-anth-1", "email_address": "cian@example.ie"}]

    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("conversations.json", json.dumps(conversations))
        zf.writestr("projects.json", json.dumps(projects))
        zf.writestr("users.json", json.dumps(users))
    return path


def test_parse_openai_dag_traversal_excludes_abandoned_branch(tmp_path: Path) -> None:
    zip_path = _make_openai_zip(tmp_path / "openai" / "2026-12-14" / "chatgpt_export.zip")
    parsed = parse_openai_export(zip_path)

    assert len(parsed["conversations"]) == 1
    assert parsed["conversations"][0]["conversation_id"] == "conv-openai-1"
    # Active path: system -> user -> assistant (abandoned branch excluded)
    roles = [m["role"] for m in parsed["messages"]]
    assert roles == ["system", "user", "assistant"]
    assert all("Abandoned branch" not in m["text"] for m in parsed["messages"])
    # Custom instructions + user_profile + memory
    kinds = {m["item_kind"] for m in parsed["memories_and_projects"]}
    assert kinds == {"custom_instructions", "user_profile", "memory"}


def test_parse_anthropic_export(tmp_path: Path) -> None:
    zip_path = _make_anthropic_zip(tmp_path / "anthropic" / "2026-12-14" / "claude_export.zip")
    parsed = parse_anthropic_export(zip_path)

    assert len(parsed["conversations"]) == 1
    assert [m["role"] for m in parsed["messages"]] == ["user", "assistant"]
    assert json.loads(parsed["messages"][0]["attachment_names"]) == ["syllabus.baml"]
    kinds = {m["item_kind"] for m in parsed["memories_and_projects"]}
    assert kinds == {"project", "user_profile"}


def test_dlt_pipeline_ingest_and_idempotent_merge(tmp_path: Path) -> None:
    root = tmp_path / "exports"
    _make_openai_zip(root / "openai" / "2026-12-14" / "chatgpt.zip")
    _make_anthropic_zip(root / "anthropic" / "2026-12-14" / "claude.zip")
    db_path = tmp_path / "lakehouse" / "ai_provider_vault.duckdb"

    pipeline = create_ai_provider_exports_pipeline(
        duckdb_path=db_path,
        pipelines_dir=tmp_path / ".dlt_pipelines",
    )
    pipeline.run(ai_provider_exports_source(exports_root=root, write_receipts=True))
    # Run a second time to assert merge primary-key idempotency
    pipeline.run(ai_provider_exports_source(exports_root=root, write_receipts=True))

    with duckdb.connect(str(db_path), read_only=True) as conn:
        archives_count = conn.execute("SELECT COUNT(*) FROM ai_provider_exports.ai_export_archives").fetchone()[0]
        convs_count = conn.execute("SELECT COUNT(*) FROM ai_provider_exports.ai_conversations").fetchone()[0]
        msgs_count = conn.execute("SELECT COUNT(*) FROM ai_provider_exports.ai_messages").fetchone()[0]
        mem_count = conn.execute("SELECT COUNT(*) FROM ai_provider_exports.ai_memories_and_projects").fetchone()[0]

    assert archives_count == 2
    assert convs_count == 2
    assert msgs_count == 5
    assert mem_count == 5


def test_airgap_endpoint_enforcement() -> None:
    assert assert_airgapped_endpoint("http://127.0.0.1:8888/v1/chat/completions")
    assert assert_airgapped_endpoint("http://localhost:8888/v1/chat/completions")

    for forbidden in (
        "https://api.openai.com/v1/chat/completions",
        "https://api.anthropic.com/v1/messages",
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "https://example.com/v1/chat/completions",
    ):
        with pytest.raises(CloudEgressViolationError):
            assert_airgapped_endpoint(forbidden)


def test_browser_domain_allowlist() -> None:
    assert assert_allowed_url("https://chatgpt.com/#settings/DataControls")
    assert assert_allowed_url("https://privacy.openai.com/policies")
    assert assert_allowed_url("https://claude.ai/settings/data-privacy-controls")
    assert assert_allowed_url("https://gemini.google.com/app")

    with pytest.raises(DisallowedDomainError):
        assert_allowed_url("https://evil.example.com/phish")
    with pytest.raises(DisallowedDomainError):
        assert_allowed_url("http://chatgpt.com/")


def test_erasure_gate_blocks_without_verification_or_duckdb(tmp_path: Path) -> None:
    zip_path = _make_openai_zip(tmp_path / "openai" / "2026-12-14" / "chatgpt.zip")
    receipt = verify_export_archive(zip_path, "openai", write_receipt=True)

    # Missing receipt
    with pytest.raises(ErasureGateError):
        assert_erasure_gate(None, duckdb_path=tmp_path / "missing.duckdb")

    # Missing DuckDB
    with pytest.raises(ErasureGateError):
        assert_erasure_gate(receipt, duckdb_path=tmp_path / "missing.duckdb", require_duckdb_rows=True)

    # Tampered archive SHA-256 mismatch
    zip_path.write_bytes(b"tampered")
    with pytest.raises(ErasureGateError, match="SHA-256 mismatch"):
        assert_erasure_gate(receipt, require_duckdb_rows=False)


def test_developer_api_export_and_gated_delete_mocked(tmp_path: Path) -> None:
    deleted_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            if request.url.path.endswith("/files"):
                return httpx.Response(200, json={"data": [{"id": "file-1", "filename": "a.jsonl"}], "has_more": False})
            if request.url.path.endswith("/vector_stores"):
                return httpx.Response(200, json={"data": [{"id": "vs-1", "name": "kb"}], "has_more": False})
            if request.url.path.endswith("/assistants"):
                return httpx.Response(200, json={"data": [{"id": "asst-1", "name": "tutor"}], "has_more": False})
            return httpx.Response(200, json={"data": [], "has_more": False})
        if request.method == "DELETE":
            deleted_paths.append(request.url.path)
            return httpx.Response(200, json={"deleted": True})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    openai_dir = tmp_path / "openai" / "2026-12-14"
    zip_path = _make_openai_zip(openai_dir / "chatgpt.zip")
    receipt = verify_export_archive(zip_path, "openai", write_receipt=True)

    counts = export_openai_api_resources(openai_dir, api_key="sk-test", transport=transport)
    assert counts["files"] == 1
    assert counts["vector_stores"] == 1
    assert counts["assistants"] == 1

    audit_path = tmp_path / "openai" / "erasure_audit.jsonl"
    # Dry-run should not call DELETE
    dry_events = delete_openai_api_resources(
        openai_dir / "api_dump",
        receipt,
        audit_path,
        require_duckdb_rows=False,
        dry_run=True,
        transport=transport,
    )
    assert len(dry_events) == 3
    assert deleted_paths == []

    # Live delete calls DELETE for files, vector_stores, assistants
    live_events = delete_openai_api_resources(
        openai_dir / "api_dump",
        receipt,
        audit_path,
        require_duckdb_rows=False,
        dry_run=False,
        api_key="sk-test",
        transport=transport,
    )
    assert len(live_events) == 3
    assert set(deleted_paths) == {"/v1/files/file-1", "/v1/vector_stores/vs-1", "/v1/assistants/asst-1"}

    # Anthropic export & dry-run delete
    anth_dir = tmp_path / "anthropic" / "2026-12-14"
    anth_zip = _make_anthropic_zip(anth_dir / "claude.zip")
    anth_receipt = verify_export_archive(anth_zip, "anthropic", write_receipt=True)
    anth_counts = export_anthropic_api_resources(anth_dir, api_key="sk-ant-test", transport=transport)
    assert anth_counts["files"] == 1
    anth_events = delete_anthropic_api_resources(
        anth_dir / "api_dump",
        anth_receipt,
        tmp_path / "anthropic" / "erasure_audit.jsonl",
        require_duckdb_rows=False,
        dry_run=True,
        transport=transport,
    )
    assert any(e["action"] == "api_retention_notice" for e in anth_events)


def test_gemini_handoff_local_llm_and_gdpr_packet(tmp_path: Path) -> None:
    root = tmp_path / "exports"
    openai_zip = _make_openai_zip(root / "openai" / "2026-12-14" / "chatgpt.zip")
    _make_anthropic_zip(root / "anthropic" / "2026-12-14" / "claude.zip")
    db_path = tmp_path / "lakehouse" / "ai_provider_vault.duckdb"

    pipeline = create_ai_provider_exports_pipeline(
        duckdb_path=db_path,
        pipelines_dir=tmp_path / ".dlt_pipelines",
    )
    pipeline.run(ai_provider_exports_source(exports_root=root, write_receipts=True))

    def fake_gemma(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "127.0.0.1"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "## Role & Background\nIrish software engineer building cianfhoghlaim."
                        }
                    }
                ]
            },
        )

    handoff_dir = root / "gemini_handoff"
    manifest = prepare_gemini_handoff(
        duckdb_path=db_path,
        out_dir=handoff_dir,
        use_local_llm=True,
        endpoint_url="http://127.0.0.1:8888/v1/chat/completions",
        transport=httpx.MockTransport(fake_gemma),
    )
    assert manifest["llm_synthesized"] is True
    assert len(manifest["verified_archives"]) == 2
    assert (handoff_dir / "memory_summary.md").exists()
    assert "Irish software engineer" in (handoff_dir / "memory_summary.md").read_text(encoding="utf-8")

    # GDPR Art. 17 DSAR erasure packet + consumer dry-run
    receipt = verify_export_archive(openai_zip, "openai", write_receipt=False)
    audit_path = root / "openai" / "erasure_audit.jsonl"
    packet = generate_gdpr_erasure_packet(
        provider="openai",
        receipt=receipt,
        account_email="cian@example.ie",
        out_dir=root / "erasure_packets",
        audit_path=audit_path,
    )
    assert packet.exists()
    packet_text = packet.read_text(encoding="utf-8")
    assert "Article 17" in packet_text
    assert receipt.archive_sha256 in packet_text
    assert "privacy.openai.com" in packet_text

    ui_dry = assist_consumer_deletion(
        provider="openai",
        receipt=receipt,
        audit_path=audit_path,
        duckdb_path=db_path,
        dry_run=True,
    )
    assert ui_dry["status"] == "dry_run_planned"
