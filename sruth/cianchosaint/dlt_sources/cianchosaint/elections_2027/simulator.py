"""Interactive PR-STV (Droop Quota + Transfer Matrix) & FPTP Demographic-Weighted Swing Simulator.

Supports all 4 `cianchosaint` Zone-A Public Electoral Atlases:
  - `ni_2027`: PR-STV across all 18 NI Assembly Constituencies (90 MLAs, 5 seats/constituency)
  - `roi_ge`: PR-STV across ROI's 43 Dáil Constituencies (174 TDs)
  - `liverpool_2027`: FPTP / Block-Vote across Liverpool's 64 LGBCE wards (85 councillors, 43 majority)
  - `england_ge`: FPTP across England's 543 Westminster constituencies (9 ITL1 regions)

Strictly deterministic, transparent, and non-partisan (`osint_ceiling_enforced = True`).
"""
from __future__ import annotations

import math
from typing import Any

from .electoral_and_census_atlas import (
    CONTEST_CATALOG,
    ENGLAND_GE_REGIONS,
    LIVERPOOL_2027_WARD_CLUSTERS,
    NI_2027_ASSEMBLY_CONSTITUENCIES,
    PARTY_COLORS,
    ROI_GE_DAIL_CLUSTERS,
)

# Default inter-party PR-STV transfer affinities (proportion of eliminated/surplus votes transferring)
NI_STV_TRANSFER_MATRIX: dict[str, dict[str, float]] = {
    "SF": {"SDLP": 0.42, "PBP": 0.22, "Alliance": 0.14},
    "SDLP": {"SF": 0.36, "Alliance": 0.34, "UUP": 0.08},
    "DUP": {"UUP": 0.44, "TUV": 0.36, "Alliance": 0.06},
    "TUV": {"DUP": 0.56, "UUP": 0.26},
    "UUP": {"DUP": 0.38, "Alliance": 0.28, "TUV": 0.14},
    "Alliance": {"SDLP": 0.32, "UUP": 0.24, "SF": 0.14, "DUP": 0.08},
    "PBP": {"SF": 0.44, "SDLP": 0.18, "Alliance": 0.14},
    "Ind": {"DUP": 0.30, "UUP": 0.25, "Alliance": 0.15},
}

ROI_STV_TRANSFER_MATRIX: dict[str, dict[str, float]] = {
    "FF": {"FG": 0.44, "Ind": 0.18, "SF": 0.10, "Lab": 0.08},
    "FG": {"FF": 0.46, "Lab": 0.14, "SD": 0.12, "Grn": 0.10},
    "SF": {"SD": 0.24, "PBP": 0.22, "Ind": 0.16, "Lab": 0.12, "Aontu": 0.10},
    "SD": {"Lab": 0.34, "SF": 0.24, "Grn": 0.18, "PBP": 0.10},
    "Lab": {"SD": 0.36, "FG": 0.18, "SF": 0.14, "Grn": 0.14},
    "PBP": {"SF": 0.42, "SD": 0.24, "Lab": 0.12},
    "Grn": {"SD": 0.32, "Lab": 0.24, "FG": 0.18, "FF": 0.12},
    "II": {"Ind": 0.38, "Aontu": 0.22, "FF": 0.16},
    "Aontu": {"SF": 0.28, "II": 0.26, "Ind": 0.22},
    "Ind": {"FF": 0.20, "SF": 0.18, "II": 0.16, "FG": 0.14},
}


def _apply_swings(
    base_shares: dict[str, float],
    party_swings: dict[str, float],
    *,
    deprivation_score: float = 50.0,
    weight_by_deprivation: bool = False,
) -> dict[str, float]:
    """Apply percentage-point swings cleanly and re-normalize to 100.0%."""
    dep_factor = 1.0 + ((deprivation_score - 50.0) / 100.0) * 0.35 if weight_by_deprivation else 1.0
    adjusted: dict[str, float] = {}
    all_parties = set(base_shares) | set(party_swings)
    for p in all_parties:
        raw = float(base_shares.get(p, 0.0)) + float(party_swings.get(p, 0.0)) * dep_factor
        adjusted[p] = max(0.0, raw)
    total = sum(adjusted.values())
    if total <= 0:
        return dict(base_shares)
    return {p: round((v / total) * 100.0, 2) for p, v in adjusted.items()}


def _allocate_pr_stv_droop(
    shares: dict[str, float],
    seats: int,
    transfer_matrix: dict[str, dict[str, float]],
    transfer_strength: float = 1.0,
) -> dict[str, int]:
    """Simulate PR-STV seat allocation using Droop quota + effective transfer-boosted largest-remainder."""
    droop_quota = 100.0 / (seats + 1.0)
    # Apply one round of transfer efficiency from sub-threshold parties (< 0.45 * quota)
    eff_votes = dict(shares)
    eliminated = [p for p, v in eff_votes.items() if v < droop_quota * 0.45]
    for loser in eliminated:
        lost_v = eff_votes.pop(loser, 0.0)
        for recipient, weight in transfer_matrix.get(loser, {}).items():
            if recipient in eff_votes:
                eff_votes[recipient] += lost_v * weight * max(0.0, min(1.5, transfer_strength))

    # Allocate full Droop quotas first, then fill remaining seats by largest remainder
    won: dict[str, int] = {}
    remainders: dict[str, float] = {}
    assigned = 0
    for p, v in eff_votes.items():
        full_q = int(math.floor(v / droop_quota))
        if full_q > 0:
            won[p] = full_q
            assigned += full_q
        remainders[p] = v - full_q * droop_quota

    while assigned < seats and remainders:
        best_p = max(remainders, key=lambda k: remainders[k])
        won[best_p] = won.get(best_p, 0) + 1
        remainders[best_p] = max(0.0, remainders[best_p] - droop_quota)
        assigned += 1

    return {p: c for p, c in won.items() if c > 0}


def _allocate_fptp_cluster(
    shares: dict[str, float],
    seats: int,
) -> dict[str, int]:
    """Cube-law / FPTP winner-bonus seat projection across a multi-ward or regional cluster."""
    # FPTP amplifies the lead party's vote share (exponent ~2.2 for ward/constituency clusters)
    weights = {p: (v ** 2.2) for p, v in shares.items() if v >= 4.0}
    total_w = sum(weights.values())
    if total_w <= 0:
        top = max(shares, key=lambda k: shares[k])
        return {top: seats}

    exact = {p: (w / total_w) * seats for p, w in weights.items()}
    won = {p: int(math.floor(x)) for p, x in exact.items()}
    rem = {p: x - won[p] for p, x in exact.items()}
    assigned = sum(won.values())
    while assigned < seats and rem:
        best_p = max(rem, key=lambda k: rem[k])
        won[best_p] = won.get(best_p, 0) + 1
        rem[best_p] = -1.0
        assigned += 1
    return {p: c for p, c in won.items() if c > 0}


def simulate_electoral_scenario(
    *,
    contest_id: str,
    party_swings: dict[str, float] | None = None,
    transfer_strength: float = 1.0,
    weight_by_deprivation: bool = False,
) -> dict[str, Any]:
    """Run a full PR-STV or FPTP scenario simulation across all units of the selected contest."""
    contest_meta = next((c for c in CONTEST_CATALOG if c["contest_id"] == contest_id), CONTEST_CATALOG[0])
    eff_contest = contest_meta["contest_id"]
    swings = party_swings or {}

    if eff_contest == "liverpool_2027":
        units = LIVERPOOL_2027_WARD_CLUSTERS
    elif eff_contest == "roi_ge":
        units = ROI_GE_DAIL_CLUSTERS
    elif eff_contest == "england_ge":
        units = ENGLAND_GE_REGIONS
    else:
        units = NI_2027_ASSEMBLY_CONSTITUENCIES

    is_stv = contest_meta["electoral_system"] == "PR_STV"
    t_matrix = NI_STV_TRANSFER_MATRIX if eff_contest == "ni_2027" else ROI_STV_TRANSFER_MATRIX

    baseline_totals: dict[str, int] = {}
    projected_totals: dict[str, int] = {}
    unit_results: list[dict[str, Any]] = []
    flipped_units: list[dict[str, Any]] = []

    for u in units:
        for p, s in u["baseline_seats"].items():
            baseline_totals[p] = baseline_totals.get(p, 0) + int(s)

        adj_shares = _apply_swings(
            u["vote_shares"],
            swings,
            deprivation_score=float(u["deprivation_score"]),
            weight_by_deprivation=weight_by_deprivation,
        )
        if not swings and transfer_strength == 1.0:
            proj_seats = dict(u["baseline_seats"])
        elif is_stv:
            proj_seats = _allocate_pr_stv_droop(
                adj_shares,
                int(u["seats"]),
                t_matrix,
                transfer_strength=transfer_strength,
            )
        else:
            proj_seats = _allocate_fptp_cluster(adj_shares, int(u["seats"]))

        for p, s in proj_seats.items():
            projected_totals[p] = projected_totals.get(p, 0) + int(s)

        proj_lead = max(proj_seats, key=lambda k: proj_seats[k])
        seat_changes = {
            p: proj_seats.get(p, 0) - u["baseline_seats"].get(p, 0)
            for p in set(proj_seats) | set(u["baseline_seats"])
            if proj_seats.get(p, 0) != u["baseline_seats"].get(p, 0)
        }
        rec = {
            "unit_id": u["unit_id"],
            "name": u["name"],
            "seats": u["seats"],
            "baseline_lead": u["lead_party"],
            "projected_lead": proj_lead,
            "projected_color": PARTY_COLORS.get(proj_lead, "#64748b"),
            "projected_seats": proj_seats,
            "adjusted_vote_shares": adj_shares,
            "seat_changes": seat_changes,
            "droop_quota_pct": round(100.0 / (int(u["seats"]) + 1.0), 2) if is_stv else None,
        }
        unit_results.append(rec)
        if seat_changes:
            flipped_units.append(rec)

    top_party = max(projected_totals, key=lambda k: projected_totals[k]) if projected_totals else "N/A"
    top_seats = projected_totals.get(top_party, 0)
    majority_threshold = int(contest_meta["majority_threshold"])

    return {
        "ok": True,
        "osint_ceiling_enforced": True,
        "contest_id": eff_contest,
        "electoral_system": contest_meta["electoral_system"],
        "seats_total": contest_meta["seats_total"],
        "majority_threshold": majority_threshold,
        "party_swings_applied": swings,
        "transfer_strength": transfer_strength,
        "weight_by_deprivation": weight_by_deprivation,
        "baseline_seat_totals": baseline_totals,
        "projected_seat_totals": projected_totals,
        "seat_deltas": {
            p: projected_totals.get(p, 0) - baseline_totals.get(p, 0)
            for p in set(baseline_totals) | set(projected_totals)
        },
        "largest_party": top_party,
        "overall_majority_achieved": top_seats >= majority_threshold,
        "flipped_unit_count": len(flipped_units),
        "flipped_units": flipped_units,
        "unit_results": unit_results,
    }


__all__ = [
    "NI_STV_TRANSFER_MATRIX",
    "ROI_STV_TRANSFER_MATRIX",
    "simulate_electoral_scenario",
]
