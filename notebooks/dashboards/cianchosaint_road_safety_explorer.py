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
def _(mo, tables_data):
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
        }
    )
    tabs
    return (tabs,)


if __name__ == "__main__":
    app.run()
