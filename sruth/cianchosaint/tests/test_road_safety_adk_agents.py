"""Tests for Google ADK 2.16 Dual-Clearance Agents, Zero-Egress Enforcement, HITL Guard & DLT/Lance Persistence."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from sruth.cianchosaint.agents.cianchosaint.ga_root_agent import ga_root_agent
from sruth.cianchosaint.agents.cianchosaint.met_root_agent import met_root_agent
from sruth.cianchosaint.agents.cianchosaint.psni_root_agent import psni_root_agent
from sruth.cianchosaint.agents.cianchosaint.road_policing_specialist import (
    build_internal_force_road_intel_agent,
    build_road_photo_evidence_workflow,
    hmgcc_offline_vehicle_research_agent,
)
from sruth.cianchosaint.agents.cianchosaint.security import (
    ClearanceScope,
    ClearanceViolationError,
    clearance_context,
    hitl_approved,
)
from sruth.cianchosaint.agents.cianchosaint.tools.road_traffic_report_tools import (
    draft_public_road_traffic_report,
    ingest_force_watchlist_observation,
)
from sruth.cianchosaint.cocoindex_flows.cianchosaint.road_safety_index import (
    materialize_road_observations_lance_index,
    search_road_observations_hybrid,
)
from sruth.cianchosaint.dlt_sources.road_safety.pipeline import (
    RoadHydrationArtifacts,
    export_gaffer_stroom_and_hmgcc_bundles,
    persist_road_artifacts_via_dlt,
    run_road_safety_extraction,
)


def _sample_artifacts() -> RoadHydrationArtifacts:
    obs_row = {
        "observation_id": "obs_psni_daytime_fog_01",
        "media_id": "a" * 64,
        "burst_id": "burst-20261126-0001",
        "session_id": "sess-20261126-0001",
        "primary_filename": "IMG_0001.HEIC",
        "primary_uri": "file:///Users/cianmacandeisigh/Documents/iphone/IMG_0001.HEIC",
        "companion_mov_uri": "file:///Users/cianmacandeisigh/Documents/iphone/IMG_0001.MOV",
        "capture_timestamp_utc": "2026-11-26T12:14:35+00:00",
        "latitude": 54.5973,
        "longitude": -5.8901,
        "locality_hint": "Greater Belfast, Northern Ireland",
        "jurisdiction_code": "UK-NIR",
        "target_police_force": "PSNI",
        "near_ni_roi_border": False,
        "solar_elevation_deg": 14.8,
        "lighting_phase": "DAYLIGHT",
        "vehicle_class": "HATCHBACK_SALOON",
        "vehicle_make": "Volkswagen",
        "vehicle_model": "Golf",
        "colour_primary": "white",
        "orientation": "RECEDING_DRIVING_AWAY",
        "plate_text_raw": "AAZ 4821",
        "plate_text_normalized": "AAZ4821",
        "plate_format": "UK_NI",
        "plate_confidence": 0.94,
        "obfuscation_types_json": json.dumps(["NONE"]),
        "vehicle_bbox_json": json.dumps({"x_min": 0.3, "y_min": 0.4, "x_max": 0.7, "y_max": 0.8}),
        "plate_bbox_json": json.dumps({"x_min": 0.45, "y_min": 0.62, "x_max": 0.55, "y_max": 0.65}),
        "front_fog_lights_illuminated": True,
        "rear_fog_light_illuminated": True,
        "brake_lights_illuminated": True,
        "dazzling_high_beam_or_lightbar": False,
        "lighting_anomalies_json": json.dumps(
            ["DAYTIME_FRONT_FOG_LIGHTS", "DAYTIME_OR_CLEAR_REAR_FOG_LIGHT", "CONSTANT_BRAKE_LIGHTS_IN_MOTION"]
        ),
        "emissive_lamp_metrics_json": json.dumps({"lower_bumper_emissive_ratio": 0.06}),
        "mov_keyframes_inspected": 3,
        "statutory_contravention_suspected": True,
        "fog_light_statute_citation": "Highway Code NI Rule 226 & RVLR (NI) 2000",
        "plate_statute_citation": "VERA 1994 & BS AU 145e",
        "clearance_scope": "internal",
        "osint_ceiling_enforced": True,
        "analyst_review_required": True,
    }
    manifest_row = {
        "media_id": "a" * 64,
        "stem_key": "IMG_0001",
        "primary_filename": "IMG_0001.HEIC",
        "primary_uri": obs_row["primary_uri"],
        "primary_ext": ".heic",
        "file_size_bytes": 3289136,
        "companion_mov_uri": obs_row["companion_mov_uri"],
        "companion_aae_uri": None,
        "triage_kind": "CAMERA_LIVE_PHOTO_PAIR",
        "is_screenshot": False,
        "is_optical_camera_capture": True,
        "has_gps": True,
        "capture_timestamp_utc": obs_row["capture_timestamp_utc"],
        "capture_epoch_s": 1795695275.0,
        "subsec_precision_available": False,
        "latitude": 54.5973,
        "longitude": -5.8901,
        "altitude_m": 21.8,
        "gps_speed_mps": 1.2,
        "gps_img_direction_deg": 3.0,
        "camera_make": "Apple",
        "camera_model": "iPhone 16e",
        "focal_length_mm": 4.2,
        "focal_length_35mm": 26.0,
        "exposure_time_s": 0.0035,
        "f_number": 1.64,
        "iso": 20,
        "width": 4284,
        "height": 5712,
        "source_adapter": "macos_image_capture_local",
        "session_id": "sess-20261126-0001",
        "burst_id": "burst-20261126-0001",
        "burst_frame_index": 0,
        "burst_frame_count": 2,
        "solar_elevation_deg": 14.8,
        "solar_azimuth_deg": 182.1,
        "lighting_phase": "DAYLIGHT",
        "is_broad_daylight": True,
        "jurisdiction_code": "UK-NIR",
        "target_police_force": "PSNI",
        "force_display_name": "Police Service of Northern Ireland (PSNI)",
        "public_reporting_portal_url": "https://www.psni.police.uk/contact-us/",
        "fog_light_statute_citation": "Highway Code NI Rule 226",
        "plate_statute_citation": "VERA 1994",
        "near_ni_roi_border": False,
        "locality_hint": "Greater Belfast, Northern Ireland",
        "clearance_scope": "internal",
        "ingested_at_utc": "2026-12-11T20:40:00+00:00",
        "road_scene_status": "ROAD_VEHICLE_OBSERVED",
    }
    kin_row = {
        "sequence_pair_id": "burst-20261126-0001:aaaa:bbbb",
        "burst_id": "burst-20261126-0001",
        "frame_start_media_id": "a" * 64,
        "frame_end_media_id": "b" * 64,
        "frame_count_used": 3,
        "reference_kind": "LICENSE_PLATE_0.52M",
        "reference_width_m": 0.52,
        "focal_length_px": 4125.33,
        "dt_seconds": 2.0,
        "dt_uncertainty_s": 0.05,
        "range_start_m": 11.2,
        "range_end_m": 32.4,
        "displacement_m": 21.2,
        "observer_speed_along_los_mps": 1.2,
        "velocity_est_mps": 11.8,
        "velocity_est_kmh": 42.5,
        "velocity_est_mph": 26.4,
        "velocity_min_kmh": 39.8,
        "velocity_max_kmh": 45.2,
        "motion_direction": "RECEDING_DRIVING_AWAY",
        "confidence_tier": "HIGH",
        "constant_brake_lights_across_frames": True,
        "flashing_lamps_across_frames": True,
    }
    plate_row = {
        "plate_key": "AAZ4821",
        "plate_format": "UK_NI",
        "sighting_count": 2,
        "contravention_sighting_count": 2,
        "first_seen_utc": "2026-11-26T12:14:35+00:00",
        "last_seen_utc": "2026-11-26T12:14:37+00:00",
        "jurisdictions_json": json.dumps(["PSNI"]),
        "localities_json": json.dumps(["Greater Belfast, Northern Ireland"]),
        "distinct_lighting_anomalies_json": obs_row["lighting_anomalies_json"],
        "cross_border_ni_roi_flag": False,
        "intel_5x5x5_default_grade": "B2-C",
        "analyst_review_required": True,
    }
    hmgcc_row = {
        "sample_id": "hmgcc-obs_psni_daytime_fog_01",
        "observation_id": "obs_psni_daytime_fog_01",
        "media_id": "a" * 64,
        "image_uri": obs_row["primary_uri"],
        "companion_mov_uri": obs_row["companion_mov_uri"],
        "camera_model": "iPhone 16e",
        "focal_length_mm": 4.2,
        "focal_length_35mm": 26.0,
        "image_width_px": 4284,
        "image_height_px": 5712,
        "vehicle_class": "HATCHBACK_SALOON",
        "vehicle_make": "Volkswagen",
        "vehicle_model": "Golf",
        "vehicle_bbox_json": obs_row["vehicle_bbox_json"],
        "plate_bbox_json": obs_row["plate_bbox_json"],
        "part_annotations_json": json.dumps([{"part_category": "lamp_assembly", "anomaly_flag": True}]),
        "solar_lighting_phase": "DAYLIGHT",
        "offline_trl6_ready": True,
    }
    return RoadHydrationArtifacts(
        manifest_rows=[manifest_row],
        observation_rows=[obs_row],
        kinematics_rows=[kin_row],
        repeat_plate_rows=[plate_row],
        hmgcc_dataset_rows=[hmgcc_row],
    )


def test_adk_216_agents_and_sequential_workflow_wiring() -> None:
    """Verify PSNI, Garda, Met root agents include road specialists + ADK 2.16 SequentialAgent builds cleanly."""
    psni_sub_names = {a.name for a in psni_root_agent.sub_agents}
    ga_sub_names = {a.name for a in ga_root_agent.sub_agents}
    met_sub_names = {a.name for a in met_root_agent.sub_agents}

    assert "psni_roads_policing_agent" in psni_sub_names
    assert "ga_roads_policing_agent" in ga_sub_names
    assert "met_roads_policing_agent" in met_sub_names

    internal_psni = build_internal_force_road_intel_agent("PSNI")
    assert internal_psni.name == "psni_internal_road_intel_agent"
    assert hmgcc_offline_vehicle_research_agent.name == "hmgcc_offline_vehicle_research_agent"

    wf = build_road_photo_evidence_workflow(ClearanceScope.INTERNAL)
    assert len(wf.sub_agents) == 3


def test_internal_clearance_blocks_cloud_egress(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """`ClearanceScope.INTERNAL` MUST raise `ClearanceViolationError` if `UNSLOTH_BASE_URL` points to cloud."""
    monkeypatch.setenv("UNSLOTH_BASE_URL", "https://api.openai.com/v1")
    with pytest.raises(ClearanceViolationError):
        run_road_safety_extraction(
            source_dir=tmp_path,
            clearance_scope=ClearanceScope.INTERNAL,
            limit=5,
            enable_apple_vision_ocr=False,
        )


@pytest.mark.asyncio
async def test_hitl_checkpoint_and_dual_citizen_vs_police_dossier_generation(tmp_path: Path) -> None:
    """Verify dlt DuckDB + Lance hybrid search + HITL block when unconfirmed + PSNI draft & 5x5x5 force dossier when approved."""
    artifacts = _sample_artifacts()
    db_path = persist_road_artifacts_via_dlt(artifacts, vault_dir=tmp_path)
    assert db_path.exists()

    lance_res = materialize_road_observations_lance_index(
        artifacts.observation_rows,
        lance_dir=tmp_path / "lancedb",
    )
    assert lance_res["indexed_rows"] == 1

    hits = search_road_observations_hybrid(
        "AAZ4821 daytime fog lights",
        lance_dir=tmp_path / "lancedb",
        police_force="PSNI",
    )
    assert len(hits) == 1
    assert hits[0]["plate_text_normalized"] == "AAZ4821"

    exports = export_gaffer_stroom_and_hmgcc_bundles(artifacts, vault_dir=tmp_path)
    assert Path(exports["gaffer_graph"]).exists()
    assert Path(exports["stroom_events"]).exists()
    assert Path(exports["hmgcc_dataset_manifest"]).exists()
    assert Path(exports["geoparquet"]).exists()

    # 1. Unconfirmed call MUST halt at ADK 2.16 HITL checkpoint (never writing dossier without human approval)
    unconfirmed = await draft_public_road_traffic_report(
        observation_id="obs_psni_daytime_fog_01",
        vault_dir_override=str(tmp_path),
    )
    assert unconfirmed["status"] == "hitl_confirmation_required"
    assert unconfirmed["confirmed"] is False

    # 2. Approved citizen report generates non-auto-submitting PSNI packet with solar + kinematic + SHA-256 proof
    with hitl_approved():
        dossier = await draft_public_road_traffic_report(
            observation_id="obs_psni_daytime_fog_01",
            additional_witness_notes="Front and rear fog lights blaring in clear midday sun while brake lights stayed continuously lit.",
            vault_dir_override=str(tmp_path),
        )
        assert dossier["auto_submitted"] is False
        assert dossier["target_police_force"] == "PSNI"
        assert Path(dossier["saved_markdown_path"]).exists()
        assert "42.5 km/h" in Path(dossier["saved_markdown_path"]).read_text(encoding="utf-8")

        # 3. Calling internal force 5x5x5 tool under PUBLIC clearance MUST fail closed with ClearanceViolationError
        with clearance_context(ClearanceScope.PUBLIC):
            with pytest.raises(ClearanceViolationError):
                await ingest_force_watchlist_observation(
                    observation_id="obs_psni_daytime_fog_01",
                    clearance_scope="public",
                    vault_dir_override=str(tmp_path),
                )

        # 4. Calling internal force 5x5x5 tool under INTERNAL clearance writes 5x5x5 intelligence packet
        intel = await ingest_force_watchlist_observation(
            observation_id="obs_psni_daytime_fog_01",
            source_evaluation_5x5x5="B",
            intel_evaluation_5x5x5="2",
            handling_code_5x5x5="C",
            clearance_scope="internal",
            vault_dir_override=str(tmp_path),
        )
        assert intel["grading_5x5x5"] == "B2-C"
        assert intel["zero_cloud_egress_enforced"] is True
        assert Path(intel["saved_intel_path"]).exists()
