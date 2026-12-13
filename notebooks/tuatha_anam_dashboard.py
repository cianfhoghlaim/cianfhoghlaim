# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "marimo>=0.13.0",
#   "duckdb>=1.5.5",
#   "pyarrow>=16.0.0",
#   "pandas>=2.2.0",
#   "altair>=5.0.0",
# ]
# ///
"""notebooks/tuatha_anam_dashboard.py — Cross-media ANAM Spirit & Sol Particle Design Dashboard."""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="wide", app_title="Tuatha ANAM & Media-Intel Dashboard")


@app.cell
def _intro():
    import marimo as mo

    from notebooks.tuatha_anam.tabs import boons, join, particles, sol_progression, sources

    mo.md(
        """
        # 🜂 Tuatha ANAM & Media-Intel Design Surface

        Strictly description-only (`provenance.shippable = False`) under the **Republic of Ireland Copyright and Related Rights Act 2000** & **S.I. No. 567/2021 (EU DSM TDM)**.
        """
    )
    return boons, join, mo, particles, sol_progression, sources


@app.cell
def _tab_switcher(boons, join, mo, particles, sol_progression, sources):
    tabs = mo.ui.tabs(
        {
            "1. Sources & Copyright": sources.render(),
            "2. Hades Boons -> LOs": boons.render(),
            "3. CIE-Lab Particle Palette": particles.render(),
            "4. ANAM Join Table": join.render(),
            "5. Sol Companion & Progression": sol_progression.render(),
        }
    )
    tabs
    return (tabs,)


if __name__ == "__main__":
    app.run()
