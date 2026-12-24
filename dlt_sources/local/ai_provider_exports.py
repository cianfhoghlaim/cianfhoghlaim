"""OpenAI, Anthropic & Gemini AI Provider Exports DLT source (local-first, zero cloud egress).

Scans `stedding/ai_provider_exports/{openai,anthropic,gemini}/` (and optional local
CLI session directories) for:
- Consumer `.zip` exports (ChatGPT, including sharded `conversations-*.json`, & Claude)
- Google Gemini Takeout `MyActivity.json` exports
- OpenAI Codex local CLI session JSONL (`rollout-*.jsonl[.zst]` / `history.jsonl`)
- Anthropic Claude Code local session transcripts (`~/.claude/projects/<cwd>/*.jsonl`)
- Developer Platform API JSONL dumps (`api_dump/*.jsonl`)
- Immutable local erasure audit logs (`erasure_audit.jsonl`)

Yields 7 normalized DLT resources with `write_disposition="merge"`:
1. `ai_export_archives`       — verified archive manifests + SHA-256 receipts
2. `ai_conversations`         — unified OpenAI, Anthropic & Gemini conversation headers
3. `ai_messages`              — ordered turns with branch metadata, content parts & attachments
4. `ai_memories_and_projects` — custom instructions, memories, Claude Projects & API objects
5. `ai_erasure_audit_log`     — local audit trail of verifications, API deletes & GDPR DSARs
6. `ai_message_events`        — search metadata, citations, tool calls, usage & activity events
7. `ai_domain_tags`           — deterministic offline keyword domain tags

All data lands locally in gitignored `stedding/lakehouse/ai_provider_vault.duckdb`
and is never committed to Git or sent to external cloud APIs.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt
import structlog

from ._ai_provider_parsers import (
    DEFAULT_ACCOUNT_ID,
    DEFAULT_PRIVACY_TIER,
    ProviderName,
    parse_anthropic_export,
    parse_claude_code_jsonl,
    parse_codex_session_jsonl,
    parse_developer_api_dump,
    parse_gemini_takeout_myactivity,
    parse_openai_export,
    verify_export_archive,
)

logger = structlog.get_logger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_AI_EXPORTS_ROOT = Path(
    os.environ.get(
        "AI_PROVIDER_EXPORTS_ROOT",
        str(REPO_ROOT / "stedding" / "ai_provider_exports"),
    )
)

DEFAULT_AI_EXPORTS_DUCKDB = Path(
    os.environ.get(
        "AI_PROVIDER_EXPORTS_DUCKDB",
        str(REPO_ROOT / "stedding" / "lakehouse" / "ai_provider_vault.duckdb"),
    )
)

SUPPORTED_PROVIDERS: tuple[ProviderName, ...] = ("openai", "anthropic")


def _discover_provider_zips(root: Path) -> list[tuple[ProviderName, Path]]:
    """Discover all `.zip` archives under `<root>/{openai,anthropic}/`."""
    found: list[tuple[ProviderName, Path]] = []
    if not root.exists():
        return found
    for provider in SUPPORTED_PROVIDERS:
        provider_dir = root / provider
        if not provider_dir.exists():
            continue
        for zip_path in sorted(provider_dir.rglob("*.zip")):
            if zip_path.is_file() and not zip_path.name.startswith("._"):
                found.append((provider, zip_path))
    return found


def _discover_api_dump_dirs(root: Path) -> list[tuple[ProviderName, Path]]:
    """Discover `api_dump` directories under `<root>/{openai,anthropic}/`."""
    found: list[tuple[ProviderName, Path]] = []
    if not root.exists():
        return found
    for provider in SUPPORTED_PROVIDERS:
        provider_dir = root / provider
        if not provider_dir.exists():
            continue
        for dump_dir in sorted(provider_dir.rglob("api_dump")):
            if dump_dir.is_dir():
                found.append((provider, dump_dir))
    return found


def _discover_gemini_myactivity(root: Path) -> list[Path]:
    """Discover `MyActivity.json` files under `<root>/gemini/`."""
    gemini_dir = root / "gemini"
    if not gemini_dir.exists():
        return []
    return sorted(
        p
        for p in gemini_dir.rglob("MyActivity.json")
        if p.is_file() and not p.name.startswith("._")
    )


@dlt.source(name="ai_provider_exports")
def ai_provider_exports_source(
    exports_root: Path | str = DEFAULT_AI_EXPORTS_ROOT,
    write_receipts: bool = True,
    *,
    include_inactive_branches: bool = False,
    codex_sessions_root: Path | str | None = None,
    claude_projects_root: Path | str | None = None,
    gemini_takeout_paths: list[Path | str] | None = None,
    source_account_id: str = DEFAULT_ACCOUNT_ID,
    privacy_tier: str = DEFAULT_PRIVACY_TIER,
) -> list[Any]:
    """DLT source for local OpenAI, Anthropic, and Gemini exports + erasure audit logs."""
    root = Path(exports_root)

    archives_rows: list[dict[str, Any]] = []
    conversations_rows: list[dict[str, Any]] = []
    messages_rows: list[dict[str, Any]] = []
    memories_rows: list[dict[str, Any]] = []
    events_rows: list[dict[str, Any]] = []
    domain_tags_rows: list[dict[str, Any]] = []

    def _extend_parsed(parsed: dict[str, list[dict[str, Any]]]) -> None:
        conversations_rows.extend(parsed.get("conversations", []))
        messages_rows.extend(parsed.get("messages", []))
        memories_rows.extend(parsed.get("memories_and_projects", []))
        events_rows.extend(parsed.get("message_events", []))
        domain_tags_rows.extend(parsed.get("domain_tags", []))

    for provider, zip_path in _discover_provider_zips(root):
        try:
            receipt = verify_export_archive(
                zip_path,
                provider,
                write_receipt=write_receipts,
            )
        except OSError as exc:
            logger.warning(
                "ai_export.archive_read_failed",
                provider=provider,
                path=str(zip_path),
                error=str(exc),
            )
            continue

        archives_rows.append(
            {
                "archive_sha256": receipt.archive_sha256,
                "provider": receipt.provider,
                "export_id": receipt.export_id,
                "archive_path": receipt.archive_path,
                "byte_size": receipt.byte_size,
                "gemini_upload_eligible": receipt.gemini_upload_eligible,
                "member_count": receipt.member_count,
                "has_conversations_json": receipt.has_conversations_json,
                "conversation_count": receipt.conversation_count,
                "message_count": receipt.message_count,
                "verified": receipt.verified,
                "verified_at": receipt.verified_at,
                "notes_json": json.dumps(receipt.notes, ensure_ascii=False),
            }
        )

        if not receipt.verified:
            continue

        parsed = (
            parse_openai_export(
                zip_path,
                archive_sha256=receipt.archive_sha256,
                include_inactive_branches=include_inactive_branches,
                source_account_id=source_account_id,
                privacy_tier=privacy_tier,
            )
            if provider == "openai"
            else parse_anthropic_export(
                zip_path,
                archive_sha256=receipt.archive_sha256,
                source_account_id=source_account_id,
                privacy_tier=privacy_tier,
            )
        )
        _extend_parsed(parsed)

    for provider, dump_dir in _discover_api_dump_dirs(root):
        memories_rows.extend(parse_developer_api_dump(dump_dir, provider))

    gemini_paths: list[Path] = _discover_gemini_myactivity(root)
    if gemini_takeout_paths:
        gemini_paths.extend(Path(p) for p in gemini_takeout_paths)
    for gemini_path in gemini_paths:
        if gemini_path.is_file():
            _extend_parsed(
                parse_gemini_takeout_myactivity(
                    gemini_path,
                    source_account_id=source_account_id,
                    privacy_tier=privacy_tier,
                )
            )

    if codex_sessions_root is not None:
        codex_path = Path(codex_sessions_root)
        if codex_path.exists():
            _extend_parsed(
                parse_codex_session_jsonl(
                    codex_path,
                    source_account_id=source_account_id,
                    privacy_tier=privacy_tier,
                )
            )

    if claude_projects_root is not None:
        claude_path = Path(claude_projects_root)
        if claude_path.exists():
            _extend_parsed(
                parse_claude_code_jsonl(
                    claude_path,
                    source_account_id=source_account_id,
                    privacy_tier=privacy_tier,
                )
            )

    @dlt.resource(
        name="ai_export_archives",
        write_disposition="merge",
        primary_key="archive_sha256",
    )
    def ai_export_archives() -> Iterator[dict[str, Any]]:
        yield from archives_rows

    @dlt.resource(
        name="ai_conversations",
        write_disposition="merge",
        primary_key=["provider", "conversation_id"],
    )
    def ai_conversations() -> Iterator[dict[str, Any]]:
        yield from conversations_rows

    @dlt.resource(
        name="ai_messages",
        write_disposition="merge",
        primary_key=["provider", "conversation_id", "message_id"],
    )
    def ai_messages() -> Iterator[dict[str, Any]]:
        yield from messages_rows

    @dlt.resource(
        name="ai_memories_and_projects",
        write_disposition="merge",
        primary_key=["provider", "item_kind", "item_id"],
    )
    def ai_memories_and_projects() -> Iterator[dict[str, Any]]:
        yield from memories_rows

    @dlt.resource(
        name="ai_erasure_audit_log",
        write_disposition="merge",
        primary_key="event_id",
    )
    def ai_erasure_audit_log() -> Iterator[dict[str, Any]]:
        if not root.exists():
            return
        for audit_file in sorted(root.rglob("erasure_audit.jsonl")):
            with audit_file.open("r", encoding="utf-8") as fh:
                for line_no, raw in enumerate(fh, start=1):
                    line = raw.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError:
                        logger.warning(
                            "ai_export.audit_log_invalid_json",
                            path=str(audit_file),
                            line_no=line_no,
                        )
                        continue
                    if isinstance(row, dict) and row.get("event_id"):
                        yield row

    @dlt.resource(
        name="ai_message_events",
        write_disposition="merge",
        primary_key=["source_provider", "conversation_id", "event_id"],
    )
    def ai_message_events() -> Iterator[dict[str, Any]]:
        yield from events_rows

    @dlt.resource(
        name="ai_domain_tags",
        write_disposition="merge",
        primary_key=[
            "source_provider",
            "conversation_id",
            "source_account_id",
            "tag_domain",
        ],
    )
    def ai_domain_tags() -> Iterator[dict[str, Any]]:
        yield from domain_tags_rows

    return [
        ai_export_archives,
        ai_conversations,
        ai_messages,
        ai_memories_and_projects,
        ai_erasure_audit_log,
        ai_message_events,
        ai_domain_tags,
    ]


def create_ai_provider_exports_pipeline(
    duckdb_path: Path | str = DEFAULT_AI_EXPORTS_DUCKDB,
    dataset_name: str = "ai_provider_exports",
    pipelines_dir: Path | str | None = None,
) -> dlt.Pipeline:
    """Create a local-only DuckDB DLT pipeline for AI provider exports.

    Intentionally isolated from remote ``DUCKLAKE_DESTINATION`` backends so
    personal/local AI export archives stay zero-egress on disk. Override the
    default path with ``CIANFHOGHLAIM_AI_EXPORTS_DUCKDB``.
    """
    env_override = os.environ.get("CIANFHOGHLAIM_AI_EXPORTS_DUCKDB")
    resolved_path = env_override if (env_override and Path(duckdb_path) == Path(DEFAULT_AI_EXPORTS_DUCKDB)) else duckdb_path
    db_path = Path(resolved_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    kwargs: dict[str, Any] = {}
    if pipelines_dir is not None:
        kwargs["pipelines_dir"] = str(pipelines_dir)
    return dlt.pipeline(
        pipeline_name="ai_provider_exports",
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name=dataset_name,
        **kwargs,
    )
