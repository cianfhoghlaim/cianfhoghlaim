"""One sync run: fetch every selected source, diff, load."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import os
from pathlib import Path
from typing import Any

from . import mirror, repos, store
from .diff import compare
from .fetchers import FetchError, fetch, make_client, now
from .models import Change, ChangeKind, Snapshot, Source

# Zone-B local System-1 endpoint (avoids :8891 paddleocr collision).
LOCAL_SYSTEM1_URL = os.getenv(
    "LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892/v1/systemone"
)


@dataclass
class SyncResult:
    checked: int = 0
    changes: list[Change] = field(default_factory=list)
    snapshots: list[tuple[Source, Snapshot]] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)
    mirror_changed: list[Path] = field(default_factory=list)
    cloned_repos: list[str] = field(default_factory=list)
    system1_decisions: dict[str, dict[str, Any]] = field(default_factory=dict)


def classify_codeolas_change_system1(
    source: Source,
    change: Change,
    *,
    system1_triage_fn: Any,
    noul_no_max: float = 0.30,
    noul_yes_min: float = 0.70,
) -> dict[str, Any]:
    """Optional tri-band System-1 classification for a detected Códeolas change.

    Splits routing strictly by ``source.private``:
      - ``source.private == True`` -> Zone-B local ``:8892`` only (zero egress).
      - ``source.private == False`` -> Zone-A default (e.g. ``jev-1.16.0``).
    """
    zone_b = bool(source.private)
    payload_text = f"{source.title}\n{change.headline}"
    raw = system1_triage_fn(
        payload_text,
        source=source,
        zone_b=zone_b,
        local_system1_url=LOCAL_SYSTEM1_URL if zone_b else None,
        trust_env=False if zone_b else None,
    )
    p_sub = float(raw.get("is_substantive_change", 1.0)) if isinstance(raw, dict) else 1.0
    if p_sub <= noul_no_max:
        band = "auto_no"
    elif p_sub >= noul_yes_min:
        band = "auto_yes"
    else:
        band = "escalate"
    return {
        "source_id": source.id,
        "zone_b_enforced": zone_b,
        "endpoint": LOCAL_SYSTEM1_URL if zone_b else "zone_a_default",
        "is_substantive_change": round(p_sub, 4),
        "tri_band": band,
        "primary_track": raw.get("primary_track", "general_ai") if isinstance(raw, dict) else "general_ai",
    }


def _one(source: Source, client: Any) -> tuple[Source, Snapshot | None, str | None]:
    try:
        return source, fetch(source, client), None
    except FetchError as exc:
        return source, None, str(exc)


def run_sync(
    sources: list[Source],
    *,
    dry_run: bool = False,
    workers: int = 8,
    system1_triage_fn: Any = None,
) -> SyncResult:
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
            if system1_triage_fn is not None:
                result.system1_decisions[source.id] = classify_codeolas_change_system1(
                    source, change, system1_triage_fn=system1_triage_fn
                )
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
