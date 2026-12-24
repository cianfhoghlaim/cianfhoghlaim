"""DLT source for sanitized Chrome CDP browser session recording manifests.

Reads `stedding/browser_sessions/manifest.json` produced by
`bonneagar/scripts/sync_browser_sessions.py` (metadata only — never raw `.mp4`
bytes, cookies, browser profiles, tokens, or vault paths) and merges rows into
DuckLake / DuckDB keyed by `recording_sha256`.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt

DEFAULT_MANIFEST_PATH = Path("stedding/browser_sessions/manifest.json")


def load_browser_session_manifest(
    manifest_path: str | Path = DEFAULT_MANIFEST_PATH,
) -> list[dict[str, Any]]:
    """Load recording metadata records from the local sanitized manifest.

    Returns an empty list when the manifest does not exist so offline CI and
    fresh checkouts succeed without crashing.
    """
    path = Path(manifest_path)
    if not path.is_file():
        return []

    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        for key in ("recordings", "sessions", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [row for row in value if isinstance(row, dict)]
    return []


@dlt.resource(
    name="browser_session_recordings",
    primary_key="recording_sha256",
    write_disposition="merge",
)
def browser_session_recordings(
    manifest_path: str | Path = DEFAULT_MANIFEST_PATH,
) -> Iterator[dict[str, Any]]:
    """Yield sanitized browser CDP recording metadata rows."""
    for row in load_browser_session_manifest(manifest_path):
        sha = row.get("recording_sha256") or row.get("sha256")
        if not sha:
            continue
        record = dict(row)
        record.setdefault("recording_sha256", sha)
        yield record


@dlt.source(name="bonneagar_browser_sessions")
def bonneagar_browser_sessions(
    manifest_path: str | Path = DEFAULT_MANIFEST_PATH,
):
    """DLT source wrapping sanitized browser CDP recording manifests."""
    return browser_session_recordings(manifest_path=manifest_path)


__all__ = [
    "DEFAULT_MANIFEST_PATH",
    "bonneagar_browser_sessions",
    "browser_session_recordings",
    "load_browser_session_manifest",
]
