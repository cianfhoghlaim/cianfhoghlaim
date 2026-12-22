"""Parsers and integrity verification for OpenAI and Anthropic data exports.

Supports:
1. OpenAI (ChatGPT) consumer `.zip` exports (`conversations.json` tree-structured
   `mapping` DAG, `user.json`, `shared_conversations.json`, `memories.json` /
   `model_comparisons.json` when present).
2. Anthropic (Claude) consumer `.zip` exports (`conversations.json` linear
   `chat_messages`, `projects.json`, `users.json`).
3. Developer platform JSONL snapshots produced by `_ai_provider_api.py`.
4. SHA-256 verification receipts + Gemini 5 GB upload eligibility checks.

All files stay strictly inside local gitignored `stedding/ai_provider_exports/`.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger(__name__)

ProviderName = Literal["openai", "anthropic"]

# Gemini full chat-history upload limit (5 GiB).
GEMINI_MAX_UPLOAD_BYTES = 5 * 1024 * 1024 * 1024

RECEIPT_FILENAME = "receipt.json"


class ExportVerificationReceipt(BaseModel):
    """Cryptographic verification receipt for a locally landed provider export."""

    provider: ProviderName
    export_id: str
    archive_path: str
    archive_sha256: str
    byte_size: int
    gemini_upload_eligible: bool
    member_count: int
    has_conversations_json: bool
    conversation_count: int
    message_count: int
    verified: bool
    verified_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    notes: list[str] = Field(default_factory=list)


def compute_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute hex SHA-256 digest of a file without loading it all into RAM."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def _epoch_to_iso(value: Any) -> str | None:
    """Convert Unix epoch seconds or ISO string to an ISO-8601 UTC string."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), tz=UTC).isoformat()
        except (OSError, OverflowError, ValueError):
            return None
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _extract_openai_text(content: dict[str, Any] | None) -> tuple[str, list[str]]:
    """Extract plain text and attachment names from an OpenAI message content dict."""
    if not isinstance(content, dict):
        return "", []
    parts = content.get("parts")
    text_chunks: list[str] = []
    attachments: list[str] = []
    if isinstance(parts, list):
        for part in parts:
            if isinstance(part, str):
                if part:
                    text_chunks.append(part)
            elif isinstance(part, dict):
                if isinstance(part.get("text"), str) and part["text"]:
                    text_chunks.append(part["text"])
                elif part.get("asset_pointer"):
                    attachments.append(str(part["asset_pointer"]))
                elif part.get("name"):
                    attachments.append(str(part["name"]))
    elif isinstance(content.get("text"), str):
        text_chunks.append(content["text"])
    return "\n".join(text_chunks).strip(), attachments


def _traverse_openai_mapping(
    mapping: dict[str, Any],
    current_node: str | None,
) -> list[dict[str, Any]]:
    """Walk OpenAI's conversation tree from `current_node` back to root.

    Falls back to topological timestamp order when `current_node` is absent or
    dangling, ensuring edited branches do not silently drop turns.
    """
    if not isinstance(mapping, dict) or not mapping:
        return []

    chain: list[dict[str, Any]] = []
    visited: set[str] = set()
    node_id = current_node

    while node_id and node_id in mapping and node_id not in visited:
        visited.add(node_id)
        node = mapping[node_id]
        if isinstance(node, dict):
            chain.append(node)
            node_id = node.get("parent")
        else:
            break

    if chain:
        chain.reverse()
        return chain

    # Fallback: sort all nodes with messages by create_time
    nodes = [n for n in mapping.values() if isinstance(n, dict)]
    nodes.sort(
        key=lambda n: float(((n.get("message") or {}).get("create_time")) or 0.0)
    )
    return nodes


def _read_zip_json(zf: zipfile.ZipFile, filename: str) -> Any | None:
    """Find and parse a JSON member inside a zip (supports root or 1-level subdir)."""
    candidates = [
        name
        for name in zf.namelist()
        if not name.startswith("__MACOSX/")
        and Path(name).name == filename
    ]
    if not candidates:
        return None
    # Prefer shallowest path
    candidates.sort(key=lambda n: (n.count("/"), len(n)))
    with zf.open(candidates[0]) as fh:
        return json.loads(fh.read().decode("utf-8"))


def parse_openai_export(
    zip_path: Path,
    archive_sha256: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Parse an OpenAI ChatGPT `.zip` export into normalized row lists."""
    sha = archive_sha256 or compute_sha256(zip_path)
    conversations_rows: list[dict[str, Any]] = []
    messages_rows: list[dict[str, Any]] = []
    memories_rows: list[dict[str, Any]] = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        raw_convs = _read_zip_json(zf, "conversations.json") or []
        if isinstance(raw_convs, list):
            for idx, conv in enumerate(raw_convs):
                if not isinstance(conv, dict):
                    continue
                conv_id = str(conv.get("conversation_id") or conv.get("id") or f"openai_{idx}")
                title = str(conv.get("title") or "Untitled Conversation")
                mapping = conv.get("mapping") or {}
                nodes = _traverse_openai_mapping(mapping, conv.get("current_node"))

                turn_idx = 0
                model_slug = conv.get("default_model_slug")
                for node in nodes:
                    msg = node.get("message")
                    if not isinstance(msg, dict):
                        continue
                    author = msg.get("author") or {}
                    role = str(author.get("role") or "unknown")
                    text, attachments = _extract_openai_text(msg.get("content"))
                    meta = msg.get("metadata") or {}
                    if not model_slug and isinstance(meta, dict):
                        model_slug = meta.get("model_slug")
                    if not text and not attachments and role == "system":
                        continue

                    # Capture custom instructions embedded in system user_context_message_data
                    if isinstance(meta, dict) and meta.get("user_context_message_data"):
                        memories_rows.append(
                            {
                                "provider": "openai",
                                "item_kind": "custom_instructions",
                                "item_id": f"{conv_id}_context",
                                "title": f"Custom Instructions ({title})",
                                "content": json.dumps(
                                    meta["user_context_message_data"],
                                    ensure_ascii=False,
                                ),
                                "created_at": _epoch_to_iso(msg.get("create_time")),
                                "source_archive_sha256": sha,
                            }
                        )

                    msg_id = str(msg.get("id") or node.get("id") or f"{conv_id}_{turn_idx}")
                    messages_rows.append(
                        {
                            "provider": "openai",
                            "conversation_id": conv_id,
                            "message_id": msg_id,
                            "turn_index": turn_idx,
                            "role": role,
                            "text": text,
                            "content_parts_json": json.dumps(
                                msg.get("content") or {},
                                ensure_ascii=False,
                            ),
                            "attachment_names": json.dumps(attachments, ensure_ascii=False),
                            "model_slug": meta.get("model_slug") if isinstance(meta, dict) else None,
                            "created_at": _epoch_to_iso(msg.get("create_time")),
                            "source_archive_sha256": sha,
                        }
                    )
                    turn_idx += 1

                conversations_rows.append(
                    {
                        "provider": "openai",
                        "conversation_id": conv_id,
                        "title": title,
                        "created_at": _epoch_to_iso(conv.get("create_time")),
                        "updated_at": _epoch_to_iso(conv.get("update_time")),
                        "model_slug": str(model_slug) if model_slug else None,
                        "turn_count": turn_idx,
                        "is_archived": bool(conv.get("is_archived", False)),
                        "source_archive_sha256": sha,
                    }
                )

        # Optional user profile
        user_obj = _read_zip_json(zf, "user.json")
        if isinstance(user_obj, dict):
            memories_rows.append(
                {
                    "provider": "openai",
                    "item_kind": "user_profile",
                    "item_id": str(user_obj.get("id") or "openai_user"),
                    "title": "OpenAI Account Profile",
                    "content": json.dumps(user_obj, ensure_ascii=False),
                    "created_at": None,
                    "source_archive_sha256": sha,
                }
            )

        # Optional memories.json (when included in newer ChatGPT exports)
        memories_obj = _read_zip_json(zf, "memories.json")
        if isinstance(memories_obj, list):
            for m_idx, mem in enumerate(memories_obj):
                if isinstance(mem, dict):
                    memories_rows.append(
                        {
                            "provider": "openai",
                            "item_kind": "memory",
                            "item_id": str(mem.get("id") or f"openai_mem_{m_idx}"),
                            "title": "ChatGPT Memory",
                            "content": str(mem.get("content") or mem.get("text") or json.dumps(mem)),
                            "created_at": _epoch_to_iso(mem.get("created_at")),
                            "source_archive_sha256": sha,
                        }
                    )

    return {
        "conversations": conversations_rows,
        "messages": messages_rows,
        "memories_and_projects": memories_rows,
    }


def parse_anthropic_export(
    zip_path: Path,
    archive_sha256: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Parse an Anthropic Claude `.zip` export into normalized row lists."""
    sha = archive_sha256 or compute_sha256(zip_path)
    conversations_rows: list[dict[str, Any]] = []
    messages_rows: list[dict[str, Any]] = []
    memories_rows: list[dict[str, Any]] = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        raw_convs = _read_zip_json(zf, "conversations.json") or []
        if isinstance(raw_convs, list):
            for idx, conv in enumerate(raw_convs):
                if not isinstance(conv, dict):
                    continue
                conv_id = str(conv.get("uuid") or conv.get("id") or f"anthropic_{idx}")
                title = str(conv.get("name") or conv.get("title") or "Untitled Conversation")
                chat_messages = conv.get("chat_messages") or []

                turn_idx = 0
                for msg in chat_messages:
                    if not isinstance(msg, dict):
                        continue
                    sender = str(msg.get("sender") or "unknown").lower()
                    role = "user" if sender == "human" else ("assistant" if sender == "assistant" else sender)

                    text = str(msg.get("text") or "").strip()
                    content_blocks = msg.get("content") or []
                    if not text and isinstance(content_blocks, list):
                        text = "\n".join(
                            str(b.get("text") or "")
                            for b in content_blocks
                            if isinstance(b, dict) and b.get("text")
                        ).strip()

                    attachments: list[str] = []
                    for att in msg.get("attachments") or []:
                        if isinstance(att, dict) and att.get("file_name"):
                            attachments.append(str(att["file_name"]))
                    for fobj in msg.get("files") or []:
                        if isinstance(fobj, dict) and fobj.get("file_name"):
                            attachments.append(str(fobj["file_name"]))

                    msg_id = str(msg.get("uuid") or f"{conv_id}_{turn_idx}")
                    messages_rows.append(
                        {
                            "provider": "anthropic",
                            "conversation_id": conv_id,
                            "message_id": msg_id,
                            "turn_index": turn_idx,
                            "role": role,
                            "text": text,
                            "content_parts_json": json.dumps(content_blocks, ensure_ascii=False),
                            "attachment_names": json.dumps(attachments, ensure_ascii=False),
                            "model_slug": conv.get("model"),
                            "created_at": _epoch_to_iso(msg.get("created_at")),
                            "source_archive_sha256": sha,
                        }
                    )
                    turn_idx += 1

                conversations_rows.append(
                    {
                        "provider": "anthropic",
                        "conversation_id": conv_id,
                        "title": title,
                        "created_at": _epoch_to_iso(conv.get("created_at")),
                        "updated_at": _epoch_to_iso(conv.get("updated_at")),
                        "model_slug": conv.get("model"),
                        "turn_count": turn_idx,
                        "is_archived": False,
                        "source_archive_sha256": sha,
                    }
                )

        # Projects (prompt templates + project knowledge docs)
        raw_projects = _read_zip_json(zf, "projects.json") or []
        if isinstance(raw_projects, list):
            for p_idx, proj in enumerate(raw_projects):
                if not isinstance(proj, dict):
                    continue
                proj_id = str(proj.get("uuid") or f"claude_project_{p_idx}")
                memories_rows.append(
                    {
                        "provider": "anthropic",
                        "item_kind": "project",
                        "item_id": proj_id,
                        "title": str(proj.get("name") or "Claude Project"),
                        "content": json.dumps(
                            {
                                "description": proj.get("description"),
                                "prompt_template": proj.get("prompt_template"),
                                "docs": proj.get("docs") or [],
                            },
                            ensure_ascii=False,
                        ),
                        "created_at": _epoch_to_iso(proj.get("created_at")),
                        "source_archive_sha256": sha,
                    }
                )

        # Users metadata
        raw_users = _read_zip_json(zf, "users.json")
        if isinstance(raw_users, list):
            for u_idx, user in enumerate(raw_users):
                if isinstance(user, dict):
                    memories_rows.append(
                        {
                            "provider": "anthropic",
                            "item_kind": "user_profile",
                            "item_id": str(user.get("uuid") or f"anthropic_user_{u_idx}"),
                            "title": "Anthropic Account Profile",
                            "content": json.dumps(user, ensure_ascii=False),
                            "created_at": None,
                            "source_archive_sha256": sha,
                        }
                    )

    return {
        "conversations": conversations_rows,
        "messages": messages_rows,
        "memories_and_projects": memories_rows,
    }


def parse_developer_api_dump(dump_dir: Path, provider: ProviderName) -> Iterator[dict[str, Any]]:
    """Yield normalized `memories_and_projects` rows from JSONL developer API dumps."""
    if not dump_dir.exists():
        return
    for jsonl_path in sorted(dump_dir.glob("*.jsonl")):
        resource_kind = jsonl_path.stem
        with jsonl_path.open("r", encoding="utf-8") as fh:
            for line_no, raw_line in enumerate(fh, start=1):
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    logger.warning(
                        "ai_export.api_dump_invalid_json",
                        path=str(jsonl_path),
                        line_no=line_no,
                    )
                    continue
                if not isinstance(obj, dict):
                    continue
                item_id = str(obj.get("id") or f"{resource_kind}_{line_no}")
                yield {
                    "provider": provider,
                    "item_kind": f"api_{resource_kind}",
                    "item_id": item_id,
                    "title": str(obj.get("filename") or obj.get("name") or item_id),
                    "content": json.dumps(obj, ensure_ascii=False),
                    "created_at": _epoch_to_iso(obj.get("created_at")),
                    "source_archive_sha256": f"api_dump:{jsonl_path.parent.name}",
                }


def verify_export_archive(
    zip_path: Path,
    provider: ProviderName,
    *,
    write_receipt: bool = True,
) -> ExportVerificationReceipt:
    """Verify a provider `.zip` export and optionally write a sidecar `receipt.json`."""
    resolved = zip_path.resolve()
    notes: list[str] = []

    if not resolved.exists() or not resolved.is_file():
        raise FileNotFoundError(f"Export archive does not exist: {resolved}")

    byte_size = resolved.stat().st_size
    archive_sha256 = compute_sha256(resolved)
    gemini_upload_eligible = 0 < byte_size <= GEMINI_MAX_UPLOAD_BYTES
    if byte_size > GEMINI_MAX_UPLOAD_BYTES:
        notes.append(
            f"Archive size ({byte_size:,} bytes) exceeds Gemini's 5 GB upload limit."
        )

    export_id = resolved.parent.name if resolved.parent.name != provider else resolved.stem
    has_conversations = False
    member_count = 0
    conversation_count = 0
    message_count = 0
    verified = False

    if not zipfile.is_zipfile(resolved):
        notes.append("File is not a valid ZIP archive.")
    else:
        with zipfile.ZipFile(resolved, "r") as zf:
            bad_member = zf.testzip()
            member_count = len(zf.namelist())
            has_conversations = any(
                Path(name).name == "conversations.json"
                and not name.startswith("__MACOSX/")
                for name in zf.namelist()
            )
            if bad_member is not None:
                notes.append(f"Corrupt ZIP member detected: {bad_member}")

        if not notes and has_conversations:
            parsed = (
                parse_openai_export(resolved, archive_sha256=archive_sha256)
                if provider == "openai"
                else parse_anthropic_export(resolved, archive_sha256=archive_sha256)
            )
            conversation_count = len(parsed["conversations"])
            message_count = len(parsed["messages"])
            verified = True
        elif not has_conversations:
            notes.append("Missing conversations.json in archive.")

    receipt = ExportVerificationReceipt(
        provider=provider,
        export_id=export_id,
        archive_path=str(resolved),
        archive_sha256=archive_sha256,
        byte_size=byte_size,
        gemini_upload_eligible=gemini_upload_eligible,
        member_count=member_count,
        has_conversations_json=has_conversations,
        conversation_count=conversation_count,
        message_count=message_count,
        verified=verified,
        notes=notes,
    )

    if write_receipt:
        receipt_path = resolved.parent / RECEIPT_FILENAME
        receipt_path.write_text(receipt.model_dump_json(indent=2), encoding="utf-8")

    return receipt
