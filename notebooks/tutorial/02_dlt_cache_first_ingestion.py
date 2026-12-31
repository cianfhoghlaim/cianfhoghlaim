# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.13.0",
# ]
# ///
"""Step 02 — Cache-First DLT Ingestion & Incremental Cursors."""

import marimo

__generated_with_marimo__ = "0.13.0"
app = marimo.App(width="full")

TUTORIAL_STEP = {
    "step": 2,
    "slug": "dlt_cache_first_ingestion",
    "title": "02 — DLT Cache-First Ingestion",
    "prev_notebook": "01_overview_and_architecture.py",
    "next_notebook": "03_lazypdf_and_structured_extraction.py",
}


@app.cell
def _imports():
    import os

    import marimo as mo

    return mo, os


@app.cell
def _header(mo):
    mo.md(
        """
        # Step 02: Cache-First DLT Ingestion (`USE_LOCAL_SCRAPES`)

        Cianfhoghlaim pipelines follow a **cache-first** DLT convention:
        - Check local snapshot caches (`USE_LOCAL_SCRAPES=1`) before hitting upstream portals.
        - Track an incremental cursor (`updated_at`) so only changed syllabi and circulars re-load.
        - Land normalized tables into DuckDB / DuckLake (`md:cianfhoghlaim`).
        """
    )
    return


@app.cell
def _controls(mo, os):
    default_offline = os.environ.get("USE_LOCAL_SCRAPES", "1") == "1"
    offline_toggle = mo.ui.checkbox(
        value=default_offline,
        label="USE_LOCAL_SCRAPES (offline-safe cache-first mode)",
    )
    cursor_slider = mo.ui.slider(
        start=2023,
        stop=2026,
        step=1,
        value=2024,
        label="Incremental cursor year (>=)",
    )
    mo.hstack([offline_toggle, cursor_slider])
    return cursor_slider, offline_toggle


@app.cell
def _simulate_dlt_resource(cursor_slider, mo, offline_toggle):
    sample_records = [
        {"doc_id": "ncca-lc-cs-2023", "jurisdiction": "IE_NCCA", "subject": "computer_science", "year": 2023, "source": "local_cache"},
        {"doc_id": "ncca-lc-math-2024", "jurisdiction": "IE_NCCA", "subject": "mathematics", "year": 2024, "source": "local_cache"},
        {"doc_id": "ncce-ks4-alg-2025", "jurisdiction": "EN_NCCE", "subject": "computer_science", "year": 2025, "source": "local_cache"},
        {"doc_id": "sqa-higher-cs-2026", "jurisdiction": "SC_SQA", "subject": "computer_science", "year": 2026, "source": "local_cache"},
    ]
    filtered = [r for r in sample_records if r["year"] >= cursor_slider.value]
    mode = "CACHE-FIRST (local snapshot)" if offline_toggle.value else "LIVE-POLL (incremental HTTP)"
    mo.vstack(
        [
            mo.md(f"**Active DLT mode:** `{mode}` — `{len(filtered)}` record(s) emitted for cursor `>= {cursor_slider.value}`."),
            mo.ui.table(filtered, label="Normalized DLT resource batch"),
        ]
    )
    return (filtered,)


@app.cell
def _nav_footer(mo):
    mo.md(
        """
        ---
        **Previous:** `01_overview_and_architecture.py` | **Next:** `marimo edit notebooks/tutorial/03_lazypdf_and_structured_extraction.py`
        """
    )
    return


if __name__ == "__main__":
    app.run()
