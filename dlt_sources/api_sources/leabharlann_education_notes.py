"""Leabharlann education notes — read-only cross-repo DLT source (`dlt_sources.api_sources.leabharlann_education_notes`).

Reads `/Users/cianmacandeisigh/dev/leabharlann` (strictly read-only!) via
`LEABHARLANN_PATH` (defaulting to sibling `../leabharlann` relative to the
monorepo root) and emits typed rows with `write_disposition="merge"`,
`primary_key="file_hash"`, and incremental `modified_at` cursor support.
"""
from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt

from ..common.paths import get_repo_root

EDUCATION_SUBDIRS: tuple[str, ...] = (
    "mata",
    "ccs",
    "gaeilge",
    "aigne",
    "ollscoil_na_gaillimhe",
)

SKIP_SUFFIXES: frozenset[str] = frozenset(
    {".png", ".jpg", ".jpeg", ".heic", ".gif", ".webp", ".pdf", ".zip", ".tar", ".gz"}
)


def _default_leabharlann_path() -> Path:
    env_val = os.environ.get("LEABHARLANN_PATH")
    if env_val:
        return Path(env_val).expanduser()
    return get_repo_root().parent / "leabharlann"


@dlt.source(name="leabharlann_education_notes")
def leabharlann_education_notes(
    leabharlann_path: str | Path | None = None,
):
    """Read-only cross-repo DLT source for `leabharlann/` education notes."""
    root = Path(leabharlann_path).expanduser() if leabharlann_path else _default_leabharlann_path()

    @dlt.resource(
        name="leabharlann_education_notes",
        write_disposition="merge",
        primary_key="file_hash",
    )
    def leabharlann_notes(
        modified_at: dlt.sources.incremental[str] = dlt.sources.incremental(  # noqa: B008
            "modified_at", initial_value="1970-01-01T00:00:00+00:00"
        ),
    ) -> Iterator[dict[str, Any]]:
        if not root.exists():
            return
        last_seen = modified_at.last_value or "1970-01-01T00:00:00+00:00"
        for subdir in EDUCATION_SUBDIRS:
            sub_path = root / subdir
            if not sub_path.is_dir():
                continue
            for file_path in sorted(sub_path.rglob("*")):
                if not file_path.is_file():
                    continue
                if file_path.name.startswith(".") or file_path.suffix.lower() in SKIP_SUFFIXES:
                    continue
                try:
                    stat = file_path.stat()
                    mtime_iso = datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat()
                    if mtime_iso < last_seen:
                        continue
                    content = file_path.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                file_hash = hashlib.sha256(
                    f"{file_path.relative_to(root)}:{content}".encode()
                ).hexdigest()[:24]
                yield {
                    "file_hash": file_hash,
                    "file_path": file_path.relative_to(root).as_posix(),
                    "subject": subdir,
                    "file_size": stat.st_size,
                    "modified_at": mtime_iso,
                    "snippet": content[:500],
                }

    return leabharlann_notes


leabharlann_education_notes_source = leabharlann_education_notes

__all__ = [
    "EDUCATION_SUBDIRS",
    "leabharlann_education_notes",
    "leabharlann_education_notes_source",
]
