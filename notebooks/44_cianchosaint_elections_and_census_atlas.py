# /// script
# requires-python = ">=3.12"
# dependencies = ["marimo>=0.20.0", "duckdb>=1.2.0", "pandas"]
# ///

"""Cianchosaint Zone-A 2027-2029 British Isles Electoral, Census & STV/FPTP Simulator — Marimo Companion.

Covers:
  - Northern Ireland Combined Polls (6 May 2027 — 18 Assembly Constituencies / 90 MLAs + 11 Councils / 462 Seats)
  - Liverpool City Council All-Out Election (6 May 2027 — 64 LGBCE Wards / 85 Seats + ONS LSOA/IMD)
  - Republic of Ireland Next General Election (43 Dáil Constituencies / 174 TDs · PR-STV)
  - England / UK Next Westminster General Election (543 English Seats across 9 ITL1 Regions · FPTP)

Run with:
    .venv/bin/marimo edit notebooks/44_cianchosaint_elections_and_census_atlas.py
"""
import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full", app_title="Cianchosaint 2027-2029 Electoral & Census Atlas")


@app.cell
def imports():
    import sys
    from pathlib import Path

    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parent.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from sruth.cianchosaint.dlt_sources.cianchosaint.elections_2027 import (
        CONTEST_CATALOG,
        build_elections_2027_atlas_bundle,
        simulate_electoral_scenario,
    )

    return CONTEST_CATALOG, build_elections_2027_atlas_bundle, mo, pd, simulate_electoral_scenario


@app.cell
def controls(CONTEST_CATALOG, mo):
    contest_dd = mo.ui.dropdown(
        options={c["title"]: c["contest_id"] for c in CONTEST_CATALOG},
        value="Northern Ireland Combined Polls (Thursday, 6 May 2027)",
        label="Electoral Contest",
    )
    transfer_slider = mo.ui.slider(0.5, 1.4, value=1.0, step=0.1, label="PR-STV Transfer Efficiency")
    dep_weight_cb = mo.ui.checkbox(value=False, label="Weight Swing by Census Deprivation (NIMDM / IMD / Pobal HP)")
    swing_p1 = mo.ui.slider(-15.0, 15.0, value=0.0, step=0.5, label="Primary Party Swing (%)")
    swing_p2 = mo.ui.slider(-15.0, 15.0, value=0.0, step=0.5, label="Challenger Party Swing (%)")

    mo.vstack(
        [
            mo.md(
                "# Cianchosaint Zone-A 2027-2029 Electoral & Statistical-Geography Atlas\n"
                "Non-partisan DuckDB `spatial` + PR-STV / FPTP swing simulator (`ClearanceScope.PUBLIC`, `osint_ceiling_enforced = True`)."
            ),
            mo.hstack([contest_dd, transfer_slider, dep_weight_cb]),
            mo.hstack([swing_p1, swing_p2]),
        ]
    )
    return contest_dd, dep_weight_cb, swing_p1, swing_p2, transfer_slider


@app.cell
def simulate_and_display(
    build_elections_2027_atlas_bundle,
    contest_dd,
    dep_weight_cb,
    mo,
    pd,
    simulate_electoral_scenario,
    swing_p1,
    swing_p2,
    transfer_slider,
):
    bundle = build_elections_2027_atlas_bundle(contest_id=contest_dd.value, persist_geoparquet=False)
    parties = bundle["contest"]["parties"]
    swings = {parties[0]: swing_p1.value, parties[1]: swing_p2.value}
    sim = simulate_electoral_scenario(
        contest_id=contest_dd.value,
        party_swings=swings,
        transfer_strength=transfer_slider.value,
        weight_by_deprivation=dep_weight_cb.value,
    )

    totals_df = pd.DataFrame(
        [
            {
                "Party": p,
                "Baseline Seats": sim["baseline_seat_totals"].get(p, 0),
                "Projected Seats": sim["projected_seat_totals"].get(p, 0),
                "Delta": sim["seat_deltas"].get(p, 0),
            }
            for p in sorted(sim["projected_seat_totals"], key=lambda k: sim["projected_seat_totals"][k], reverse=True)
        ]
    )
    units_df = pd.DataFrame(sim["unit_results"])
    crosswalk_df = pd.DataFrame(bundle["statistical_unit_crosswalk"])

    mo.ui.tabs(
        {
            "1. Seat Projection": mo.ui.table(totals_df, selection=None),
            f"2. Constituencies / Ward Clusters ({len(units_df)})": mo.ui.table(units_df, selection=None),
            "3. Statistical-Unit Crosswalk (CSO vs NISRA vs ONS)": mo.ui.table(crosswalk_df, selection=None),
        }
    )
    return bundle, sim


if __name__ == "__main__":
    app.run()
