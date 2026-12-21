"""Canonical 8-subnation British Isles & Awarding-Body Theming Registry."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import color
from .color import delta_e, hex_to_rgb, is_valid_hex, rgb_to_lab

THEMES_DIR = Path(__file__).resolve().parent / "themes"
CANONICAL_SUBNATION_SLUGS: dict[str, str] = {
    "ie": "republic_of_ireland",
    "eng": "england",
    "ni": "northern_ireland",
    "sct": "scotland",
    "wls": "wales",
    "im": "isle_of_man",
    "je": "jersey",
    "gg": "guernsey",
}


def list_theme_names() -> list[str]:
    return sorted(p.stem for p in THEMES_DIR.glob("*.json"))


def load_theme(name: str) -> dict[str, Any]:
    slug = CANONICAL_SUBNATION_SLUGS.get(name, name)
    for candidate in (THEMES_DIR / f"{name}.json", THEMES_DIR / f"{slug}.json"):
        if candidate.exists():
            return json.loads(candidate.read_text(encoding="utf-8"))
    raise KeyError(f"Unknown theme: {name}")


__all__ = [
    "CANONICAL_SUBNATION_SLUGS",
    "THEMES_DIR",
    "color",
    "delta_e",
    "hex_to_rgb",
    "is_valid_hex",
    "list_theme_names",
    "load_theme",
    "rgb_to_lab",
]
