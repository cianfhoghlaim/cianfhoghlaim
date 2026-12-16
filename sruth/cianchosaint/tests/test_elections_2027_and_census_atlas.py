"""Tests for Cianchosaint Zone-A 2027-2029 British Isles Electoral & Census Atlas + PR-STV/FPTP Simulator."""
from __future__ import annotations

from pathlib import Path

from sruth.cianchosaint.dlt_sources.cianchosaint.elections_2027 import (
    NI_2027_ASSEMBLY_CONSTITUENCIES,
    NI_2027_LOCAL_COUNCILS,
    build_elections_2027_atlas_bundle,
    simulate_electoral_scenario,
)


def test_all_4_electoral_atlases_seat_totals_and_crosswalk(tmp_path: Path) -> None:
    """NI 2027 (90 MLAs / 462 councillors), Liverpool 2027 (64 wards / 85 seats), ROI GE (174 TDs), England GE (543 seats)."""
    db_path = tmp_path / "british_isles_politics.duckdb"
    geo_dir = tmp_path / "geo"

    # 1. Northern Ireland Combined Polls (6 May 2027)
    ni = build_elections_2027_atlas_bundle(contest_id="ni_2027", db_path=db_path, geo_dir=geo_dir)
    assert ni["ok"] is True
    assert ni["clearance_scope"] == "PUBLIC"
    assert ni["osint_ceiling_enforced"] is True
    assert len(NI_2027_ASSEMBLY_CONSTITUENCIES) == 18
    assert sum(ni["baseline_seat_totals"].values()) == 90
    assert len(NI_2027_LOCAL_COUNCILS) == 11
    assert sum(c["total_seats"] for c in NI_2027_LOCAL_COUNCILS) == 462
    assert len(ni["statistical_unit_crosswalk"]) == 3
    assert Path(ni["geoparquet_path"]).is_file()

    # 2. Liverpool City Council All-Out Election (6 May 2027)
    liv = build_elections_2027_atlas_bundle(contest_id="liverpool_2027", db_path=db_path, geo_dir=geo_dir)
    assert sum(liv["baseline_seat_totals"].values()) == 85
    assert liv["baseline_seat_totals"]["Lab"] == 61
    assert liv["baseline_seat_totals"]["LD"] == 15
    assert sum(f["properties"]["ward_count"] for f in liv["geojson"]["units"]["features"]) == 64

    # 3. Republic of Ireland General Election (43 Constituencies / 174 TDs)
    roi = build_elections_2027_atlas_bundle(contest_id="roi_ge", db_path=db_path, geo_dir=geo_dir)
    assert sum(roi["baseline_seat_totals"].values()) == 174

    # 4. England Westminster General Election (9 ITL1 Regions / 543 Seats)
    eng = build_elections_2027_atlas_bundle(contest_id="england_ge", db_path=db_path, geo_dir=geo_dir)
    assert sum(eng["baseline_seat_totals"].values()) == 543


def test_pr_stv_and_fptp_swing_simulators() -> None:
    """Both PR-STV (NI & ROI) and FPTP (Liverpool & England) simulators conserve seat totals and respond to swings."""
    ni_sim = simulate_electoral_scenario(
        contest_id="ni_2027",
        party_swings={"Alliance": 5.0, "DUP": -5.0},
        transfer_strength=1.2,
    )
    assert ni_sim["ok"] is True
    assert sum(ni_sim["projected_seat_totals"].values()) == 90
    assert ni_sim["projected_seat_totals"]["Alliance"] >= ni_sim["baseline_seat_totals"]["Alliance"]

    liv_sim = simulate_electoral_scenario(
        contest_id="liverpool_2027",
        party_swings={"Lab": -12.0, "LD": 6.0, "Grn": 6.0},
        weight_by_deprivation=True,
    )
    assert sum(liv_sim["projected_seat_totals"].values()) == 85
    assert liv_sim["projected_seat_totals"]["Lab"] < liv_sim["baseline_seat_totals"]["Lab"]

    roi_sim = simulate_electoral_scenario(
        contest_id="roi_ge",
        party_swings={"SF": 4.0, "FF": -4.0},
    )
    assert sum(roi_sim["projected_seat_totals"].values()) == 174

    eng_sim = simulate_electoral_scenario(
        contest_id="england_ge",
        party_swings={"Lab": -10.0, "Ref": 8.0, "Con": 2.0},
    )
    assert sum(eng_sim["projected_seat_totals"].values()) == 543
