"""On-disk markdown mirror for CocoIndex incremental indexing.

Every fetched network source (``github_repo``, ``docs_site``, ``wikipedia_page``)
is written to ``stedding/codeolas/mirror/<domain>/<id>.md`` with YAML
front-matter. ``private`` / local sources are NEVER mirrored.

When a source is removed from the catalog, :func:`prune_mirror` deletes its
mirror file so CocoIndex propagates the deletion to LanceDB.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

from .models import Snapshot, Source
from .paths import mirror_dir


def rel_mirror_path(source: Source) -> Path:
    """Path relative to :func:`mirror_dir` (used as CocoIndex component selector key)."""
    return Path(source.domain) / f"{source.id}.md"


def _format_mirror(source: Source, *, url: str | None, fingerprint: str, fetched_at: str, body: str) -> str:
    header = {
        "source_id": source.id,
        "domain": source.domain,
        "kind": source.kind.value,
        "title": source.title,
        "url": url or "",
        "fingerprint": fingerprint,
        "licence": source.licence or "",
        "fetched_at": fetched_at,
    }
    fm = yaml.safe_dump(header, sort_keys=False, allow_unicode=True).strip()
    return f"---\n{fm}\n---\n\n{body.strip()}\n"


def _body_from_snapshot(source: Source, snap: Snapshot) -> str:
    body = snap.full_text or snap.content or ""
    notes = snap.summary.get("release_notes_preview") if isinstance(snap.summary, dict) else None
    if notes and notes not in body:
        body = f"# {source.title} ({snap.version_label or ''})\n\n## Release notes\n\n{notes}\n\n## Recent commits\n\n{body}"
    return body


def write_mirror(source: Source, snap: Snapshot) -> Path | None:
    """Write or update one mirror markdown file. Returns its path relative to mirror_dir."""
    if source.private or not source.is_network:
        return None
    body = _body_from_snapshot(source, snap)
    if not body.strip():
        return None
    rel = rel_mirror_path(source)
    dest = mirror_dir() / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    text = _format_mirror(
        source,
        url=snap.url,
        fingerprint=snap.fingerprint,
        fetched_at=snap.taken_at.isoformat(),
        body=body,
    )
    dest.write_text(text, encoding="utf-8")
    return rel


def prune_mirror(catalog_sources: Iterable[Source]) -> list[Path]:
    """Delete mirror files whose source id is no longer in the catalog. Returns deleted rel paths."""
    root = mirror_dir()
    expected = {rel_mirror_path(s) for s in catalog_sources if not s.private and s.is_network}
    removed: list[Path] = []
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root)
        if rel not in expected:
            p.unlink(missing_ok=True)
            removed.append(rel)
    return removed


def hydrate_mirror_from_store(
    sources: Iterable[Source], latest: dict[str, dict[str, Any]]
) -> list[Path]:
    """Populate missing mirror files from already-stored DuckDB snapshots (avoids refetching)."""
    root = mirror_dir()
    written: list[Path] = []
    for s in sources:
        if s.private or not s.is_network:
            continue
        rel = rel_mirror_path(s)
        dest = root / rel
        if dest.is_file():
            continue
        row = latest.get(s.id)
        if not row:
            continue
        body = row.get("content") or ""
        if not body.strip():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        taken = row.get("taken_at")
        fetched_at = taken.isoformat() if hasattr(taken, "isoformat") else str(taken or "")
        dest.write_text(
            _format_mirror(
                s,
                url=row.get("url"),
                fingerprint=str(row.get("fingerprint") or ""),
                fetched_at=fetched_at,
                body=body,
            ),
            encoding="utf-8",
        )
        written.append(rel)
    return written
