"""Parsers and integrity verification for OpenAI, Anthropic, and Gemini data exports.

Supports:
1. OpenAI (ChatGPT) consumer `.zip` exports (`conversations.json` and sharded
   `conversations-*.json`, tree-structured `mapping` DAG preserving branch metadata,
   `user.json`, `shared_conversations.json`, `memories.json`).
2. Anthropic (Claude) consumer `.zip` exports (`conversations.json` linear
   `chat_messages`, `projects.json`, `users.json`).
3. Google Gemini Takeout `MyActivity.json` exports (groups turns by conversation ID
   from `titleUrl`, strips HTML safely, emits activity/search events).
4. OpenAI Codex local CLI session logs (`~/.codex/sessions/**/rollout-*.jsonl`,
   optional `.jsonl.zst` when `zstandard` is installed, plus `history.jsonl`).
5. Anthropic Claude Code local session transcripts (`~/.claude/projects/<cwd>/*.jsonl`).
6. Developer platform JSONL snapshots produced by `_ai_provider_api.py`.
7. SHA-256 verification receipts + Gemini 5 GB upload eligibility checks.
8. Deterministic offline domain tagging across `cianfhoghlaim`, `cianchosaint`,
   `ciandlithe`, `tuatha`, `ciancheiltis`, `infra`, and `personal`.

All files stay strictly inside local gitignored `stedding/ai_provider_exports/`.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import zipfile
from collections import defaultdict
from collections.abc import Iterator
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Literal

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger(__name__)

ProviderName = Literal["openai", "anthropic"]
SourceProvider = Literal["openai", "anthropic", "gemini"]
SourceSurface = Literal[
    "web_export",
    "cli_local",
    "takeout_activity",
    "drive_doc",
    "compliance_api",
    "vault_api",
]

DEFAULT_PRIVACY_TIER = "zero_egress_stedding"
DEFAULT_ACCOUNT_ID = "default"

# Gemini full chat-history upload limit (5 GiB).
GEMINI_MAX_UPLOAD_BYTES = 5 * 1024 * 1024 * 1024

RECEIPT_FILENAME = "receipt.json"

_CONVERSATION_SHARD_RE = re.compile(r"^conversations(?:-\d+)?\.json$")
_GEMINI_CONV_URL_RE = re.compile(r"/app/(?:c/)?([A-Za-z0-9_-]{6,})")

# Deterministic offline keyword map for cross-domain routing (zero network calls).
_DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "cianfhoghlaim": (
        "cianfhoghlaim",
        "ncca",
        "leaving cert",
        "junior cycle",
        "syllabus",
        "curriculum",
        "biep",
        "ducklake",
        "structured",
        "dagster",
        "cocoindex",
        "marimo",
        "motherduck",
        "lancedb",
    ),
    "cianchosaint": (
        "cianchosaint",
        "chosaint_vault",
        "garda",
        "osint",
        "surveillance",
        "policing",
        "foi",
        "public inquiry",
        "politician",
        "oireachtas",
    ),
    "ciandlithe": (
        "ciandlithe",
        "dlithe_vault",
        "statute",
        "irish law",
        "high court",
        "supreme court",
        "data protection",
        "gdpr",
        "article 17",
        "litigation",
        "solicitor",
        "barrister",
    ),
    "tuatha": (
        "tuatha",
        "anam",
        "spacetimedb",
        "pixijs",
        "babylon",
        "mmo",
        "formative assessment",
        "realm-canvas",
        "realm-3d",
    ),
    "ciancheiltis": (
        "ciancheiltis",
        "gaeilge",
        "scots gaelic",
        "scottish gaelic",
        "welsh",
        "cornish",
        "manx",
        "breton",
        "ulster scots",
        "celtic",
        "logainm",
        "tearma",
        "duchas",
    ),
    "infra": (
        "pangolin",
        "infisical",
        "locket",
        "komodo",
        "docker",
        "compose.yaml",
        "arm1-oci",
        "garage",
        "traefik",
        "wireguard",
        "mise",
        "unsloth",
    ),
    "personal": (
        "identity",
        "medical",
        "mortgage",
        "family",
        "holiday",
        "recipe",
        "fitness",
        "journal",
    ),
}


class _HTMLTextExtractor(HTMLParser):
    """Minimal stdlib HTML-to-text extractor for Takeout `safeHtmlItem` blocks."""

    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data:
            self._parts.append(data)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4"}:
            self._parts.append("\n")

    def get_text(self) -> str:
        joined = html.unescape("".join(self._parts))
        lines = [line.strip() for line in joined.splitlines()]
        return "\n".join(line for line in lines if line)


def _strip_html(raw: str | None) -> str:
    """Safely strip HTML tags from Takeout markup using stdlib `HTMLParser`."""
    if not raw:
        return ""
    extractor = _HTMLTextExtractor()
    try:
        extractor.feed(raw)
        extractor.close()
        return extractor.get_text()
    except Exception:
        return html.unescape(re.sub(r"<[^>]+>", " ", raw)).strip()


def _utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(UTC).isoformat()


def _make_event_id(*parts: str) -> str:
    """Compute a stable short SHA-256 event identifier."""
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return f"evt_{digest[:24]}"


def classify_domain_tags(
    text: str,
    *,
    source_provider: SourceProvider,
    conversation_id: str,
    source_account_id: str = DEFAULT_ACCOUNT_ID,
    ingested_at: str | None = None,
) -> list[dict[str, Any]]:
    """Deterministic offline keyword tagger across canonical workspace domains.

    Zero external network calls. Returns one row per matched domain.
    """
    if not text or not text.strip():
        return []
    lowered = text.lower()
    now_iso = ingested_at or _utc_now_iso()
    rows: list[dict[str, Any]] = []
    for domain, keywords in _DOMAIN_KEYWORDS.items():
        hits = [kw for kw in keywords if kw in lowered]
        if not hits:
            continue
        confidence = min(1.0, round(0.45 + 0.15 * len(hits), 3))
        rows.append(
            {
                "source_provider": source_provider,
                "provider": source_provider,
                "conversation_id": conversation_id,
                "source_account_id": source_account_id,
                "tag_domain": domain,
                "tag_source": "keyword_rules",
                "matched_terms_json": json.dumps(hits, ensure_ascii=False),
                "confidence": confidence,
                "classifier_tier": "deterministic_offline",
                "ingested_at": now_iso,
            }
        )
    return rows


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
    verified_at: str = Field(default_factory=_utc_now_iso)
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


def _analyze_openai_mapping(
    mapping: dict[str, Any],
    current_node: str | None,
) -> tuple[list[dict[str, Any]], set[str], str | None, int]:
    """Analyze OpenAI's conversation DAG.

    Returns `(active_chain, active_ids, canonical_leaf_id, branch_count)`.
    """
    if not isinstance(mapping, dict) or not mapping:
        return [], set(), None, 0

    chain: list[dict[str, Any]] = []
    active_ids: set[str] = set()
    node_id = current_node

    while node_id and node_id in mapping and node_id not in active_ids:
        active_ids.add(node_id)
        node = mapping[node_id]
        if isinstance(node, dict):
            chain.append(node)
            node_id = node.get("parent")
        else:
            break

    canonical_leaf_id = current_node if current_node in mapping else None

    if chain:
        chain.reverse()
    else:
        nodes = [n for n in mapping.values() if isinstance(n, dict)]
        nodes.sort(
            key=lambda n: float(((n.get("message") or {}).get("create_time")) or 0.0)
        )
        chain = nodes
        active_ids = {str(n.get("id")) for n in chain if n.get("id") is not None}
        if chain and chain[-1].get("id") is not None:
            canonical_leaf_id = str(chain[-1]["id"])

    # Count leaf nodes (branches) in the mapping DAG.
    parent_refs: set[str] = set()
    valid_ids: set[str] = set()
    for nid, nobj in mapping.items():
        if isinstance(nobj, dict):
            valid_ids.add(str(nid))
            parent = nobj.get("parent")
            if parent is not None:
                parent_refs.add(str(parent))
    leaf_count = max(1, len(valid_ids - parent_refs)) if valid_ids else 0
    return chain, active_ids, canonical_leaf_id, leaf_count


def _traverse_openai_mapping(
    mapping: dict[str, Any],
    current_node: str | None,
    *,
    include_inactive_branches: bool = False,
) -> list[dict[str, Any]]:
    """Walk OpenAI's conversation tree.

    When `include_inactive_branches=False` (default, backward compatible),
    returns only the active `current_node -> root` spine.
    When `include_inactive_branches=True`, returns ALL nodes in `mapping`
    sorted by `create_time` so callers can persist non-active/edited branches.
    """
    chain, active_ids, _leaf, _branches = _analyze_openai_mapping(mapping, current_node)
    if not include_inactive_branches:
        return chain

    all_nodes: list[dict[str, Any]] = []
    for node in mapping.values():
        if not isinstance(node, dict):
            continue
        all_nodes.append(node)
    all_nodes.sort(
        key=lambda n: (
            float(((n.get("message") or {}).get("create_time")) or 0.0),
            0 if str(n.get("id") or "") in active_ids else 1,
            str(n.get("id") or ""),
        )
    )
    return all_nodes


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
    candidates.sort(key=lambda n: (n.count("/"), len(n)))
    with zf.open(candidates[0]) as fh:
        return json.loads(fh.read().decode("utf-8"))


def _read_zip_conversation_shards(zf: zipfile.ZipFile) -> list[Any]:
    """Load `conversations.json` AND sorted `conversations-*.json` shards."""
    candidates = [
        name
        for name in zf.namelist()
        if not name.startswith("__MACOSX/")
        and _CONVERSATION_SHARD_RE.match(Path(name).name)
    ]
    if not candidates:
        return []
    candidates.sort(key=lambda n: (n.count("/"), Path(n).name))
    combined: list[Any] = []
    for member in candidates:
        with zf.open(member) as fh:
            payload = json.loads(fh.read().decode("utf-8"))
        if isinstance(payload, list):
            combined.extend(payload)
    return combined


def _extract_openai_message_events(
    msg: dict[str, Any],
    *,
    conv_id: str,
    msg_id: str,
    source_account_id: str,
    privacy_tier: str,
    valid_at: str | None,
    ingested_at: str,
) -> list[dict[str, Any]]:
    """Extract search, citation, grounding, and tool events from an OpenAI message."""
    events: list[dict[str, Any]] = []
    meta = msg.get("metadata") if isinstance(msg.get("metadata"), dict) else {}
    content = msg.get("content") if isinstance(msg.get("content"), dict) else {}
    author_role = str((msg.get("author") or {}).get("role") or "")
    content_type = str(content.get("content_type") or "")

    for key, kind in (
        ("search_results", "web_search_results"),
        ("search_queries", "web_search_query"),
        ("citations", "web_citation"),
        ("content_references", "content_reference"),
        ("invoked_plugin", "tool_call"),
        ("canvas", "canvas_artifact"),
    ):
        value = meta.get(key)
        if value:
            events.append(
                {
                    "source_provider": "openai",
                    "provider": "openai",
                    "source_surface": "web_export",
                    "source_account_id": source_account_id,
                    "privacy_tier": privacy_tier,
                    "conversation_id": conv_id,
                    "message_id": msg_id,
                    "event_id": _make_event_id("openai", conv_id, msg_id, kind),
                    "event_kind": kind,
                    "payload_json": json.dumps(value, ensure_ascii=False),
                    "valid_at": valid_at,
                    "invalid_at": None,
                    "ingested_at": ingested_at,
                }
            )

    if author_role == "tool" or content_type in {
        "code",
        "execution_output",
        "tether_browsing_display",
        "tether_quote",
    }:
        events.append(
            {
                "source_provider": "openai",
                "provider": "openai",
                "source_surface": "web_export",
                "source_account_id": source_account_id,
                "privacy_tier": privacy_tier,
                "conversation_id": conv_id,
                "message_id": msg_id,
                "event_id": _make_event_id("openai", conv_id, msg_id, "tool_event", content_type),
                "event_kind": f"tool_{content_type or 'output'}",
                "payload_json": json.dumps(
                    {"author": msg.get("author"), "content_type": content_type},
                    ensure_ascii=False,
                ),
                "valid_at": valid_at,
                "invalid_at": None,
                "ingested_at": ingested_at,
            }
        )
    return events


def parse_openai_export(
    zip_path: Path,
    archive_sha256: str | None = None,
    *,
    include_inactive_branches: bool = False,
    source_account_id: str = DEFAULT_ACCOUNT_ID,
    privacy_tier: str = DEFAULT_PRIVACY_TIER,
) -> dict[str, list[dict[str, Any]]]:
    """Parse an OpenAI ChatGPT `.zip` export into normalized row lists."""
    sha = archive_sha256 or compute_sha256(zip_path)
    ingested_at = _utc_now_iso()
    conversations_rows: list[dict[str, Any]] = []
    messages_rows: list[dict[str, Any]] = []
    memories_rows: list[dict[str, Any]] = []
    events_rows: list[dict[str, Any]] = []
    domain_tags_rows: list[dict[str, Any]] = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        raw_convs = _read_zip_conversation_shards(zf)
        for idx, conv in enumerate(raw_convs):
            if not isinstance(conv, dict):
                continue
            conv_id = str(conv.get("conversation_id") or conv.get("id") or f"openai_{idx}")
            title = str(conv.get("title") or "Untitled Conversation")
            mapping = conv.get("mapping") or {}
            _chain, active_ids, canonical_leaf_id, branch_count = _analyze_openai_mapping(
                mapping, conv.get("current_node")
            )
            nodes = _traverse_openai_mapping(
                mapping,
                conv.get("current_node"),
                include_inactive_branches=include_inactive_branches,
            )

            # Map parent_id -> active child timestamp for supersession (`invalid_at`).
            active_child_time_by_parent: dict[str, str] = {}
            for node in nodes:
                nid = str(node.get("id") or "")
                parent_id = node.get("parent")
                msg_obj = node.get("message")
                if (
                    nid in active_ids
                    and parent_id is not None
                    and isinstance(msg_obj, dict)
                ):
                    ts = _epoch_to_iso(msg_obj.get("create_time"))
                    if ts:
                        active_child_time_by_parent[str(parent_id)] = ts

            turn_idx = 0
            model_slug = conv.get("default_model_slug")
            conv_text_samples: list[str] = [title]
            for node in nodes:
                msg = node.get("message")
                if not isinstance(msg, dict):
                    continue
                node_id = str(node.get("id") or "")
                parent_node_id = str(node["parent"]) if node.get("parent") is not None else None
                is_active = node_id in active_ids
                author = msg.get("author") or {}
                role = str(author.get("role") or "unknown")
                text, attachments = _extract_openai_text(msg.get("content"))
                meta = msg.get("metadata") or {}
                if not model_slug and isinstance(meta, dict):
                    model_slug = meta.get("model_slug")
                if not text and not attachments and role == "system":
                    continue

                valid_at = _epoch_to_iso(msg.get("create_time"))
                invalid_at = (
                    None
                    if is_active
                    else active_child_time_by_parent.get(parent_node_id or "")
                )

                if text:
                    conv_text_samples.append(text)

                if isinstance(meta, dict) and meta.get("user_context_message_data"):
                    memories_rows.append(
                        {
                            "provider": "openai",
                            "source_provider": "openai",
                            "source_surface": "web_export",
                            "source_account_id": source_account_id,
                            "privacy_tier": privacy_tier,
                            "item_kind": "custom_instructions",
                            "item_id": f"{conv_id}_context",
                            "title": f"Custom Instructions ({title})",
                            "content": json.dumps(
                                meta["user_context_message_data"],
                                ensure_ascii=False,
                            ),
                            "created_at": valid_at,
                            "valid_at": valid_at,
                            "invalid_at": None,
                            "ingested_at": ingested_at,
                            "source_archive_sha256": sha,
                        }
                    )

                msg_id = str(msg.get("id") or node_id or f"{conv_id}_{turn_idx}")
                messages_rows.append(
                    {
                        "provider": "openai",
                        "source_provider": "openai",
                        "source_surface": "web_export",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
                        "conversation_id": conv_id,
                        "message_id": msg_id,
                        "parent_message_id": parent_node_id,
                        "is_active_branch": is_active,
                        "turn_index": turn_idx,
                        "role": role,
                        "text": text,
                        "content_parts_json": json.dumps(
                            msg.get("content") or {},
                            ensure_ascii=False,
                        ),
                        "attachment_names": json.dumps(attachments, ensure_ascii=False),
                        "model_slug": meta.get("model_slug") if isinstance(meta, dict) else None,
                        "created_at": valid_at,
                        "valid_at": valid_at,
                        "invalid_at": invalid_at,
                        "ingested_at": ingested_at,
                        "source_archive_sha256": sha,
                    }
                )
                events_rows.extend(
                    _extract_openai_message_events(
                        msg,
                        conv_id=conv_id,
                        msg_id=msg_id,
                        source_account_id=source_account_id,
                        privacy_tier=privacy_tier,
                        valid_at=valid_at,
                        ingested_at=ingested_at,
                    )
                )
                turn_idx += 1

            conv_created = _epoch_to_iso(conv.get("create_time"))
            conv_updated = _epoch_to_iso(conv.get("update_time"))
            conversations_rows.append(
                {
                    "provider": "openai",
                    "source_provider": "openai",
                    "source_surface": "web_export",
                    "source_account_id": source_account_id,
                    "privacy_tier": privacy_tier,
                    "conversation_id": conv_id,
                    "title": title,
                    "created_at": conv_created,
                    "updated_at": conv_updated,
                    "valid_at": conv_created,
                    "invalid_at": None,
                    "ingested_at": ingested_at,
                    "model_slug": str(model_slug) if model_slug else None,
                    "turn_count": turn_idx,
                    "branch_count": branch_count,
                    "canonical_leaf_id": canonical_leaf_id,
                    "is_archived": bool(conv.get("is_archived", False)),
                    "source_archive_sha256": sha,
                }
            )
            domain_tags_rows.extend(
                classify_domain_tags(
                    "\n".join(conv_text_samples),
                    source_provider="openai",
                    conversation_id=conv_id,
                    source_account_id=source_account_id,
                    ingested_at=ingested_at,
                )
            )

        user_obj = _read_zip_json(zf, "user.json")
        if isinstance(user_obj, dict):
            memories_rows.append(
                {
                    "provider": "openai",
                    "source_provider": "openai",
                    "source_surface": "web_export",
                    "source_account_id": source_account_id,
                    "privacy_tier": privacy_tier,
                    "item_kind": "user_profile",
                    "item_id": str(user_obj.get("id") or "openai_user"),
                    "title": "OpenAI Account Profile",
                    "content": json.dumps(user_obj, ensure_ascii=False),
                    "created_at": None,
                    "valid_at": None,
                    "invalid_at": None,
                    "ingested_at": ingested_at,
                    "source_archive_sha256": sha,
                }
            )

        memories_obj = _read_zip_json(zf, "memories.json")
        if isinstance(memories_obj, list):
            for m_idx, mem in enumerate(memories_obj):
                if isinstance(mem, dict):
                    mem_ts = _epoch_to_iso(mem.get("created_at"))
                    memories_rows.append(
                        {
                            "provider": "openai",
                            "source_provider": "openai",
                            "source_surface": "web_export",
                            "source_account_id": source_account_id,
                            "privacy_tier": privacy_tier,
                            "item_kind": "memory",
                            "item_id": str(mem.get("id") or f"openai_mem_{m_idx}"),
                            "title": "ChatGPT Memory",
                            "content": str(
                                mem.get("content") or mem.get("text") or json.dumps(mem)
                            ),
                            "created_at": mem_ts,
                            "valid_at": mem_ts,
                            "invalid_at": None,
                            "ingested_at": ingested_at,
                            "source_archive_sha256": sha,
                        }
                    )

    return {
        "conversations": conversations_rows,
        "messages": messages_rows,
        "memories_and_projects": memories_rows,
        "message_events": events_rows,
        "domain_tags": domain_tags_rows,
    }


def parse_anthropic_export(
    zip_path: Path,
    archive_sha256: str | None = None,
    *,
    source_account_id: str = DEFAULT_ACCOUNT_ID,
    privacy_tier: str = DEFAULT_PRIVACY_TIER,
) -> dict[str, list[dict[str, Any]]]:
    """Parse an Anthropic Claude `.zip` export into normalized row lists."""
    sha = archive_sha256 or compute_sha256(zip_path)
    ingested_at = _utc_now_iso()
    conversations_rows: list[dict[str, Any]] = []
    messages_rows: list[dict[str, Any]] = []
    memories_rows: list[dict[str, Any]] = []
    events_rows: list[dict[str, Any]] = []
    domain_tags_rows: list[dict[str, Any]] = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        raw_convs = _read_zip_json(zf, "conversations.json") or []
        if isinstance(raw_convs, list):
            for idx, conv in enumerate(raw_convs):
                if not isinstance(conv, dict):
                    continue
                conv_id = str(conv.get("uuid") or conv.get("id") or f"anthropic_{idx}")
                title = str(conv.get("name") or conv.get("title") or "Untitled Conversation")
                chat_messages = conv.get("chat_messages") or []
                conv_text_samples: list[str] = [title]

                turn_idx = 0
                prev_msg_id: str | None = None
                for msg in chat_messages:
                    if not isinstance(msg, dict):
                        continue
                    sender = str(msg.get("sender") or "unknown").lower()
                    role = (
                        "user"
                        if sender == "human"
                        else ("assistant" if sender == "assistant" else sender)
                    )

                    text = str(msg.get("text") or "").strip()
                    content_blocks = msg.get("content") or []
                    if not text and isinstance(content_blocks, list):
                        text = "\n".join(
                            str(b.get("text") or "")
                            for b in content_blocks
                            if isinstance(b, dict) and b.get("text")
                        ).strip()
                    if text:
                        conv_text_samples.append(text)

                    attachments: list[str] = []
                    for att in msg.get("attachments") or []:
                        if isinstance(att, dict) and att.get("file_name"):
                            attachments.append(str(att["file_name"]))
                    for fobj in msg.get("files") or []:
                        if isinstance(fobj, dict) and fobj.get("file_name"):
                            attachments.append(str(fobj["file_name"]))

                    msg_id = str(msg.get("uuid") or f"{conv_id}_{turn_idx}")
                    msg_ts = _epoch_to_iso(msg.get("created_at"))
                    messages_rows.append(
                        {
                            "provider": "anthropic",
                            "source_provider": "anthropic",
                            "source_surface": "web_export",
                            "source_account_id": source_account_id,
                            "privacy_tier": privacy_tier,
                            "conversation_id": conv_id,
                            "message_id": msg_id,
                            "parent_message_id": prev_msg_id,
                            "is_active_branch": True,
                            "turn_index": turn_idx,
                            "role": role,
                            "text": text,
                            "content_parts_json": json.dumps(content_blocks, ensure_ascii=False),
                            "attachment_names": json.dumps(attachments, ensure_ascii=False),
                            "model_slug": conv.get("model"),
                            "created_at": msg_ts,
                            "valid_at": msg_ts,
                            "invalid_at": None,
                            "ingested_at": ingested_at,
                            "source_archive_sha256": sha,
                        }
                    )
                    if isinstance(content_blocks, list):
                        for b_idx, block in enumerate(content_blocks):
                            if not isinstance(block, dict):
                                continue
                            btype = str(block.get("type") or "")
                            if btype in {"thinking", "tool_use", "tool_result"}:
                                events_rows.append(
                                    {
                                        "source_provider": "anthropic",
                                        "provider": "anthropic",
                                        "source_surface": "web_export",
                                        "source_account_id": source_account_id,
                                        "privacy_tier": privacy_tier,
                                        "conversation_id": conv_id,
                                        "message_id": msg_id,
                                        "event_id": _make_event_id(
                                            "anthropic", conv_id, msg_id, btype, str(b_idx)
                                        ),
                                        "event_kind": btype,
                                        "payload_json": json.dumps(block, ensure_ascii=False),
                                        "valid_at": msg_ts,
                                        "invalid_at": None,
                                        "ingested_at": ingested_at,
                                    }
                                )
                    prev_msg_id = msg_id
                    turn_idx += 1

                conv_created = _epoch_to_iso(conv.get("created_at"))
                conv_updated = _epoch_to_iso(conv.get("updated_at"))
                conversations_rows.append(
                    {
                        "provider": "anthropic",
                        "source_provider": "anthropic",
                        "source_surface": "web_export",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
                        "conversation_id": conv_id,
                        "title": title,
                        "created_at": conv_created,
                        "updated_at": conv_updated,
                        "valid_at": conv_created,
                        "invalid_at": None,
                        "ingested_at": ingested_at,
                        "model_slug": conv.get("model"),
                        "turn_count": turn_idx,
                        "branch_count": 1,
                        "canonical_leaf_id": prev_msg_id,
                        "is_archived": False,
                        "source_archive_sha256": sha,
                    }
                )
                domain_tags_rows.extend(
                    classify_domain_tags(
                        "\n".join(conv_text_samples),
                        source_provider="anthropic",
                        conversation_id=conv_id,
                        source_account_id=source_account_id,
                        ingested_at=ingested_at,
                    )
                )

        raw_projects = _read_zip_json(zf, "projects.json") or []
        if isinstance(raw_projects, list):
            for p_idx, proj in enumerate(raw_projects):
                if not isinstance(proj, dict):
                    continue
                proj_id = str(proj.get("uuid") or f"claude_project_{p_idx}")
                proj_ts = _epoch_to_iso(proj.get("created_at"))
                memories_rows.append(
                    {
                        "provider": "anthropic",
                        "source_provider": "anthropic",
                        "source_surface": "web_export",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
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
                        "created_at": proj_ts,
                        "valid_at": proj_ts,
                        "invalid_at": None,
                        "ingested_at": ingested_at,
                        "source_archive_sha256": sha,
                    }
                )

        raw_users = _read_zip_json(zf, "users.json")
        if isinstance(raw_users, list):
            for u_idx, user in enumerate(raw_users):
                if isinstance(user, dict):
                    memories_rows.append(
                        {
                            "provider": "anthropic",
                            "source_provider": "anthropic",
                            "source_surface": "web_export",
                            "source_account_id": source_account_id,
                            "privacy_tier": privacy_tier,
                            "item_kind": "user_profile",
                            "item_id": str(user.get("uuid") or f"anthropic_user_{u_idx}"),
                            "title": "Anthropic Account Profile",
                            "content": json.dumps(user, ensure_ascii=False),
                            "created_at": None,
                            "valid_at": None,
                            "invalid_at": None,
                            "ingested_at": ingested_at,
                            "source_archive_sha256": sha,
                        }
                    )

    return {
        "conversations": conversations_rows,
        "messages": messages_rows,
        "memories_and_projects": memories_rows,
        "message_events": events_rows,
        "domain_tags": domain_tags_rows,
    }


def _extract_gemini_conv_id(entry: dict[str, Any], fallback_idx: int) -> str:
    """Extract stable Gemini conversation ID from `titleUrl` or fallback hash."""
    title_url = str(entry.get("titleUrl") or "")
    match = _GEMINI_CONV_URL_RE.search(title_url)
    if match:
        return match.group(1)
    ts = str(entry.get("time") or fallback_idx)
    title = str(entry.get("title") or "")
    return f"gemini_{hashlib.sha256(f'{title_url}|{ts}|{title}'.encode()).hexdigest()[:16]}"


def parse_gemini_takeout_myactivity(
    myactivity_path: Path,
    *,
    source_account_id: str = DEFAULT_ACCOUNT_ID,
    archive_sha256: str | None = None,
    privacy_tier: str = DEFAULT_PRIVACY_TIER,
) -> dict[str, list[dict[str, Any]]]:
    """Parse Google Takeout Gemini Apps `MyActivity.json` into normalized rows."""
    resolved = Path(myactivity_path)
    sha = archive_sha256 or compute_sha256(resolved)
    ingested_at = _utc_now_iso()
    raw_entries = json.loads(resolved.read_text(encoding="utf-8"))
    if not isinstance(raw_entries, list):
        return {
            "conversations": [],
            "messages": [],
            "memories_and_projects": [],
            "message_events": [],
            "domain_tags": [],
        }

    grouped: dict[str, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    for idx, entry in enumerate(raw_entries):
        if not isinstance(entry, dict):
            continue
        conv_id = _extract_gemini_conv_id(entry, idx)
        grouped[conv_id].append((idx, entry))

    conversations_rows: list[dict[str, Any]] = []
    messages_rows: list[dict[str, Any]] = []
    events_rows: list[dict[str, Any]] = []
    domain_tags_rows: list[dict[str, Any]] = []

    for conv_id, items in sorted(grouped.items()):
        items.sort(key=lambda pair: (str(pair[1].get("time") or ""), pair[0]))
        turn_idx = 0
        prev_msg_id: str | None = None
        conv_times: list[str] = []
        conv_title = "Gemini Activity"
        conv_text_samples: list[str] = []

        for idx, entry in items:
            raw_title = str(entry.get("title") or "").strip()
            event_time = _epoch_to_iso(entry.get("time"))
            if event_time:
                conv_times.append(event_time)

            prompt_text = raw_title
            for prefix in ("Prompted ", "Asked ", "Searched for "):
                if prompt_text.startswith(prefix):
                    prompt_text = prompt_text[len(prefix) :].strip()
                    break

            html_parts: list[str] = []
            for item in entry.get("safeHtmlItem") or []:
                if isinstance(item, dict) and item.get("html"):
                    stripped = _strip_html(str(item["html"]))
                    if stripped:
                        html_parts.append(stripped)
            response_text = "\n\n".join(html_parts).strip()

            if turn_idx == 0 and prompt_text:
                conv_title = prompt_text[:120]

            user_msg_id = _make_event_id("gemini_u", conv_id, str(idx), event_time or "")
            if prompt_text:
                conv_text_samples.append(prompt_text)
                messages_rows.append(
                    {
                        "provider": "gemini",
                        "source_provider": "gemini",
                        "source_surface": "takeout_activity",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
                        "conversation_id": conv_id,
                        "message_id": user_msg_id,
                        "parent_message_id": prev_msg_id,
                        "is_active_branch": True,
                        "turn_index": turn_idx,
                        "role": "user",
                        "text": prompt_text,
                        "content_parts_json": json.dumps(
                            {"title": raw_title, "titleUrl": entry.get("titleUrl")},
                            ensure_ascii=False,
                        ),
                        "attachment_names": "[]",
                        "model_slug": None,
                        "created_at": event_time,
                        "valid_at": event_time,
                        "invalid_at": None,
                        "ingested_at": ingested_at,
                        "source_archive_sha256": sha,
                    }
                )
                prev_msg_id = user_msg_id
                turn_idx += 1

            if response_text:
                conv_text_samples.append(response_text)
                asst_msg_id = _make_event_id("gemini_a", conv_id, str(idx), event_time or "")
                messages_rows.append(
                    {
                        "provider": "gemini",
                        "source_provider": "gemini",
                        "source_surface": "takeout_activity",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
                        "conversation_id": conv_id,
                        "message_id": asst_msg_id,
                        "parent_message_id": prev_msg_id,
                        "is_active_branch": True,
                        "turn_index": turn_idx,
                        "role": "assistant",
                        "text": response_text,
                        "content_parts_json": json.dumps(
                            {"safeHtmlItem_count": len(entry.get("safeHtmlItem") or [])},
                            ensure_ascii=False,
                        ),
                        "attachment_names": "[]",
                        "model_slug": None,
                        "created_at": event_time,
                        "valid_at": event_time,
                        "invalid_at": None,
                        "ingested_at": ingested_at,
                        "source_archive_sha256": sha,
                    }
                )
                prev_msg_id = asst_msg_id
                turn_idx += 1

            events_rows.append(
                {
                    "source_provider": "gemini",
                    "provider": "gemini",
                    "source_surface": "takeout_activity",
                    "source_account_id": source_account_id,
                    "privacy_tier": privacy_tier,
                    "conversation_id": conv_id,
                    "message_id": prev_msg_id or user_msg_id,
                    "event_id": _make_event_id("gemini_act", conv_id, str(idx), event_time or ""),
                    "event_kind": "takeout_activity",
                    "payload_json": json.dumps(
                        {
                            "header": entry.get("header"),
                            "products": entry.get("products") or [],
                            "titleUrl": entry.get("titleUrl"),
                            "details": entry.get("details") or [],
                        },
                        ensure_ascii=False,
                    ),
                    "valid_at": event_time,
                    "invalid_at": None,
                    "ingested_at": ingested_at,
                }
            )

        conv_created = conv_times[0] if conv_times else None
        conv_updated = conv_times[-1] if conv_times else None
        conversations_rows.append(
            {
                "provider": "gemini",
                "source_provider": "gemini",
                "source_surface": "takeout_activity",
                "source_account_id": source_account_id,
                "privacy_tier": privacy_tier,
                "conversation_id": conv_id,
                "title": conv_title,
                "created_at": conv_created,
                "updated_at": conv_updated,
                "valid_at": conv_created,
                "invalid_at": None,
                "ingested_at": ingested_at,
                "model_slug": None,
                "turn_count": turn_idx,
                "branch_count": 1,
                "canonical_leaf_id": prev_msg_id,
                "is_archived": False,
                "source_archive_sha256": sha,
            }
        )
        domain_tags_rows.extend(
            classify_domain_tags(
                "\n".join(conv_text_samples),
                source_provider="gemini",
                conversation_id=conv_id,
                source_account_id=source_account_id,
                ingested_at=ingested_at,
            )
        )

    return {
        "conversations": conversations_rows,
        "messages": messages_rows,
        "memories_and_projects": [],
        "message_events": events_rows,
        "domain_tags": domain_tags_rows,
    }


def _iter_jsonl_lines(path: Path) -> Iterator[tuple[int, dict[str, Any]]]:
    """Yield `(line_no, parsed_obj)` from `.jsonl` or `.jsonl.zst` (graceful fallback)."""
    if path.suffix == ".zst":
        try:
            import zstandard  # type: ignore[import-not-found]
        except ImportError:
            logger.warning("ai_export.zstandard_missing", path=str(path))
            return
        with path.open("rb") as raw_fh:
            dctx = zstandard.ZstdDecompressor()
            with dctx.stream_reader(raw_fh) as reader:
                text_data = reader.read().decode("utf-8", errors="replace")
        for line_no, raw_line in enumerate(text_data.splitlines(), start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                yield line_no, obj
        return

    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                yield line_no, obj


def parse_codex_session_jsonl(
    path_or_dir: Path,
    *,
    source_account_id: str = DEFAULT_ACCOUNT_ID,
    privacy_tier: str = DEFAULT_PRIVACY_TIER,
) -> dict[str, list[dict[str, Any]]]:
    """Parse OpenAI Codex local CLI JSONL session files (`rollout-*.jsonl[.zst]` & `history.jsonl`)."""
    target = Path(path_or_dir)
    ingested_at = _utc_now_iso()
    files: list[Path] = []
    if target.is_file():
        files = [target]
    elif target.is_dir():
        files = sorted(
            p
            for p in target.rglob("*")
            if p.is_file()
            and (p.name.endswith(".jsonl") or p.name.endswith(".jsonl.zst"))
            and not p.name.startswith("._")
        )

    conversations_rows: list[dict[str, Any]] = []
    messages_rows: list[dict[str, Any]] = []
    events_rows: list[dict[str, Any]] = []
    domain_tags_rows: list[dict[str, Any]] = []

    for jsonl_path in files:
        file_sha = compute_sha256(jsonl_path)
        conv_id = jsonl_path.stem.replace(".jsonl", "")
        model_slug: str | None = None
        conv_title = f"Codex session {conv_id}"
        conv_times: list[str] = []
        conv_text_samples: list[str] = []
        turn_idx = 0
        prev_msg_id: str | None = None

        for line_no, obj in _iter_jsonl_lines(jsonl_path):
            rec_type = str(obj.get("type") or "history")
            ts = _epoch_to_iso(obj.get("timestamp") or obj.get("ts"))
            if ts:
                conv_times.append(ts)
            payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else obj

            if rec_type == "session_meta":
                conv_id = str(payload.get("id") or obj.get("session_id") or conv_id)
                if payload.get("cwd"):
                    conv_title = f"Codex: {payload['cwd']}"
                events_rows.append(
                    {
                        "source_provider": "openai",
                        "provider": "openai",
                        "source_surface": "cli_local",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
                        "conversation_id": conv_id,
                        "message_id": None,
                        "event_id": _make_event_id("codex_meta", conv_id, str(line_no)),
                        "event_kind": "session_meta",
                        "payload_json": json.dumps(payload, ensure_ascii=False),
                        "valid_at": ts,
                        "invalid_at": None,
                        "ingested_at": ingested_at,
                    }
                )
                continue

            if rec_type == "turn_context":
                model_slug = payload.get("model") or model_slug
                events_rows.append(
                    {
                        "source_provider": "openai",
                        "provider": "openai",
                        "source_surface": "cli_local",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
                        "conversation_id": conv_id,
                        "message_id": prev_msg_id,
                        "event_id": _make_event_id("codex_ctx", conv_id, str(line_no)),
                        "event_kind": "turn_context",
                        "payload_json": json.dumps(payload, ensure_ascii=False),
                        "valid_at": ts,
                        "invalid_at": None,
                        "ingested_at": ingested_at,
                    }
                )
                continue

            if rec_type in {"event_msg", "compacted"}:
                events_rows.append(
                    {
                        "source_provider": "openai",
                        "provider": "openai",
                        "source_surface": "cli_local",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
                        "conversation_id": conv_id,
                        "message_id": prev_msg_id,
                        "event_id": _make_event_id("codex_evt", conv_id, str(line_no)),
                        "event_kind": rec_type,
                        "payload_json": json.dumps(payload, ensure_ascii=False),
                        "valid_at": ts,
                        "invalid_at": None,
                        "ingested_at": ingested_at,
                    }
                )
                continue

            # `response_item` or flat `history.jsonl` prompt row
            role = str(payload.get("role") or ("user" if rec_type == "history" else "assistant"))
            text = ""
            content_obj = payload.get("content")
            if isinstance(content_obj, list):
                chunks = [
                    str(item.get("text") or "")
                    for item in content_obj
                    if isinstance(item, dict) and item.get("text")
                ]
                text = "\n".join(chunks).strip()
            elif isinstance(payload.get("text"), str):
                text = payload["text"].strip()
            elif isinstance(payload.get("input"), str):
                text = payload["input"].strip()

            if payload.get("type") in {"function_call", "function_call_output"}:
                events_rows.append(
                    {
                        "source_provider": "openai",
                        "provider": "openai",
                        "source_surface": "cli_local",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
                        "conversation_id": conv_id,
                        "message_id": prev_msg_id,
                        "event_id": _make_event_id("codex_tool", conv_id, str(line_no)),
                        "event_kind": str(payload.get("type")),
                        "payload_json": json.dumps(payload, ensure_ascii=False),
                        "valid_at": ts,
                        "invalid_at": None,
                        "ingested_at": ingested_at,
                    }
                )
                if not text:
                    continue

            if not text:
                continue
            conv_text_samples.append(text)
            msg_id = str(payload.get("id") or f"{conv_id}_{line_no}")
            messages_rows.append(
                {
                    "provider": "openai",
                    "source_provider": "openai",
                    "source_surface": "cli_local",
                    "source_account_id": source_account_id,
                    "privacy_tier": privacy_tier,
                    "conversation_id": conv_id,
                    "message_id": msg_id,
                    "parent_message_id": prev_msg_id,
                    "is_active_branch": True,
                    "turn_index": turn_idx,
                    "role": role,
                    "text": text,
                    "content_parts_json": json.dumps(payload, ensure_ascii=False),
                    "attachment_names": "[]",
                    "model_slug": payload.get("model") or model_slug,
                    "created_at": ts,
                    "valid_at": ts,
                    "invalid_at": None,
                    "ingested_at": ingested_at,
                    "source_archive_sha256": file_sha,
                }
            )
            prev_msg_id = msg_id
            turn_idx += 1

        conv_created = conv_times[0] if conv_times else None
        conv_updated = conv_times[-1] if conv_times else None
        conversations_rows.append(
            {
                "provider": "openai",
                "source_provider": "openai",
                "source_surface": "cli_local",
                "source_account_id": source_account_id,
                "privacy_tier": privacy_tier,
                "conversation_id": conv_id,
                "title": conv_title,
                "created_at": conv_created,
                "updated_at": conv_updated,
                "valid_at": conv_created,
                "invalid_at": None,
                "ingested_at": ingested_at,
                "model_slug": model_slug,
                "turn_count": turn_idx,
                "branch_count": 1,
                "canonical_leaf_id": prev_msg_id,
                "is_archived": False,
                "source_archive_sha256": file_sha,
            }
        )
        domain_tags_rows.extend(
            classify_domain_tags(
                "\n".join(conv_text_samples),
                source_provider="openai",
                conversation_id=conv_id,
                source_account_id=source_account_id,
                ingested_at=ingested_at,
            )
        )

    return {
        "conversations": conversations_rows,
        "messages": messages_rows,
        "memories_and_projects": [],
        "message_events": events_rows,
        "domain_tags": domain_tags_rows,
    }


def parse_claude_code_jsonl(
    path_or_dir: Path,
    *,
    source_account_id: str = DEFAULT_ACCOUNT_ID,
    privacy_tier: str = DEFAULT_PRIVACY_TIER,
) -> dict[str, list[dict[str, Any]]]:
    """Parse Anthropic Claude Code local transcripts (`~/.claude/projects/<cwd>/*.jsonl`)."""
    target = Path(path_or_dir)
    ingested_at = _utc_now_iso()
    files: list[Path] = []
    if target.is_file():
        files = [target]
    elif target.is_dir():
        files = sorted(
            p
            for p in target.rglob("*.jsonl")
            if p.is_file() and not p.name.startswith("._")
        )

    conversations_rows: list[dict[str, Any]] = []
    messages_rows: list[dict[str, Any]] = []
    events_rows: list[dict[str, Any]] = []
    domain_tags_rows: list[dict[str, Any]] = []

    for jsonl_path in files:
        file_sha = compute_sha256(jsonl_path)
        conv_id = jsonl_path.stem
        model_slug: str | None = None
        cwd: str | None = None
        git_branch: str | None = None
        conv_times: list[str] = []
        conv_text_samples: list[str] = []
        turn_idx = 0
        last_msg_id: str | None = None

        for line_no, obj in _iter_jsonl_lines(jsonl_path):
            rec_type = str(obj.get("type") or "")
            ts = _epoch_to_iso(obj.get("timestamp"))
            if ts:
                conv_times.append(ts)
            conv_id = str(obj.get("sessionId") or conv_id)
            cwd = str(obj.get("cwd")) if obj.get("cwd") else cwd
            git_branch = str(obj.get("gitBranch")) if obj.get("gitBranch") else git_branch
            msg = obj.get("message") if isinstance(obj.get("message"), dict) else {}
            if msg.get("model"):
                model_slug = str(msg["model"])

            if rec_type not in {"user", "assistant"}:
                continue

            role = str(msg.get("role") or rec_type)
            raw_content = msg.get("content")
            text_chunks: list[str] = []
            msg_id = str(obj.get("uuid") or f"{conv_id}_{line_no}")
            parent_msg_id = str(obj["parentUuid"]) if obj.get("parentUuid") else None

            if isinstance(raw_content, str):
                text_chunks.append(raw_content)
            elif isinstance(raw_content, list):
                for b_idx, block in enumerate(raw_content):
                    if not isinstance(block, dict):
                        continue
                    btype = str(block.get("type") or "")
                    if btype == "text" and block.get("text"):
                        text_chunks.append(str(block["text"]))
                    elif btype in {"tool_use", "tool_result", "thinking"}:
                        events_rows.append(
                            {
                                "source_provider": "anthropic",
                                "provider": "anthropic",
                                "source_surface": "cli_local",
                                "source_account_id": source_account_id,
                                "privacy_tier": privacy_tier,
                                "conversation_id": conv_id,
                                "message_id": msg_id,
                                "event_id": _make_event_id(
                                    "claude_code", conv_id, msg_id, btype, str(b_idx)
                                ),
                                "event_kind": btype,
                                "payload_json": json.dumps(
                                    {
                                        "block": block,
                                        "cwd": cwd,
                                        "gitBranch": git_branch,
                                        "usage": msg.get("usage"),
                                    },
                                    ensure_ascii=False,
                                ),
                                "valid_at": ts,
                                "invalid_at": None,
                                "ingested_at": ingested_at,
                            }
                        )

            if msg.get("usage"):
                events_rows.append(
                    {
                        "source_provider": "anthropic",
                        "provider": "anthropic",
                        "source_surface": "cli_local",
                        "source_account_id": source_account_id,
                        "privacy_tier": privacy_tier,
                        "conversation_id": conv_id,
                        "message_id": msg_id,
                        "event_id": _make_event_id("claude_code_usage", conv_id, msg_id),
                        "event_kind": "token_usage",
                        "payload_json": json.dumps(msg["usage"], ensure_ascii=False),
                        "valid_at": ts,
                        "invalid_at": None,
                        "ingested_at": ingested_at,
                    }
                )

            text = "\n".join(text_chunks).strip()
            if text:
                conv_text_samples.append(text)

            messages_rows.append(
                {
                    "provider": "anthropic",
                    "source_provider": "anthropic",
                    "source_surface": "cli_local",
                    "source_account_id": source_account_id,
                    "privacy_tier": privacy_tier,
                    "conversation_id": conv_id,
                    "message_id": msg_id,
                    "parent_message_id": parent_msg_id,
                    "is_active_branch": True,
                    "turn_index": turn_idx,
                    "role": role,
                    "text": text,
                    "content_parts_json": json.dumps(
                        {
                            "content": raw_content,
                            "cwd": cwd,
                            "gitBranch": git_branch,
                            "stop_reason": msg.get("stop_reason"),
                            "usage": msg.get("usage"),
                        },
                        ensure_ascii=False,
                    ),
                    "attachment_names": "[]",
                    "model_slug": msg.get("model") or model_slug,
                    "created_at": ts,
                    "valid_at": ts,
                    "invalid_at": None,
                    "ingested_at": ingested_at,
                    "source_archive_sha256": file_sha,
                }
            )
            last_msg_id = msg_id
            turn_idx += 1

        conv_created = conv_times[0] if conv_times else None
        conv_updated = conv_times[-1] if conv_times else None
        title = f"Claude Code: {cwd}" if cwd else f"Claude Code {conv_id}"
        conversations_rows.append(
            {
                "provider": "anthropic",
                "source_provider": "anthropic",
                "source_surface": "cli_local",
                "source_account_id": source_account_id,
                "privacy_tier": privacy_tier,
                "conversation_id": conv_id,
                "title": title,
                "created_at": conv_created,
                "updated_at": conv_updated,
                "valid_at": conv_created,
                "invalid_at": None,
                "ingested_at": ingested_at,
                "model_slug": model_slug,
                "turn_count": turn_idx,
                "branch_count": 1,
                "canonical_leaf_id": last_msg_id,
                "is_archived": False,
                "source_archive_sha256": file_sha,
            }
        )
        domain_tags_rows.extend(
            classify_domain_tags(
                "\n".join(conv_text_samples),
                source_provider="anthropic",
                conversation_id=conv_id,
                source_account_id=source_account_id,
                ingested_at=ingested_at,
            )
        )

    return {
        "conversations": conversations_rows,
        "messages": messages_rows,
        "memories_and_projects": [],
        "message_events": events_rows,
        "domain_tags": domain_tags_rows,
    }


def parse_developer_api_dump(dump_dir: Path, provider: ProviderName) -> Iterator[dict[str, Any]]:
    """Yield normalized `memories_and_projects` rows from JSONL developer API dumps."""
    if not dump_dir.exists():
        return
    ingested_at = _utc_now_iso()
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
                created_iso = _epoch_to_iso(obj.get("created_at"))
                yield {
                    "provider": provider,
                    "source_provider": provider,
                    "source_surface": "vault_api",
                    "source_account_id": DEFAULT_ACCOUNT_ID,
                    "privacy_tier": DEFAULT_PRIVACY_TIER,
                    "item_kind": f"api_{resource_kind}",
                    "item_id": item_id,
                    "title": str(obj.get("filename") or obj.get("name") or item_id),
                    "content": json.dumps(obj, ensure_ascii=False),
                    "created_at": created_iso,
                    "valid_at": created_iso,
                    "invalid_at": None,
                    "ingested_at": ingested_at,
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
                _CONVERSATION_SHARD_RE.match(Path(name).name)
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
