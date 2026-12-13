"""Tab 5 — Sol (Dust of Krypton) Companion & Longitudinal Character Progression (Avatar / Hickman)."""
from __future__ import annotations

import marimo as mo
import pandas as pd

from notebooks._shared.subject_notebook_engine import load_anam_media_descriptors


def render() -> mo.Html:
    rows = load_anam_media_descriptors()
    df = pd.DataFrame(rows)
    return mo.vstack(
        [
            mo.md(
                """
## Sol (Dust of Krypton) AI Companion & Multi-Arc Character Progression

Maps non-expressive particle swarm kinematics and mastery progression arcs into Tuatha's `ANAM` spirit companion:
- **DC *Absolute Superman* (`Sol`)**: Sentient particle mantle transitioning across `AmbientCloak -> ProtectiveBarrier -> KineticSwarm -> OghamGlyphProjection`.
- **Marvel *Jonathan Hickman Saga***: Cooperative multi-node synergy circuits & Swiss-grid data-page infographic layouts.
- ***Avatar: The Last Airbender* (`Aang`)**: Multi-book mastery rings (`Novice -> Apprentice -> Practitioner -> Master`).
                """
            ),
            mo.ui.table(df, page_size=10),
        ]
    )
