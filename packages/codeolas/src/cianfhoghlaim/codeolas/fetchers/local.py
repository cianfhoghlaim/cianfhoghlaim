"""Local files/folders: a sha256 manifest. Never touches the network."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx

from ..models import Snapshot, Source
from ..paths import resolve_local
from . import FetchError, now

SKIP_NAMES = frozenset({".DS_Store", "Thumbs.db", ".git", "__pycache__", ".venv", "node_modules"})


def iter_files(root: Path) -> Iterator[Path]:
    if root.is_file():
        yield root
        return
    for p in sorted(root.rglob("*")):
        if any(part in SKIP_NAMES for part in p.relative_to(root).parts):
            continue
        if p.is_file():
            yield p


QUICK_HASH_THRESHOLD = 64 << 20  # files above 64 MB get a head+tail+size hash


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    """Full sha256 for normal files; quick head+tail+size hash for very large media."""
    h = hashlib.sha256()
    size = path.stat().st_size
    with path.open("rb") as f:
        if size > QUICK_HASH_THRESHOLD:
            h.update(f"quick:{size}:".encode())
            h.update(f.read(chunk))
            f.seek(-chunk, 2)
            h.update(f.read(chunk))
            return h.hexdigest()
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def manifest_snapshot(
    source: Source,
    *,
    include: Callable[[Path], bool] = lambda _p: True,
    extra: Callable[[Path], str] = lambda _p: "",
) -> Snapshot:
    root = resolve_local(source.locator)
    if not root.exists():
        raise FetchError(f"path not found: {source.locator}")
    base = root if root.is_dir() else root.parent
    lines: list[str] = []
    total = 0
    for p in iter_files(root):
        if not include(p):
            continue
        size = p.stat().st_size
        total += size
        suffix = extra(p)
        lines.append(f"{p.relative_to(base)}\t{sha256_file(p)[:16]}\t{size}{suffix}")
    manifest = "\n".join(lines)
    return Snapshot(
        source_id=source.id,
        taken_at=now(),
        fingerprint=f"manifest:{hashlib.sha256(manifest.encode()).hexdigest()[:24]}",
        version_label=f"{len(lines)} files",
        url=None,
        summary={"files": len(lines), "bytes": total},
        content=manifest,
    )


def fetch(source: Source, client: httpx.Client) -> Snapshot:
    return manifest_snapshot(source)
