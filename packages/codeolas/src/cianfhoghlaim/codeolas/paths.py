"""Filesystem locations used by Códeolas."""

from __future__ import annotations

import os
from pathlib import Path

_PKG_ROOT = Path(__file__).resolve().parents[3]  # packages/codeolas


def repo_root() -> Path:
    """Monorepo root (override with ``CODEOLAS_REPO_ROOT``)."""
    env = os.getenv("CODEOLAS_REPO_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    return _PKG_ROOT.parents[1]


def catalog_dir() -> Path:
    env = os.getenv("CODEOLAS_CATALOG_DIR")
    return Path(env).expanduser().resolve() if env else _PKG_ROOT / "catalog"


def home_dir() -> Path:
    """State dir (DuckDB, dlt pipelines, reports). Gitignored: lives under stedding/."""
    env = os.getenv("CODEOLAS_HOME")
    path = Path(env).expanduser() if env else repo_root() / "stedding" / "codeolas"
    path.mkdir(parents=True, exist_ok=True)
    return path


def resolve_local(locator: str) -> Path:
    p = Path(locator).expanduser()
    return p if p.is_absolute() else repo_root() / p
