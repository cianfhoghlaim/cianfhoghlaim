"""Tests for the Bi-Temporal Stock, Software-Update Docs & Captive-UX Knowledge Graph Pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agents.meaisinfhoghlaim.memory.platform_ux_temporal_graph_sync import (
    diff_temporal_graph_windows,
    materialize_platform_ux_temporal_duckdb,
    query_temporal_graph_as_of,
    sync_platform_ux_episodes_to_graphiti,
)
from dlt_sources.common.cli import resolve_source_callable
from dlt_sources.gdpr_app_takeout_self_audit import (
    SYNTHETIC_REFERENCE_TAKEOUTS,
    audit_local_gdpr_takeout_directory,
    gdpr_app_takeout_self_audit_source,
)
from dlt_sources.platform_ux_temporal_graph import (
    platform_ux_temporal_graph_source,
)
from meaisinfhoghlaim.nlp.dating_and_ephemeral_ux_audit import (
    analyze_temporal_stock_doc_ux_alignment,
    build_trauma_and_generational_de_entrapment_dossier,
    simulate_grindr_proximity_grid_dilution,
    simulate_snapchat_synthetic_friendship_and_ephemeral_risk,
    simulate_tinder_hinge_affinity_withholding,
)
from notebooks.cli import find_notebook


def test_cli_resolves_platform_ux_temporal_graph_source() -> None:
    fn = resolve_source_callable("platform_ux_temporal_graph")
    assert fn is platform_ux_temporal_graph_source


def test_offline_dlt_materialisation_and_merge_idempotency(tmp_path: Path) -> None:
    db_file = tmp_path / "temporal_ux_audit.duckdb"
    first = materialize_platform_ux_temporal_duckdb(db_file, use_local_scrapes=True)
    assert first["has_failed_jobs"] is False
    counts_1 = first["table_counts"]
    assert counts_1["stock_and_arpu_regimes"] >= 8
    assert counts_1["software_update_docs"] >= 7
    assert counts_1["captive_ux_changes"] >= 5
    assert counts_1["regulatory_and_defensive_countermeasures"] >= 6
    assert counts_1["temporal_graph_nodes"] >= 35
    assert counts_1["temporal_graph_edges"] >= 35

    # Second run verifies idempotent merge primary keys (zero duplicate inflation)
    second = materialize_platform_ux_temporal_duckdb(db_file, use_local_scrapes=True)
    assert second["has_failed_jobs"] is False
    assert second["table_counts"] == counts_1


def test_bitemporal_time_travel_grindr_2013_vs_2026_and_tinder_doc_supersession() -> None:
    grindr_2013 = query_temporal_graph_as_of("2013-06-01", platform_slug="grindr")
    assert grindr_2013["bounded_utility_era_active"] is True
    assert grindr_2013["captive_ux_changes_active"] == []

    grindr_2026 = query_temporal_graph_as_of("2026-06-01", platform_slug="grindr")
    assert grindr_2026["bounded_utility_era_active"] is False
    assert "ux:grindr:infinite_vertical_distance_diluted_grid" in grindr_2026["captive_ux_changes_active"]
    assert "stock:grnd:2022_2026_spac_listing_and_direct_arpu_escalation" in grindr_2026["active_stock_regimes"]
    assert "reg:no_eu:datatilsynet_grindr_gdpr_art9_fine" in grindr_2026["active_countermeasures"]

    diff = diff_temporal_graph_windows("2013-06-01", "2026-06-01", platform_slug="grindr")
    assert "era:grindr:early_bounded_utility" in diff["lost_utility_baselines"]
    assert "ux:grindr:infinite_vertical_distance_diluted_grid" in diff["newly_deployed_captive_ux_changes"]

    # Verify Tinder's 2016 Elo doc was active in 2017 and superseded after March 2019
    tinder_2017 = query_temporal_graph_as_of("2017-01-15", platform_slug="tinder")
    assert "updoc:tinder:2016_elo_desirability_acknowledgement" in tinder_2017["active_update_docs"]

    tinder_diff = diff_temporal_graph_windows("2017-01-15", "2020-06-01", platform_slug="tinder")
    assert "updoc:tinder:2016_elo_desirability_acknowledgement" in tinder_diff["superseded_or_retired_update_docs"]


def test_graphiti_json_episode_sync_with_mock_and_unavailable_fallback() -> None:
    recorded_calls: list[dict[str, Any]] = []

    class _FakeGraphitiStore:
        def add_episode(self, **kwargs: Any) -> dict[str, Any]:
            recorded_calls.append(kwargs)
            return {"ok": True, "status": "pushed", "error": None}

    pushed_res = sync_platform_ux_episodes_to_graphiti(
        push_live_graphiti=True,
        graphiti_store=_FakeGraphitiStore(),
    )
    assert pushed_res["graphiti_status"] == "pushed"
    assert pushed_res["graphiti_pushed"] == len(pushed_res["episodes"]) >= 5
    assert all(call["episode_type"] == "json" for call in recorded_calls)

    class _UnavailableGraphitiStore:
        def add_episode(self, **_kwargs: Any) -> dict[str, Any]:
            return {"ok": False, "status": "unavailable", "error": "graphiti_runtime_unavailable"}

    fallback_res = sync_platform_ux_episodes_to_graphiti(
        push_live_graphiti=True,
        graphiti_store=_UnavailableGraphitiStore(),
    )
    assert fallback_res["graphiti_status"] == "falkordb_unavailable_degraded_cleanly"


def test_stock_doc_ux_alignment_simulators_and_trauma_de_entrapment_dossiers() -> None:
    findings = analyze_temporal_stock_doc_ux_alignment()
    assert len(findings) >= 5
    by_slug = {f["platform_slug"]: f for f in findings}
    assert by_slug["grindr"]["doc_euphemism_divergence_score"] >= 0.90
    assert by_slug["tinder"]["captive_extraction_index"] >= 0.75
    assert len(by_slug["tinder"]["superseded_prior_docs"]) == 1
    assert by_slug["snapchat"]["zero_pii_public_audit"] is True

    grindr_sim = simulate_grindr_proximity_grid_dilution()
    assert grindr_sim["verdict"] == "SEVERE_PROXIMITY_DILUTION_AND_CAPTIVE_GRID_PAYWALL"
    assert grindr_sim["current_local_signal_ratio"] < 0.50

    mtch_sim = simulate_tinder_hinge_affinity_withholding()
    assert mtch_sim["verdict"] == "CAPTIVE_AFFINITY_QUARANTINE_AND_VARIABLE_RATIO_PAYWALL"
    assert mtch_sim["top_affinity_paywall_quarantine_ratio"] >= 0.85

    snap_sim = simulate_snapchat_synthetic_friendship_and_ephemeral_risk()
    assert snap_sim["verdict"] == "HIGH_SYNTHETIC_FRIENDSHIP_DILUTION_AND_EPHEMERAL_EVIDENCE_VOID"
    assert snap_sim["ephemeral_sexual_abuse_evidentiary_void"] is True

    for jur in ("IE", "NI", "UK", "EU"):
        dossier = build_trauma_and_generational_de_entrapment_dossier(
            platform_slug="snapchat",
            cohort="gen_z",
            jurisdiction=jur,
            cptsd_dso_considerations=True,
        )
        assert dossier["zero_pii_public_audit"] is True
        assert len(dossier["cptsd_6b41_trauma_informed_reframing"]) == 3
        assert len(dossier["technical_and_legal_de_entrapment_actions"]) >= 3


def test_marimo_notebook_47_registered_and_importable() -> None:
    nb_path = find_notebook("47_platform_ux_stock_temporal_graph")
    assert nb_path is not None and nb_path.exists()
    import notebooks  # noqa: F401
    import importlib

    mod = importlib.import_module("notebooks.47_platform_ux_stock_temporal_graph")
    assert hasattr(mod, "app")


def test_instagram_meta_att_drawdown_bridge_and_gdpr_takeout_self_audit(tmp_path: Path) -> None:
    import json

    assert resolve_source_callable("gdpr_app_takeout_self_audit") is gdpr_app_takeout_self_audit_source

    ig_2014 = query_temporal_graph_as_of("2014-06-01", platform_slug="instagram")
    assert ig_2014["bounded_utility_era_active"] is True
    assert ig_2014["captive_ux_changes_active"] == []

    ig_2026 = query_temporal_graph_as_of("2026-06-01", platform_slug="instagram")
    assert "ux:instagram:suggested_reels_ad_saturation_and_friend_dilution" in ig_2026["captive_ux_changes_active"]
    assert "stock:meta:2022_att_drawdown_and_reels_ad_load_escalation" in ig_2026["active_stock_regimes"]
    assert "def:oss:browser_isolation_streak_disarm_and_gdpr_self_audit" in ig_2026["active_countermeasures"]

    # Synthetic default zero-PII self-audit
    synth_rows = audit_local_gdpr_takeout_directory()
    assert len(synth_rows) == 3
    assert {r["platform_slug"] for r in synth_rows} == {"tinder", "grindr", "snapchat"}
    assert all(r["pii_redacted_local_only"] is True for r in synth_rows)

    # Local export directory parsing with zero PII retained
    (tmp_path / "json").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data.json").write_text(json.dumps(SYNTHETIC_REFERENCE_TAKEOUTS["tinder"]), encoding="utf-8")
    (tmp_path / "grindr_gdpr_export.json").write_text(json.dumps(SYNTHETIC_REFERENCE_TAKEOUTS["grindr"]), encoding="utf-8")
    (tmp_path / "json" / "friends.json").write_text(json.dumps(SYNTHETIC_REFERENCE_TAKEOUTS["snapchat"]), encoding="utf-8")

    parsed_rows = audit_local_gdpr_takeout_directory(tmp_path)
    assert len(parsed_rows) == 3
    by_plat = {r["platform_slug"]: r for r in parsed_rows}
    assert by_plat["tinder"]["active_stock_regime_id"] == "stock:mtch:2022_2026_drawdown_and_payer_churn_squeeze"
    assert by_plat["grindr"]["active_stock_regime_id"] == "stock:grnd:2022_2026_spac_listing_and_direct_arpu_escalation"
    assert by_plat["snapchat"]["active_stock_regime_id"] == "stock:snap:2021_2026_att_ad_shock_and_snapchat_plus_monetisation"

