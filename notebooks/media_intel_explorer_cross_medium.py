# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "pandas>=2.2.0", "altair>=5.0.0"]
# ///
"""media_intel_explorer_cross_medium — Live Cross-Medium Power Kinematics & Palette Consistency Explorer."""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="wide", app_title="Media-Intel Explorer — Cross-Medium")


@app.cell
def _setup():
    import altair as alt
    import marimo as mo
    import pandas as pd

    from notebooks._shared.subject_notebook_engine import load_anam_media_descriptors
    from notebooks.tuatha_anam.helpers import delta_e

    rows = load_anam_media_descriptors()
    return alt, delta_e, mo, pd, rows


@app.cell
def _view(alt, delta_e, mo, pd, rows):
    matrix = []
    for r in rows:
        src_hex = str(r.get("source_color_hex") or "#D93829")
        anam_hex = str(r.get("anam_color_hex") or "#18C4B8")
        matrix.append(
            {
                "franchise": r.get("franchise"),
                "celtic_deity": r.get("celtic_deity"),
                "formation_state": r.get("formation_state"),
                "anam_motion": r.get("anam_motion"),
                "chromatic_delta_e": round(delta_e(src_hex, anam_hex), 2),
                "copyright_basis": r.get("irish_copyright_basis"),
                "shippable": bool(r.get("shippable", False)),
            }
        )
    df = pd.DataFrame(matrix)
    chart = (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("franchise:N", title="Reference Media Class"),
            y=alt.Y("chromatic_delta_e:Q", title="CIE76 Delta-E Shift to ANAM Palette"),
            color=alt.Color("celtic_deity:N"),
            tooltip=["franchise", "celtic_deity", "formation_state", "chromatic_delta_e", "copyright_basis"],
        )
        .properties(title="Cross-Medium Chromatic Translation Distance to Tuatha ANAM Turquoise", width=620, height=260)
    )
    mo.vstack(
        [
            mo.md(
                "# Media-Intel Explorer — Cross-Medium Kinematics & Chromatic Translation  \n"
                "Compares non-expressive particle motion and CIE-Lab colour distance across **DC *Absolute Superman* (`Sol`)**, "
                "**Marvel *Jonathan Hickman Saga***, ***Avatar: The Last Airbender* (`Aang`)**, and ***Hades*** (`shippable=False`)."
            ),
            mo.ui.altair_chart(chart),
            mo.ui.table(df, page_size=10),
        ]
    )
    return chart, df


if __name__ == "__main__":
    app.run()
