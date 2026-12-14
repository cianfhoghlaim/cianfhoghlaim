"""Shared CocoIndex 1.4 live-mode / incremental-walk settings.

One place for the knobs every file-walking App uses, so live mode behaves the
same everywhere:

- ``rescan_interval`` (NOT ``refresh_interval`` -- that keyword never existed
  on ``localfs.walk_dir`` and raised ``TypeError`` in 12 flows before
  2026-12-14) re-creates the OS watcher periodically (macOS FSEvents can go
  silent).
- ``debounce`` / ``debounce_max_wait`` (CocoIndex 1.4): a burst of saves to one
  file becomes ONE run on the file as it then is; a file that never goes quiet
  (an appended log) is still processed every ``debounce_max_wait``. Changed
  files are processed side by side, so one slow embedding no longer blocks
  other files.
- ``recursive=True`` by default -- ``walk_dir`` defaults to the top directory
  only, which silently indexed almost nothing for tree-shaped sources.

Override per-environment with ``COCOINDEX_LIVE_DEBOUNCE_MS``,
``COCOINDEX_LIVE_DEBOUNCE_MAX_WAIT_S`` and ``COCOINDEX_RESCAN_SECS``.
"""

from __future__ import annotations

import datetime
import os
import pathlib
from typing import Any

LIVE_DEBOUNCE = datetime.timedelta(
    milliseconds=int(os.getenv("COCOINDEX_LIVE_DEBOUNCE_MS", "250"))
)
LIVE_DEBOUNCE_MAX_WAIT = datetime.timedelta(
    seconds=float(os.getenv("COCOINDEX_LIVE_DEBOUNCE_MAX_WAIT_S", "5"))
)
RESCAN_INTERVAL = datetime.timedelta(seconds=int(os.getenv("COCOINDEX_RESCAN_SECS", "3600")))

# Directories no indexer should ever descend into.
COMMON_EXCLUDES: tuple[str, ...] = (
    "**/.git",
    "**/.git/**",
    "**/.venv/**",
    "**/node_modules/**",
    "**/__pycache__/**",
    "**/.mypy_cache/**",
    "**/.ruff_cache/**",
    "**/.pytest_cache/**",
    "**/dist/**",
    "**/build/**",
    "**/target/**",
    "**/.cocoindex_code/**",
    "**/.DS_Store",
)


def live_walk(
    path: Any,
    *,
    path_matcher: Any = None,
    live: bool = True,
    recursive: bool = True,
    rescan_interval: datetime.timedelta | None = RESCAN_INTERVAL,
    debounce: datetime.timedelta | None = LIVE_DEBOUNCE,
    debounce_max_wait: datetime.timedelta | None = LIVE_DEBOUNCE_MAX_WAIT,
) -> Any:
    """``localfs.walk_dir`` with the platform's CocoIndex 1.4 live defaults."""
    from cocoindex.connectors import localfs

    if isinstance(path, str):
        path = pathlib.Path(path)
    return localfs.walk_dir(
        path,
        live=live,
        recursive=recursive,
        path_matcher=path_matcher,
        rescan_interval=rescan_interval,
        debounce=debounce,
        debounce_max_wait=debounce_max_wait,
    )


__all__ = [
    "COMMON_EXCLUDES",
    "LIVE_DEBOUNCE",
    "LIVE_DEBOUNCE_MAX_WAIT",
    "RESCAN_INTERVAL",
    "live_walk",
]
