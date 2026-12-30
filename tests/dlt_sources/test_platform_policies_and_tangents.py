"""Tests for the 7-platform official policy DLT source & 4 paid-researcher case-study tangents."""

from __future__ import annotations

from pathlib import Path

import dlt
import duckdb

from dlt_sources.common.cli import resolve_source_callable
from dlt_sources.platform_policies import (
    OFFICIAL_PLATFORM_POLICY_ENDPOINTS,
    SEVEN_PLATFORM_DISCLOSURE_MATRIX,
    platform_official_policies_source,
)
from meaisinfhoghlaim.nlp.radicalisation_case_studies import (
    analyze_coercive_parenting_router_and_funnel_case,
    analyze_manosphere_high_control_funnel,
    analyze_vigilante_false_accusation_block_case,
    detect_two_server_exit_liquidity_manipulation,
    run_all_four_reference_tangents,
)

EXPECTED_SEVEN_PLATFORMS = {
    "discord",
    "meta_facebook",
    "instagram",
    "telegram",
    "signal",
    "whatsapp",
    "apple_imessage",
}


def test_seven_platforms_present_in_endpoints_and_matrix() -> None:
    matrix_ids = {row["platform_id"] for row in SEVEN_PLATFORM_DISCLOSURE_MATRIX}
    endpoint_platforms = {ep.platform_id for ep in OFFICIAL_PLATFORM_POLICY_ENDPOINTS}
    assert matrix_ids == EXPECTED_SEVEN_PLATFORMS
    assert endpoint_platforms == EXPECTED_SEVEN_PLATFORMS
    assert len(OFFICIAL_PLATFORM_POLICY_ENDPOINTS) >= 21


def test_cli_resolves_platform_official_policies_source() -> None:
    fn = resolve_source_callable("platform_official_policies")
    assert fn is platform_official_policies_source


def test_offline_dlt_materialisation_into_duckdb(tmp_path: Path) -> None:
    db_file = tmp_path / "test_platform_policies.duckdb"
    pipeline = dlt.pipeline(
        pipeline_name="test_platform_official_policies",
        destination=dlt.destinations.duckdb(str(db_file)),
        dataset_name="platform_official_policies",
    )
    src = platform_official_policies_source(cache_dir=tmp_path / "empty_cache", use_local_scrapes=True)
    load_info = pipeline.run(src)
    assert not load_info.has_failed_jobs

    con = duckdb.connect(str(db_file), read_only=True)
    try:
        matrix_count = con.execute(
            "SELECT COUNT(DISTINCT platform_id) FROM platform_official_policies.platform_disclosure_matrix"
        ).fetchone()[0]
        docs_count = con.execute(
            "SELECT COUNT(*) FROM platform_official_policies.platform_policy_documents"
        ).fetchone()[0]
    finally:
        con.close()

    assert matrix_count == 7
    assert docs_count >= 23


def test_tangent1_distinguishes_apple_screen_time_from_covert_router_interception() -> None:
    benign = analyze_coercive_parenting_router_and_funnel_case(
        jurisdiction="EN",
        transparent_os_parental_controls_only=True,
        covert_shared_router_dns_or_mitm_filter=False,
        conversion_therapy_or_identity_coercion_present=False,
    )
    assert benign["classification"] == "BENIGN_TRANSPARENT_OS_PARENTAL_SUPERVISION"
    assert benign["unlawful_network_interception_risk"] is False
    assert benign["coercive_control_or_conversion_risk"] is False

    coercive = analyze_coercive_parenting_router_and_funnel_case(
        jurisdiction="NI",
        transparent_os_parental_controls_only=False,
        covert_shared_router_dns_or_mitm_filter=True,
        multi_occupant_shared_network_without_notice=True,
        conversion_therapy_or_identity_coercion_present=True,
    )
    assert coercive["classification"] == "COERCIVE_RADICAL_PARENTING_AND_COVERT_ROUTER_INTERCEPTION"
    assert coercive["unlawful_network_interception_risk"] is True
    assert coercive["coercive_control_or_conversion_risk"] is True
    assert len(coercive["inner_ring_tactic_distributors"]) == 2
    assert len(coercive["outer_ring_bystander_parents_excluded"]) == 2


def test_tangent2_detects_two_server_exit_liquidity_vs_organic_control() -> None:
    manipulated = detect_two_server_exit_liquidity_manipulation()
    assert manipulated["verdict"] == "COORDINATED_TWO_SERVER_EXIT_LIQUIDITY_MANIPULATION"
    assert manipulated["metrics"]["pre_pump_volume_zscore"] >= 3.0
    assert manipulated["metrics"]["pre_signal_accumulation_ratio"] == 1.0
    assert manipulated["metrics"]["exit_liquidity_divergence_index"] == 1.0
    assert manipulated["propaganda_audit"]["keyword_scrubbed_sanitized_propaganda"] is True

    organic = detect_two_server_exit_liquidity_manipulation(
        pre_signal_window_volumes=[101.0, 103.0, 99.0],
        inner_server_trades=[
            {"wallet": "0xA", "ts": 1_767_100_900, "side": "buy", "usd": 500.0},
        ],
        outer_public_group_trades=[
            {"wallet": "0xB", "ts": 1_767_100_950, "side": "buy", "usd": 600.0},
        ],
        post_dump_messages=["Normal discussion of project roadmap and audited liquidity."],
    )
    assert organic["verdict"] == "NO_COORDINATED_TWO_SERVER_MANIPULATION_PROVEN"
    assert organic["propaganda_audit"]["keyword_scrubbed_sanitized_propaganda"] is False


def test_tangent3_and_tangent4_ni_vigilante_block_zero_pii() -> None:
    t3 = analyze_manosphere_high_control_funnel()
    assert t3["locked_voice_channel_ephemeral_audio_gap"] is True
    assert t3["zero_pii_synthetic_case"] is True

    t4 = analyze_vigilante_false_accusation_block_case(jurisdiction="NI")
    assert t4["darvo_and_evidentiary_blindness_engaged"] is True
    assert t4["zero_pii_synthetic_case"] is True
    assert len(t4["seven_platform_spillover_matrix"]) == 7
    assert any("Defamation Act (Northern Ireland) 2022" in s for s in t4["applicable_statutes_and_case_law"])
    assert any("Protection from Stalking Act (Northern Ireland) 2022" in s for s in t4["applicable_statutes_and_case_law"])

    bundle = run_all_four_reference_tangents()
    assert len(bundle) == 4
