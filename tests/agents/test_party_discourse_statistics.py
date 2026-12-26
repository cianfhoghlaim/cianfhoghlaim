"""Offline unit tests for agents.adk.tools.party_discourse_statistics."""

from __future__ import annotations

import math
from pathlib import Path

import duckdb
import pytest

from agents.adk.tools.party_discourse_statistics import (
    ELECTION_COMPARISON_EXAMPLES,
    PARTY_DISCOURSE_STATS_ADK_TOOLS,
    compare_party_pair_discourse,
    compute_source_diversity_metrics,
)


def _seed_party_db(db_path: Path) -> None:
    con = duckdb.connect(str(db_path))
    try:
        con.execute('CREATE SCHEMA "party_evidence"')
        con.execute(
            """
            CREATE TABLE "party_evidence"."party_registry" (
                party_id VARCHAR PRIMARY KEY,
                subnation VARCHAR,
                party_name VARCHAR,
                ig_username VARCHAR,
                website_url VARCHAR,
                wikipedia_title VARCHAR,
                verified_at VARCHAR,
                is_allowlisted BOOLEAN
            )
            """
        )
        con.execute(
            """
            CREATE TABLE "party_evidence"."party_evidence_items" (
                evidence_id VARCHAR PRIMARY KEY,
                channel VARCHAR,
                party_id VARCHAR,
                subnation VARCHAR,
                party_name VARCHAR,
                source_url VARCHAR,
                observed_at VARCHAR,
                language VARCHAR,
                policy_topic VARCHAR,
                constitutional_claim_type VARCHAR,
                verbatim_excerpt VARCHAR,
                attribution_note VARCHAR,
                clearance_scope VARCHAR
            )
            """
        )
        con.execute(
            """
            INSERT INTO "party_evidence"."party_registry" VALUES
                ('labour-uk', 'EN', 'Labour Party (UK)', 'labourparty',
                 'https://labour.org.uk/contact/', 'Labour Party (UK)', '2026-06-18', TRUE),
                ('conservative-uk', 'EN', 'Conservative and Unionist Party (UK)', 'ukconservative',
                 'https://www.conservatives.com/contact', 'Conservative Party (UK)', '2026-06-18', TRUE),
                ('single-ch-party', 'NI', 'Example Single Channel Party', 'example',
                 'https://example.org', 'Example', '2026-06-18', TRUE)
            """
        )
        con.execute(
            """
            INSERT INTO "party_evidence"."party_evidence_items" VALUES
                ('e1', 'website', 'labour-uk', 'EN', 'Labour Party (UK)',
                 'https://labour.org.uk/nhs', '2026-12-20T09:00:00Z', 'en', 'health',
                 'policy_critique', 'Public investment supports NHS hospitals and energy grid growth.',
                 'Official website excerpt.', 'PUBLIC'),
                ('e2', 'instagram', 'labour-uk', 'EN', 'Labour Party (UK)',
                 'https://www.instagram.com/p/LAB1/', '2026-12-21T10:00:00Z', 'en', 'energy',
                 'neutral_info', 'NHS clinics and clean energy jobs in regional communities.',
                 'Public Instagram caption.', 'PUBLIC'),
                ('e3', 'deep_research', 'labour-uk', 'EN', 'Labour Party (UK)',
                 'https://example.org/dr-lab', '2026-12-22T11:00:00Z', 'en', 'economy',
                 'neutral_info', 'Report citing public investment and NHS staffing.',
                 'PUBLIC Deep Research summary.', 'PUBLIC'),
                ('e4', 'website', 'conservative-uk', 'EN', 'Conservative and Unionist Party (UK)',
                 'https://www.conservatives.com/economy', '2026-12-20T12:00:00Z', 'en', 'economy',
                 'policy_critique', 'Tax reductions support business growth and NHS efficiency.',
                 'Official website excerpt.', 'PUBLIC'),
                ('e5', 'instagram', 'conservative-uk', 'EN', 'Conservative and Unionist Party (UK)',
                 'https://www.instagram.com/p/CON1/', '2026-12-21T12:00:00Z', 'en', 'health',
                 'policy_critique', 'Lower taxation encourages regional business growth.',
                 'Public Instagram caption.', 'PUBLIC'),
                ('e6', 'instagram', 'single-ch-party', 'NI', 'Example Single Channel Party',
                 'https://www.instagram.com/p/NI1/', '2026-12-22T12:00:00Z', 'en', 'other',
                 'none', 'Single channel statement only.',
                 'Public Instagram caption.', 'PUBLIC')
            """
        )
    finally:
        con.close()


def test_source_diversity_balanced_and_imbalanced(tmp_path: Path) -> None:
    db_path = tmp_path / "party.duckdb"
    _seed_party_db(db_path)

    en = compute_source_diversity_metrics(db_path, "EN")
    assert en["subnation"] == "EN"
    assert en["total_items"] == 5
    assert en["single_party_imbalance"] is False
    assert en["single_channel_imbalance"] is False
    assert en["imbalance_flags"] == []

    by_party = {p["party_id"]: p for p in en["parties"]}
    lab = by_party["labour-uk"]
    # Uniform 1/1/1 across 3 channels -> H = ln(3), effective_channels = 3.0.
    assert lab["single_channel_imbalance"] is False
    assert math.isclose(lab["channel_entropy_nats"], math.log(3), abs_tol=1e-3)
    assert math.isclose(lab["effective_channels"], 3.0, abs_tol=1e-3)
    assert lab["missing_channels"] == []

    con_party = by_party["conservative-uk"]
    assert con_party["missing_channels"] == ["deep_research"]
    assert math.isclose(con_party["effective_channels"], 2.0, abs_tol=1e-3)

    ni = compute_source_diversity_metrics(db_path, "NI")
    assert ni["single_party_imbalance"] is True
    assert ni["single_channel_imbalance"] is True
    assert "single_party_corpus" in ni["imbalance_flags"]
    assert "single_channel_corpus" in ni["imbalance_flags"]
    assert ni["parties"][0]["channel_entropy_nats"] == 0.0
    assert ni["parties"][0]["effective_channels"] == 1.0


def test_compare_party_pair_discourse_overlap_and_attribution(tmp_path: Path) -> None:
    db_path = tmp_path / "party.duckdb"
    _seed_party_db(db_path)

    res = compare_party_pair_discourse(db_path, "labour-uk", "conservative-uk", top_n=10)
    assert res["party_a"]["item_count"] == 3
    assert res["party_b"]["item_count"] == 2
    assert 0.0 < res["jaccard_term_overlap"] < 1.0

    shared_terms = {item["term"] for item in res["shared_term_contrast"]}
    assert {"nhs", "growth", "regional"} <= shared_terms

    for side in ("party_a", "party_b"):
        for exc in res[side]["excerpts"]:
            assert exc["source_url"]
            assert exc["observed_at"]
            assert exc["attribution_note"]


def test_election_comparison_examples_and_schema_validation() -> None:
    subnations = {ex["subnation"] for ex in ELECTION_COMPARISON_EXAMPLES}
    assert subnations == {"EN", "IE", "NI"}
    assert len(PARTY_DISCOURSE_STATS_ADK_TOOLS) == 2

    all_handles: set[str] = set()
    for ex in ELECTION_COMPARISON_EXAMPLES:
        assert ex["paired_related_parties"]
        assert ex["paired_contrasting_parties"]
        for pair in (*ex["paired_related_parties"], *ex["paired_contrasting_parties"]):
            all_handles.add(pair["party_a"]["ig_username"])
            all_handles.add(pair["party_b"]["ig_username"])
    assert "whistlingmilk" not in all_handles
    assert "snp" not in all_handles
    assert "plaid_cymru" not in all_handles

    with pytest.raises(ValueError, match="Invalid dataset schema"):
        compute_source_diversity_metrics(Path("unused.duckdb"), "EN", dataset_schema="bad; DROP TABLE x")
