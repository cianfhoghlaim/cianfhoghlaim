"""Load and validate ``catalog/*.yaml``."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import yaml
from pydantic import ValidationError

from .models import Source
from .paths import catalog_dir, repo_root


class CatalogError(ValueError):
    """Raised when the catalog is invalid."""


def _load_file(path: Path) -> list[Source]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    if not isinstance(data, list):
        raise CatalogError(f"{path.name}: top level must be a list of sources")
    out: list[Source] = []
    for i, raw in enumerate(data):
        try:
            out.append(Source.model_validate(raw))
        except ValidationError as exc:
            raise CatalogError(f"{path.name}[{i}] ({raw.get('id', '?')}): {exc}") from exc
    return out


def load_catalog(directory: Path | None = None) -> list[Source]:
    """Load every ``*.yaml`` in the catalog dir; ids must be globally unique."""
    directory = directory or catalog_dir()
    sources: list[Source] = []
    for path in sorted(directory.glob("*.yaml")):
        sources.extend(_load_file(path))
    seen: dict[str, int] = {}
    for s in sources:
        seen[s.id] = seen.get(s.id, 0) + 1
    dupes = sorted(k for k, n in seen.items() if n > 1)
    if dupes:
        raise CatalogError(f"duplicate source ids: {dupes}")
    return sources


def validate_paths(sources: Iterable[Source]) -> list[str]:
    """Return human-readable problems with repo-relative paths (clippings)."""
    problems: list[str] = []
    root = repo_root()
    for s in sources:
        if s.clipping is not None and not (root / s.clipping).is_file():
            problems.append(f"{s.id}: clipping not found: {s.clipping}")
    return problems


def select(
    sources: Iterable[Source], *, domain: str | None = None, ids: Iterable[str] | None = None
) -> list[Source]:
    wanted = set(ids or [])
    return [
        s
        for s in sources
        if (domain is None or s.domain == domain) and (not wanted or s.id in wanted)
    ]
