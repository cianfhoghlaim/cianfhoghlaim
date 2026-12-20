"""Deterministic SI-unit road-harm physics engine (pure, zero-I/O).

Implements the physical loss-of-control margins from the Dec 20 CIANFHOGHLAIM
Geospatial Road Risk Architecture blueprint:
1. Total stopping distance with longitudinal slope, brake-system lag
   (0.10 s hydraulic car vs 0.45 s pneumatic 44t HGV), and HGV tire friction
   scaling (0.72×).
2. AASHTO / DMRB CD 109 adverse-camber critical lateral skidding speed.
3. 44-tonne HGV kinetic energy multiplier vs 1.4-tonne passenger car.
4. 3.0 s amber dilemma zone width + Nilsson Power Model fatal risk ratio
   + ROI/NI cross-border signal phasing flag.

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

GRAVITY_MPS2 = 9.80665

CAR_BRAKE_LAG_S = 0.10
HGV_BRAKE_LAG_S = 0.45
HGV_TIRE_FRICTION_FACTOR = 0.72

DEFAULT_CAR_MASS_KG = 1_400.0
DEFAULT_HGV_MASS_KG = 44_000.0

DEFAULT_AMBER_PHASE_S = 3.0
DEFAULT_RED_RED_CLEARANCE_S = 2.0
EXTENDED_RED_RED_CLEARANCE_S = 3.0

SignalPhasingMode = Literal[
    "UK_NI_RED_AMBER_2S",
    "ROI_DIRECT_RED_TO_GREEN",
    "NOT_SIGNALIZED",
]

# Typical effective longitudinal tire-pavement friction priors
SURFACE_FRICTION_MU: dict[str, float] = {
    "dry_asphalt": 0.75,
    "wet_rainfall": 0.41,
    "black_ice": 0.12,
}


@dataclass(frozen=True)
class StoppingDistanceResult:
    speed_kmh: float
    grade_pct: float
    mu_effective: float
    reaction_time_s: float
    brake_lag_s: float
    perception_reaction_m: float
    braking_m: float
    total_stopping_m: float
    is_hgv: bool


@dataclass(frozen=True)
class AmberDilemmaResult:
    speed_kmh: float
    amber_phase_s: float
    red_red_clearance_s: float
    stopping_distance_m: float
    amber_travel_m: float
    dilemma_zone_width_m: float
    in_dilemma_zone: bool
    signal_phasing_mode: SignalPhasingMode


def kmh_to_mps(speed_kmh: float) -> float:
    return speed_kmh / 3.6


def mph_to_kmh(speed_mph: float) -> float:
    return speed_mph * 1.609344


def compute_stopping_distance(
    speed_kmh: float,
    *,
    grade_pct: float = 0.0,
    mu_surface: float = SURFACE_FRICTION_MU["dry_asphalt"],
    reaction_time_s: float = 1.5,
    is_hgv: bool = False,
    brake_lag_s: float | None = None,
) -> StoppingDistanceResult:
    """Compute total longitudinal stopping distance (m) on a sloped road.

    `grade_pct` is negative for downhill descent (e.g. `-8.0` for an 8% downhill grade).
    For 44t HGVs (`is_hgv=True`), applies 0.45 s air-brake lag and 0.72× tire friction
    scaling unless `brake_lag_s` is explicitly overridden.
    """
    if speed_kmh < 0.0:
        raise ValueError("speed_kmh must be >= 0")
    if reaction_time_s < 0.0:
        raise ValueError("reaction_time_s must be >= 0")
    if mu_surface <= 0.0:
        raise ValueError("mu_surface must be > 0")

    v = kmh_to_mps(speed_kmh)
    theta = math.atan(grade_pct / 100.0)
    lag = (HGV_BRAKE_LAG_S if is_hgv else CAR_BRAKE_LAG_S) if brake_lag_s is None else brake_lag_s
    mu_eff = mu_surface * (HGV_TIRE_FRICTION_FACTOR if is_hgv else 1.0)

    denom = mu_eff * math.cos(theta) + math.sin(theta)
    if denom <= 0.0:
        raise ValueError(
            f"Vehicle cannot decelerate on grade={grade_pct}% with mu_eff={mu_eff:.3f} (net denom={denom:.4f})."
        )

    d_react = v * (reaction_time_s + lag)
    d_brake = (v * v) / (2.0 * GRAVITY_MPS2 * denom)
    return StoppingDistanceResult(
        speed_kmh=speed_kmh,
        grade_pct=grade_pct,
        mu_effective=round(mu_eff, 4),
        reaction_time_s=reaction_time_s,
        brake_lag_s=lag,
        perception_reaction_m=round(d_react, 2),
        braking_m=round(d_brake, 2),
        total_stopping_m=round(d_react + d_brake, 2),
        is_hgv=is_hgv,
    )


def compute_adverse_camber_skid_speed_kmh(
    radius_m: float,
    *,
    superelevation: float = -0.025,
    side_friction_f: float = 0.22,
) -> float:
    """Compute AASHTO / DMRB CD 109 critical lateral skidding onset speed (km/h).

    `superelevation`: decimal cross-slope (`>0` banked inward, `-0.025` for -2.5% adverse camber).
    `side_friction_f`: effective lateral tire-pavement friction demand.
    """
    if radius_m <= 0.0:
        raise ValueError("radius_m must be > 0")
    net_lat = superelevation + side_friction_f
    if net_lat <= 0.0:
        raise ValueError("superelevation + side_friction_f must be > 0")
    v_mps = math.sqrt(GRAVITY_MPS2 * radius_m * net_lat)
    return round(v_mps * 3.6, 2)


def compute_kinetic_energy_kj(mass_kg: float, speed_kmh: float) -> float:
    """Return translational kinetic energy in kilojoules (kJ)."""
    if mass_kg < 0.0 or speed_kmh < 0.0:
        raise ValueError("mass_kg and speed_kmh must be >= 0")
    v = kmh_to_mps(speed_kmh)
    return round((0.5 * mass_kg * v * v) / 1000.0, 2)


def compute_hgv_energy_multiplier(
    hgv_speed_kmh: float = 80.0,
    car_speed_kmh: float = 100.0,
    *,
    hgv_mass_kg: float = DEFAULT_HGV_MASS_KG,
    car_mass_kg: float = DEFAULT_CAR_MASS_KG,
) -> float:
    """Compute ratio of HGV kinetic energy to reference passenger-car kinetic energy."""
    car_kj = compute_kinetic_energy_kj(car_mass_kg, car_speed_kmh)
    if car_kj <= 0.0:
        raise ValueError("Reference car kinetic energy must be > 0")
    hgv_kj = compute_kinetic_energy_kj(hgv_mass_kg, hgv_speed_kmh)
    return round(hgv_kj / car_kj, 2)


def compute_nilsson_fatal_risk_ratio(
    speed_actual: float,
    speed_baseline: float,
    *,
    exponent: float = 4.0,
) -> float:
    """Nilsson Power Model fatal crash risk multiplier: `(v_actual / v_baseline)^exponent`."""
    if speed_baseline <= 0.0 or speed_actual < 0.0:
        raise ValueError("speed_baseline must be > 0 and speed_actual >= 0")
    return round((speed_actual / speed_baseline) ** exponent, 4)


def resolve_signal_phasing_mode(jurisdiction: str) -> SignalPhasingMode:
    """Return cross-border signal phasing mode for UK/NI vs ROI."""
    norm = jurisdiction.strip().upper()
    if norm in {"IE", "ROI", "IRELAND"}:
        return "ROI_DIRECT_RED_TO_GREEN"
    if norm in {"NI", "UK-NIR", "NIR", "ENG", "UK-ENG", "UK-ENG-LON", "GB", "UK"}:
        return "UK_NI_RED_AMBER_2S"
    raise ValueError(f"Unsupported jurisdiction for signal phasing: '{jurisdiction}'")


def compute_amber_dilemma_zone(
    speed_kmh: float,
    *,
    mu_surface: float = SURFACE_FRICTION_MU["wet_rainfall"],
    reaction_time_s: float = 2.2,
    grade_pct: float = 0.0,
    amber_phase_s: float = DEFAULT_AMBER_PHASE_S,
    v85_exceeds_35mph: bool | None = None,
    jurisdiction: str = "NI",
) -> AmberDilemmaResult:
    """Compute the physical 3.0 s stopping-amber dilemma zone width (m)."""
    stop = compute_stopping_distance(
        speed_kmh,
        grade_pct=grade_pct,
        mu_surface=mu_surface,
        reaction_time_s=reaction_time_s,
        is_hgv=False,
    )
    amber_travel = kmh_to_mps(speed_kmh) * amber_phase_s
    width = max(0.0, stop.total_stopping_m - amber_travel)

    is_fast = (speed_kmh > mph_to_kmh(35.0)) if v85_exceeds_35mph is None else v85_exceeds_35mph
    red_red = EXTENDED_RED_RED_CLEARANCE_S if is_fast else DEFAULT_RED_RED_CLEARANCE_S

    return AmberDilemmaResult(
        speed_kmh=round(speed_kmh, 2),
        amber_phase_s=amber_phase_s,
        red_red_clearance_s=red_red,
        stopping_distance_m=stop.total_stopping_m,
        amber_travel_m=round(amber_travel, 2),
        dilemma_zone_width_m=round(width, 2),
        in_dilemma_zone=width > 0.0,
        signal_phasing_mode=resolve_signal_phasing_mode(jurisdiction),
    )


__all__ = [
    "CAR_BRAKE_LAG_S",
    "DEFAULT_AMBER_PHASE_S",
    "DEFAULT_CAR_MASS_KG",
    "DEFAULT_HGV_MASS_KG",
    "DEFAULT_RED_RED_CLEARANCE_S",
    "EXTENDED_RED_RED_CLEARANCE_S",
    "GRAVITY_MPS2",
    "HGV_BRAKE_LAG_S",
    "HGV_TIRE_FRICTION_FACTOR",
    "SURFACE_FRICTION_MU",
    "AmberDilemmaResult",
    "SignalPhasingMode",
    "StoppingDistanceResult",
    "compute_adverse_camber_skid_speed_kmh",
    "compute_amber_dilemma_zone",
    "compute_hgv_energy_multiplier",
    "compute_kinetic_energy_kj",
    "compute_nilsson_fatal_risk_ratio",
    "compute_stopping_distance",
    "kmh_to_mps",
    "mph_to_kmh",
    "resolve_signal_phasing_mode",
]
