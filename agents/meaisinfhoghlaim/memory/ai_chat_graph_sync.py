"""Air-gapped bi-temporal Graphiti chat sync for multi-provider AI exports.

Mirrors the canonical pattern from ``deep_research_graph_sync.py`` for the
2-year multi-provider AI chat lakehouse (OpenAI/ChatGPT, Codex, Anthropic/Claude,
Claude Code, Gemini Takeout & Deep Research):

  1. Fail-closed privacy routing (``should_sync_to_cloud_graph``):
     only explicitly cleared ``public_edu`` / ``cleared_planning`` records with
     no sensitive domain tags (``ciandlithe``, ``cianchosaint``, ``identity``)
     may route to ``PUBLIC_GROUP_ID``. Everything else (including missing or
     unknown ``privacy_tier``) fails closed to ``PRIVATE_GROUP_ID``.
  2. Strict loopback endpoint verification for private payloads / local
     Unsloth Studio Gemma 4 (``:8888``), reusing ``assert_airgapped_endpoint``
     from ``dlt_sources.local._ai_memory_handoff``.
  3. Structured ``EpisodeType.json``-compatible Graphiti episode payloads with
     bi-temporal anchors (``reference_time`` / ``valid_at``, ``invalid_at``,
     ``ingested_at``) and ``saga_id`` rollups for ``Graphiti.summarize_saga``.
  4. Canonical offline DuckDB edge & node materialization (idempotent, zero
     network calls) covering ``HAS_DOMAIN_TAG``, ``HAS_ARTIFACT``,
     ``SUPERSEDED_BY``, ``DEDUP_MATCH_OF``, and ``SEARCHED_FOR``.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import duckdb

try:
    from dlt_sources.local._ai_memory_handoff import (
        CloudEgressViolationError,
        assert_airgapped_endpoint,
    )
except ImportError:  # pragma: no cover - standalone fallback mirroring canonical guard
    _CLOUD_HOST_DENY_SUFFIXES: tuple[str, ...] = (
        "googleapis.com",
        "openai.com",
        "anthropic.com",
        "firecrawl.dev",
        "huggingface.co",
        "amazonaws.com",
        "azure.com",
        "cloudflare.com",
    )

    class CloudEgressViolationError(RuntimeError):  # type: ignore[no-redef]
        """Raised when a non-loopback or cloud endpoint is passed for private data."""

    def assert_airgapped_endpoint(url: str) -> str:  # type: ignore[misc]
        """Strictly allow only loopback endpoints (``localhost``, ``127.0.0.1``, ``::1``)."""
        parsed = urlparse(url)
        host = (parsed.hostname or "").strip().lower()
        if not host:
            raise CloudEgressViolationError(f"Empty hostname in endpoint URL: {url!r}")
        if any(host == suffix or host.endswith(f".{suffix}") for suffix in _CLOUD_HOST_DENY_SUFFIXES):
            raise CloudEgressViolationError(
                f"Air-gap violation: cloud host {host!r} is forbidden for private AI chat exports."
            )
        if host == "localhost":
            return url
        try:
            ip = ipaddress.ip_address(host)
        except ValueError as exc:
            raise CloudEgressViolationError(
                f"Air-gap violation: non-loopback hostname {host!r} is forbidden."
            ) from exc
        if not ip.is_loopback:
            raise CloudEgressViolationError(
                f"Air-gap violation: IP {host!r} is not loopback."
            )
        return url


PRIVACY_PRIVATE_TIERS: frozenset[str] = frozenset(
    {"zero_egress_stedding", "internal_sensitive"}
)
PRIVACY_CLOUD_ALLOWED_TIERS: frozenset[str] = frozenset(
    {"public_edu", "cleared_planning"}
)
SENSITIVE_DOMAIN_TAGS: frozenset[str] = frozenset(
    {"ciandlithe", "cianchosaint", "identity"}
)

PRIVATE_GROUP_ID = "ai_chats_private"
PUBLIC_GROUP_ID = "ai_chats_public"

DEFAULT_DATASET_NAME = "ai_chat_graph"
DEFAULT_LOCAL_GEMMA4_URL = os.environ.get(
    "LOCAL_GEMMA4_TEXT_URL",
    "http://127.0.0.1:8888/v1/chat/completions",
)

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _slugify(value: str | None, *, fallback: str = "general") -> str:
    text = _SLUG_RE.sub("_", (value or "").strip().lower()).strip("_")
    return text or fallback


def _parse_reference_time(raw: Any) -> datetime:
    """Parse an ISO-8601/date string or datetime into a UTC-aware datetime."""
    if isinstance(raw, datetime):
        return raw.astimezone(UTC) if raw.tzinfo is not None else raw.replace(tzinfo=UTC)
    if not raw:
        return datetime.now(UTC)
    text = str(raw).strip()
    if not text:
        return datetime.now(UTC)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    for candidate in (text, f"{text}T00:00:00+00:00"):
        try:
            dt = datetime.fromisoformat(candidate)
            return dt.astimezone(UTC) if dt.tzinfo is not None else dt.replace(tzinfo=UTC)
        except ValueError:
            continue
    return datetime.now(UTC)


def _normalize_domain_tag_names(domain_tags: Iterable[Any] | None) -> list[str]:
    """Extract lowercase normalized domain tag names from dicts or strings."""
    if not domain_tags:
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in domain_tags:
        if isinstance(item, Mapping):
            raw = item.get("tag_domain") or item.get("domain") or item.get("name") or ""
        else:
            raw = str(item or "")
        tag = raw.strip().lower()
        if tag and tag not in seen:
            seen.add(tag)
            result.append(tag)
    return result


def _edge_id(subject_id: str, predicate: str, object_value: str) -> str:
    return hashlib.sha256(f"{subject_id}:{predicate}:{object_value}".encode()).hexdigest()[:20]


def should_sync_to_cloud_graph(record: Mapping[str, Any]) -> bool:
    """Fail-closed gate controlling whether a chat record may leave local Zone-B.

    Returns ``False`` when:
    - ``privacy_tier`` is missing, empty, unknown, or in ``PRIVACY_PRIVATE_TIERS``.
    - Any domain tag (from ``domain_tags``, ``tag_domain``, or ``tags``) is in
      ``SENSITIVE_DOMAIN_TAGS`` (``ciandlithe``, ``cianchosaint``, ``identity``).
    - Explicitly flagged ``contains_pii=True`` or ``zero_egress=True``.

    Only explicitly cleared ``public_edu`` / ``cleared_planning`` records with
    zero sensitive domain tags return ``True``.
    """
    if not isinstance(record, Mapping):
        return False

    if record.get("contains_pii") or record.get("zero_egress"):
        return False

    tier_raw = record.get("privacy_tier")
    if not isinstance(tier_raw, str):
        return False
    tier = tier_raw.strip().lower()
    if not tier or tier in PRIVACY_PRIVATE_TIERS or tier not in PRIVACY_CLOUD_ALLOWED_TIERS:
        return False

    combined_tags: list[Any] = []
    for key in ("domain_tags", "tags"):
        val = record.get(key)
        if isinstance(val, (list, tuple, set, frozenset)):
            combined_tags.extend(val)
        elif isinstance(val, str) and val.strip():
            combined_tags.append(val)
    if record.get("tag_domain"):
        combined_tags.append(record["tag_domain"])

    normalized_tags = _normalize_domain_tag_names(combined_tags)
    if any(tag in SENSITIVE_DOMAIN_TAGS for tag in normalized_tags):
        return False

    return True


def resolve_graphiti_group_id(record: Mapping[str, Any]) -> str:
    """Return ``PUBLIC_GROUP_ID`` iff ``should_sync_to_cloud_graph`` passes."""
    return PUBLIC_GROUP_ID if should_sync_to_cloud_graph(record) else PRIVATE_GROUP_ID


def validate_endpoint_for_record(record: Mapping[str, Any], endpoint_url: str) -> str:
    """Enforce loopback-only endpoints for any record failing the cloud gate."""
    if not should_sync_to_cloud_graph(record):
        return assert_airgapped_endpoint(endpoint_url)
    return endpoint_url


def _resolve_saga_id(
    conversation: Mapping[str, Any],
    domain_tags: Sequence[str],
) -> str:
    """Compute a deterministic per-(domain, project) saga ID for ``summarize_saga``."""
    primary_domain = _slugify(
        conversation.get("primary_domain") or (domain_tags[0] if domain_tags else "general"),
        fallback="general",
    )
    project = _slugify(
        conversation.get("project_slug")
        or conversation.get("project_id")
        or conversation.get("repo_name")
        or "default",
        fallback="default",
    )
    return f"saga:{primary_domain}:{project}"


def build_graphiti_episode(
    conversation: Mapping[str, Any],
    messages: Sequence[Mapping[str, Any]] | None = None,
    events: Sequence[Mapping[str, Any]] | None = None,
    artifacts: Sequence[Mapping[str, Any]] | None = None,
    domain_tags: Sequence[Any] | None = None,
    *,
    ingested_at: str | None = None,
) -> dict[str, Any]:
    """Build a structured ``EpisodeType.json``-compatible Graphiti episode payload."""
    messages = list(messages or [])
    events = list(events or [])
    artifacts = list(artifacts or [])
    tag_names = _normalize_domain_tag_names(domain_tags or conversation.get("domain_tags"))

    tier_raw = conversation.get("privacy_tier")
    privacy_tier = (
        tier_raw.strip().lower()
        if isinstance(tier_raw, str) and tier_raw.strip()
        else "zero_egress_stedding"
    )

    gate_record = {
        **conversation,
        "privacy_tier": privacy_tier,
        "domain_tags": tag_names,
    }
    group_id = resolve_graphiti_group_id(gate_record)

    conv_id = str(conversation.get("conversation_id") or conversation.get("id") or "unknown")
    source_provider = str(
        conversation.get("source_provider") or conversation.get("provider") or "unknown"
    ).strip().lower()
    source_surface = str(
        conversation.get("source_surface") or source_provider
    ).strip().lower()
    source_account_id = str(
        conversation.get("source_account_id") or "default"
    ).strip()

    valid_raw = (
        conversation.get("valid_at")
        or conversation.get("created_at")
        or conversation.get("updated_at")
    )
    ref_dt = _parse_reference_time(valid_raw)
    valid_at_iso = ref_dt.isoformat()
    invalid_at = (
        _parse_reference_time(conversation["invalid_at"]).isoformat()
        if conversation.get("invalid_at")
        else None
    )
    now_iso = ingested_at or datetime.now(UTC).isoformat()

    active_messages = [m for m in messages if m.get("is_active_branch", True)]
    inactive_messages = [m for m in messages if not m.get("is_active_branch", True)]
    search_queries = [
        str(ev.get("query") or ev.get("value") or "")
        for ev in events
        if str(ev.get("event_kind") or "").lower() in {"search", "web_search", "grounding_query"}
        and (ev.get("query") or ev.get("value"))
    ]
    artifact_ids = [
        str(art.get("artifact_sha256") or art.get("artifact_id") or art.get("file_path") or "")
        for art in artifacts
        if art.get("artifact_sha256") or art.get("artifact_id") or art.get("file_path")
    ]

    saga_id = _resolve_saga_id(conversation, tag_names)
    episode_id = f"ep:{source_provider}:{source_account_id}:{conv_id}"

    episode_body = {
        "conversation_id": conv_id,
        "title": str(conversation.get("title") or "Untitled Conversation"),
        "source_provider": source_provider,
        "source_surface": source_surface,
        "source_account_id": source_account_id,
        "privacy_tier": privacy_tier,
        "domain_tags": tag_names,
        "saga_id": saga_id,
        "dedup_cluster_id": conversation.get("dedup_cluster_id"),
        "model_slug": conversation.get("model_slug"),
        "message_count": len(messages),
        "active_message_count": len(active_messages),
        "inactive_branch_message_count": len(inactive_messages),
        "artifact_ids": artifact_ids,
        "search_queries": search_queries[:25],
        "valid_at": valid_at_iso,
        "invalid_at": invalid_at,
        "ingested_at": now_iso,
    }

    return {
        "episode_id": episode_id,
        "name": str(conversation.get("title") or conv_id),
        "episode_type": "json",
        "episode_body": episode_body,
        "reference_time": ref_dt,
        "valid_at": valid_at_iso,
        "invalid_at": invalid_at,
        "ingested_at": now_iso,
        "group_id": group_id,
        "saga_id": saga_id,
        "source_provider": source_provider,
        "source_surface": source_surface,
        "source_account_id": source_account_id,
        "privacy_tier": privacy_tier,
        "source_description": f"ai_chat:{source_provider}:{source_surface}",
    }


def build_offline_chat_edges(
    conversation: Mapping[str, Any],
    messages: Sequence[Mapping[str, Any]] | None = None,
    events: Sequence[Mapping[str, Any]] | None = None,
    artifacts: Sequence[Mapping[str, Any]] | None = None,
    domain_tags: Sequence[Any] | None = None,
    *,
    ingested_at: str | None = None,
) -> list[dict[str, Any]]:
    """Build canonical DuckDB-ready edge rows for one conversation.

    Emits:
    - ``HAS_DOMAIN_TAG`` (conversation -> domain tag)
    - ``HAS_ARTIFACT`` (conversation -> artifact sha256/id)
    - ``SUPERSEDED_BY`` (inactive DAG branch message -> active/replacement node)
    - ``DEDUP_MATCH_OF`` (conversation -> ``dedup_cluster_id``)
    - ``SEARCHED_FOR`` (conversation -> search/grounding event query)
    """
    messages = list(messages or [])
    events = list(events or [])
    artifacts = list(artifacts or [])
    now_iso = ingested_at or datetime.now(UTC).isoformat()

    conv_id = str(conversation.get("conversation_id") or conversation.get("id") or "unknown")
    source_provider = str(
        conversation.get("source_provider") or conversation.get("provider") or "unknown"
    ).strip().lower()
    source_account_id = str(conversation.get("source_account_id") or "default").strip()
    conv_node = f"conv:{source_provider}:{source_account_id}:{conv_id}"
    valid_at_iso = _parse_reference_time(
        conversation.get("valid_at") or conversation.get("created_at") or now_iso
    ).isoformat()

    tier_raw = conversation.get("privacy_tier")
    privacy_tier = (
        tier_raw.strip().lower()
        if isinstance(tier_raw, str) and tier_raw.strip()
        else "zero_egress_stedding"
    )
    tag_names = _normalize_domain_tag_names(domain_tags or conversation.get("domain_tags"))
    group_id = resolve_graphiti_group_id(
        {**conversation, "privacy_tier": privacy_tier, "domain_tags": tag_names}
    )

    edges: list[dict[str, Any]] = []

    def _append(
        subject_id: str,
        predicate: str,
        object_value: str,
        *,
        edge_valid_at: str = valid_at_iso,
        edge_invalid_at: str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        if not object_value:
            return
        edges.append(
            {
                "edge_id": _edge_id(subject_id, predicate, object_value),
                "subject_id": subject_id,
                "predicate": predicate,
                "object_value": object_value,
                "source_provider": source_provider,
                "source_account_id": source_account_id,
                "privacy_tier": privacy_tier,
                "group_id": group_id,
                "valid_at": edge_valid_at,
                "invalid_at": edge_invalid_at,
                "ingested_at": now_iso,
                "metadata_json": json.dumps(dict(metadata or {}), ensure_ascii=False),
            }
        )

    # 1. HAS_DOMAIN_TAG
    for tag in tag_names:
        _append(conv_node, "HAS_DOMAIN_TAG", tag)

    # 2. HAS_ARTIFACT
    for art in artifacts:
        art_key = str(
            art.get("artifact_sha256") or art.get("artifact_id") or art.get("file_path") or ""
        ).strip()
        if art_key:
            _append(
                conv_node,
                "HAS_ARTIFACT",
                art_key,
                edge_valid_at=_parse_reference_time(art.get("valid_at") or valid_at_iso).isoformat(),
                metadata={
                    "mime_type": art.get("mime_type"),
                    "source_origin": art.get("source_origin"),
                },
            )

    # 3. SUPERSEDED_BY for inactive DAG branches
    active_by_parent: dict[str, str] = {}
    for msg in messages:
        parent_id = msg.get("parent_message_id")
        if msg.get("is_active_branch", True) and parent_id and msg.get("message_id"):
            active_by_parent[str(parent_id)] = str(msg["message_id"])

    canonical_leaf = conversation.get("canonical_leaf_id")
    for msg in messages:
        if msg.get("is_active_branch", True):
            continue
        msg_id = str(msg.get("message_id") or "")
        if not msg_id:
            continue
        parent_id = str(msg.get("parent_message_id") or "")
        replacement_id = (
            str(msg.get("superseded_by_message_id"))
            if msg.get("superseded_by_message_id")
            else active_by_parent.get(parent_id) or (str(canonical_leaf) if canonical_leaf else "")
        )
        if not replacement_id:
            continue
        msg_node = f"msg:{source_provider}:{source_account_id}:{conv_id}:{msg_id}"
        target_node = f"msg:{source_provider}:{source_account_id}:{conv_id}:{replacement_id}"
        msg_valid = _parse_reference_time(msg.get("valid_at") or msg.get("created_at") or valid_at_iso).isoformat()
        msg_invalid = (
            _parse_reference_time(msg["invalid_at"]).isoformat()
            if msg.get("invalid_at")
            else now_iso
        )
        _append(
            msg_node,
            "SUPERSEDED_BY",
            target_node,
            edge_valid_at=msg_valid,
            edge_invalid_at=msg_invalid,
            metadata={"parent_message_id": parent_id or None},
        )

    # 4. DEDUP_MATCH_OF
    dedup_cluster = conversation.get("dedup_cluster_id")
    if dedup_cluster:
        _append(
            conv_node,
            "DEDUP_MATCH_OF",
            str(dedup_cluster),
            metadata={"canonical_conversation_id": conversation.get("canonical_conversation_id")},
        )

    # 5. SEARCHED_FOR
    for ev in events:
        event_kind = str(ev.get("event_kind") or "").lower()
        query = str(ev.get("query") or ev.get("search_query") or ev.get("value") or "").strip()
        if event_kind in {"search", "web_search", "grounding_query"} and query:
            ev_valid = _parse_reference_time(ev.get("valid_at") or ev.get("created_at") or valid_at_iso).isoformat()
            _append(
                conv_node,
                "SEARCHED_FOR",
                query,
                edge_valid_at=ev_valid,
                metadata={"event_id": ev.get("event_id"), "event_kind": event_kind},
            )

    return edges


def sync_ai_chats_offline_to_duckdb(
    db_path: str | Path,
    conversations: Sequence[Mapping[str, Any]],
    *,
    messages_by_conv: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
    events_by_conv: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
    artifacts_by_conv: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
    domain_tags_by_conv: Mapping[str, Sequence[Any]] | None = None,
    dataset_name: str = DEFAULT_DATASET_NAME,
    ingested_at: str | None = None,
) -> dict[str, int]:
    """Materialize bi-temporal Graphiti episodes & edges into local DuckDB idempotently.

    Performs zero network calls. Safe for repeated runs using ``INSERT OR REPLACE``
    keyed on primary keys (``episode_id`` and ``edge_id``).
    """
    target_path = Path(db_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    now_iso = ingested_at or datetime.now(UTC).isoformat()

    messages_map = messages_by_conv or {}
    events_map = events_by_conv or {}
    artifacts_map = artifacts_by_conv or {}
    tags_map = domain_tags_by_conv or {}

    episode_rows: list[tuple[Any, ...]] = []
    edge_rows: list[tuple[Any, ...]] = []
    private_count = 0
    public_count = 0

    for conv in conversations:
        conv_id = str(conv.get("conversation_id") or conv.get("id") or "unknown")
        msgs = messages_map.get(conv_id) or []
        evs = events_map.get(conv_id) or []
        arts = artifacts_map.get(conv_id) or []
        tags = tags_map.get(conv_id) or conv.get("domain_tags") or []

        ep = build_graphiti_episode(
            conv, msgs, evs, arts, tags, ingested_at=now_iso
        )
        if ep["group_id"] == PUBLIC_GROUP_ID:
            public_count += 1
        else:
            private_count += 1

        episode_rows.append(
            (
                ep["episode_id"],
                ep["name"],
                ep["episode_type"],
                ep["group_id"],
                ep["saga_id"],
                ep["source_provider"],
                ep["source_surface"],
                ep["source_account_id"],
                ep["privacy_tier"],
                ep["valid_at"],
                ep["invalid_at"],
                ep["ingested_at"],
                json.dumps(ep["episode_body"], ensure_ascii=False),
            )
        )

        for edge in build_offline_chat_edges(
            conv, msgs, evs, arts, tags, ingested_at=now_iso
        ):
            edge_rows.append(
                (
                    edge["edge_id"],
                    edge["subject_id"],
                    edge["predicate"],
                    edge["object_value"],
                    edge["source_provider"],
                    edge["source_account_id"],
                    edge["privacy_tier"],
                    edge["group_id"],
                    edge["valid_at"],
                    edge["invalid_at"],
                    edge["ingested_at"],
                    edge["metadata_json"],
                )
            )

    with duckdb.connect(str(target_path)) as con:
        catalog = con.execute("SELECT current_database()").fetchone()[0]
        qualified_schema = f'"{catalog}"."{dataset_name}"'
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {qualified_schema}")
        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {qualified_schema}.ai_chat_graph_episodes (
                episode_id VARCHAR PRIMARY KEY,
                name VARCHAR,
                episode_type VARCHAR,
                group_id VARCHAR,
                saga_id VARCHAR,
                source_provider VARCHAR,
                source_surface VARCHAR,
                source_account_id VARCHAR,
                privacy_tier VARCHAR,
                valid_at VARCHAR,
                invalid_at VARCHAR,
                ingested_at VARCHAR,
                episode_body_json VARCHAR
            )
            """
        )
        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {qualified_schema}.ai_chat_graph_edges (
                edge_id VARCHAR PRIMARY KEY,
                subject_id VARCHAR,
                predicate VARCHAR,
                object_value VARCHAR,
                source_provider VARCHAR,
                source_account_id VARCHAR,
                privacy_tier VARCHAR,
                group_id VARCHAR,
                valid_at VARCHAR,
                invalid_at VARCHAR,
                ingested_at VARCHAR,
                metadata_json VARCHAR
            )
            """
        )

        if episode_rows:
            con.executemany(
                f"""
                INSERT OR REPLACE INTO {qualified_schema}.ai_chat_graph_episodes
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                episode_rows,
            )
        if edge_rows:
            con.executemany(
                f"""
                INSERT OR REPLACE INTO {qualified_schema}.ai_chat_graph_edges
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                edge_rows,
            )

    return {
        "episodes_written": len(episode_rows),
        "edges_written": len(edge_rows),
        "private_episodes": private_count,
        "public_episodes": public_count,
    }


__all__ = [
    "CloudEgressViolationError",
    "DEFAULT_DATASET_NAME",
    "DEFAULT_LOCAL_GEMMA4_URL",
    "PRIVACY_CLOUD_ALLOWED_TIERS",
    "PRIVACY_PRIVATE_TIERS",
    "PRIVATE_GROUP_ID",
    "PUBLIC_GROUP_ID",
    "SENSITIVE_DOMAIN_TAGS",
    "assert_airgapped_endpoint",
    "build_graphiti_episode",
    "build_offline_chat_edges",
    "resolve_graphiti_group_id",
    "should_sync_to_cloud_graph",
    "sync_ai_chats_offline_to_duckdb",
    "validate_endpoint_for_record",
]
