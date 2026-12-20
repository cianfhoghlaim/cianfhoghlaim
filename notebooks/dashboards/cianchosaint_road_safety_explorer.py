"""Reactive Marimo Dashboard — CIANCHOSAINT Road-Safety, License-Plate & HMGCC Vehicle Explorer.

Supports interactive Date Range (`since_date`), Locality (`Bangor`, `Co. Down`, etc.),
and Registration Plate / Lighting Anomaly filtering over the local DuckDB lakehouse.

Launch interactively:
    .venv/bin/marimo edit notebooks/dashboards/cianchosaint_road_safety_explorer.py
"""
import marimo

__generated_with = "0.14.0"
app = marimo.App(width="full")


@app.cell
def _():
    from pathlib import Path

    import duckdb
    import marimo as mo

    vault_dir = Path("/Users/cianmacandeisigh/dev/stedding/chosaint_vault/road_safety")
    db_path = vault_dir / "cianchosaint_road_lakehouse.duckdb"
    return Path, db_path, duckdb, mo, vault_dir


@app.cell
def _(mo):
    since_input = mo.ui.text(value="2026-10-30", label="Since Date (YYYY-MM-DD)")
    locality_input = mo.ui.text(value="Bangor", label="Locality Filter (e.g. Bangor, Down, Belfast)")
    plate_input = mo.ui.text(value="", label="Plate Substring Filter")
    only_strict_plates = mo.ui.checkbox(value=True, label="Confirmed NI / ROI / GB Plates Only")
    mo.hstack([since_input, locality_input, plate_input, only_strict_plates])
    return locality_input, only_strict_plates, plate_input, since_input


@app.cell
def _(Path, mo):
    import importlib.util
    import sys

    _repo_root = Path(__file__).resolve().parents[2]
    _rs_dir = _repo_root / "sruth" / "cianchosaint" / "dlt_sources" / "road_safety"

    def _load_pure(mod_name: str, file_name: str):
        if mod_name in sys.modules:
            return sys.modules[mod_name]
        spec = importlib.util.spec_from_file_location(mod_name, _rs_dir / file_name)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = mod
        spec.loader.exec_module(mod)
        return mod

    phys_mod = _load_pure("_marimo_road_physics", "road_physics.py")
    mask_mod = _load_pure("_marimo_structural_mask", "structural_mask.py")
    risk_mod = _load_pure("_marimo_risk_scoring", "risk_scoring.py")

    sim_speed_kmh = mo.ui.slider(30, 120, step=5, value=80, label="Approach Speed (km/h)")
    sim_grade_pct = mo.ui.slider(-10.0, 10.0, step=0.5, value=-6.0, label="Longitudinal Grade (%)")
    sim_surface = mo.ui.dropdown(
        options={"Dry Asphalt (μ=0.72)": "dry", "Wet Asphalt (μ=0.41)": "wet", "Black Ice (μ=0.12)": "black_ice"},
        value="Wet Asphalt (μ=0.41)",
        label="Surface Condition",
    )
    sim_reaction_s = mo.ui.dropdown(
        options={"Alert Driver (1.5 s)": "1.5", "Impaired / HHC (2.2 s)": "2.2"},
        value="Impaired / HHC (2.2 s)",
        label="Perception-Reaction Time",
    )
    sim_vehicle = mo.ui.dropdown(
        options={"Passenger Car (1.4t, 0.10 s brake lag)": "car", "44t Articulated HGV (0.45 s air-brake lag)": "hgv"},
        value="44t Articulated HGV (0.45 s air-brake lag)",
        label="Vehicle Class",
    )
    sim_bend_radius_m = mo.ui.slider(50, 300, step=10, value=150, label="Bend Radius (m, -2.5% adverse camber)")
    sim_jurisdiction = mo.ui.dropdown(
        options={"IE (ROI — direct Red → Green)": "IE", "NI (2.0 s Red + Amber)": "NI", "ENG (2.0 s Red + Amber)": "ENG"},
        value="NI (2.0 s Red + Amber)",
        label="Jurisdiction / Signal Phasing",
    )
    sim_bridge_deck = mo.ui.checkbox(value=False, label="Structure / Bridge Deck Mask (OSM or DSM-DTM > 3.5 m)")
    return (
        mask_mod,
        phys_mod,
        risk_mod,
        sim_bend_radius_m,
        sim_bridge_deck,
        sim_grade_pct,
        sim_jurisdiction,
        sim_reaction_s,
        sim_speed_kmh,
        sim_surface,
        sim_vehicle,
    )


@app.cell
def _(db_path, duckdb, locality_input, mo, only_strict_plates, plate_input, since_input):
    if not db_path.exists():
        status_banner = mo.md(
            "### Road-Safety Vault Not Yet Hydrated\n"
            "Run `PYTHONPATH=. .venv/bin/python sruth/cianchosaint/scripts/road_safety_hydrate.py "
            "--all --optical-only --since 2026-10-30 --area ards-north-down "
            "--case-study bangor_co_down_since_2026_10_30` first."
        )
        tables_data = {}
    else:
        con = duckdb.connect(str(db_path), read_only=True)
        try:
            tables_data = {}
            for tbl in (
                "photo_library_catalog",
                "road_media_manifest",
                "road_vehicle_observations",
                "road_sequence_kinematics",
                "road_repeat_plates_ledger",
                "hmgcc_vehicle_dataset_records",
            ):
                try:
                    cur = con.execute(f"SELECT * FROM road_safety.{tbl} LIMIT 5000")
                    cols = [d[0] for d in cur.description]
                    tables_data[tbl] = [dict(zip(cols, r, strict=False)) for r in cur.fetchall()]
                except Exception:
                    tables_data[tbl] = []
        finally:
            con.close()

        since_val = since_input.value.strip()
        loc_val = locality_input.value.strip().lower()
        plate_val = plate_input.value.strip().upper().replace(" ", "").replace("-", "")

        obs_filtered = []
        for r in tables_data.get("road_vehicle_observations", []):
            if since_val and str(r.get("capture_timestamp_utc") or "") < since_val:
                continue
            if loc_val and loc_val not in str(r.get("locality_hint") or "").lower():
                continue
            if only_strict_plates.value and r.get("plate_format") not in {"UK_NI", "IE_ROI", "UK_GB"}:
                continue
            if plate_val and plate_val not in str(r.get("plate_text_normalized") or "").upper():
                continue
            obs_filtered.append(r)

        plates_filtered = []
        for r in tables_data.get("road_repeat_plates_ledger", []):
            if only_strict_plates.value and r.get("plate_format") not in {"UK_NI", "IE_ROI", "UK_GB"}:
                continue
            if loc_val and loc_val not in str(r.get("localities_json") or "").lower():
                continue
            if plate_val and plate_val not in str(r.get("plate_key") or "").upper():
                continue
            plates_filtered.append(r)

        tables_data["obs_filtered"] = obs_filtered
        tables_data["plates_filtered"] = plates_filtered

        status_banner = mo.md(
            f"### CIANCHOSAINT Multi-City Road-Safety & Photo Catalog Explorer (`{db_path}`)\n"
            f"- **First-Pass Multi-City Catalog Rows**: `{len(tables_data.get('photo_library_catalog', []))}`\n"
            f"- **Triaged Media Bundles**: `{len(tables_data.get('road_media_manifest', []))}`\n"
            f"- **Filtered Vehicle & Plate Observations**: `{len(obs_filtered)}` (of `{len(tables_data.get('road_vehicle_observations', []))}` total)\n"
            f"- **Filtered Distinct Plates**: `{len(plates_filtered)}`\n"
            f"- **Multi-Frame Kinematic Pairs**: `{len(tables_data.get('road_sequence_kinematics', []))}`\n"
            f"- **HMGCC TRL-6 Vehicle Dataset Records**: `{len(tables_data.get('hmgcc_vehicle_dataset_records', []))}`"
        )
    status_banner
    return status_banner, tables_data


@app.cell
def _(
    mask_mod,
    mo,
    phys_mod,
    risk_mod,
    sim_bend_radius_m,
    sim_bridge_deck,
    sim_grade_pct,
    sim_jurisdiction,
    sim_reaction_s,
    sim_speed_kmh,
    sim_surface,
    sim_vehicle,
    tables_data,
):
    _mu_map = {"dry": 0.72, "wet": 0.41, "black_ice": 0.12}
    _speed = float(sim_speed_kmh.value)
    _grade = float(sim_grade_pct.value)
    _mu = _mu_map.get(str(sim_surface.value), 0.41)
    _reaction = float(sim_reaction_s.value)
    _is_hgv = str(sim_vehicle.value) == "hgv"
    _radius = float(sim_bend_radius_m.value)
    _jur = str(sim_jurisdiction.value)

    _stop = phys_mod.compute_stopping_distance(
        speed_kmh=_speed,
        grade_pct=0.0 if sim_bridge_deck.value else _grade,
        mu_surface=_mu,
        reaction_time_s=_reaction,
        is_hgv=_is_hgv,
    )
    _camber_skid_kmh = phys_mod.compute_adverse_camber_skid_speed_kmh(
        radius_m=_radius,
        superelevation=-0.025,
        side_friction_f=0.22 if str(sim_surface.value) == "wet" else (0.08 if str(sim_surface.value) == "black_ice" else 0.35),
    )
    _ke_hgv = phys_mod.compute_kinetic_energy_kj(mass_kg=44_000.0, speed_kmh=80.0)
    _ke_car = phys_mod.compute_kinetic_energy_kj(mass_kg=1_400.0, speed_kmh=100.0)
    _ke_mult = phys_mod.compute_hgv_energy_multiplier(hgv_speed_kmh=80.0, car_speed_kmh=100.0)
    _dilemma = phys_mod.compute_amber_dilemma_zone(
        speed_kmh=_speed,
        mu_surface=_mu,
        reaction_time_s=_reaction,
        grade_pct=0.0 if sim_bridge_deck.value else _grade,
        jurisdiction=_jur,
    )
    _nilsson_surge = phys_mod.compute_nilsson_fatal_risk_ratio(
        speed_actual=_speed * 1.5,
        speed_baseline=_speed,
    )
    _deck_flag = mask_mod.is_lidar_elevated_deck(
        dtm_elev_m=10.0,
        dsm_elev_m=14.2 if sim_bridge_deck.value else 10.5,
    )
    _overrun_norm = min(1.0, max(_stop.total_stopping_m / 180.0, _speed / max(_camber_skid_kmh, 1.0) - 0.5))
    _score = risk_mod.compute_expected_road_harm_score(
        risk_mod.RoadHarmFactorInputs(
            h3_res9="89186182c4fffff",
            valid_ts="2026-12-20T21:00:00Z",
            jurisdiction=_jur,
            exposure_hgv_ke_norm=0.95 if _is_hgv else 0.45,
            kinematic_overrun_norm=_overrun_norm,
            disruption_norm=0.35,
            temporal_cohort_norm=0.80 if _reaction >= 2.0 else 0.45,
            hospital_travel_minutes=22.0,
        )
    )

    _sim_panel = mo.vstack(
        [
            mo.md(
                "#### Interactive Road Physics & `H3_HEXAGON` Risk Simulator (Zero Vault DB Required)\n"
                "Uses pure `road_physics.py`, `structural_mask.py`, and `risk_scoring.py` — "
                "zero PII, zero external network calls."
            ),
            mo.hstack([sim_speed_kmh, sim_grade_pct, sim_bend_radius_m]),
            mo.hstack([sim_surface, sim_reaction_s, sim_vehicle]),
            mo.hstack([sim_jurisdiction, sim_bridge_deck]),
            mo.md(
                f"| Metric | Value | Notes |\n"
                f"|---|---|---|\n"
                f"| **Total Stopping Distance** | `{_stop.total_stopping_m:.2f} m` | Brake lag `{_stop.brake_lag_s:.2f} s`, effective `μ={_stop.mu_effective:.3f}` |\n"
                f"| **Adverse-Camber Wet Skid Speed** | `{_camber_skid_kmh:.2f} km/h` | DMRB CD 109 (`R={_radius:.0f} m`, `-2.5%` crown) |\n"
                f"| **44t HGV vs 1.4t Car KE** | `{_ke_hgv:,.1f} kJ` vs `{_ke_car:,.1f} kJ` | **`{_ke_mult:.1f}×`** lethality multiplier (80 vs 100 km/h) |\n"
                f"| **3.0 s Amber Dilemma Zone** | `{_dilemma.dilemma_zone_width_m:.2f} m` | Phasing: `{_dilemma.signal_phasing_mode}` |\n"
                f"| **Nilsson +50% Speed Surge** | **`{_nilsson_surge:.2f}×`** | Fatal risk multiplier (`(v₂/v₁)⁴`) |\n"
                f"| **LiDAR Deck Mask Active** | `{_deck_flag}` | `DSM - DTM > 3.5 m` or OSM structure override |\n"
                f"| **5-Factor H3 Road-Harm Score** | **`{_score.expected_road_harm_score:.3f}`** (`{_score.risk_band}`) | Scope: `{_score.entity_scope}` (zero PII) |"
            ),
        ]
    )

    tabs = mo.ui.tabs(
        {
            "0. Multi-City Library Catalog": mo.ui.table(
                tables_data.get("photo_library_catalog", [])[:1000]
            ),
            "1. Filtered Plates & Illegal Lighting": mo.ui.table(
                tables_data.get("obs_filtered", [])
            ),
            "2. Repeat-Plate Watchlist": mo.ui.table(
                tables_data.get("plates_filtered", [])
            ),
            "3. Multi-Frame Kinematics": mo.ui.table(
                tables_data.get("road_sequence_kinematics", [])
            ),
            "4. Full Manifest & HMGCC Dataset": mo.vstack(
                [
                    mo.md("#### Triaged Media Manifest"),
                    mo.ui.table(tables_data.get("road_media_manifest", [])[:500]),
                    mo.md("#### HMGCC Co-Creation (May 2025) Offline TRL-6 Vehicle Parts Dataset"),
                    mo.ui.table(tables_data.get("hmgcc_vehicle_dataset_records", [])[:500]),
                ]
            ),
            "5. Road Physics & H3 Risk Simulator": _sim_panel,
        }
    )
    tabs
    return (tabs,)


if __name__ == "__main__":
    app.run()
