"""Shared helpers for the Tuatha ANAM Dashboard notebook tabs (Offline DuckLake + LanceDB)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pyarrow as pa

from notebooks._shared.db import connect_md
from notebooks._shared.subject_notebook_engine import load_anam_media_descriptors

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
LOCAL_LANCE_PATH = os.environ.get("LANCEDB_LOCAL_PATH", str(REPO_ROOT / "storage" / "data" / "lancedb"))
LANCE_URI = os.environ.get("LANCEDB_URI", LOCAL_LANCE_PATH)

TABLE_HADES = "cianfhoghlaim.tuatha.hades.boons"
TABLE_COMIC = "cianfhoghlaim.tuatha.comic.particles"
TABLE_GBA = "cianfhoghlaim.tuatha.gba.magic"
TABLE_ANAM = "cianfhoghlaim.tuatha.anam_particles"


def open_db() -> Any:
    """Open local LanceDB or DuckLake connection safely offline."""
    try:
        import lancedb

        return lancedb.connect(LOCAL_LANCE_PATH)
    except Exception:  # noqa: BLE001
        return None


def query_via_lance_scan(db: Any, table: str) -> pa.Table:
    """Query ANAM / source tables via local DuckLake or synthesized description-only arrow records."""
    conn = connect_md()
    anam_rows = load_anam_media_descriptors(conn)

    if table == TABLE_HADES:
        rows = [
            {
                "boon_id": "hades:athena_divine_strike",
                "god": "Athena",
                "tier": "Epic",
                "slot": "Attack",
                "effect_text": "Your Attack is stronger, and can Deflect.",
                "color_hex": "#E2B714",
                "particle_motion": "arc_deflect_boon_selection_pulse",
                "shippable": False,
                "irish_copyright_basis": "SI_567_2021_Reg4_TDM_NonExpressive",
            },
            {
                "boon_id": "hades:poseidon_tempest_strike",
                "god": "Poseidon",
                "tier": "Rare",
                "slot": "Attack",
                "effect_text": "Your Attack deals more damage and knocks foes away.",
                "color_hex": "#00B4D8",
                "particle_motion": "cresting_wave_knockback_arc",
                "shippable": False,
                "irish_copyright_basis": "SI_567_2021_Reg4_TDM_NonExpressive",
            },
        ]
        return pa.Table.from_pylist(rows)

    if table == TABLE_COMIC:
        rows = [
            {
                "issue_id": "absolute-superman-2024-001",
                "companion_entity_name": "Sol (Sentient Dust of Krypton AI)",
                "formation_state": "ProtectiveBarrier",
                "color_hex": "#D93829",
                "motion_description": "Laminar red-dust mantle coalescing into crystalline shield lattice",
                "shippable": False,
                "irish_copyright_basis": "SI_567_2021_Reg4_TDM_NonExpressive",
            },
            {
                "issue_id": "house-of-x-2019-001",
                "companion_entity_name": "Krakoan Five-Fold Mutant Circuit & Data-Page",
                "formation_state": "OghamGlyphProjection",
                "color_hex": "#F4C430",
                "motion_description": "Radial typographic circuit link & Swiss-grid data hierarchy",
                "shippable": False,
                "irish_copyright_basis": "SI_567_2021_Reg4_TDM_NonExpressive",
            },
        ]
        return pa.Table.from_pylist(rows)

    if table == TABLE_GBA:
        rows = [
            {
                "game": "GoldenSun",
                "djinn_name": "Flint",
                "psynergy_name": "Ragnarok",
                "element": "Venus",
                "color_hex": "#D97706",
                "shippable": False,
                "irish_copyright_basis": "SI_567_2021_Reg4_TDM_NonExpressive",
            }
        ]
        return pa.Table.from_pylist(rows)

    normalized = []
    for r in anam_rows:
        aid = str(r.get("anam_id") or "anam:default:brigid")
        normalized.append(
            {
                "anam_id": aid,
                "source": str(r.get("franchise") or r.get("source") or "media"),
                "source_id": aid.rsplit(":", 1)[0],
                "celtic_deity": str(r.get("celtic_deity") or "Brigid"),
                "formation_state": str(r.get("formation_state") or "ProtectiveBarrier"),
                "source_color_hex": str(r.get("source_color_hex") or "#D93829"),
                "anam_color_hex": str(r.get("anam_color_hex") or "#18C4B8"),
                "anam_motion": str(r.get("anam_motion") or "laminar_swarm"),
                "bias_mode": str(r.get("bias_mode") or "balanced"),
                "description_en": str(r.get("description_en") or ""),
                "irish_copyright_basis": str(r.get("irish_copyright_basis") or "SI_567_2021_Reg4_TDM_NonExpressive"),
                "shippable": False,
            }
        )
    return pa.Table.from_pylist(normalized)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (24, 196, 184)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    """sRGB -> CIE-Lab (D65). Used by the color scatter plot."""
    r, g, b = (c / 255.0 for c in rgb)

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    rl, gl, bl = lin(r), lin(g), lin(b)
    x = (rl * 0.4124564 + gl * 0.3575761 + bl * 0.1804375) / 0.95047
    y = rl * 0.2126729 + gl * 0.7151522 + bl * 0.0721750
    z = (rl * 0.0193339 + gl * 0.1191920 + bl * 0.9503041) / 1.08883

    def f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t) + (16.0 / 116.0)

    L = 116.0 * f(y) - 16.0
    A = 500.0 * (f(x) - f(y))
    B = 200.0 * (f(y) - f(z))
    return L, A, B


def delta_e(c1: str, c2: str) -> float:
    """CIE76 delta-E between two #RRGGBB colors."""
    L1, a1, b1 = rgb_to_lab(hex_to_rgb(c1))
    L2, a2, b2 = rgb_to_lab(hex_to_rgb(c2))
    return ((L1 - L2) ** 2 + (a1 - a2) ** 2 + (b1 - b2) ** 2) ** 0.5
