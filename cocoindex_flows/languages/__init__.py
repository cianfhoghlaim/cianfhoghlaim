"""Canonical `cocoindex_flows.languages` domain package.

Consolidates Celtic and insular British Isles language flows:
  - Irish (`gaeilge`, `caighdean`, `canuint`, `gaois`, `tg4_foghlaim`)
  - Cross-Celtic (`celtic_curriculum`, `ud_celtic`, `multilingual`)
  - Vernacular factory and 10 per-vernacular flows (`vernacular_factory`,
    `welsh`, `scottish_gaelic`, `manx`, `breton`, `cornish`, `jersey_french`,
    `guernsey_french`, `ni_irish`, `scots`, `ulster_scots`)
"""

from __future__ import annotations

from . import (
    caighdean,
    canuint,
    celtic_curriculum,
    gaeilge,
    gaois,
    multilingual,
    tg4_foghlaim,
    ud_celtic,
    vernacular_factory,
)

__all__ = [
    "caighdean",
    "canuint",
    "celtic_curriculum",
    "gaeilge",
    "gaois",
    "multilingual",
    "tg4_foghlaim",
    "ud_celtic",
    "vernacular_factory",
]
