"""Unified lakehouse mode selector (`CIANFHOGHLAIM_LAKEHOUSE_MODE`).

Single source of truth for choosing between:
  - ``local``      : Zero-egress local DuckDB file (mandatory for Zone-B / ``stedding/``)
  - ``ducklake``   : Self-hosted DuckLake (Postgres catalog + Garage S3)
  - ``motherduck`` : Cloud MotherDuck (``md:cianfhoghlaim``, public/non-vault only)

Any source path matching Zone-B markers is forced to ``local`` regardless of
env configuration.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from cianfhoghlaim.model_registry.offline_registry import is_zone_b_private

LakehouseMode = Literal["local", "ducklake", "motherduck"]
_VALID_MODES: frozenset[str] = frozenset({"local", "ducklake", "motherduck"})


def resolve_lakehouse_mode(
    *,
    source_path: str | Path | None = None,
    default: LakehouseMode = "ducklake",
) -> LakehouseMode:
    """Resolve the active lakehouse mode with fail-closed Zone-B enforcement."""
    if source_path is not None and is_zone_b_private(source_path):
        return "local"
    if os.getenv("CIANFHOGHLAIM_OFFLINE_ONLY", "").lower() in {"1", "true", "yes"}:
        return "local"

    raw = os.getenv("CIANFHOGHLAIM_LAKEHOUSE_MODE", "").strip().lower()
    if not raw:
        return default
    if raw not in _VALID_MODES:
        raise ValueError(
            f"Invalid CIANFHOGHLAIM_LAKEHOUSE_MODE={raw!r}; expected one of {sorted(_VALID_MODES)}"
        )
    return raw  # type: ignore[return-value]


def sensitivity_tier_for_path(source_path: str | Path | None) -> str:
    """Return OTEL/lineage sensitivity tier tag for a given source path."""
    if source_path is not None and is_zone_b_private(source_path):
        return "vault"
    if os.getenv("CIANFHOGHLAIM_OFFLINE_ONLY", "").lower() in {"1", "true", "yes"}:
        return "private"
    return "public"
