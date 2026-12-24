"""DLT source for toggleable Tuatha / RetroArch game capture metadata.

Reads `stedding/game_captures/manifest.json` written by
`bonneagar/scripts/tuatha_record_toggle.py` (metadata only; `shippable=False`)
and merges rows into DuckLake / DuckDB keyed by `capture_id`.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt

DEFAULT_MANIFEST_PATH = Path("stedding/game_captures/manifest.json")


def load_game_capture_manifest(
    manifest_path: str | Path = DEFAULT_MANIFEST_PATH,
) -> list[dict[str, Any]]:
    """Load game capture metadata rows from the local manifest.

    Returns an empty list when the manifest does not exist so fresh checkouts
    and offline CI runs succeed without crashing.
    """
    path = Path(manifest_path)
    if not path.is_file():
        return []

    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        for key in ("captures", "sessions", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [row for row in value if isinstance(row, dict)]
    return []


@dlt.resource(
    name="game_capture_sessions",
    primary_key="capture_id",
    write_disposition="merge",
)
def game_capture_sessions(
    manifest_path: str | Path = DEFAULT_MANIFEST_PATH,
) -> Iterator[dict[str, Any]]:
    """Yield description-only game capture session metadata rows."""
    for row in load_game_capture_manifest(manifest_path):
        if not row.get("capture_id"):
            continue
        record = dict(row)
        # Enforce shippable=False invariant at the ingestion boundary.
        record["shippable"] = False
        yield record


@dlt.source(name="tuatha_game_captures")
def tuatha_game_captures(
    manifest_path: str | Path = DEFAULT_MANIFEST_PATH,
):
    """DLT source wrapping toggleable Tuatha / RetroArch game capture manifests."""
    return game_capture_sessions(manifest_path=manifest_path)


__all__ = [
    "DEFAULT_MANIFEST_PATH",
    "game_capture_sessions",
    "load_game_capture_manifest",
    "tuatha_game_captures",
]
