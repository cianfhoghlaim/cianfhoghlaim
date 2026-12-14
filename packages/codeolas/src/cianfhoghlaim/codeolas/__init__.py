"""Códeolas — source catalog + change tracker.

One catalog (``packages/codeolas/catalog/*.yaml``) of every source the project
depends on or draws from: GitHub repos, documentation sites, Wikipedia pages,
local files/folders and media directories. ``codeolas sync`` snapshots each
source, diffs it against the previous snapshot, and loads ``sources`` /
``snapshots`` / ``changes`` tables via dlt (local DuckDB by default).
"""

from __future__ import annotations

from .catalog import load_catalog
from .models import Change, ChangeKind, Snapshot, Source, SourceKind

__all__ = ["Change", "ChangeKind", "Snapshot", "Source", "SourceKind", "load_catalog"]
