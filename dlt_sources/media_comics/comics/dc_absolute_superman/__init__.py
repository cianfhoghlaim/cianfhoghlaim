"""DC Absolute Superman (Sol / Dust of Krypton) description-only DLT source.

Compliant with Republic of Ireland CRRA 2000 & S.I. No. 567/2021 Regulation 4
(Text and Data Mining non-expressive abstraction; `shippable: False`, zero pixels).
"""
from __future__ import annotations

from .absolute_superman_ingest import (
    SOL_ANAM_COUNTERPARTS,
    SOL_FORMATIONS,
    absolute_superman_anam_particles,
    absolute_superman_sol_formations,
    dc_absolute_superman_source,
)

__all__ = [
    "SOL_ANAM_COUNTERPARTS",
    "SOL_FORMATIONS",
    "absolute_superman_anam_particles",
    "absolute_superman_sol_formations",
    "dc_absolute_superman_source",
]
