"""Offline unit & integration tests for the 1972-2027 British Isles Critical Events,
EEC/EU Weighted Council Votes, Códeolas Legislative/Opinion Catalog, 6-Channel Party
Evidence Extension, and Four-Horizon Upcoming Election Readiness Matrix.
"""

from __future__ import annotations

import math
from pathlib import Path

import dlt
import duckdb
import pytest

from agents.adk.apps.political_analyst.tools import (
    query_critical_events_1972_2027_all_perspectives,
    query_four_election_readiness_matrix,
    query_uk_ireland_eu_voting_weights,
)
from agents.adk.tools.party_discourse_statistics import (
    ALL_SIX_PUBLIC_CHANNELS,
    compute_critical_event_perspective_balance,
)
from cianfhoghlaim.codeolas.catalog import load_catalog
from dlt_sources.british_isles.critical_events_1972_2027_and_elections_source import (
    CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS,
    CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS,
    CRITICAL_EVENTS_1972_2027,
    UPCOMING_ELECTIONS_ALL_PERSPECTIVES_READINESS,
    compute_uk_ireland_council_voting_trajectory,
    critical_events_1972_2027_and_elections_source,
    evaluate_all_perspective_event_and_election_balance,
    materialize_critical_events_duckdb,
)
from dlt_sources.british_isles.unified_party_evidence import (
    VALID_CHANNELS,
    unified_party_evidence_source,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CODEOLAS_CATALOG_FILE = (
    REPO_ROOT
    / "packages"
    / "codeolas"
    / "catalog"
    / "british_isles_events_legislatures_and_opinion.yaml"
)


def test_uk_ireland_eec_and_eu_weighted_voting_trajectory_1973_2020() -> None:
    rows = compute_uk_ireland_council_voting_trajectory()
    assert len(rows) == 6
    by_era = {r["era_id"]: r for r in rows}

    eec_1973 = by_era["1973_eec_9_accession"]
    assert eec_1973["combined_uk_ie_units"] == 13.0
    assert math.isclose(eec_1973["combined_uk_ie_council_share_pct"], 22.41, abs_tol=0.02)
    assert math.isclose(eec_1973["combined_share_of_blocking_minority_pct"], 72.22, abs_tol=0.02)

    lisbon_2014 = by_era["2014_lisbon_double_majority_eu_28"]
    assert math.isclose(lisbon_2014["combined_uk_ie_council_share_pct"], 13.71, abs_tol=0.02)
    assert math.isclose(lisbon_2014["combined_share_of_blocking_minority_pct"], 39.17, abs_tol=0.02)

    post_brexit = by_era["2020_post_brexit_eu_27"]
    assert post_brexit["uk_votes_or_pop_pct"] == 0.0
    assert math.isclose(post_brexit["combined_uk_ie_council_share_pct"], 1.18, abs_tol=0.02)
    assert all(r["clearance_scope"] == "PUBLIC" for r in rows)


def test_1972_2027_critical_events_perspectives_and_opinion_benchmarks() -> None:
    assert len(CRITICAL_EVENTS_1972_2027) == 15
    event_ids = {e["event_id"] for e in CRITICAL_EVENTS_1972_2027}
    required_events = {
        "evt_1973_joint_uk_ie_eec_accession",
        "evt_2008_2009_ireland_lisbon_referendums_and_protocol",
        "evt_2011_cameron_public_services_network_vpn",
        "evt_2016_uk_eu_brexit_referendum_and_ni_liverpool_remain",
        "evt_2020_2024_ni_protocol_windsor_framework_and_stormont_return",
        "evt_2023_2026_roi_public_order_and_dublin_riot_inquiries",
        "evt_2024_2026_uk_ni_summer_disorder_and_parliamentary_reviews",
        "evt_2021_2026_galway_and_roi_critical_infrastructure_ransom_and_disruption",
    }
    assert required_events <= event_ids

    # Verify all 4 primary lenses and executive vs party separation
    lenses = {s["source_lens"] for s in CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS}
    assert lenses == {
        "legislative_debate",
        "executive_statement",
        "party_position",
        "oversight_or_civic_body",
    }
    actor_kinds = {s["actor_kind"] for s in CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS}
    assert actor_kinds == {"executive_civil_service", "political_party"}
    assert any(s["contested_claim"] is True for s in CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS)
    assert any(s["contested_claim"] is False for s in CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS)

    # Verify Brexit NI 55.78% & Liverpool 58.19% Remain and Lisbon I/II counts
    polls_by_id = {p["observation_id"]: p for p in CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS}
    brexit_poll = polls_by_id["op_2016_brexit_uk_ni_scotland_liverpool_official"]
    assert brexit_poll["headline_metrics"]["northern_ireland_remain_pct"] == 55.78
    assert brexit_poll["headline_metrics"]["liverpool_remain_pct"] == 58.19
    lisbon_poll = polls_by_id["op_2008_2009_ie_lisbon_1_and_2_official_and_eurobarometer"]
    assert lisbon_poll["headline_metrics"]["lisbon_1_2008_no_pct"] == 53.40
    assert lisbon_poll["headline_metrics"]["lisbon_2_2009_yes_pct"] == 67.13

    for obs in CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS:
        assert int(obs["sample_size_n"]) > 0
        assert obs["fieldwork_window"]
        assert obs["bpc_or_academic_accredited"] is True


def test_four_election_horizons_and_offline_duckdb_materialization(tmp_path: Path) -> None:
    horizons = {h["election_horizon_id"]: h for h in UPCOMING_ELECTIONS_ALL_PERSPECTIVES_READINESS}
    assert set(horizons) == {
        "liverpool_council_2027",
        "ni_assembly_2027",
        "uk_general_2029",
        "roi_dail_2030",
    }
    assert len(horizons["liverpool_council_2027"]["contesting_parties_all_perspectives"]) >= 6
    assert len(horizons["ni_assembly_2027"]["contesting_parties_all_perspectives"]) >= 6
    assert len(horizons["uk_general_2029"]["contesting_parties_all_perspectives"]) >= 6
    assert len(horizons["roi_dail_2030"]["contesting_parties_all_perspectives"]) >= 8

    db_file = tmp_path / "critical_events.duckdb"
    counts = materialize_critical_events_duckdb(str(db_file))
    assert counts == {
        "eu_council_uk_ireland_voting_weights_1973_2020": 6,
        "british_isles_critical_events_1972_2027": 15,
        "critical_event_multiperspective_statements": len(CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS),
        "critical_event_public_opinion_and_referendums": len(CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS),
        "upcoming_elections_all_perspectives_readiness": 4,
    }

    with duckdb.connect(str(db_file), read_only=True) as con:
        n_ev = con.execute(
            'SELECT COUNT(*) FROM "critical_events_elections"."british_isles_critical_events_1972_2027"'
        ).fetchone()[0]
        assert n_ev == 15

    # Verify @dlt.source exposes all 5 resources cleanly
    dlt_src = critical_events_1972_2027_and_elections_source(use_local_scrapes=True)
    assert len(dlt_src.resources) == 5


def test_codeolas_legislative_and_public_opinion_catalog_validates() -> None:
    assert CODEOLAS_CATALOG_FILE.is_file()
    sources = load_catalog(CODEOLAS_CATALOG_FILE.parent)
    gov_sources = [s for s in sources if s.domain == "government_politics"]
    gov_ids = {s.id for s in gov_sources}
    assert "leg.youtube.uk-parliament" in gov_ids
    assert "leg.youtube.oireachtas-tv" in gov_ids
    assert "leg.youtube.ni-assembly" in gov_ids
    assert "leg.docs.liverpool-council-moderngov" in gov_ids
    assert "leg.docs.galway-city-council" in gov_ids
    assert "opinion.docs.british-election-study" in gov_ids
    assert "opinion.docs.irish-national-election-study" in gov_ids
    assert "opinion.docs.ni-life-and-times" in gov_ids
    assert "opinion.docs.british-polling-council" in gov_ids


def test_six_channel_party_evidence_public_only_gate(tmp_path: Path) -> None:
    assert set(ALL_SIX_PUBLIC_CHANNELS) == VALID_CHANNELS

    src = unified_party_evidence_source(
        subnations=["IE", "NI", "EN"],
        legislative_debate_records=[
            {
                "party_id": "fianna-fail",
                "source_url": "https://www.oireachtas.ie/en/debates/debate/dail/2026-05-14/",
                "observed_at": "2026-05-14T15:00:00Z",
                "language": "en",
                "policy_topic": "energy",
                "verbatim_excerpt": "Dáil contribution on critical infrastructure grid resilience.",
                "attribution_note": "Oireachtas Official Report verbatim debate record.",
                "clearance_scope": "PUBLIC",
            },
            {
                "party_id": "fianna-fail",
                "source_url": "https://example.org/private-draft",
                "verbatim_excerpt": "Must be dropped fail-closed.",
                "clearance_scope": "ZONE_B",
            },
        ],
        executive_statement_records=[
            {
                "party_id": "labour-uk",
                "source_url": "https://www.gov.uk/publications/uk-ireland-2030-joint-statement",
                "observed_at": "2026-03-12T12:00:00Z",
                "policy_topic": "energy",
                "verbatim_excerpt": "Ministerial statement on UK-Ireland subsea and energy interconnectors.",
                "clearance_scope": "PUBLIC",
            }
        ],
        public_opinion_records=[
            {
                "party_id": "alliance-ni",
                "source_url": "https://www.ark.ac.uk/nilt/",
                "observed_at": "2025-12-15T00:00:00Z",
                "policy_topic": "constitutional_status",
                "verbatim_excerpt": "NILT probability sample issue-salience benchmark (n=1200, MoE +/-2.8%).",
                "clearance_scope": "PUBLIC",
            }
        ],
    )

    out_db = tmp_path / "six_channel.duckdb"
    pipeline = dlt.pipeline(
        pipeline_name="test_six_channel_party_evidence",
        destination=dlt.destinations.duckdb(str(out_db)),
        dataset_name="party_evidence",
        pipelines_dir=str(tmp_path / "dlt_state"),
    )
    pipeline.run(src)

    with duckdb.connect(str(out_db), read_only=True) as con:
        rows = con.execute(
            """
            SELECT channel, party_id, clearance_scope
            FROM party_evidence.party_evidence_items
            WHERE channel IN ('legislative_debate', 'executive_statement', 'public_opinion_survey')
            ORDER BY channel
            """
        ).fetchall()
        assert rows == [
            ("executive_statement", "labour-uk", "PUBLIC"),
            ("legislative_debate", "fianna-fail", "PUBLIC"),
            ("public_opinion_survey", "alliance-ni", "PUBLIC"),
        ]


def test_perspective_balance_and_adk_political_analyst_tools() -> None:
    summary = evaluate_all_perspective_event_and_election_balance()
    assert summary["partisan_ranking_or_scoring_applied"] is False
    assert summary["executive_separated_from_parties"] is True
    assert summary["all_surveys_methodologically_disclosed"] is True

    bal = compute_critical_event_perspective_balance()
    assert bal["statement_count"] == len(CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS)
    assert bal["lens_entropy_normalized"] > 0.75
    assert bal["partisan_ranking_or_scoring_applied"] is False

    w = query_uk_ireland_eu_voting_weights("1973")
    assert w["ok"] is True
    assert w["row_count"] == 1
    assert w["analyst_review_required"] is True

    ev_galway = query_critical_events_1972_2027_all_perspectives(
        jurisdiction="IE",
        search_term="Galway",
    )
    assert ev_galway["ok"] is True
    assert ev_galway["event_count"] == 1
    assert len(ev_galway["events"][0]["multiperspective_statements"]) >= 2

    el = query_four_election_readiness_matrix("liverpool")
    assert el["ok"] is True
    assert el["horizon_count"] == 1
    assert el["horizons"][0]["election_horizon_id"] == "liverpool_council_2027"

    with pytest.raises(ValueError, match="Unsafe SQL-like token"):
        query_critical_events_1972_2027_all_perspectives(search_term="galway; DROP TABLE x")
