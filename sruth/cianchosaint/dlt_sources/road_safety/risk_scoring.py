"""5-factor 15-minute Expected Road-Harm Score calculator (H3-hexagon-only).

Statutory & Privacy Invariant (`BUSL-1.1-v2-cianchosaint`, DPA 2018 Part 3/5):
- Scores **physical Uber H3 hexagons ONLY** (`entity_scope == "H3_HEXAGON"`).
- Fails closed (`PrivacyBoundaryError`) if any input payload contains PII, ANPR,
  or individual-identifying keys.

5 Normalized Factors:
1. `exposure_score`          — Traffic volume & 44t HGV kinetic energy exposure
2. `kinematic_overrun_score` — Max of stopping-distance sightline overrun, adverse-camber
                               skidding ratio, and 3.0 s amber dilemma-zone ratio
3. `disruption_score`        — Active DATEX II closures/diversions, Street Manager permits,
                               TrafficwatchNI works, flood & weather warnings
4. `temporal_cohort_score`   — Empirical risk window multiplier (e.g. Fri-Sun 20:00-04:00,
                               winter dawn/dusk glare)
5. `hospital_isolation_score`— OSRM snap-to-road travel time to nearest hospital POI
                               (with straight-line × road-factor fallback when OSRM offline)

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

ENTITY_SCOPE_H3 = "H3_HEXAGON"

FORBIDDEN_PII_KEYS: frozenset[str] = frozenset(
    {
        "plate",
        "plate_number",
        "plate_text",
        "plate_text_raw",
        "plate_text_normalized",
        "license_plate",
        "registration_mark",
        "vrm",
        "anpr",
        "driver_name",
        "owner_name",
        "keeper_name",
        "full_name",
        "email",
        "phone",
        "address",
        "home_address",
        "dob",
        "date_of_birth",
        "nin",
        "ppsn",
        "social_handle",
        "username",
    }
)


class PrivacyBoundaryError(PermissionError):
    """Raised when non-H3 scope or PII/ANPR keys enter the open road-harm scoring layer."""


@dataclass(frozen=True)
class RoadHarmFactorInputs:
    h3_res9: str
    valid_ts: str
    jurisdiction: str
    entity_scope: str = ENTITY_SCOPE_H3
    exposure_hgv_ke_norm: float | None = None
    kinematic_overrun_norm: float | None = None
    disruption_norm: float | None = None
    temporal_cohort_norm: float | None = None
    hospital_travel_minutes: float | None = None
    missing_neutral_floor: float = 0.2


@dataclass(frozen=True)
class RoadHarmScoreResult:
    h3_res9: str
    valid_ts: str
    jurisdiction: str
    entity_scope: str
    exposure_score: float
    kinematic_overrun_score: float
    disruption_score: float
    temporal_cohort_score: float
    hospital_isolation_score: float
    expected_road_harm_score: float
    risk_band: str
    missing_factors: tuple[str, ...]
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def assert_h3_only_no_pii(payload: Mapping[str, Any]) -> None:
    """Fail-closed check enforcing H3-only scoring and zero PII/ANPR keys."""
    scope = payload.get("entity_scope", ENTITY_SCOPE_H3)
    if scope != ENTITY_SCOPE_H3:
        raise PrivacyBoundaryError(
            f"Road-harm scoring only permits entity_scope='{ENTITY_SCOPE_H3}', got '{scope}'."
        )
    bad_keys = sorted(k for k in payload if str(k).strip().lower() in FORBIDDEN_PII_KEYS)
    if bad_keys:
        raise PrivacyBoundaryError(
            f"Forbidden PII/ANPR keys detected in H3 road-harm payload: {bad_keys}"
        )


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def normalize_hospital_travel_minutes(
    travel_minutes: float | None,
    *,
    max_reference_min: float = 45.0,
) -> float | None:
    """Normalize OSRM hospital travel time (min) into `[0.0, 1.0]` isolation factor."""
    if travel_minutes is None:
        return None
    if travel_minutes < 0.0:
        raise ValueError("travel_minutes must be >= 0")
    return round(_clamp01(travel_minutes / max_reference_min), 4)


def estimate_hospital_travel_minutes_fallback(
    origin_lat: float,
    origin_lon: float,
    hospital_lat: float,
    hospital_lon: float,
    *,
    detour_factor: float = 1.32,
    avg_ambulance_kmh: float = 55.0,
) -> float:
    """Straight-line × road-detour fallback when local OSRM container is offline."""
    r_km = 6371.0088
    lat1, lon1 = math.radians(origin_lat), math.radians(origin_lon)
    lat2, lon2 = math.radians(hospital_lat), math.radians(hospital_lon)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2.0) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2.0) ** 2
    great_circle_km = 2.0 * r_km * math.asin(min(1.0, math.sqrt(a)))
    road_km = great_circle_km * detour_factor
    return round((road_km / avg_ambulance_kmh) * 60.0, 2)


def _band_for_score(score: float) -> str:
    if score >= 0.65:
        return "CRITICAL"
    if score >= 0.40:
        return "HIGH"
    if score >= 0.20:
        return "MODERATE"
    return "LOW"


def compute_expected_road_harm_score(
    inputs: RoadHarmFactorInputs,
    *,
    raw_payload: Mapping[str, Any] | None = None,
) -> RoadHarmScoreResult:
    """Compute the 5-factor 15-minute Expected Road-Harm Score for one `h3_res9` cell.

    Uses the blueprint's multiplicative structure (`exposure × overrun × disruption
    × temporal × isolation`) with a gentle geometric calibration so `[0, 1]` factors
    remain interpretable across partial-feed degradation.
    """
    if raw_payload is not None:
        assert_h3_only_no_pii(raw_payload)
    assert_h3_only_no_pii({"entity_scope": inputs.entity_scope})

    if not inputs.h3_res9 or not str(inputs.h3_res9).strip():
        raise ValueError("h3_res9 must be a non-empty cell identifier")

    floor = _clamp01(inputs.missing_neutral_floor)
    missing: list[str] = []

    def _resolve(name: str, value: float | None) -> float:
        if value is None:
            missing.append(name)
            return floor
        return round(_clamp01(value), 4)

    f_exp = _resolve("exposure_hgv_ke_norm", inputs.exposure_hgv_ke_norm)
    f_kin = _resolve("kinematic_overrun_norm", inputs.kinematic_overrun_norm)
    f_dis = _resolve("disruption_norm", inputs.disruption_norm)
    f_tmp = _resolve("temporal_cohort_norm", inputs.temporal_cohort_norm)
    iso_norm = normalize_hospital_travel_minutes(inputs.hospital_travel_minutes)
    f_iso = _resolve("hospital_isolation", iso_norm)

    # Pure product scaled via 5th-root geometric mean preserves multiplicative sensitivity
    # while keeping values legible in [0.0, 1.0] for dashboard risk bands.
    product = f_exp * f_kin * f_dis * f_tmp * f_iso
    score = round(product ** 0.2, 4) if product > 0.0 else 0.0

    return RoadHarmScoreResult(
        h3_res9=inputs.h3_res9,
        valid_ts=inputs.valid_ts,
        jurisdiction=inputs.jurisdiction,
        entity_scope=ENTITY_SCOPE_H3,
        exposure_score=f_exp,
        kinematic_overrun_score=f_kin,
        disruption_score=f_dis,
        temporal_cohort_score=f_tmp,
        hospital_isolation_score=f_iso,
        expected_road_harm_score=score,
        risk_band=_band_for_score(score),
        missing_factors=tuple(missing),
    )


__all__ = [
    "ENTITY_SCOPE_H3",
    "FORBIDDEN_PII_KEYS",
    "PrivacyBoundaryError",
    "RoadHarmFactorInputs",
    "RoadHarmScoreResult",
    "assert_h3_only_no_pii",
    "compute_expected_road_harm_score",
    "estimate_hospital_travel_minutes_fallback",
    "normalize_hospital_travel_minutes",
]
