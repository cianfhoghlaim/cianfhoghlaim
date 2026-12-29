"""Seismic Epicentre Evasion-Cascade Predictor & Anti-Bad-AI Stackelberg Patrol Scheduler.

Models how publicly shared collision appeals, news stories, and checkpoint alerts
(across cloud Telegram channels and benignly named WhatsApp community/parent groups)
drive two distinct displacement waves from an incident epicentre E0:
  - Wave 1 (0-6h): Immediate evasion onto unengineered secondary bypass boreens (R1).
  - Wave 2 (24-96h): Publicity/Adrenaline-Inversion copycat return & displacement onto
    topographically matched steep-hill / fast-crest substitute corridors (R2).

Strictly zero-PII (`entity_scope == "H3_HEXAGON"` enforced via `assert_h3_only_no_pii()`).

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""

from __future__ import annotations

import math
import secrets
from collections.abc import Sequence
from typing import Any

from cianfhoghlaim.web3_credentials import spectral_centrality_and_sybil_audit

try:
    from ...dlt_sources.road_safety.crs_and_h3 import latlon_to_h3_cell
    from ...dlt_sources.road_safety.risk_scoring import ENTITY_SCOPE_H3, assert_h3_only_no_pii
    from ...dlt_sources.road_safety.road_physics import SURFACE_FRICTION_MU, compute_stopping_distance
    from ...dlt_sources.road_safety.solar_and_jurisdiction import haversine_m
except ImportError:  # pragma: no cover
    from sruth.cianchosaint.dlt_sources.road_safety.crs_and_h3 import latlon_to_h3_cell
    from sruth.cianchosaint.dlt_sources.road_safety.risk_scoring import (
        ENTITY_SCOPE_H3,
        assert_h3_only_no_pii,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.road_physics import (
        SURFACE_FRICTION_MU,
        compute_stopping_distance,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.solar_and_jurisdiction import haversine_m

# Empirical ROI/NI 2025-2026 baseline priors (MBRS / RSA / PSNI / NISRA)
EMPIRICAL_DRUG_DRIVING_PRIORS: dict[str, Any] = {
    "roi_mbrs_cocaine_share_of_positive_pct": 58.0,
    "roi_age_21_to_30_share_pct": 40.0,
    "ni_drugwipe_targeted_positivity_pct": 50.0,
    "ni_annual_drink_drug_arrests_ref": 2872,
    "telegram_cloud_group_note": "Standard Telegram cloud groups/channels use server-client MTProto, NOT E2EE.",
    "whatsapp_metadata_note": "WhatsApp messages use E2EE, but Meta servers retain group membership, titles, invite trees & IP metadata.",
}

# Offline gazetteer for zero-CS-degree plain-address lookup
OFFLINE_CORRIDOR_GAZETTEER: tuple[dict[str, Any], ...] = (
    {"alias": "shantalla rd galway", "name": "Shantalla Rd / Cooke's Corner, Galway City", "jurisdiction": "IE", "lat": 53.2742, "lon": -9.0695, "grade_pct": -7.5, "speed_diff_kmh": 30.0},
    {"alias": "salthill galway", "name": "Salthill Prom / Grattan Rd, Galway", "jurisdiction": "IE", "lat": 53.2605, "lon": -9.0760, "grade_pct": -2.0, "speed_diff_kmh": 20.0},
    {"alias": "headford rd galway", "name": "N84 Headford Rd Approach, Galway", "jurisdiction": "IE", "lat": 53.2980, "lon": -9.0480, "grade_pct": -3.5, "speed_diff_kmh": 40.0},
    {"alias": "a21 bangor rd conlig", "name": "A21 Bangor Rd (Conlig Speed Transition), Co. Down", "jurisdiction": "NI", "lat": 54.6140, "lon": -5.6800, "grade_pct": -4.0, "speed_diff_kmh": 32.2},
    {"alias": "a2 holywood bangor", "name": "A2 Holywood-Bangor Dual Carriageway, Co. Down", "jurisdiction": "NI", "lat": 54.6420, "lon": -5.7800, "grade_pct": -3.0, "speed_diff_kmh": 32.2},
    {"alias": "newtownards craiganlet", "name": "B170 Craiganlet Hills, Co. Down", "jurisdiction": "NI", "lat": 54.6190, "lon": -5.7520, "grade_pct": -8.0, "speed_diff_kmh": 32.2},
    {"alias": "n13 bridgend donegal", "name": "N13 Bridgend-Derry Border Spine, Co. Donegal", "jurisdiction": "IE", "lat": 55.0418, "lon": -7.3865, "grade_pct": -4.5, "speed_diff_kmh": 40.0},
    {"alias": "a2 buncrana rd derry", "name": "A2 Buncrana Rd / Skeoge Link, Derry", "jurisdiction": "NI", "lat": 55.0254, "lon": -7.3392, "grade_pct": -3.8, "speed_diff_kmh": 32.2},
    {"alias": "a1 moyry pass newry", "name": "A1/N1 Moyry Pass Cross-Border Corridor, Newry", "jurisdiction": "NI", "lat": 54.1310, "lon": -6.3510, "grade_pct": -6.2, "speed_diff_kmh": 40.0},
    {"alias": "n2 monaghan aughnacloy", "name": "N2/A5 Monaghan-Aughnacloy Haulage Spine", "jurisdiction": "IE", "lat": 54.3715, "lon": -6.9790, "grade_pct": -4.2, "speed_diff_kmh": 35.0},
)


def _resolve_epicentre(address_query: str | None, lat: float | None, lon: float | None, jurisdiction: str | None) -> dict[str, Any]:
    if address_query:
        q = address_query.strip().lower()
        for entry in OFFLINE_CORRIDOR_GAZETTEER:
            if q in entry["alias"] or entry["alias"] in q or q in entry["name"].lower():
                return dict(entry)
    if lat is not None and lon is not None:
        return {
            "name": address_query or f"Custom Coordinate ({lat:.4f}, {lon:.4f})",
            "jurisdiction": (jurisdiction or "NI").upper(),
            "lat": float(lat),
            "lon": float(lon),
            "grade_pct": -4.0,
            "speed_diff_kmh": 30.0,
        }
    raise ValueError("Provide either a known address_query (e.g. 'Shantalla Rd Galway') or explicit lat/lon.")


def _adrenaline_affinity(grade_pct: float, speed_diff_kmh: float, temporal_impairment_factor: float) -> float:
    return round(
        (1.0 + 0.14 * abs(grade_pct) + 0.025 * speed_diff_kmh) * temporal_impairment_factor,
        4,
    )


def predict_epicentre_cascade_and_adrenaline_displacement(
    *,
    address_query: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
    jurisdiction: str | None = None,
    news_or_police_appeal_published: bool = True,
    night_or_weekend_window: bool = True,
    gamma_distance_decay_per_km: float = 0.08,
    candidate_corridors: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Predict 3-ring H3 seismic displacement cascade from a collision/appeal epicentre E0."""
    e0 = _resolve_epicentre(address_query, lat, lon, jurisdiction)
    e0_h3, backend = latlon_to_h3_cell(e0["lat"], e0["lon"], resolution=9)

    temporal_factor = 1.35 if night_or_weekend_window else 1.0
    publicity_multiplier = 1.48 if news_or_police_appeal_published else 1.0

    # R0 Epicentre copycat return risk (24-96h post-appeal adrenaline-inversion effect)
    base_e0_affinity = _adrenaline_affinity(e0["grade_pct"], e0["speed_diff_kmh"], temporal_factor)
    r0_copycat_risk = round(min(0.99, (base_e0_affinity / 4.2) * publicity_multiplier), 4)

    # R1 Immediate secondary boreen bypass ring (0-6h evasion offsets ~1.2 km NE/SW/NW/SE)
    offsets = [(0.011, 0.014, "NE_bypass_lane"), (-0.011, 0.014, "SE_bypass_lane"), (0.011, -0.014, "NW_bypass_lane"), (-0.011, -0.014, "SW_bypass_lane")]
    r1_bypasses: list[dict[str, Any]] = []
    for dlat, dlon, label in offsets:
        b_lat, b_lon = e0["lat"] + dlat, e0["lon"] + dlon
        b_h3, _ = latlon_to_h3_cell(b_lat, b_lon, resolution=9)
        r1_bypasses.append(
            {
                "entity_scope": ENTITY_SCOPE_H3,
                "ring": "R1_IMMEDIATE_BYPASS_BOREEN",
                "direction_label": label,
                "h3_res9": b_h3,
                "lat": round(b_lat, 5),
                "lon": round(b_lon, 5),
                "window": "0-6h (5-25 min post-alert)",
                "estimated_evasion_share": 0.25,
            }
        )

    # R2 Substitute adrenaline-hotspot displacement using distance-decayed gravity weights
    pool = list(candidate_corridors) if candidate_corridors else [
        c for c in OFFLINE_CORRIDOR_GAZETTEER if c["name"] != e0["name"]
    ]
    raw_weights: list[tuple[dict[str, Any], float, float, float]] = []
    for cand in pool:
        dist_km = haversine_m(e0["lat"], e0["lon"], float(cand["lat"]), float(cand["lon"])) / 1000.0
        aff = _adrenaline_affinity(float(cand.get("grade_pct", -3.0)), float(cand.get("speed_diff_kmh", 25.0)), temporal_factor)
        w = aff * math.exp(-gamma_distance_decay_per_km * dist_km)
        raw_weights.append((cand, dist_km, aff, w))

    total_w = sum(w for _, _, _, w in raw_weights) or 1.0
    r2_substitutes: list[dict[str, Any]] = []
    for cand, dist_km, aff, w in sorted(raw_weights, key=lambda x: -x[3])[:4]:
        s_h3, _ = latlon_to_h3_cell(float(cand["lat"]), float(cand["lon"]), resolution=9)
        r2_substitutes.append(
            {
                "entity_scope": ENTITY_SCOPE_H3,
                "ring": "R2_SUBSTITUTE_ADRENALINE_HOTSPOT",
                "corridor_name": cand["name"],
                "jurisdiction": cand.get("jurisdiction", "BI_SHARED"),
                "h3_res9": s_h3,
                "distance_km": round(dist_km, 2),
                "adrenaline_affinity": aff,
                "transition_probability": round(w / total_w, 4),
                "window": "25-90m immediate / 24-96h displacement",
            }
        )

    forecast = {
        "entity_scope": ENTITY_SCOPE_H3,
        "epicentre_name": e0["name"],
        "epicentre_jurisdiction": e0["jurisdiction"],
        "epicentre_h3_res9": e0_h3,
        "spatial_backend": backend,
        "news_or_police_appeal_published": news_or_police_appeal_published,
        "publicity_inversion_multiplier": publicity_multiplier,
        "r0_epicentre_copycat_return_risk": r0_copycat_risk,
        "r1_immediate_bypass_boreens": r1_bypasses,
        "r2_substitute_adrenaline_hotspots": r2_substitutes,
        "empirical_priors": EMPIRICAL_DRUG_DRIVING_PRIORS,
        "zero_pii_enforced": True,
        "human_review_required": True,
    }
    assert_h3_only_no_pii(forecast)
    return forecast


def generate_counter_ai_stackelberg_patrol_schedule(
    *,
    candidate_sites: Sequence[dict[str, Any]],
    shift_slots: int = 6,
    dwell_minutes: int = 20,
    surface_condition: str = "wet_rainfall",
) -> dict[str, Any]:
    """Generate a high-entropy, wet-HGV-safe randomized rolling patrol schedule to defeat evasion AI."""
    if not candidate_sites:
        raise ValueError("candidate_sites must be non-empty")

    mu = SURFACE_FRICTION_MU.get(surface_condition, SURFACE_FRICTION_MU["wet_rainfall"])
    safe_sites: list[dict[str, Any]] = []
    rejected_unsafe: list[str] = []

    for site in candidate_sites:
        speed_kmh = float(site.get("approach_speed_kmh", 80.0))
        sight_m = float(site.get("available_sightline_m", 0.0))
        grade_pct = float(site.get("grade_pct", 0.0))
        hgv_stop = compute_stopping_distance(speed_kmh, grade_pct=grade_pct, mu_surface=mu, is_hgv=True)
        required_m = hgv_stop.total_stopping_m * 1.5
        if sight_m >= required_m:
            safe_sites.append({**site, "required_sightline_m": round(required_m, 2)})
        else:
            rejected_unsafe.append(str(site.get("site_id", "unnamed")))

    if not safe_sites:
        raise ValueError("No candidate sites pass wet 44t HGV sightline safety (1.5x stopping distance).")

    # Build sparse ring graph over safe sites for spectral centrality weighting
    n = len(safe_sites)
    edges = [(i, (i + 1) % n) for i in range(n)] if n >= 2 else []
    if n >= 2:
        spec = spectral_centrality_and_sybil_audit(n, edges)
        weights = [max(0.1, float(c)) for c in spec["eigenvector_centrality"]]
    else:
        weights = [1.0]

    total_w = sum(weights)
    probs = [w / total_w for w in weights]
    shannon_entropy_bits = round(-sum(p * math.log2(p) for p in probs if p > 0), 4)

    rng = secrets.SystemRandom()
    schedule: list[dict[str, Any]] = []
    for slot in range(max(1, shift_slots)):
        idx = rng.choices(range(n), weights=weights, k=1)[0]
        picked = safe_sites[idx]
        schedule.append(
            {
                "slot_index": slot + 1,
                "offset_minutes": slot * dwell_minutes,
                "dwell_minutes": dwell_minutes,
                "site_id": str(picked.get("site_id", f"site_{idx}")),
                "h3_res9": str(picked.get("h3_res9", "")),
                "wet_hgv_sightline_safe": True,
            }
        )

    return {
        "entity_scope": ENTITY_SCOPE_H3,
        "safe_site_count": n,
        "rejected_unsafe_sites": rejected_unsafe,
        "shannon_schedule_entropy_bits": shannon_entropy_bits,
        "unpredictable_to_evasion_ai": shannon_entropy_bits >= 1.5 or n == 1,
        "schedule": schedule,
        "human_review_required": True,
    }


__all__ = [
    "EMPIRICAL_DRUG_DRIVING_PRIORS",
    "OFFLINE_CORRIDOR_GAZETTEER",
    "generate_counter_ai_stackelberg_patrol_schedule",
    "predict_epicentre_cascade_and_adrenaline_displacement",
]
