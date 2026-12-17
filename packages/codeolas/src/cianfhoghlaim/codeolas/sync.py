"""One sync run: fetch every selected source, diff, load."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import mirror, repos, store
from .diff import compare
from .fetchers import FetchError, fetch, make_client, now
from .models import Change, ChangeKind, Snapshot, Source


@dataclass
class SyncResult:
    checked: int = 0
    changes: list[Change] = field(default_factory=list)
    snapshots: list[tuple[Source, Snapshot]] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)
    mirror_changed: list[Path] = field(default_factory=list)
    cloned_repos: list[str] = field(default_factory=list)


def _one(source: Source, client: Any) -> tuple[Source, Snapshot | None, str | None]:
    try:
        return source, fetch(source, client), None
    except FetchError as exc:
        return source, None, str(exc)


def run_sync(sources: list[Source], *, dry_run: bool = False, workers: int = 8) -> SyncResult:
    previous = store.latest_snapshots()
    result = SyncResult()
    statuses: dict[str, dict[str, Any]] = {}
    with make_client() as client, ThreadPoolExecutor(max_workers=workers) as pool:
        outcomes = list(pool.map(lambda s: _one(s, client), sources))

    for source, snap, err in outcomes:
        result.checked += 1
        checked_at = now().isoformat()
        if err is not None or snap is None:
            result.errors[source.id] = err or "unknown error"
            statuses[source.id] = {
                "last_checked_at": checked_at,
                "last_status": "error",
                "last_error": err,
            }
            result.changes.append(
                Change(
                    source_id=source.id,
                    domain=source.domain,
                    detected_at=now(),
                    kind=ChangeKind.ERROR,
                    previous_fingerprint=(previous.get(source.id) or {}).get("fingerprint"),
                    headline=err or "unknown error",
                )
            )
            continue
        change = compare(source, previous.get(source.id), snap)
        statuses[source.id] = {
            "last_checked_at": checked_at,
            "last_status": "changed" if change else "unchanged",
            "last_error": None,
            "current_fingerprint": snap.fingerprint,
            "current_version": snap.version_label,
        }
        if change is not None:
            result.changes.append(change)
            result.snapshots.append((source, snap))

    if not dry_run:
        store.load(sources, statuses, result.snapshots, result.changes)
        for src, snap in result.snapshots:
            rel = mirror.write_mirror(src, snap)
            if rel is not None:
                result.mirror_changed.append(rel)
            result.mirror_changed.extend(mirror.write_article_mirrors(src, snap))
            if src.clone:
                try:
                    if repos.sync_repo(src) is not None:
                        result.cloned_repos.append(src.id)
                except Exception as exc:
                    result.errors[f"clone:{src.id}"] = str(exc)
    return result
