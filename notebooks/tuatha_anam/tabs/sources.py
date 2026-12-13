"""Tab 1 — Sources. Per-source capture health & Irish CRRA 2000 / S.I. 567/2021 compliance."""
from __future__ import annotations

import marimo as mo

from ..helpers import TABLE_ANAM, TABLE_COMIC, TABLE_GBA, TABLE_HADES, open_db, query_via_lance_scan


def render() -> mo.Html:
    db = open_db()
    counts = {}
    for label, tbl in [
        ("Hades / Hades II Boons", TABLE_HADES),
        ("Comic Particles (DC Absolute Superman Sol + Marvel Hickman)", TABLE_COMIC),
        ("Retro GBA Homage (Golden Sun Djinn)", TABLE_GBA),
        ("Joined ANAM Spirit Descriptors (incl. Avatar Aang Arc)", TABLE_ANAM),
    ]:
        t = query_via_lance_scan(db, tbl)
        counts[label] = len(t)

    rows = "\n".join(f"| {lbl} | {val} | `False` | `SI_567_2021_Reg4_TDM_NonExpressive` |" for lbl, val in counts.items())
    return mo.md(
        f"""
## Sources & Republic of Ireland Copyright Audit

| Source Family | Row Count | `shippable` | Statutory Basis (`CRRA 2000` / `S.I. No. 567/2021`) |
|:--|--:|:--:|:--|
{rows}

> **Zero-Pixel Invariant**: No source thumbnails, comic panels, animation cels, or game sprites are stored in LanceDB or DuckLake. Only non-expressive kinematic, progression, and CIE-Lab color descriptions flow into Tuatha's original `ANAM` shaders.
        """
    )
