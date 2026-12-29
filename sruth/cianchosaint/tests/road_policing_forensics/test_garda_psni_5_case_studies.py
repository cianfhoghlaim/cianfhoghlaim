"""End-to-end tests for all 5 Garda (ROI) & PSNI (NI) geospatial & cryptographic case studies."""

from __future__ import annotations

import secrets

import pytest

from sruth.cianchosaint.dlt_sources.road_safety.all_island_traffic_cams_and_checkpoints import (
    all_island_traffic_cams_and_checkpoints_source,
    official_traffic_and_safety_cameras_resource,
    public_checkpoint_alert_h3_telemetry_resource,
)
from sruth.cianchosaint.dlt_sources.road_safety.risk_scoring import PrivacyBoundaryError
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
    analyze_public_traffic_cam_sharing_channel,
    compute_cross_border_h3_trajectory_psi,
    evaluate_checkpoint_location_safety_and_decay,
    predict_cross_border_corridor_prevention_plan,
    verify_seized_driver_phone_software_and_activity,
)


def test_all_island_official_cameras_and_h3_alerts_dlt_source() -> None:
    src = all_island_traffic_cams_and_checkpoints_source(use_local_scrapes=True)
    assert len(src.selected_resources) == 3
    cams = list(official_traffic_and_safety_cameras_resource(use_local_scrapes=True))
    assert len(cams) == 6
    operators = {c["dataset_key"] for c in cams}
    assert {"tii_open_data", "garda_gosafe_safety_cameras", "trafficwatch_ni", "nirsp_safety_cameras_ni"} <= operators


def test_case_study_1_warrant_gate_and_offline_phone_distraction_filter() -> None:
    # Unwarranted roadside inspection MUST fail closed
    with pytest.raises(PermissionError, match="Statutory warrant/seizure gate failed"):
        verify_seized_driver_phone_software_and_activity(
            case_ref="PSNI-NO-WARRANT",
            jurisdiction="NI",
            warrant_or_seizure_ref="",
            statutory_authority_verified=False,
            offence_threshold="FATAL_OR_SERIOUS_INJURY_RTC",
            incident_timestamp_utc="2026-12-20T21:30:00Z",
            installed_packages=[],
            system_events=[],
        )

    # Minor summary-only infraction MUST fail closed even with a reference string
    with pytest.raises(PermissionError, match="does not authorise forensic mobile extraction"):
        verify_seized_driver_phone_software_and_activity(
            case_ref="GA-MINOR",
            jurisdiction="IE",
            warrant_or_seizure_ref="REF-001",
            statutory_authority_verified=True,
            offence_threshold="MINOR_PARKING",
            incident_timestamp_utc="2026-12-20T21:30:00Z",
            installed_packages=[],
            system_events=[],
        )

    # Valid serious-RTC warrant filters out-of-window events, verifies Waze, flags laser jammer
    res = verify_seized_driver_phone_software_and_activity(
        case_ref="GA-RTC-2026-411",
        jurisdiction="IE",
        warrant_or_seizure_ref="DC-LETTERKENNY-2026-1092",
        statutory_authority_verified=True,
        offence_threshold="FATAL_OR_SERIOUS_INJURY_RTC",
        incident_timestamp_utc="2026-12-20T21:30:00Z",
        installed_packages=[
            {"bundle_id": "com.waze.iphone", "code_signature_valid": True},
            {"bundle_id": "com.clone.laser_jammer_pro", "code_signature_valid": False},
        ],
        system_events=[
            {"timestamp_utc": "2026-12-20T18:00:00Z", "bundle_id": "com.apple.Health", "event_kind": "background_sync"},
            {"timestamp_utc": "2026-12-20T21:25:00Z", "bundle_id": "com.waze.iphone", "event_kind": "carplay_projected_nav"},
            {"timestamp_utc": "2026-12-20T21:29:42Z", "bundle_id": "org.chat.app", "event_kind": "message_compose_send"},
        ],
    )
    assert res["allow_cloud_egress"] is False
    assert res["verified_standard_navigation_apps"] == ["com.waze.iphone"]
    assert len(res["flagged_unlawful_or_unsigned_software"]) == 1
    assert res["redacted_out_of_window_events"] == 1
    assert res["in_window_event_count"] == 2
    assert res["distraction_assessment"] == "ACTIVE_HANDHELD_USE_IN_COLLISION_WINDOW"
    assert res["semantic_proof"]["valid"] is True


def test_case_study_2_cross_border_h3_trajectory_psi() -> None:
    with pytest.raises(PermissionError):
        compute_cross_border_h3_trajectory_psi(
            cooperation_instrument_ref="  ",
            session_shared_key=secrets.token_bytes(32),
            garda_points=[],
            psni_points=[],
        )

    psi = compute_cross_border_h3_trajectory_psi(
        cooperation_instrument_ref="TCA-P3-IE-NI-2026-088",
        session_shared_key=secrets.token_bytes(32),
        garda_points=[
            {"lat": 54.0050, "lon": -6.4020, "timestamp_utc": "2026-12-21T22:10:00Z"},
            {"lat": 54.1422, "lon": -6.3455, "timestamp_utc": "2026-12-21T22:34:00Z"},
        ],
        psni_points=[
            {"lat": 54.1422, "lon": -6.3455, "timestamp_utc": "2026-12-21T22:41:00Z"},
            {"lat": 54.5973, "lon": -5.9301, "timestamp_utc": "2026-12-21T23:25:00Z"},
        ],
    )
    assert psi["matched_intersection_count"] == 1
    assert psi["unmatched_points_disclosed"] == 0
    assert psi["psi_token_entropy_verified"] is True


def test_case_study_3_checkpoint_sightline_physics_and_decay() -> None:
    safe_chk = evaluate_checkpoint_location_safety_and_decay(
        lat=55.0418,
        lon=-7.3865,
        jurisdiction="IE",
        timestamp_utc="2026-12-22T22:15:00Z",
        approach_speed_kmh=100.0,
        available_sightline_m=420.0,
        grade_pct=-2.0,
        unmonitored_secondary_bypass_count=4,
    )
    assert safe_chk["officer_sightline_safe"] is True
    assert safe_chk["deterrence_half_life_min"] > 0

    unsafe_crest = evaluate_checkpoint_location_safety_and_decay(
        lat=55.0418,
        lon=-7.3865,
        jurisdiction="IE",
        timestamp_utc="2026-12-22T22:15:00Z",
        approach_speed_kmh=100.0,
        available_sightline_m=80.0,
        grade_pct=-5.0,
    )
    assert unsafe_crest["officer_sightline_safe"] is False
    assert unsafe_crest["tactical_recommendation"] == "UNSAFE_SIGHTLINE_OR_GLARE_RELOCATE_IMMEDIATELY"


def test_case_study_4_zero_pii_public_camera_group_analysis() -> None:
    # Any PII / plate / username key MUST trigger PrivacyBoundaryError
    with pytest.raises(PrivacyBoundaryError):
        analyze_public_traffic_cam_sharing_channel(
            h3_alert_records=[{"entity_scope": "H3_HEXAGON", "alert_posts_15m": 5, "username": "@bad_input"}]
        )

    rows = list(public_checkpoint_alert_h3_telemetry_resource(use_local_scrapes=True))
    res = analyze_public_traffic_cam_sharing_channel(
        h3_alert_records=rows,
        serious_indictable_offence_nexus=True,
        stage1_structural_members=[
            {"uid": "1001", "role": "admin", "cross_group_count": 3},
            {"uid": "1002", "role": "member", "cross_group_count": 0},
        ],
        stage1_structural_edges=[{"source_uid": "1001", "target_uid": "1002"}],
    )
    assert res["entity_scope"] == "H3_HEXAGON"
    assert res["stage2_topology_rings"]["inner_ring_count"] == 1
    assert res["stage2_topology_rings"]["outer_ring_excluded_count"] == 1


def test_case_study_5_predictive_corridor_and_cross_border_trauma_routing() -> None:
    plan = predict_cross_border_corridor_prevention_plan(
        lat=55.0100,
        lon=-7.3600,
        jurisdiction="IE",
        timestamp_utc="2026-12-23T18:30:00Z",
        upstream_speed_kmh=100.0,
        downstream_speed_kmh=60.0,
    )
    assert plan["zero_pii_enforced"] is True
    assert plan["fastest_trauma_hospital"]["hospital_id"] == "ni_altnagelvin_derry"
    assert plan["fastest_trauma_hospital"]["cross_border_transfer"] is True
