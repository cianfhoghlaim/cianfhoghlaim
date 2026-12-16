# /// script
# requires-python = ">=3.12"
# dependencies = ["marimo>=0.20.0", "duckdb>=1.2.0", "pandas"]
# ///

"""Túatha Dual-World Historical Éire & British Isles Syllabus Atlas — Reactive Marimo Companion.

Explores the 4 historical & spiritual eras of Ireland (Sídhe Royal Mounds, Leath Cuinn & Leath Mogha
along the Esker Riada, Early Medieval Kingdoms incl. Aileach, Uí Liatháin, Déisi Muman, Dál gCais &
Connachta, and High Medieval Overkingdoms) paired with modern British Isles syllabi & Gate-G7 provenance.

Run with:
    .venv/bin/marimo edit notebooks/43_tuatha_historical_and_syllabus_atlas.py
"""
import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full", app_title="Túatha Dual-World Historical Éire & Syllabus Atlas")


@app.cell
def imports():
    import sys
    from pathlib import Path

    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parent.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from sruth.tuatha.tuatha.geospatial.historical_ireland_atlas import (
        ERA_METADATA,
        build_tuatha_historical_atlas_bundle,
    )

    return ERA_METADATA, build_tuatha_historical_atlas_bundle, mo, pd


@app.cell
def controls(ERA_METADATA, mo):
    era_selector = mo.ui.dropdown(
        options={e["label"]: e["era_id"] for e in ERA_METADATA},
        value="Era 2 · Early Medieval Kingdoms & Túatha (Aileach · Uí Liatháin · Déisi)",
        label="Historical Era of Éire",
    )
    world_selector = mo.ui.dropdown(
        options=["dual", "ancient", "syllabus"],
        value="dual",
        label="World Mode",
    )
    mo.vstack(
        [
            mo.md(
                "# Túatha Dual-World Geospatial Atlas (Modern Syllabi ↔ Historical Éire)\n"
                "Backed by DuckDB `spatial`, GeoParquet (`tuatha_historical_polities.parquet`), and "
                "`packages/codeolas/catalog/tuatha_history.yaml` (CC-BY-SA-4.0 Wikipedia)."
            ),
            mo.hstack([era_selector, world_selector]),
        ]
    )
    return era_selector, world_selector


@app.cell
def atlas_tables(build_tuatha_historical_atlas_bundle, era_selector, mo, pd, world_selector):
    bundle = build_tuatha_historical_atlas_bundle(
        era_id=era_selector.value,
        world_mode=world_selector.value,
        persist_geoparquet=False,
    )
    polities_df = pd.DataFrame([f["properties"] for f in bundle["geojson"]["historical_polities"]["features"]])
    seats_df = pd.DataFrame([f["properties"] for f in bundle["geojson"]["royal_seats"]["features"]])
    syllabi_df = pd.DataFrame([f["properties"] for f in bundle["geojson"]["modern_syllabi"]["features"]])

    mo.ui.tabs(
        {
            f"1. Historical Polities ({len(polities_df)})": mo.ui.table(polities_df, selection=None),
            f"2. Royal Seats & Sídhe ({len(seats_df)})": mo.ui.table(seats_df, selection=None),
            f"3. Modern British Isles Syllabi ({len(syllabi_df)})": mo.ui.table(syllabi_df, selection=None),
        }
    )
    return (bundle,)


if __name__ == "__main__":
    app.run()
