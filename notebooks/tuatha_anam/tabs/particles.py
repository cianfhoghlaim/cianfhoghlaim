"""Tab 3 — Particles. CIE-Lab color palette translation from reference media to ANAM turquoise."""
from __future__ import annotations

import altair as alt
import marimo as mo
import pandas as pd

from ..helpers import TABLE_ANAM, delta_e, hex_to_rgb, open_db, query_via_lance_scan, rgb_to_lab


def render() -> mo.Html:
    db = open_db()
    anam_df = query_via_lance_scan(db, TABLE_ANAM).to_pandas()
    pts = []
    for _, r in anam_df.iterrows():
        for kind, col in [("Reference Media", "source_color_hex"), ("Tuatha ANAM", "anam_color_hex")]:
            hx = str(r.get(col) or "#18C4B8")
            L, A, B = rgb_to_lab(hex_to_rgb(hx))
            pts.append(
                {
                    "palette_stage": kind,
                    "anam_id": r["anam_id"],
                    "celtic_deity": r["celtic_deity"],
                    "hex": hx,
                    "L": round(L, 2),
                    "A": round(A, 2),
                    "B": round(B, 2),
                    "delta_e_shift": round(delta_e(str(r.get("source_color_hex", "#D93829")), str(r.get("anam_color_hex", "#18C4B8"))), 2),
                }
            )
    df_pts = pd.DataFrame(pts)
    chart = (
        alt.Chart(df_pts)
        .mark_circle(size=160)
        .encode(
            x=alt.X("A:Q", title="CIE-Lab a* (Green <-> Red)"),
            y=alt.Y("B:Q", title="CIE-Lab b* (Blue <-> Yellow)"),
            color=alt.Color("palette_stage:N"),
            tooltip=["anam_id", "celtic_deity", "hex", "L", "A", "B", "delta_e_shift"],
        )
        .properties(title="CIE-Lab Chromatic Shift: Source Media -> Tuatha ANAM Turquoise", width=520, height=300)
    )
    return mo.vstack([mo.md("## CIE-Lab Particle Palette Translation"), mo.ui.altair_chart(chart), mo.ui.table(df_pts, page_size=10)])
