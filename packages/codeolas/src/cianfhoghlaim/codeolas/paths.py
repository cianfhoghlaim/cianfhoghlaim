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
    """State dir (DuckDB, dlt pipelines, reports, mirror, repos). Gitignored: lives under stedding/."""
    env = os.getenv("CODEOLAS_HOME")
    path = Path(env).expanduser() if env else repo_root() / "stedding" / "codeolas"
    path.mkdir(parents=True, exist_ok=True)
    return path


def mirror_dir() -> Path:
    """On-disk markdown mirror of fetched network sources (indexed by CocoIndex)."""
    p = home_dir() / "mirror"
    p.mkdir(parents=True, exist_ok=True)
    return p


def repos_dir() -> Path:
    """Shallow-cloned upstream repositories (``clone: true``) for code indexing."""
    p = home_dir() / "repos"
    p.mkdir(parents=True, exist_ok=True)
    return p


def cocoindex_db_path() -> Path:
    """Local LMDB state database for Códeolas CocoIndex Apps."""
    return Path(os.getenv("CODEOLAS_COCOINDEX_DB", str(home_dir() / "cocoindex.db")))


def lancedb_dir() -> Path:
    """Local LanceDB directory used when no remote LanceDB server is configured."""
    p = Path(os.getenv("CODEOLAS_LANCEDB_URI", str(home_dir() / "lancedb")))
    if "://" not in str(p):
        p.mkdir(parents=True, exist_ok=True)
    return p


def resolve_local(locator: str) -> Path:
    p = Path(locator).expanduser()
    return p if p.is_absolute() else repo_root() / p
