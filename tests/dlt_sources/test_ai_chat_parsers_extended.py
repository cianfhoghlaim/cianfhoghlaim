"""Unit tests for extended multi-provider AI chat parsers & DLT resources.

Uses synthetic `tmp_path` fixtures only (zero real vault data, zero network calls).
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import duckdb

from dlt_sources.local._ai_provider_parsers import (
    DEFAULT_PRIVACY_TIER,
    classify_domain_tags,
    parse_anthropic_export,
    parse_claude_code_jsonl,
    parse_codex_session_jsonl,
    parse_gemini_takeout_myactivity,
    parse_openai_export,
    verify_export_archive,
)
from dlt_sources.local.ai_provider_exports import (
    ai_provider_exports_source,
    create_ai_provider_exports_pipeline,
)


def _make_sharded_openai_zip(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    shard_0 = [
        {
            "id": "conv-shard-0",
            "title": "NCCA Leaving Cert DuckLake Design",
            "create_time": 1730000000.0,
            "update_time": 1730000500.0,
            "default_model_slug": "gpt-4o",
            "current_node": "n-active-a",
            "mapping": {
                "n-root": {"id": "n-root", "parent": None, "message": None},
                "n-u": {
                    "id": "n-u",
                    "parent": "n-root",
                    "message": {
                        "id": "m-u",
                        "author": {"role": "user"},
                        "create_time": 1730000010.0,
                        "content": {"content_type": "text", "parts": ["Search NCCA syllabus updates"]},
                        "metadata": {},
                    },
                },
                "n-old-a": {
                    "id": "n-old-a",
                    "parent": "n-u",
                    "message": {
                        "id": "m-old-a",
                        "author": {"role": "assistant"},
                        "create_time": 1730000015.0,
                        "content": {"content_type": "text", "parts": ["Old regenerated response"]},
                        "metadata": {"model_slug": "gpt-4o"},
                    },
                },
                "n-active-a": {
                    "id": "n-active-a",
                    "parent": "n-u",
                    "message": {
                        "id": "m-active-a",
                        "author": {"role": "assistant"},
                        "create_time": 1730000020.0,
                        "content": {"content_type": "text", "parts": ["Updated response with citations"]},
                        "metadata": {
                            "model_slug": "gpt-4o",
                            "search_queries": ["NCCA leaving cert 2026"],
                            "citations": [{"url": "https://ncca.ie", "title": "NCCA"}],
                        },
                    },
                },
            },
        }
    ]
    shard_1 = [
        {
            "id": "conv-shard-1",
            "title": "Gaeilge Corpus Planning",
            "create_time": 1730001000.0,
            "update_time": 1730001200.0,
            "default_model_slug": "o3-mini",
            "current_node": "n-1",
            "mapping": {
                "n-1": {
                    "id": "n-1",
                    "parent": None,
                    "message": {
                        "id": "m-1",
                        "author": {"role": "user"},
                        "create_time": 1730001001.0,
                        "content": {"content_type": "text", "parts": ["Link logainm and tearma corpora"]},
                        "metadata": {},
                    },
                }
            },
        }
    ]
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("conversations-000.json", json.dumps(shard_0))
        zf.writestr("conversations-001.json", json.dumps(shard_1))
    return path


def _make_anthropic_with_tools_zip(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    convs = [
        {
            "uuid": "conv-anth-tools",
            "name": "GDPR & Ciandlithe Review",
            "created_at": "2026-06-01T10:00:00Z",
            "updated_at": "2026-06-01T10:10:00Z",
            "chat_messages": [
                {
                    "uuid": "am-1",
                    "sender": "human",
                    "text": "Check Irish law Article 17 GDPR erasure rules.",
                    "content": [{"type": "text", "text": "Check Irish law Article 17 GDPR erasure rules."}],
                    "created_at": "2026-06-01T10:00:01Z",
                },
                {
                    "uuid": "am-2",
                    "sender": "assistant",
                    "text": "Here is the summary.",
                    "content": [
                        {"type": "thinking", "thinking": "Evaluating GDPR Art 17 scope"},
                        {"type": "tool_use", "id": "tu-1", "name": "web_search", "input": {"query": "GDPR Art 17"}},
                        {"type": "text", "text": "Here is the summary."},
                    ],
                    "created_at": "2026-06-01T10:00:10Z",
                },
            ],
        }
    ]
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("conversations.json", json.dumps(convs))
    return path


def test_openai_sharded_zip_and_inactive_branches(tmp_path: Path) -> None:
    zip_path = _make_sharded_openai_zip(tmp_path / "openai" / "2026-12-24" / "export.zip")

    # verify_export_archive recognizes sharded conversations-000.json
    receipt = verify_export_archive(zip_path, "openai", write_receipt=False)
    assert receipt.verified is True
    assert receipt.has_conversations_json is True
    assert receipt.conversation_count == 2

    # Default (backward compatible): active branch only
    active_only = parse_openai_export(zip_path, source_account_id="acct-personal")
    assert len(active_only["conversations"]) == 2
    assert all("Old regenerated" not in m["text"] for m in active_only["messages"])
    conv0 = next(c for c in active_only["conversations"] if c["conversation_id"] == "conv-shard-0")
    assert conv0["branch_count"] == 2
    assert conv0["canonical_leaf_id"] == "n-active-a"
    assert conv0["source_provider"] == "openai"
    assert conv0["source_surface"] == "web_export"
    assert conv0["source_account_id"] == "acct-personal"
    assert conv0["privacy_tier"] == DEFAULT_PRIVACY_TIER

    # Full DAG mode: preserves inactive/edited branch with supersession `invalid_at`
    full_dag = parse_openai_export(
        zip_path,
        include_inactive_branches=True,
        source_account_id="acct-personal",
    )
    old_msgs = [m for m in full_dag["messages"] if m["message_id"] == "m-old-a"]
    assert len(old_msgs) == 1
    assert old_msgs[0]["is_active_branch"] is False
    assert old_msgs[0]["parent_message_id"] == "n-u"
    assert old_msgs[0]["invalid_at"] is not None

    # Search & citation events captured
    event_kinds = {e["event_kind"] for e in full_dag["message_events"]}
    assert {"web_search_query", "web_citation"}.issubset(event_kinds)

    # Deterministic domain tagging
    tags_by_conv = {(t["conversation_id"], t["tag_domain"]) for t in full_dag["domain_tags"]}
    assert ("conv-shard-0", "cianfhoghlaim") in tags_by_conv
    assert ("conv-shard-1", "ciancheiltis") in tags_by_conv


def test_anthropic_extracts_thinking_and_tool_events(tmp_path: Path) -> None:
    zip_path = _make_anthropic_with_tools_zip(tmp_path / "anthropic" / "2026-12-24" / "claude.zip")
    parsed = parse_anthropic_export(zip_path, source_account_id="acct-work")
    assert len(parsed["conversations"]) == 1
    assert parsed["conversations"][0]["source_provider"] == "anthropic"
    assert parsed["conversations"][0]["source_account_id"] == "acct-work"
    assert {e["event_kind"] for e in parsed["message_events"]} == {"thinking", "tool_use"}
    assert any(t["tag_domain"] == "ciandlithe" for t in parsed["domain_tags"])


def test_parse_gemini_takeout_myactivity(tmp_path: Path) -> None:
    activity_path = tmp_path / "gemini" / "MyActivity.json"
    activity_path.parent.mkdir(parents=True, exist_ok=True)
    data = [
        {
            "header": "Gemini Apps",
            "title": "Prompted Explain Garda OSINT oversight",
            "titleUrl": "https://gemini.google.com/app/c/abc123def456",
            "time": "2026-08-10T12:00:00.000Z",
            "products": ["Gemini Apps"],
            "safeHtmlItem": [
                {"html": "<p>Here is an <b>overview</b> of oversight.</p>"}
            ],
        },
        {
            "header": "Gemini Apps",
            "title": "Prompted Link to Tuatha MMO design",
            "titleUrl": "https://gemini.google.com/app/c/abc123def456",
            "time": "2026-08-10T12:05:00.000Z",
            "products": ["Gemini Apps"],
            "safeHtmlItem": [
                {"html": "<p>Use SpacetimeDB &amp; PixiJS.</p>"}
            ],
        },
    ]
    activity_path.write_text(json.dumps(data), encoding="utf-8")

    parsed = parse_gemini_takeout_myactivity(activity_path, source_account_id="acct-google")
    assert len(parsed["conversations"]) == 1
    conv = parsed["conversations"][0]
    assert conv["conversation_id"] == "abc123def456"
    assert conv["source_provider"] == "gemini"
    assert conv["source_surface"] == "takeout_activity"
    assert conv["privacy_tier"] == DEFAULT_PRIVACY_TIER
    assert conv["turn_count"] == 4
    assert any("overview" in m["text"] and "<b>" not in m["text"] for m in parsed["messages"])
    assert any("SpacetimeDB & PixiJS" in m["text"] for m in parsed["messages"])
    assert len(parsed["message_events"]) == 2
    domains = {t["tag_domain"] for t in parsed["domain_tags"]}
    assert {"cianchosaint", "tuatha"}.issubset(domains)


def test_parse_codex_session_jsonl(tmp_path: Path) -> None:
    session_file = tmp_path / "codex" / "2026" / "12" / "24" / "rollout-2026-12-24-sess1.jsonl"
    session_file.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        {
            "timestamp": "2026-12-24T08:00:00Z",
            "type": "session_meta",
            "payload": {"id": "codex-sess-1", "cwd": "/Users/dev/cianfhoghlaim"},
        },
        {
            "timestamp": "2026-12-24T08:00:01Z",
            "type": "turn_context",
            "payload": {"model": "codex-mini"},
        },
        {
            "timestamp": "2026-12-24T08:00:02Z",
            "type": "response_item",
            "payload": {
                "id": "codex-msg-1",
                "role": "user",
                "content": [{"type": "input_text", "text": "Refactor DuckLake pipeline"}],
            },
        },
        {
            "timestamp": "2026-12-24T08:00:05Z",
            "type": "response_item",
            "payload": {"type": "function_call", "name": "shell", "arguments": "{\"cmd\":\"ls\"}"},
        },
    ]
    session_file.write_text("\n".join(json.dumps(line) for line in lines), encoding="utf-8")

    parsed = parse_codex_session_jsonl(tmp_path / "codex", source_account_id="local-mac")
    assert len(parsed["conversations"]) == 1
    assert parsed["conversations"][0]["conversation_id"] == "codex-sess-1"
    assert parsed["conversations"][0]["source_surface"] == "cli_local"
    assert parsed["conversations"][0]["model_slug"] == "codex-mini"
    assert len(parsed["messages"]) == 1
    assert parsed["messages"][0]["text"] == "Refactor DuckLake pipeline"
    event_kinds = {e["event_kind"] for e in parsed["message_events"]}
    assert {"session_meta", "turn_context", "function_call"}.issubset(event_kinds)
    assert any(t["tag_domain"] == "cianfhoghlaim" for t in parsed["domain_tags"])


def test_parse_claude_code_jsonl(tmp_path: Path) -> None:
    proj_dir = tmp_path / "claude" / "projects" / "-Users-dev-cianfhoghlaim"
    proj_dir.mkdir(parents=True, exist_ok=True)
    transcript = proj_dir / "cc-sess-1.jsonl"
    lines = [
        {
            "type": "user",
            "uuid": "cc-u1",
            "parentUuid": None,
            "timestamp": "2026-12-24T07:00:00Z",
            "sessionId": "cc-sess-1",
            "cwd": "/Users/dev/cianfhoghlaim",
            "gitBranch": "main",
            "message": {"role": "user", "content": "Inspect Pangolin compose.yaml"},
        },
        {
            "type": "assistant",
            "uuid": "cc-a1",
            "parentUuid": "cc-u1",
            "timestamp": "2026-12-24T07:00:05Z",
            "sessionId": "cc-sess-1",
            "cwd": "/Users/dev/cianfhoghlaim",
            "gitBranch": "main",
            "message": {
                "role": "assistant",
                "model": "claude-sonnet-4",
                "content": [
                    {"type": "text", "text": "Checking compose config."},
                    {"type": "tool_use", "id": "toolu_1", "name": "Read", "input": {"path": "compose.yaml"}},
                ],
                "stop_reason": "tool_use",
                "usage": {"input_tokens": 120, "output_tokens": 45},
            },
        },
    ]
    transcript.write_text("\n".join(json.dumps(line) for line in lines), encoding="utf-8")

    parsed = parse_claude_code_jsonl(tmp_path / "claude" / "projects")
    assert len(parsed["conversations"]) == 1
    conv = parsed["conversations"][0]
    assert conv["conversation_id"] == "cc-sess-1"
    assert conv["source_provider"] == "anthropic"
    assert conv["source_surface"] == "cli_local"
    assert conv["model_slug"] == "claude-sonnet-4"
    assert len(parsed["messages"]) == 2
    assert parsed["messages"][1]["parent_message_id"] == "cc-u1"
    event_kinds = {e["event_kind"] for e in parsed["message_events"]}
    assert {"tool_use", "token_usage"}.issubset(event_kinds)
    assert any(t["tag_domain"] == "infra" for t in parsed["domain_tags"])


def test_dlt_source_loads_all_new_resources_idempotently(tmp_path: Path) -> None:
    root = tmp_path / "exports"
    _make_sharded_openai_zip(root / "openai" / "2026-12-24" / "chatgpt.zip")
    _make_anthropic_with_tools_zip(root / "anthropic" / "2026-12-24" / "claude.zip")
    gemini_file = root / "gemini" / "2026-12-24" / "MyActivity.json"
    gemini_file.parent.mkdir(parents=True, exist_ok=True)
    gemini_file.write_text(
        json.dumps(
            [
                {
                    "header": "Gemini Apps",
                    "title": "Prompted Check Pydantic v2 schema",
                    "titleUrl": "https://gemini.google.com/app/c/gem999888",
                    "time": "2026-11-01T09:00:00Z",
                    "safeHtmlItem": [{"html": "<p>Looks good.</p>"}],
                }
            ]
        ),
        encoding="utf-8",
    )

    codex_dir = tmp_path / "codex_sessions"
    codex_dir.mkdir()
    (codex_dir / "history.jsonl").write_text(
        json.dumps({"ts": 1730000000, "text": "Fix Infisical locket mount"}),
        encoding="utf-8",
    )

    claude_dir = tmp_path / "claude_projects"
    claude_dir.mkdir()
    (claude_dir / "s1.jsonl").write_text(
        json.dumps(
            {
                "type": "user",
                "uuid": "u1",
                "timestamp": "2026-12-24T06:00:00Z",
                "sessionId": "cc-s1",
                "message": {"role": "user", "content": "Review Tuatha Anam"},
            }
        ),
        encoding="utf-8",
    )

    db_path = tmp_path / "vault.duckdb"
    pipeline = create_ai_provider_exports_pipeline(
        duckdb_path=db_path,
        pipelines_dir=tmp_path / ".dlt_pipelines",
    )
    src_kwargs = {
        "exports_root": root,
        "write_receipts": True,
        "include_inactive_branches": True,
        "codex_sessions_root": codex_dir,
        "claude_projects_root": claude_dir,
        "source_account_id": "test-acct",
    }
    pipeline.run(ai_provider_exports_source(**src_kwargs))
    pipeline.run(ai_provider_exports_source(**src_kwargs))

    with duckdb.connect(str(db_path), read_only=True) as conn:
        convs = conn.execute("SELECT COUNT(*) FROM ai_provider_exports.ai_conversations").fetchone()[0]
        events = conn.execute("SELECT COUNT(*) FROM ai_provider_exports.ai_message_events").fetchone()[0]
        tags = conn.execute("SELECT COUNT(*) FROM ai_provider_exports.ai_domain_tags").fetchone()[0]

    assert convs == 6  # 2 openai shards + 1 anthropic + 1 gemini + 1 codex + 1 claude code
    assert events >= 5
    assert tags >= 4


def test_classify_domain_tags_empty() -> None:
    assert classify_domain_tags("", source_provider="openai", conversation_id="c1") == []
