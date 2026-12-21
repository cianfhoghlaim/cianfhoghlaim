"""Canonical UoG thesis figures vertical pipeline bridge re-exporting L4 tertiary assets."""
from __future__ import annotations

import importlib

_l4 = importlib.import_module("orchestration.defs.4_asset_generation.tertiary.uog_personal_archive_figures")

FIGURES_DIR = _l4.FIGURES_DIR
uog_personal_archive_thesis_figures = _l4.uog_personal_archive_thesis_figures

__all__ = [
    "FIGURES_DIR",
    "uog_personal_archive_thesis_figures",
]
