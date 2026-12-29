"""Checkpoint deterrence decay, SI sightline safety, zero-PII traffic-cam group analytics
& predictive cross-border golden-hour trauma routing for An Garda Síochána & PSNI.

Enforces `assert_h3_only_no_pii()` on all checkpoint-planning and public broadcast records.

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from cianfhoghlaim.web3_credentials import (
    bootstrap_confidence_interval,
    logistic_risk_probability,
    pchip_monotone_interp,
)

try:
    from ...dlt_sources.road_safety.all_island_traffic_cams_and_checkpoints import (
        CROSS_BORDER_TRAUMA_HOSPITALS,
        OFFICIAL_CAMERA_AND_ZONE_SEEDS,
    )
    from ...dlt_sources.road_safety.crs_and_h3 import latlon_to_h3_cell
    from ...dlt_sources.road_safety.risk_scoring import (
        ENTITY_SCOPE_H3,
        RoadHarmFactorInputs,
        assert_h3_only_no_pii,
        compute_expected_road_harm_score,
        estimate_hospital_travel_minutes_fallback,
    )
    from ...dlt_sources.road_safety.road_physics import (
        SURFACE_FRICTION_MU,
        compute_stopping_distance,
    )
    from ...dlt_sources.road_safety.solar_and_jurisdiction import (
        compute_solar_lighting_context,
        haversine_m,
    )
    from ..investigator_workbench.platform_production_and_spo import (
        stratify_group_topology_rings,
    )
    from ..multimodal_forensics.synthetic_media_verifier import (
        verify_image_authenticity,
    )
except ImportError:  # pragma: no cover
    from sruth.cianchosaint.dlt_sources.road_safety.all_island_traffic_cams_and_checkpoints import (
        CROSS_BORDER_TRAUMA_HOSPITALS,
        OFFICIAL_CAMERA_AND_ZONE_SEEDS,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.crs_and_h3 import latlon_to_h3_cell
    from sruth.cianchosaint.dlt_sources.road_safety.risk_scoring import (
        ENTITY_SCOPE_H3,
        RoadHarmFactorInputs,
        assert_h3_only_no_pii,
        compute_expected_road_harm_score,
        estimate_hospital_travel_minutes_fallback,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.road_physics import (
        SURFACE_FRICTION_MU,
        compute_stopping_distance,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.solar_and_jurisdiction import (
        compute_solar_lighting_context,
        haversine_m,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench.platform_production_and_spo import (
        stratify_group_topology_rings,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.multimodal_forensics.synthetic_media_verifier import (
        verify_image_authenticity,
    )


def evaluate_checkpoint_location_safety_and_decay(
    *,
    lat: float,
    lon: float,
    jurisdiction: str,
    timestamp_utc: str,
    approach_speed_kmh: float,
    available_sightline_m: float,
    grade_pct: float = 0.0,
    surface_condition: str = "wet_rainfall",
    observed_leak_latencies_min: Sequence[float] = (6.5, 8.0, 5.5, 9.0, 7.0),
    unmonitored_secondary_bypass_count: int = 2,
    sightline_safety_factor: float = 1.5,
) -> dict[str, Any]:
    """Check SI wet-HGV sightline officer safety, solar glare, deterrence decay & bypass risk."""
    if available_sightline_m <= 0 or approach_speed_kmh <= 0:
        raise ValueError("available_sightline_m and approach_speed_kmh must be > 0")

    mu = SURFACE_FRICTION_MU.get(surface_condition, SURFACE_FRICTION_MU["wet_rainfall"])
    hgv_stop = compute_stopping_distance(
        approach_speed_kmh,
        grade_pct=grade_pct,
        mu_surface=mu,
        is_hgv=True,
    )
    car_stop = compute_stopping_distance(
        approach_speed_kmh,
        grade_pct=grade_pct,
        mu_surface=mu,
        is_hgv=False,
    )
    required_sightline_m = round(hgv_stop.total_stopping_m * sightline_safety_factor, 2)
    solar = compute_solar_lighting_context(lat, lon, timestamp_utc)
    low_sun_glare_hazard = bool(
        solar.solar_elevation_deg is not None and 0.5 <= solar.solar_elevation_deg <= 12.0
    )
    officer_sightline_safe = (available_sightline_m >= required_sightline_m) and (not low_sun_glare_hazard)

    # Deterrence decay D(t) = exp(-lambda * t) where half-life approximates median leak latency * 1.4
    leak_ci = bootstrap_confidence_interval(observed_leak_latencies_min, n_boot=400, ci=0.95, seed=42)
    mean_leak_min = max(1.0, leak_ci["point_estimate"])
    half_life_min = round(mean_leak_min * 1.4, 2)
    decay_rate_lambda = math.log(2.0) / half_life_min
    deterrence_at_15m = round(math.exp(-decay_rate_lambda * 15.0), 4)
    deterrence_at_30m = round(math.exp(-decay_rate_lambda * 30.0), 4)

    # Check proximity to published Garda GoSafe / NIRSP / TII / TrafficWatch NI official sites
    nearby_official_sites: list[str] = []
    for site in OFFICIAL_CAMERA_AND_ZONE_SEEDS:
        dist_m = haversine_m(lat, lon, float(site["lat"]), float(site["lon"]))
        if dist_m <= 5_000.0:
            nearby_official_sites.append(f"{site['site_id']} ({round(dist_m)}m)")

    bypass_diversion_risk = round(
        logistic_risk_probability(
            features=[
                float(unmonitored_secondary_bypass_count),
                max(0.0, 1.0 - deterrence_at_15m),
                1.0 if approach_speed_kmh >= 80.0 else 0.0,
            ],
            weights=[0.55, 1.9, 0.6],
            intercept=-1.8,
        ),
        4,
    )

    h3_cell, backend = latlon_to_h3_cell(lat, lon, resolution=9)
    recommended_dwell_min = max(15, min(45, int(round(half_life_min * 1.6))))

    result = {
        "entity_scope": ENTITY_SCOPE_H3,
        "h3_res9": h3_cell,
        "spatial_backend": backend,
        "jurisdiction": jurisdiction.strip().upper(),
        "officer_sightline_safe": officer_sightline_safe,
        "available_sightline_m": available_sightline_m,
        "required_wet_hgv_sightline_m": required_sightline_m,
        "hgv_wet_stopping_m": hgv_stop.total_stopping_m,
        "car_wet_stopping_m": car_stop.total_stopping_m,
        "low_sun_glare_hazard": low_sun_glare_hazard,
        "solar_elevation_deg": solar.solar_elevation_deg,
        "lighting_phase": solar.lighting_phase,
        "leak_latency_bootstrap_ci_min": leak_ci,
        "deterrence_half_life_min": half_life_min,
        "deterrence_remaining_15m": deterrence_at_15m,
        "deterrence_remaining_30m": deterrence_at_30m,
        "secondary_boreen_bypass_risk": bypass_diversion_risk,
        "nearby_official_camera_or_gosafe_sites": nearby_official_sites,
        "recommended_rolling_checkpoint_dwell_min": recommended_dwell_min,
        "tactical_recommendation": (
            "UNSAFE_SIGHTLINE_OR_GLARE_RELOCATE_IMMEDIATELY"
            if not officer_sightline_safe
            else (
                "DEPLOY_SHORT_ROLLING_MICRO_CHECKPOINT_WITH_SECONDARY_BOREEN_SATELLITE_UNIT"
                if bypass_diversion_risk >= 0.55
                else "STATIC_OR_STANDARD_CHECKPOINT_ACCEPTABLE"
            )
        ),
        "human_review_required": True,
    }
    assert_h3_only_no_pii(result)
    return result


def analyze_public_traffic_cam_sharing_channel(
    *,
    h3_alert_records: Sequence[Mapping[str, Any]],
    shared_camera_snapshot_bytes: bytes | None = None,
    serious_indictable_offence_nexus: bool = False,
    stage1_structural_members: list[dict[str, Any]] | None = None,
    stage1_structural_edges: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """NPCC Level-1 / Garda overt zero-PII analysis of public traffic-cam/checkpoint channels.

    Fails closed via `assert_h3_only_no_pii()` if any record carries VRMs, usernames, or PII.
    Escalates to Two-Stage Group-Topology stratification ONLY when `serious_indictable_offence_nexus=True`.
    """
    if not h3_alert_records:
        raise ValueError("h3_alert_records must be non-empty")

    total_alerts = 0
    corridors: set[str] = set()
    leak_times: list[float] = []

    for rec in h3_alert_records:
        assert_h3_only_no_pii(rec)
        total_alerts += int(rec.get("alert_posts_15m", 0))
        if rec.get("corridor"):
            corridors.add(str(rec["corridor"]))
        if rec.get("median_first_leak_minutes") is not None:
            leak_times.append(float(rec["median_first_leak_minutes"]))

    mean_leak = sum(leak_times) / len(leak_times) if leak_times else 15.0
    evasion_intensity_prob = round(
        logistic_risk_probability(
            features=[total_alerts / 10.0, max(0.0, (15.0 - mean_leak) / 5.0)],
            weights=[0.85, 1.1],
            intercept=-1.6,
        ),
        4,
    )

    snapshot_triage = (
        verify_image_authenticity(shared_camera_snapshot_bytes)
        if shared_camera_snapshot_bytes is not None
        else None
    )

    topology_result = None
    if serious_indictable_offence_nexus and stage1_structural_members and stage1_structural_edges:
        topology_result = stratify_group_topology_rings(
            stage1_structural_members,
            stage1_structural_edges,
        )

    return {
        "entity_scope": ENTITY_SCOPE_H3,
        "osint_level": "NPCC_LEVEL_1_OVERT_PUBLIC_ZERO_PII",
        "window_count": len(h3_alert_records),
        "total_alert_posts": total_alerts,
        "corridors_observed": sorted(corridors),
        "evasion_amplification_score": evasion_intensity_prob,
        "shared_snapshot_authenticity_triage": snapshot_triage,
        "stage2_judicial_topology_eligible": serious_indictable_offence_nexus,
        "stage2_topology_rings": topology_result,
        "statutory_note": (
            "Closed messaging groups and subscriber identities cannot be queried without a "
            "Stage-2 judicial/OCDA order tied to an indictable offence."
        ),
        "human_review_required": True,
    }


def predict_cross_border_corridor_prevention_plan(
    *,
    lat: float,
    lon: float,
    jurisdiction: str,
    timestamp_utc: str,
    upstream_speed_kmh: float,
    downstream_speed_kmh: float,
    exposure_hgv_ke_norm: float = 0.65,
    disruption_norm: float = 0.45,
    temporal_cohort_norm: float = 0.70,
) -> dict[str, Any]:
    """Predict 15-min H3 road-harm score with PCHIP speed-transition hazard & cross-border trauma routing."""
    h3_res9, backend = latlon_to_h3_cell(lat, lon, resolution=9)
    speed_drop = max(0.0, upstream_speed_kmh - downstream_speed_kmh)
    # Monotone PCHIP mapping speed-limit transition drop (0..60 km/h) -> kinematic overrun factor
    kinematic_overrun_norm = pchip_monotone_interp(
        [0.0, 15.0, 30.0, 45.0, 65.0],
        [0.18, 0.34, 0.62, 0.84, 0.96],
        [speed_drop],
    )[0]

    # Evaluate travel minutes to ALL cross-border acute trauma hospitals (ROI & NI) and pick fastest
    ranked_hospitals: list[dict[str, Any]] = []
    for hosp in CROSS_BORDER_TRAUMA_HOSPITALS:
        mins = estimate_hospital_travel_minutes_fallback(
            lat, lon, float(hosp["lat"]), float(hosp["lon"])
        )
        ranked_hospitals.append(
            {
                "hospital_id": hosp["hospital_id"],
                "name": hosp["name"],
                "hospital_jurisdiction": hosp["jurisdiction"],
                "estimated_ambulance_minutes": mins,
                "cross_border_transfer": hosp["jurisdiction"] != jurisdiction.strip().upper(),
            }
        )
    ranked_hospitals.sort(key=lambda h: h["estimated_ambulance_minutes"])
    nearest = ranked_hospitals[0]

    harm = compute_expected_road_harm_score(
        RoadHarmFactorInputs(
            h3_res9=h3_res9,
            valid_ts=timestamp_utc,
            jurisdiction=jurisdiction.strip().upper(),
            exposure_hgv_ke_norm=exposure_hgv_ke_norm,
            kinematic_overrun_norm=kinematic_overrun_norm,
            disruption_norm=disruption_norm,
            temporal_cohort_norm=temporal_cohort_norm,
            hospital_travel_minutes=nearest["estimated_ambulance_minutes"],
        )
    )

    plan = {
        "entity_scope": ENTITY_SCOPE_H3,
        "h3_res9": h3_res9,
        "spatial_backend": backend,
        "jurisdiction": jurisdiction.strip().upper(),
        "speed_transition_drop_kmh": round(speed_drop, 2),
        "pchip_kinematic_overrun_factor": round(kinematic_overrun_norm, 4),
        "road_harm_score": harm.expected_road_harm_score,
        "risk_band": harm.risk_band,
        "fastest_trauma_hospital": nearest,
        "alternate_trauma_hospital": ranked_hospitals[1],
        "recommended_joint_action": (
            "PRE_POSITION_VISIBLE_GARDA_PSNI_HIGH_VIS_PATROL_AND_VAS_SIGNAGE"
            if harm.risk_band in {"HIGH", "CRITICAL"}
            else "ROUTINE_CORRIDOR_MONITORING"
        ),
        "zero_pii_enforced": True,
        "human_review_required": True,
    }
    assert_h3_only_no_pii(plan)
    return plan


__all__ = [
    "analyze_public_traffic_cam_sharing_channel",
    "evaluate_checkpoint_location_safety_and_decay",
    "predict_cross_border_corridor_prevention_plan",
]
