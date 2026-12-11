"""Reactive Marimo Dashboard — CIANCHOSAINT Road-Safety, License-Plate & HMGCC Vehicle Explorer.

Launch interactively:
    uv run marimo edit notebooks/dashboards/cianchosaint_road_safety_explorer.py
"""
import marimo

__generated_with = "0.14.0"
app = marimo.App(width="full")


@app.cell
def _():
    import json
    from pathlib import Path

    import duckdb
    import marimo as mo

    vault_dir = Path("/Users/cianmacandeisigh/dev/stedding/chosaint_vault/road_safety")
    db_path = vault_dir / "cianchosaint_road_lakehouse.duckdb"
    return Path, db_path, duckdb, json, mo, vault_dir


@app.cell
def _(db_path, duckdb, mo):
    if not db_path.exists():
        status_banner = mo.md(
            "### Road-Safety Vault Not Yet Hydrated\n"
            "Run `uv run python sruth/cianchosaint/scripts/road_safety_hydrate.py --sample 100` first."
        )
        tables_data = {}
    else:
        con = duckdb.connect(str(db_path), read_only=True)
        try:
            tables_data = {}
            for tbl in (
                "road_media_manifest",
                "road_vehicle_observations",
                "road_sequence_kinematics",
                "road_repeat_plates_ledger",
                "hmgcc_vehicle_dataset_records",
            ):
                try:
                    cur = con.execute(f"SELECT * FROM road_safety.{tbl} LIMIT 500")
                    cols = [d[0] for d in cur.description]
                    tables_data[tbl] = [dict(zip(cols, r)) for r in cur.fetchall()]
                except Exception:
                    tables_data[tbl] = []
        finally:
            con.close()
        status_banner = mo.md(
            f"### CIANCHOSAINT Road-Safety & HMGCC Vehicle Lakehouse (`{db_path}`)\n"
            f"- **Triaged Media Bundles**: `{len(tables_data.get('road_media_manifest', []))}`\n"
            f"- **Vehicle & Lighting Observations**: `{len(tables_data.get('road_vehicle_observations', []))}`\n"
            f"- **Multi-Frame Kinematic Pairs**: `{len(tables_data.get('road_sequence_kinematics', []))}`\n"
            f"- **Distinct Plates in Repeat Ledger**: `{len(tables_data.get('road_repeat_plates_ledger', []))}`\n"
            f"- **HMGCC Co-Creation TRL-6 Vehicle Dataset Records**: `{len(tables_data.get('hmgcc_vehicle_dataset_records', []))}`"
        )
    status_banner
    return status_banner, tables_data


@app.cell
def _(mo, tables_data):
    tabs = mo.ui.tabs(
        {
            "1. 41 GB Export Triage": mo.ui.table(tables_data.get("road_media_manifest", [])),
            "2. Plates & Illegal Lighting": mo.ui.table(
                tables_data.get("road_vehicle_observations", [])
            ),
            "3. Multi-Frame Kinematics": mo.ui.table(
                tables_data.get("road_sequence_kinematics", [])
            ),
            "4. Force Watchlist & HMGCC Dataset": mo.vstack(
                [
                    mo.md("#### Repeat-Plate Longitudinal Watchlist (PSNI / Garda / Met)"),
                    mo.ui.table(tables_data.get("road_repeat_plates_ledger", [])),
                    mo.md("#### HMGCC Co-Creation (May 2025) Offline TRL-6 Vehicle Parts Dataset"),
                    mo.ui.table(tables_data.get("hmgcc_vehicle_dataset_records", [])),
                ]
            ),
        }
    )
    tabs
    return (tabs,)


if __name__ == "__main__":
    app.run()
