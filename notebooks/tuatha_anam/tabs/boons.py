"""Tab 2 — Boons. Searchable table of Hades boons -> Tuatha ANAM mapping."""
from __future__ import annotations

import marimo as mo
import pandas as pd

from ..helpers import TABLE_ANAM, TABLE_HADES, open_db, query_via_lance_scan


def render() -> mo.Html:
    db = open_db()
    boons_df = query_via_lance_scan(db, TABLE_HADES).to_pandas()
    anam_df = query_via_lance_scan(db, TABLE_ANAM).to_pandas()
    joined = pd.merge(
        boons_df,
        anam_df[["source_id", "celtic_deity", "anam_color_hex", "anam_motion"]],
        left_on="boon_id",
        right_on="source_id",
        how="left",
    )
    return mo.vstack(
        [
            mo.md("## Hades Boon Mechanics -> Tuatha Learning-Outcome Boon Economy (`shippable=False`)"),
            mo.ui.table(joined, page_size=10),
        ]
    )
