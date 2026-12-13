"""Tab 4 — Join. Cross-source anam_particles_v1 table."""
from __future__ import annotations

import marimo as mo

from ..helpers import TABLE_ANAM, open_db, query_via_lance_scan


def render(deity_filter: list[str] | None = None) -> mo.Html:
    db = open_db()
    df = query_via_lance_scan(db, TABLE_ANAM).to_pandas()
    if deity_filter:
        df = df[df["celtic_deity"].isin(deity_filter)]
    return mo.vstack(
        [
            mo.md("## Cross-Source `anam_particles_v1` Join Table (`CRRA 2000` & `S.I. 567/2021` Non-Expressive TDM)"),
            mo.ui.table(df, page_size=15),
        ]
    )
