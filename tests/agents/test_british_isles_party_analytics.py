"""Offline unit tests for neutral British Isles party analytics ADK tools."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

from agents.adk.tools.british_isles_party_analytics import (
    PARTY_ANALYTICS_ADK_TOOLS,
    build_party_analytics_toolset_metadata,
    compare_party_coverage,
    compute_party_term_frequencies,
    get_party_evidence_samples,
    list_parties_by_subnation,
)
from dlt_sources.british_isles.unified_party_evidence import create_party_analytics_views


def _seed_party_db(db_path: Path, schema: str = "party_evidence") -> Path:
    with duckdb.connect(str(db_path)) as conn:
        conn.execute(f'CREATE SCHEMA "{schema}"')
        conn.execute(
            f"""
            CREATE TABLE "{schema}"."party_registry" (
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
        conn.execute(
            f"""
            CREATE TABLE "{schema}"."party_evidence_items" (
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
        conn.executemany(
            f'INSERT INTO "{schema}"."party_registry" VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            [
                (
                    "plaid-cymru",
                    "WL",
                    "Plaid Cymru — Party of Wales",
                    "plaidcymruwales",
                    "https://www.partyof.wales/contact/",
                    "Plaid Cymru",
                    "2026-12-24",
                    True,
                ),
                (
                    "snp",
                    "SC",
                    "Scottish National Party",
                    "thesnp",
                    "https://www.snp.org/contact/",
                    "Scottish National Party",
                    "2026-12-24",
                    True,
                ),
            ],
        )
        conn.executemany(
            f'INSERT INTO "{schema}"."party_evidence_items" VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
            [
                (
                    "ev-wl-1",
                    "website",
                    "plaid-cymru",
                    "WL",
                    "Plaid Cymru — Party of Wales",
                    "https://www.partyof.wales/contact/",
                    "2026-12-01",
                    "en",
                    "housing",
                    "devolution",
                    "Housing investment supports communities across Wales and housing supply.",
                    "Official party website contact page.",
                    "PUBLIC",
                ),
                (
                    "ev-wl-2",
                    "instagram",
                    "plaid-cymru",
                    "WL",
                    "Plaid Cymru — Party of Wales",
                    "https://www.instagram.com/plaidcymruwales/",
                    "2026-12-24",
                    "cy",
                    "language",
                    "devolution",
                    "Cymraeg education and housing priorities for communities.",
                    "Official party Instagram profile snapshot.",
                    "PUBLIC",
                ),
                (
                    "ev-sc-1",
                    "deep_research",
                    "snp",
                    "SC",
                    "Scottish National Party",
                    "https://example.org/public-report",
                    "2026-12-20",
                    "en",
                    "energy",
                    "independence",
                    "Renewable energy transition across Scotland.",
                    "Public Deep Research citation.",
                    "PUBLIC",
                ),
            ],
        )
        create_party_analytics_views(conn, dataset_schema=schema)
    return db_path


def test_list_parties_by_subnation_and_alias(tmp_path: Path) -> None:
    db_path = _seed_party_db(tmp_path / "parties.duckdb")

    all_parties = list_parties_by_subnation(db_path)
    assert [p["party_id"] for p in all_parties] == ["snp", "plaid-cymru"]

    wl_parties = list_parties_by_subnation(db_path, subnation="CY")
    assert len(wl_parties) == 1
    assert wl_parties[0]["party_id"] == "plaid-cymru"
    assert wl_parties[0]["ig_username"] == "plaidcymruwales"


def test_compare_party_coverage_is_factual_and_neutral(tmp_path: Path) -> None:
    db_path = _seed_party_db(tmp_path / "parties.duckdb")

    coverage = compare_party_coverage(db_path, subnation="WL")
    assert coverage["subnation"] == "WL"
    assert coverage["party_count"] == 1
    party = coverage["parties"][0]
    assert party["party_id"] == "plaid-cymru"
    assert party["total_evidence_items"] == 2
    assert party["channels"] == {"instagram": 1, "website": 1}
    assert party["languages"] == ["cy", "en"]
    assert party["min_observed_at"] == "2026-12-01"
    assert party["max_observed_at"] == "2026-12-24"

    # Neutrality invariant: no ranking/score keys
    forbidden_keys = {"rank", "ranking", "score", "threat", "propaganda", "rating"}
    assert forbidden_keys.isdisjoint(party.keys())


def test_get_party_evidence_samples_filters_and_sql_injection_safe(tmp_path: Path) -> None:
    db_path = _seed_party_db(tmp_path / "parties.duckdb")

    samples = get_party_evidence_samples(
        db_path,
        party_id="plaid-cymru",
        channel="instagram",
        policy_topic="language",
        limit=5,
    )
    assert len(samples) == 1
    sample = samples[0]
    assert sample["evidence_id"] == "ev-wl-2"
    assert sample["source_url"]
    assert sample["observed_at"]
    assert sample["attribution_note"]
    assert sample["clearance_scope"] == "PUBLIC"

    # Parameterized query safety check
    injected = get_party_evidence_samples(db_path, party_id="' OR '1'='1")
    assert injected == []


def test_compute_party_term_frequencies(tmp_path: Path) -> None:
    db_path = _seed_party_db(tmp_path / "parties.duckdb")

    result = compute_party_term_frequencies(db_path, subnation="WL", top_n=5)
    assert result["subnation"] == "WL"
    assert len(result["parties"]) == 1
    terms = {row["term"]: row["count"] for row in result["parties"][0]["terms"]}
    assert terms["housing"] == 3
    assert terms["communities"] == 2
    assert "the" not in terms
    assert "and" not in terms


def test_schema_validation_and_toolset_metadata() -> None:
    with pytest.raises(ValueError, match="Invalid dataset schema identifier"):
        list_parties_by_subnation("unused.duckdb", dataset_schema='party_evidence"; DROP TABLE x; --')

    meta = build_party_analytics_toolset_metadata()
    assert meta["read_only"] is True
    assert meta["clearance_scope"] == "PUBLIC"
    assert len(meta["tools"]) == 4
    assert len(PARTY_ANALYTICS_ADK_TOOLS) == 4
