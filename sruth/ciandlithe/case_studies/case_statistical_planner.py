"""Zero-Egress Statistical Case Planner, Corroboration & Quantum Estimator (`sruth/ciandlithe`).

Aggregates local DuckDB evidence across:
  - `ciandlithe_private.case_evidence_artifacts`
  - `ciandlithe_private.case_email_chronology`
  - `ciandlithe_private.email_discovery_hits`
  - `ciandlithe_private.case_search_entities`
  - `ciandlithe_private.case_multimodal_spans`

Persists `ciandlithe_private.case_statistical_estimates` with:
  1. Multimodal corroboration & proof-density metrics
  2. Temporal inter-arrival & counterparty silence/latency statistics (median / P90 / max days)
  3. Unseen-during-incapacity message counts & contradiction density (via `VaultGraphitiClient.detect_date_contradictions`)
  4. Indicative currency-locked (`GBP` / `EUR`) P10 / P50 / P90 timeline & quantum ranges
  5. Mandatory governance flags: `reference_only = True`, `analyst_review_required = True`,
     `automated_submission_allowed = False`, and explicit `nipso_non_stay_warning`.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from ..agents.memory.vault_graphiti import detect_date_contradictions
from .litigation_reference_models import APPLICATION_PROCEDURAL_TRACKS
from .vault_labeler import (
    NI_GREEN_BOOK_6TH_ED_BRACKETS,
    ROI_JC_PI_GUIDELINES_BRACKETS,
    compute_limitation_deadlines,
)


def init_stats_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_private")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_statistical_estimates (
            estimate_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            jurisdiction VARCHAR NOT NULL,
            currency VARCHAR NOT NULL,
            track_id VARCHAR NOT NULL,
            artifact_count INTEGER NOT NULL,
            email_turn_count INTEGER NOT NULL,
            discovered_email_hits INTEGER NOT NULL,
            unseen_incapacity_hits INTEGER NOT NULL,
            unique_modalities INTEGER NOT NULL,
            corroboration_index DOUBLE NOT NULL,
            median_response_gap_days DOUBLE,
            p90_response_gap_days DOUBLE,
            max_silence_gap_days DOUBLE,
            contradiction_count INTEGER NOT NULL,
            timeline_p10_months DOUBLE NOT NULL,
            timeline_p50_months DOUBLE NOT NULL,
            timeline_p90_months DOUBLE NOT NULL,
            quantum_p10 DOUBLE NOT NULL,
            quantum_p50 DOUBLE NOT NULL,
            quantum_p90 DOUBLE NOT NULL,
            nipso_non_stay_warning BOOLEAN NOT NULL,
            limitation_summary_json VARCHAR NOT NULL,
            reference_only BOOLEAN NOT NULL,
            analyst_review_required BOOLEAN NOT NULL,
            automated_submission_allowed BOOLEAN NOT NULL,
            computed_at_utc VARCHAR NOT NULL
        )
        """
    )


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _percentile(sorted_vals: list[float], pct: float) -> float | None:
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return round(sorted_vals[0], 2)
    rank = (len(sorted_vals) - 1) * pct
    lo = int(math.floor(rank))
    hi = int(math.ceil(rank))
    if lo == hi:
        return round(sorted_vals[lo], 2)
    frac = rank - lo
    return round(sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac, 2)


def _default_track_for_case(case_id: str, jurisdiction: str) -> str:
    cid = case_id.lower()
    if "roi_hse" in cid:
        return "roi_hse_clinical_negligence_high_court"
    if "ni_hsc_rvh" in cid:
        return "ni_high_court_kbd"
    if "castle_park" in cid:
        return "ni_gms_primary_care_mchp_sppg_nipso"
    if "nihe" in cid:
        return "ni_nihe_licensee_homelessness_dda_jr"
    if any(k in cid for k in ("belfast_road", "dufferin", "bangor_shared")):
        return "ni_shared_tenancy_stalking_acoustic_harassment"
    if any(k in cid for k in ("earlscourt", "bangor")):
        return "ni_tenancy_deposit_and_unlawful_eviction"
    if "qub" in cid:
        return "ni_higher_education_sendo_pid_nipso"
    if any(k in cid for k in ("uog", "dkit")):
        return "roi_higher_education_equal_status_ombudsman_jr"
    if "eric" in cid:
        return "cross_border_galway_london_belfast_harassment_and_contract"
    if "UK-NIR" in jurisdiction.upper() or jurisdiction.upper() == "NI":
        return "ni_high_court_kbd"
    if "UK-ENG" in jurisdiction.upper():
        return "uk_eng_civil_et"
    return "roi_piab_high_court"


def _compute_quantum_bands(jurisdiction: str, track_id: str, corroboration_index: float) -> tuple[str, float, float, float]:
    norm = jurisdiction.upper()
    if norm in {"NI", "UK-NIR", "UK-ENG", "CROSS_BORDER_NI_ROI"}:
        currency = "GBP"
        if track_id == "ni_gms_primary_care_mchp_sppg_nipso":
            low, high = 12600.0, 62900.0  # Ninth Addendum April 2026 Vento middle-to-upper indicative
        elif track_id == "ni_shared_tenancy_stalking_acoustic_harassment":
            low, high = 15000.0, 150000.0  # JSB NI Green Book (6th Ed.) moderate-to-moderately-severe
        elif track_id == "ni_nihe_licensee_homelessness_dda_jr":
            low, high = 12600.0, 37700.0
        elif track_id == "ni_higher_education_sendo_pid_nipso":
            low, high = 12600.0, 62900.0
        elif track_id == "cross_border_galway_london_belfast_harassment_and_contract":
            low, high = 10000.0, 75000.0  # Indicative harassment/PI range; contract quantum requires counsel valuation
        elif track_id == "ni_tenancy_deposit_and_unlawful_eviction":
            low, high = 3500.0, 28000.0
        elif track_id == "ni_nipso":
            low, high = 500.0, 10000.0
        else:
            b = NI_GREEN_BOOK_6TH_ED_BRACKETS["moderate_psychiatric_anxiety_depression"]
            low, high = float(b["low"]), float(b["high"])
    else:
        currency = "EUR"
        b = ROI_JC_PI_GUIDELINES_BRACKETS["moderate_psychiatric_anxiety_depression"]
        low, high = float(b["low"]), float(b["high"])

    # Slightly tighten/adjust midpoint using corroboration completeness (strictly indicative)
    weight = 0.35 + 0.40 * min(1.0, max(0.0, corroboration_index))
    p10 = round(low + (high - low) * 0.10, 2)
    p50 = round(low + (high - low) * weight, 2)
    p90 = round(low + (high - low) * 0.90, 2)
    return currency, p10, p50, p90


def compute_case_statistical_estimates(
    db_path: Path,
    *,
    case_id: str | None = None,
    nipso_overlap_override: bool | None = None,
) -> dict[str, Any]:
    """Compute and persist statistical case planning estimates into DuckDB."""
    con = duckdb.connect(str(db_path))
    init_stats_schema(con)
    now_iso = datetime.now(UTC).isoformat()
    try:
        where_sql = "WHERE case_id = ?" if case_id else ""
        params = [case_id] if case_id else []
        cases = con.execute(
            f"SELECT case_id, jurisdiction FROM ciandlithe_private.case_studies_catalog {where_sql} ORDER BY case_id",
            params,
        ).fetchall()

        has_hits = _table_exists(con, "ciandlithe_private", "email_discovery_hits")
        has_turns = _table_exists(con, "ciandlithe_private", "case_email_chronology")
        has_arts = _table_exists(con, "ciandlithe_private", "case_evidence_artifacts")

        # Detect whether any NIPSO case/references are present for cross-case non-stay alerting
        nipso_present_global = any("nipso" in str(c[0]).lower() for c in cases)

        estimates: list[dict[str, Any]] = []
        for cid, jur in cases:
            cid_s = str(cid)
            jur_s = str(jur)
            track_id = _default_track_for_case(cid_s, jur_s)
            track = APPLICATION_PROCEDURAL_TRACKS.get(track_id) or next(iter(APPLICATION_PROCEDURAL_TRACKS.values()))
            steps = track.get("steps") or []

            t_min = sum(float(s.get("min_months", 0.0)) for s in steps)
            t_typ = sum(float(s.get("typical_months", 0.0)) for s in steps)
            t_max = sum(float(s.get("max_months", 0.0)) for s in steps)

            art_count = 0
            modalities: set[str] = set()
            if has_arts:
                art_rows = con.execute(
                    "SELECT modality FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ?",
                    [cid_s],
                ).fetchall()
                art_count = len(art_rows)
                modalities.update(str(r[0]) for r in art_rows if r[0])

            turn_count = 0
            dates_iso: list[datetime] = []
            contradiction_events: list[dict[str, Any]] = []
            if has_turns:
                turn_rows = con.execute(
                    """
                    SELECT turn_id, source_file_name, sent_at_iso, thread_subject_norm, raw_subject
                    FROM ciandlithe_private.case_email_chronology
                    WHERE case_id = ?
                    ORDER BY COALESCE(sent_at_iso, '9999-12-31')
                    """,
                    [cid_s],
                ).fetchall()
                turn_count = len(turn_rows)
                if turn_count > 0:
                    modalities.add("email_correspondence")
                for tid, src_name, s_iso, subj_norm, raw_subj in turn_rows:
                    if s_iso and len(str(s_iso)) >= 10:
                        try:
                            dates_iso.append(datetime.fromisoformat(str(s_iso).replace("Z", "+00:00")))
                        except ValueError:
                            pass
                        contradiction_events.append(
                            {
                                "event_id": str(tid),
                                "entity_name": cid_s,
                                "claim_key": str(subj_norm or raw_subj or "correspondence"),
                                "event_date": str(s_iso)[:10],
                                "source_exhibit_id": str(src_name),
                                "summary": str(raw_subj or ""),
                            }
                        )

            disc_hits = 0
            unseen_hits = 0
            if has_hits:
                hrow = con.execute(
                    """
                    SELECT COUNT(*),
                           SUM(CASE WHEN incapacity_window_unseen_flag THEN 1 ELSE 0 END)
                    FROM ciandlithe_private.email_discovery_hits
                    WHERE case_id = ?
                    """,
                    [cid_s],
                ).fetchone()
                disc_hits = int(hrow[0] or 0) if hrow else 0
                unseen_hits = int(hrow[1] or 0) if hrow else 0
                if disc_hits > 0:
                    modalities.add("discovered_email")

            gaps_days: list[float] = []
            dates_iso.sort()
            for idx in range(1, len(dates_iso)):
                delta_d = (dates_iso[idx] - dates_iso[idx - 1]).total_seconds() / 86400.0
                if delta_d >= 0:
                    gaps_days.append(round(delta_d, 2))
            gaps_days.sort()

            contradictions = detect_date_contradictions(contradiction_events, min_day_delta=14)
            unique_mod_count = len(modalities)
            corroboration_index = round(
                min(1.0, (0.35 * min(1.0, unique_mod_count / 4.0)) + (0.35 * min(1.0, (art_count + disc_hits) / 10.0)) + (0.30 * min(1.0, turn_count / 10.0))),
                3,
            )

            currency, q10, q50, q90 = _compute_quantum_bands(jur_s, track_id, corroboration_index)
            is_ni_landlord = track_id == "ni_tenancy_deposit_and_unlawful_eviction"
            nipso_warn = (
                bool(nipso_overlap_override)
                if nipso_overlap_override is not None
                else (is_ni_landlord and nipso_present_global)
            )
            earliest_event = dates_iso[0].date().isoformat() if dates_iso else "2024-09-01"
            lim_jur = "NI" if jur_s.upper() in {"NI", "UK-NIR", "CROSS_BORDER_NI_ROI"} else "ROI"
            lim_cause = "tenancy_deposit" if is_ni_landlord else "personal_injury"
            lim_info = compute_limitation_deadlines(
                lim_jur,
                earliest_event,
                cause_type=lim_cause,
                incapacity_window_start_iso="2024-09-01" if lim_jur == "NI" else None,
                incapacity_window_end_iso="2025-06-30" if lim_jur == "NI" else None,
                nipso_review_active=nipso_warn,
            )

            est_id = f"est_{hashlib.sha256(f'{cid_s}::{track_id}'.encode('utf-8')).hexdigest()[:16]}"
            est = {
                "estimate_id": est_id,
                "case_id": cid_s,
                "jurisdiction": jur_s,
                "currency": currency,
                "track_id": track_id,
                "artifact_count": art_count,
                "email_turn_count": turn_count,
                "discovered_email_hits": disc_hits,
                "unseen_incapacity_hits": unseen_hits,
                "unique_modalities": unique_mod_count,
                "corroboration_index": corroboration_index,
                "median_response_gap_days": _percentile(gaps_days, 0.50),
                "p90_response_gap_days": _percentile(gaps_days, 0.90),
                "max_silence_gap_days": round(gaps_days[-1], 2) if gaps_days else None,
                "contradiction_count": len(contradictions),
                "timeline_p10_months": round(t_min, 2),
                "timeline_p50_months": round(t_typ, 2),
                "timeline_p90_months": round(t_max, 2),
                "quantum_p10": q10,
                "quantum_p50": q50,
                "quantum_p90": q90,
                "nipso_non_stay_warning": nipso_warn,
                "limitation_summary": lim_info,
                "reference_only": True,
                "analyst_review_required": True,
                "automated_submission_allowed": False,
                "computed_at_utc": now_iso,
            }
            con.execute(
                """
                INSERT OR REPLACE INTO ciandlithe_private.case_statistical_estimates
                (estimate_id, case_id, jurisdiction, currency, track_id,
                 artifact_count, email_turn_count, discovered_email_hits, unseen_incapacity_hits,
                 unique_modalities, corroboration_index,
                 median_response_gap_days, p90_response_gap_days, max_silence_gap_days,
                 contradiction_count,
                 timeline_p10_months, timeline_p50_months, timeline_p90_months,
                 quantum_p10, quantum_p50, quantum_p90,
                 nipso_non_stay_warning, limitation_summary_json,
                 reference_only, analyst_review_required, automated_submission_allowed, computed_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    est["estimate_id"],
                    est["case_id"],
                    est["jurisdiction"],
                    est["currency"],
                    est["track_id"],
                    est["artifact_count"],
                    est["email_turn_count"],
                    est["discovered_email_hits"],
                    est["unseen_incapacity_hits"],
                    est["unique_modalities"],
                    est["corroboration_index"],
                    est["median_response_gap_days"],
                    est["p90_response_gap_days"],
                    est["max_silence_gap_days"],
                    est["contradiction_count"],
                    est["timeline_p10_months"],
                    est["timeline_p50_months"],
                    est["timeline_p90_months"],
                    est["quantum_p10"],
                    est["quantum_p50"],
                    est["quantum_p90"],
                    bool(est["nipso_non_stay_warning"]),
                    json.dumps(lim_info),
                    True,
                    True,
                    False,
                    est["computed_at_utc"],
                ],
            )
            estimates.append(est)

        return {
            "ok": True,
            "cases_estimated": len(estimates),
            "estimates": estimates,
            "reference_only": True,
            "analyst_review_required": True,
            "automated_submission_allowed": False,
            "clearance_zone": "PRIVATE_VAULT",
        }
    finally:
        con.close()


__all__ = [
    "compute_case_statistical_estimates",
    "init_stats_schema",
]
