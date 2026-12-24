"""Unit tests for air-gapped bi-temporal Graphiti chat sync."""
from __future__ import annotations

import json
from datetime import UTC, datetime

import duckdb
import pytest

from agents.meaisinfhoghlaim.memory.ai_chat_graph_sync import (
    PRIVATE_GROUP_ID,
    PUBLIC_GROUP_ID,
    CloudEgressViolationError,
    build_graphiti_episode,
    build_offline_chat_edges,
    resolve_graphiti_group_id,
    should_sync_to_cloud_graph,
    sync_ai_chats_offline_to_duckdb,
    validate_endpoint_for_record,
)


class TestPrivacyGate:
    """Fail-closed privacy gating rules."""

    @pytest.mark.parametrize(
        "record",
        [
            {},
            {"privacy_tier": None},
            {"privacy_tier": ""},
            {"privacy_tier": "unknown_tier"},
            {"privacy_tier": "zero_egress_stedding"},
            {"privacy_tier": "internal_sensitive"},
            {"privacy_tier": "public_edu", "domain_tags": ["ciandlithe"]},
            {"privacy_tier": "cleared_planning", "domain_tags": ["cianchosaint"]},
            {"privacy_tier": "public_edu", "domain_tags": ["cianfhoghlaim", "identity"]},
            {"privacy_tier": "public_edu", "tag_domain": "ciandlithe"},
            {"privacy_tier": "cleared_planning", "contains_pii": True},
            {"privacy_tier": "public_edu", "zero_egress": True},
        ],
    )
    def test_blocks_sensitive_and_unknown_records(self, record: dict) -> None:
        assert should_sync_to_cloud_graph(record) is False
        assert resolve_graphiti_group_id(record) == PRIVATE_GROUP_ID

    @pytest.mark.parametrize(
        "record",
        [
            {"privacy_tier": "public_edu", "domain_tags": ["cianfhoghlaim"]},
            {"privacy_tier": "cleared_planning", "domain_tags": ["tuatha"]},
            {"privacy_tier": "public_edu", "domain_tags": ["ciancheiltis", "cianfhoghlaim"]},
        ],
    )
    def test_allows_explicitly_cleared_non_sensitive_records(self, record: dict) -> None:
        assert should_sync_to_cloud_graph(record) is True
        assert resolve_graphiti_group_id(record) == PUBLIC_GROUP_ID

    def test_validate_endpoint_blocks_cloud_for_private(self) -> None:
        private_record = {"privacy_tier": "zero_egress_stedding", "domain_tags": ["ciandlithe"]}
        with pytest.raises(CloudEgressViolationError):
            validate_endpoint_for_record(
                private_record,
                "https://generativelanguage.googleapis.com/v1beta/openai",
            )
        assert (
            validate_endpoint_for_record(private_record, "http://127.0.0.1:8888/v1/chat/completions")
            == "http://127.0.0.1:8888/v1/chat/completions"
        )


class TestEpisodeBuilder:
    """EpisodeType.json payload shape and bi-temporal fields."""

    def test_build_graphiti_episode_public_and_private_routing(self) -> None:
        conv = {
            "conversation_id": "conv-123",
            "title": "LC Maths Syllabus Planning",
            "source_provider": "openai",
            "source_surface": "chatgpt_web",
            "source_account_id": "acct_main",
            "privacy_tier": "public_edu",
            "project_slug": "biep_v3",
            "created_at": "2026-05-01T10:30:00Z",
            "dedup_cluster_id": "cluster-abc",
            "model_slug": "gpt-5",
        }
        messages = [
            {"message_id": "m1", "parent_message_id": None, "is_active_branch": True, "text": "Plan"},
            {"message_id": "m2", "parent_message_id": "m1", "is_active_branch": False, "text": "Old"},
        ]
        events = [
            {"event_id": "e1", "event_kind": "web_search", "query": "NCCA LC Maths 2026"},
        ]
        artifacts = [
            {"artifact_sha256": "sha_art_1", "mime_type": "application/pdf"},
        ]

        ep = build_graphiti_episode(
            conv,
            messages,
            events,
            artifacts,
            ["cianfhoghlaim"],
            ingested_at="2026-12-24T08:00:00+00:00",
        )

        assert ep["episode_type"] == "json"
        assert ep["group_id"] == PUBLIC_GROUP_ID
        assert ep["saga_id"] == "saga:cianfhoghlaim:biep_v3"
        assert ep["source_provider"] == "openai"
        assert ep["source_surface"] == "chatgpt_web"
        assert ep["source_account_id"] == "acct_main"
        assert ep["privacy_tier"] == "public_edu"
        assert ep["reference_time"] == datetime(2026, 5, 1, 10, 30, tzinfo=UTC)
        assert ep["invalid_at"] is None
        assert ep["episode_body"]["active_message_count"] == 1
        assert ep["episode_body"]["inactive_branch_message_count"] == 1
        assert ep["episode_body"]["artifact_ids"] == ["sha_art_1"]
        assert ep["episode_body"]["search_queries"] == ["NCCA LC Maths 2026"]

        # Adding a sensitive domain tag forces fail-closed routing to private group.
        ep_priv = build_graphiti_episode(conv, messages, events, artifacts, ["cianfhoghlaim", "ciandlithe"])
        assert ep_priv["group_id"] == PRIVATE_GROUP_ID


class TestOfflineEdgesAndDuckDB:
    """Edge emission and idempotent local DuckDB materialization."""

    def test_build_offline_chat_edges_covers_all_predicates(self) -> None:
        conv = {
            "conversation_id": "conv-dag",
            "title": "Draft Branching Chat",
            "source_provider": "openai",
            "source_account_id": "acct_1",
            "privacy_tier": "zero_egress_stedding",
            "created_at": "2026-06-01T12:00:00Z",
            "dedup_cluster_id": "cluster-xyz",
            "canonical_leaf_id": "m2_active",
        }
        messages = [
            {"message_id": "m1", "parent_message_id": None, "is_active_branch": True},
            {"message_id": "m2_old", "parent_message_id": "m1", "is_active_branch": False},
            {"message_id": "m2_active", "parent_message_id": "m1", "is_active_branch": True},
        ]
        events = [{"event_id": "ev1", "event_kind": "search", "query": "housing rights ie"}]
        artifacts = [{"artifact_sha256": "art-sha-99", "mime_type": "text/markdown"}]

        edges = build_offline_chat_edges(conv, messages, events, artifacts, ["ciandlithe"])
        predicates = {e["predicate"] for e in edges}
        assert predicates == {
            "HAS_DOMAIN_TAG",
            "HAS_ARTIFACT",
            "SUPERSEDED_BY",
            "DEDUP_MATCH_OF",
            "SEARCHED_FOR",
        }
        sup = [e for e in edges if e["predicate"] == "SUPERSEDED_BY"][0]
        assert sup["subject_id"].endswith(":m2_old")
        assert sup["object_value"].endswith(":m2_active")
        assert sup["group_id"] == PRIVATE_GROUP_ID

    def test_sync_ai_chats_offline_to_duckdb_is_idempotent(self, tmp_path) -> None:
        db_path = tmp_path / "ai_chat_graph.duckdb"
        conversations = [
            {
                "conversation_id": "c_pub",
                "title": "Tuatha Realm Design",
                "source_provider": "anthropic",
                "source_surface": "claude_web",
                "source_account_id": "personal",
                "privacy_tier": "cleared_planning",
                "created_at": "2026-07-01T09:00:00Z",
                "dedup_cluster_id": "dup-1",
            },
            {
                "conversation_id": "c_priv",
                "title": "Case Notes",
                "source_provider": "openai",
                "source_surface": "chatgpt_web",
                "source_account_id": "personal",
                "privacy_tier": "public_edu",  # overridden by sensitive tag!
                "created_at": "2026-07-02T09:00:00Z",
            },
        ]
        messages_by_conv = {
            "c_priv": [
                {"message_id": "m1", "parent_message_id": None, "is_active_branch": True},
                {"message_id": "m2_a", "parent_message_id": "m1", "is_active_branch": False},
                {"message_id": "m2_b", "parent_message_id": "m1", "is_active_branch": True},
            ]
        }
        events_by_conv = {"c_pub": [{"event_id": "e1", "event_kind": "web_search", "query": "PixiJS v8"}]}
        artifacts_by_conv = {"c_pub": [{"artifact_sha256": "art-1", "mime_type": "text/plain"}]}
        tags_by_conv = {"c_pub": ["tuatha"], "c_priv": ["cianchosaint"]}

        first = sync_ai_chats_offline_to_duckdb(
            db_path,
            conversations,
            messages_by_conv=messages_by_conv,
            events_by_conv=events_by_conv,
            artifacts_by_conv=artifacts_by_conv,
            domain_tags_by_conv=tags_by_conv,
            ingested_at="2026-12-24T08:00:00+00:00",
        )
        second = sync_ai_chats_offline_to_duckdb(
            db_path,
            conversations,
            messages_by_conv=messages_by_conv,
            events_by_conv=events_by_conv,
            artifacts_by_conv=artifacts_by_conv,
            domain_tags_by_conv=tags_by_conv,
            ingested_at="2026-12-24T08:05:00+00:00",
        )

        assert first == second
        assert first["private_episodes"] == 1
        assert first["public_episodes"] == 1
        assert first["edges_written"] == 6

        with duckdb.connect(str(db_path), read_only=True) as con:
            cat = con.execute("SELECT current_database()").fetchone()[0]
            ep_count = con.execute(f'SELECT COUNT(*) FROM "{cat}".ai_chat_graph.ai_chat_graph_episodes').fetchone()[0]
            edge_count = con.execute(f'SELECT COUNT(*) FROM "{cat}".ai_chat_graph.ai_chat_graph_edges').fetchone()[0]
            priv_group = con.execute(
                f'SELECT group_id, episode_body_json FROM "{cat}".ai_chat_graph.ai_chat_graph_episodes WHERE episode_id LIKE \'%:c_priv\''
            ).fetchone()

        assert ep_count == 2
        assert edge_count == 6
        assert priv_group[0] == PRIVATE_GROUP_ID
        assert json.loads(priv_group[1])["domain_tags"] == ["cianchosaint"]
