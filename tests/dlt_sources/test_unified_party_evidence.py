"""Offline unit tests for dlt_sources.british_isles.unified_party_evidence."""
from __future__ import annotations

from pathlib import Path

import dlt
import duckdb
import pytest

from dlt_sources.british_isles.unified_party_evidence import (
    build_party_registry,
    create_party_analytics_views,
    normalize_subnation,
    resolve_party_id,
    unified_party_evidence_source,
)


def test_subnation_and_party_id_normalization() -> None:
    assert normalize_subnation("CY") == "WL"
    assert normalize_subnation("uk") == "EN"
    assert normalize_subnation("SC") == "SC"
    assert normalize_subnation("NI") == "NI"
    assert normalize_subnation("IE") == "IE"

    # Both legacy and updated Instagram handles resolve to the same canonical party_id.
    assert resolve_party_id(ig_username="@snp") == "snp"
    assert resolve_party_id(ig_username="@thesnp") == "snp"
    assert resolve_party_id(ig_username="@plaid_cymru") == "plaid-cymru"
    assert resolve_party_id(ig_username="@plaidcymruwales") == "plaid-cymru"


def test_build_party_registry_maps_all_five_subnations() -> None:
    rows, by_id, by_handle = build_party_registry()
    assert len(rows) >= 20
    assert {r.subnation for r in rows} == {"IE", "NI", "SC", "WL", "EN"}
    assert by_id["snp"].subnation == "SC"
    assert by_id["plaid-cymru"].subnation == "WL"
    # Legacy alias lookup works seamlessly.
    assert by_handle["snp"].party_id == "snp"
    assert by_handle["plaid_cymru"].party_id == "plaid-cymru"


def test_deep_research_strictly_filters_public_clearance_only(tmp_path: Path) -> None:
    dr_db = tmp_path / "deep_research.duckdb"
    con = duckdb.connect(str(dr_db))
    try:
        con.execute(
            """
            CREATE TABLE deep_research_documents (
                file_hash VARCHAR,
                party_id VARCHAR,
                source_url VARCHAR,
                title VARCHAR,
                observed_at VARCHAR,
                language VARCHAR,
                policy_topic VARCHAR,
                constitutional_claim_type VARCHAR,
                clearance_scope VARCHAR
            )
            """
        )
        con.execute(
            """
            INSERT INTO deep_research_documents VALUES
                ('h1', 'snp', 'https://example.org/pub-snp', 'Public energy policy report',
                 '2026-12-20T00:00:00Z', 'en', 'energy', 'policy_critique', 'PUBLIC'),
                ('h2', 'snp', 'https://example.org/priv-snp', 'Private vault draft',
                 '2026-12-20T00:00:00Z', 'en', 'economy', 'none', 'PRIVATE'),
                ('h3', 'plaid-cymru', 'https://example.org/vault-pc', 'Zone-B restricted notes',
                 '2026-12-20T00:00:00Z', 'cy', 'education', 'none', 'ZONE_B')
            """
        )
    finally:
        con.close()

    source = unified_party_evidence_source(
        subnations=["SC", "WL"],
        instagram_manifests=[
            {
                "ig_username": "@thesnp",
                "collector_tier": "offline_fixture",
                "access_status": "public_partial",
                "observed_at": "2026-12-24T12:00:00Z",
                "posts": [
                    {
                        "shortcode": "SC001",
                        "posted_at": "2026-12-22T10:00:00Z",
                        "caption_text": "Grid upgrade announcement.",
                        "media_type": "image",
                        "language": "en",
                    }
                ],
                "discourse_records": [
                    {
                        "source_url": "https://www.instagram.com/p/SC001/",
                        "posted_at": "2026-12-22T10:00:00Z",
                        "quoted_text": "Grid upgrade announcement.",
                        "policy_topic": "energy",
                        "constitutional_claim_type": "policy_critique",
                        "language": "en",
                        "attribution_note": "Direct caption quote.",
                    }
                ],
            }
        ],
        deep_research_docs=[
            {
                "party_id": "plaid-cymru",
                "source_url": "https://example.org/missing-clearance",
                "title": "Should be dropped because clearance_scope missing",
            }
        ],
        deep_research_duckdb=dr_db,
    )

    out_db = tmp_path / "unified.duckdb"
    pipeline = dlt.pipeline(
        pipeline_name="test_unified_party_evidence",
        destination=dlt.destinations.duckdb(str(out_db)),
        dataset_name="party_evidence",
        pipelines_dir=str(tmp_path / "dlt_state"),
    )
    pipeline.run(source)
    # Re-run to verify idempotent merge keys.
    pipeline.run(source)

    with pipeline.sql_client() as client:
        reg_count = client.execute_sql("SELECT COUNT(*) FROM party_registry")[0][0]
        assert reg_count == 3  # snp, scottish-greens, plaid-cymru

        dr_rows = client.execute_sql(
            "SELECT party_id, source_url, clearance_scope FROM party_evidence_items WHERE channel = 'deep_research'"
        )
        assert len(dr_rows) == 1
        assert dr_rows[0] == ("snp", "https://example.org/pub-snp", "PUBLIC")

        ig_rows = client.execute_sql(
            "SELECT party_id, source_url, policy_topic FROM party_evidence_items WHERE channel = 'instagram'"
        )
        assert ig_rows == [("snp", "https://www.instagram.com/p/SC001/", "energy")]

    con = duckdb.connect(str(out_db))
    try:
        cov_view, topic_view = create_party_analytics_views(con, dataset_schema="party_evidence")
        cov_rows = con.execute(
            f"SELECT subnation, party_id, channel, evidence_count FROM {cov_view}"
        ).fetchall()
        assert ("SC", "snp", "deep_research", 1) in cov_rows
        assert ("SC", "snp", "instagram", 1) in cov_rows
        assert ("SC", "snp", "website", 1) in cov_rows

        topic_rows = con.execute(
            f"SELECT party_id, policy_topic, constitutional_claim_type, evidence_count FROM {topic_view} WHERE party_id = 'snp' AND policy_topic = 'energy'"
        ).fetchall()
        assert topic_rows == [("snp", "energy", "policy_critique", 2)]
    finally:
        con.close()


def test_create_party_analytics_views_rejects_bad_schema_identifier() -> None:
    con = duckdb.connect(":memory:")
    try:
        with pytest.raises(ValueError, match="Invalid dataset_schema"):
            create_party_analytics_views(con, dataset_schema="main; DROP TABLE x")
    finally:
        con.close()
