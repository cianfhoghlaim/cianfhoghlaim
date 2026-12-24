"""dlt_sources/media_comics/gdrive_comics_source.py — Zero-Copy Google Drive Comics DLT Source.

Indexes comic archives (`.cbz`, `.cbr`, `.pdf`, `.zip`) and `Reading Orders/` directly in-place
from macOS Google Drive FileProvider (`ruaridh/comics`) into DuckLake (`media_comics.*`) with
ZERO bytes duplicated on disk.

Strictly description-only (`shippable = False`): records metadata (series folder, filename,
extension, byte size, mtime, duplicate detection) — NEVER copies or embeds copyrighted pages.

Also provides `apfs_clone_to_stedding()` using macOS APFS Copy-on-Write (`cp -c`) if a writable
local clone in `stedding/comics` is ever needed for `.cbr -> .cbz` conversion at 0 extra bytes.

Usage:
    .venv/bin/python -m dlt_sources.media_comics.gdrive_comics_source --dry-run
    .venv/bin/python -m dlt_sources.media_comics.gdrive_comics_source --write-duckdb
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from fnmatch import fnmatch

from dlt_sources.common.destinations.gdrive_rclone import DEFAULT_VAULT_EXCLUDES
import subprocess
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:
    import dlt
except ImportError:  # pragma: no cover
    dlt = None  # type: ignore[assignment]

DEFAULT_GDRIVE_COMICS_DIR = Path(
    os.environ.get(
        "GDRIVE_COMICS_PATH",
        "/Users/cianmacandeisigh/Library/CloudStorage/GoogleDrive-falmetomayene@gmail.com/My Drive/ruaridh/comics",
    )
)
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DUCKDB_PATH = REPO_ROOT / "stedding" / "lakehouse" / "media_comics.duckdb"
COMIC_EXTS = {".cbz", ".cbr", ".pdf", ".zip"}
SKIP_NAMES = {".DS_Store", ".zzz_check"}


def collect_gdrive_comics(root_dir: Path = DEFAULT_GDRIVE_COMICS_DIR) -> list[dict[str, Any]]:
    """Scan Google Drive comics folder in-place (zero copy) and return description-only rows."""
    now = datetime.now(UTC).isoformat()
    if not root_dir.is_dir():
        return []

    rows: list[dict[str, Any]] = []
    seen_size_names: dict[tuple[str, int], str] = {}

    for path in sorted(root_dir.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_NAMES or part.startswith(".") for part in path.relative_to(root_dir).parts):
            continue
        ext = path.suffix.lower()
        if ext not in COMIC_EXTS:
            continue

        rel = path.relative_to(root_dir)
        rel_posix = rel.as_posix()
        if any(fnmatch(rel_posix, pat) or fnmatch(f"/{rel_posix}", pat) for pat in DEFAULT_VAULT_EXCLUDES):
            continue
        series_folder = rel.parts[0] if len(rel.parts) > 1 else "(root)"
        stat = path.stat()
        key = (path.stem.replace("(1)", "").strip().lower(), stat.st_size)
        is_duplicate = key in seen_size_names
        if not is_duplicate:
            seen_size_names[key] = rel.as_posix()

        item_id = hashlib.sha256(rel.as_posix().encode("utf-8")).hexdigest()[:16]
        rows.append(
            {
                "item_id": item_id,
                "source": "google_drive_ruaridh",
                "series_folder": series_folder,
                "filename": path.name,
                "relative_path": rel.as_posix(),
                "format": ext.lstrip("."),
                "size_bytes": stat.st_size,
                "mtime_iso": datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat(),
                "is_likely_duplicate": is_duplicate,
                "codex_mount_path": f"/comics-gdrive/{rel.as_posix()}",
                "komga_mount_path": f"/data-gdrive/{rel.as_posix()}",
                "shippable": False,
                "scanned_at": now,
            }
        )
    return rows


def collect_gdrive_reading_orders(root_dir: Path = DEFAULT_GDRIVE_COMICS_DIR) -> list[dict[str, Any]]:
    """Scan the Reading Orders subfolder in-place."""
    now = datetime.now(UTC).isoformat()
    ro_dir = root_dir / "Reading Orders"
    if not ro_dir.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(ro_dir.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        rel = path.relative_to(ro_dir)
        rows.append(
            {
                "order_id": hashlib.sha256(rel.as_posix().encode("utf-8")).hexdigest()[:16],
                "filename": path.name,
                "relative_path": rel.as_posix(),
                "format": path.suffix.lower().lstrip("."),
                "codex_cbl_path": f"/cbl-gdrive/{rel.as_posix()}",
                "scanned_at": now,
            }
        )
    return rows


def apfs_clone_to_stedding(source_file: Path, dest_root: Path) -> Path:
    """Create a 0-byte APFS Copy-on-Write clone on macOS (`cp -c`) when a writable copy is needed."""
    dest_root.mkdir(parents=True, exist_ok=True)
    dest = dest_root / source_file.name
    if not dest.exists():
        subprocess.run(["cp", "-c", str(source_file), str(dest)], check=True)
    return dest


if dlt is not None:

    @dlt.source(name="gdrive_comics")
    def gdrive_comics_source(root_dir: Path = DEFAULT_GDRIVE_COMICS_DIR) -> Iterator[Any]:
        @dlt.resource(name="gdrive_comics_catalog", write_disposition="merge", primary_key="item_id")
        def gdrive_comics_catalog() -> Iterator[dict[str, Any]]:
            yield from collect_gdrive_comics(root_dir)

        @dlt.resource(name="gdrive_reading_orders", write_disposition="merge", primary_key="order_id")
        def gdrive_reading_orders() -> Iterator[dict[str, Any]]:
            yield from collect_gdrive_reading_orders(root_dir)

        yield gdrive_comics_catalog
        yield gdrive_reading_orders


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-copy Google Drive Comics DLT Source")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--write-duckdb", action="store_true")
    args = parser.parse_args(argv)

    comics = collect_gdrive_comics()
    orders = collect_gdrive_reading_orders()
    by_fmt: dict[str, int] = {}
    for c in comics:
        by_fmt[c["format"]] = by_fmt.get(c["format"], 0) + 1

    summary: dict[str, Any] = {
        "root_dir": str(DEFAULT_GDRIVE_COMICS_DIR),
        "comics_total": len(comics),
        "by_format": by_fmt,
        "likely_duplicates": sum(1 for c in comics if c["is_likely_duplicate"]),
        "reading_orders_total": len(orders),
        "extra_disk_bytes_used": 0,
    }

    if args.write_duckdb and dlt is not None:
        DEFAULT_DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
        pipeline = dlt.pipeline(
            pipeline_name="gdrive_comics",
            destination=dlt.destinations.duckdb(str(DEFAULT_DUCKDB_PATH)),
            dataset_name="comics_catalog",
        )
        info = pipeline.run(gdrive_comics_source())
        summary["duckdb_path"] = str(DEFAULT_DUCKDB_PATH)
        summary["load_id"] = str(info.loads_ids[0]) if info.loads_ids else ""

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
