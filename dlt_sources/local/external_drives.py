"""dlt_sources.raw_files.external_drives — General Raw External Hard Drive DLT Source.

Catalogs removable external hard drives mounted under ``/Volumes/*`` into
DuckLake / DuckDB (dataset ``raw_external_drives``) with **zero local disk
duplication**, while pairing with :class:`RcloneBlobDestination` to stream
arbitrary raw binary blobs directly from the external drive to Google Drive
(20 TB Google AI Ultra).

Architecture role:
- Lives in the root shared substrate (``dlt_sources/raw_files/``), strictly
  outside any individual ``sruth/*`` vertical.
- Emits three queryable tables:
  1. ``external_drive_volumes`` — registered/mounted drive inventory.
  2. ``external_drive_manifest`` — zero-copy file catalog with deterministic
     ``file_id``, canonical ``gdrive_uri``, ``sensitivity_tier``, lightweight
     rule-based ``sruth_candidates``, and ``triage_status = "unassigned"``.
  3. ``external_drive_sync_runs`` — structured audit receipts from ``rclone copy``.
- Downstream ``sruth/*`` verticals query ``raw_external_drives.external_drive_manifest``
  later and pull only the files relevant to their domain on demand.

CLI usage:
    uv run python -m dlt_sources.raw_files.external_drives scan --drive merged_harddrives --dry-run
    uv run python -m dlt_sources.raw_files.external_drives sync --drive merged_harddrives --dry-run
    uv run python -m dlt_sources.raw_files.external_drives verify --drive merged_harddrives
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import shutil
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import dlt
import structlog
import yaml

from dlt_sources.common.destinations import named_destinations
from dlt_sources.common.destinations.gdrive_rclone import (
    DEFAULT_RCLONE_REMOTE,
    DEFAULT_RCLONE_ROOT,
    DEFAULT_VAULT_EXCLUDES,
    RcloneBlobConfig,
    RcloneBlobDestination,
    RcloneRunReceipt,
    RcloneVerifyReceipt,
)

from ._scanner import DEFAULT_SKIP_PATTERNS, PathGrammar, compute_file_hash, get_file_type

DEFAULT_PATH_GRAMMAR = PathGrammar()

logger = structlog.get_logger(__name__)

SensitivityTier = Literal["public", "personal", "vault_local_only"]
HashMode = Literal["stat", "sha256"]

DEFAULT_CONFIG_CANDIDATES: tuple[Path, ...] = (
    Path("stedding/external_drives.yaml"),
    Path("external_drives.yaml"),
)

# Extra macOS volume-level metadata directories always skipped during raw scanning
VOLUME_SKIP_NAMES: frozenset[str] = frozenset(
    DEFAULT_SKIP_PATTERNS
    | {
        ".Spotlight-V100",
        ".Trashes",
        ".fseventsd",
        ".TemporaryItems",
        ".DocumentRevisions-V100",
        "$RECYCLE.BIN",
        "System Volume Information",
    }
)

# Purely additive, zero-LLM path hints for future per-sruth triage.
# Never imports from sruth/* — preserves the strict sruth/ isolation contract.
SRUTH_PATH_HINTS: dict[str, tuple[str, ...]] = {
    "ciancheiltis": ("gaeilge", "irish", "celtic", "gaelic", "welsh", "breton", "cornish", "manx", "duchas", "tearma"),
    "ciandlithe": ("legal", "law", "statute", "tribunal", "court", "dlithe", "solicitor", "contract"),
    "cianchosaint": ("osint", "chosaint", "dashcam", "road_safety", "security", "cyber"),
    "crypteolas": ("crypto", "blockchain", "defi", "wallet", "solidity", "web3"),
    "tuatha": ("tuatha", "mmo", "comics", "manga", "games", "roms", "sprites", "wheel_of_time", "hades"),
    "oideachais": ("leaving_cert", "junior_cycle", "ncca", "sec_", "curriculum", "teaching", "school_placement", "uog", "galway", "exam"),
}


@dataclass(frozen=True)
class ExternalDriveEntry:
    """One registered removable hard drive."""

    drive_id: str
    volume_label: str
    mount_path: Path
    sensitivity_tier: SensitivityTier = "personal"
    exclude_from_cloud_paths: tuple[str, ...] = ()
    notes: str = ""

    @property
    def is_mounted(self) -> bool:
        return self.mount_path.exists() and self.mount_path.is_dir()

    @property
    def cloud_upload_allowed(self) -> bool:
        return self.sensitivity_tier != "vault_local_only"


@dataclass(frozen=True)
class ExternalDrivesConfig:
    """Top-level configuration loaded from ``external_drives.yaml``."""

    remote_name: str = DEFAULT_RCLONE_REMOTE
    remote_root: str = DEFAULT_RCLONE_ROOT
    drives: tuple[ExternalDriveEntry, ...] = ()

    def get_drive(self, drive_id: str) -> ExternalDriveEntry | None:
        for entry in self.drives:
            if entry.drive_id == drive_id or entry.volume_label == drive_id:
                return entry
        return None


def load_external_drives_config(config_path: Path | str | None = None) -> ExternalDrivesConfig:
    """Load external drive registry YAML; returns empty config if absent (graceful no-op)."""
    resolved: Path | None = None
    if config_path is not None:
        candidate = Path(config_path).expanduser()
        if candidate.exists():
            resolved = candidate
    else:
        env_path = os.getenv("CIANFHOGHLAIM_EXTERNAL_DRIVES_CONFIG")
        if env_path and Path(env_path).expanduser().exists():
            resolved = Path(env_path).expanduser()
        else:
            for candidate in DEFAULT_CONFIG_CANDIDATES:
                if candidate.exists():
                    resolved = candidate
                    break

    if resolved is None:
        return ExternalDrivesConfig()

    raw = yaml.safe_load(resolved.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        return ExternalDrivesConfig()

    remote_name = str(raw.get("remote_name") or DEFAULT_RCLONE_REMOTE)
    remote_root = str(raw.get("remote_root") or DEFAULT_RCLONE_ROOT)
    entries: list[ExternalDriveEntry] = []
    for item in raw.get("drives") or []:
        if not isinstance(item, dict) or not item.get("drive_id"):
            continue
        drive_id = str(item["drive_id"]).strip()
        volume_label = str(item.get("volume_label") or drive_id).strip()
        mount_raw = str(item.get("mount_path") or f"/Volumes/{volume_label}")
        tier_raw = str(item.get("sensitivity_tier") or "personal").strip()
        tier: SensitivityTier = (
            tier_raw if tier_raw in ("public", "personal", "vault_local_only") else "personal"
        )
        excludes = tuple(str(p) for p in (item.get("exclude_from_cloud_paths") or []) if p)
        entries.append(
            ExternalDriveEntry(
                drive_id=drive_id,
                volume_label=volume_label,
                mount_path=Path(mount_raw).expanduser(),
                sensitivity_tier=tier,
                exclude_from_cloud_paths=excludes,
                notes=str(item.get("notes") or ""),
            )
        )

    return ExternalDrivesConfig(
        remote_name=remote_name,
        remote_root=remote_root,
        drives=tuple(entries),
    )


def resolve_drive_entry(
    drive_id: str,
    *,
    mount_path: Path | str | None = None,
    config: ExternalDrivesConfig | None = None,
) -> ExternalDriveEntry:
    """Resolve a drive from YAML config or construct an ad-hoc entry from ``/Volumes/<drive_id>``."""
    cfg = config or load_external_drives_config()
    found = cfg.get_drive(drive_id)
    if found is not None:
        if mount_path is not None:
            return ExternalDriveEntry(
                drive_id=found.drive_id,
                volume_label=found.volume_label,
                mount_path=Path(mount_path).expanduser(),
                sensitivity_tier=found.sensitivity_tier,
                exclude_from_cloud_paths=found.exclude_from_cloud_paths,
                notes=found.notes,
            )
        return found

    resolved_mount = Path(mount_path).expanduser() if mount_path is not None else Path("/Volumes") / drive_id
    return ExternalDriveEntry(
        drive_id=drive_id,
        volume_label=resolved_mount.name,
        mount_path=resolved_mount,
    )


def compute_manifest_file_id(drive_id: str, relative_path: str) -> str:
    """Deterministic primary key for ``external_drive_manifest``."""
    digest = hashlib.sha256(f"{drive_id}:{relative_path}".encode()).hexdigest()
    return digest[:32]


def is_cloud_excluded(
    relative_path: str,
    *,
    sensitivity_tier: SensitivityTier,
    extra_excludes: Sequence[str] = (),
) -> bool:
    """Return True if a file must NEVER be uploaded to Google Drive."""
    if sensitivity_tier == "vault_local_only":
        return True
    norm = relative_path.lstrip("/")
    for pattern in (*DEFAULT_VAULT_EXCLUDES, *extra_excludes):
        if fnmatch.fnmatch(norm, pattern) or fnmatch.fnmatch(f"/{norm}", pattern):
            return True
    return False


def infer_sruth_candidates(relative_path: str) -> list[str]:
    """Return lightweight, rule-based ``sruth/*`` candidate tags for later triage."""
    lowered = relative_path.lower()
    hits = [
        sruth_name
        for sruth_name, keywords in SRUTH_PATH_HINTS.items()
        if any(kw in lowered for kw in keywords)
    ]
    return hits or ["unassigned"]


def build_volume_row(
    drive: ExternalDriveEntry,
    blob_dest: RcloneBlobDestination,
) -> dict[str, Any]:
    """Collect capacity and mount metadata for one external volume."""
    now_iso = datetime.now(UTC).isoformat()
    total_bytes = 0
    used_bytes = 0
    free_bytes = 0
    if drive.is_mounted:
        try:
            usage = shutil.disk_usage(drive.mount_path)
            total_bytes = usage.total
            used_bytes = usage.used
            free_bytes = usage.free
        except OSError as exc:
            logger.warning("disk_usage_failed", drive_id=drive.drive_id, error=str(exc))

    return {
        "drive_id": drive.drive_id,
        "volume_label": drive.volume_label,
        "mount_path": str(drive.mount_path),
        "is_mounted": drive.is_mounted,
        "gdrive_remote_path": (
            blob_dest.remote_target_for(drive.drive_id) if drive.cloud_upload_allowed else None
        ),
        "sensitivity_tier": drive.sensitivity_tier,
        "cloud_upload_allowed": drive.cloud_upload_allowed,
        "total_bytes": total_bytes,
        "used_bytes": used_bytes,
        "free_bytes": free_bytes,
        "notes": drive.notes,
        "last_seen_utc": now_iso,
    }


def iter_drive_manifest(
    drive: ExternalDriveEntry,
    blob_dest: RcloneBlobDestination,
    *,
    hash_mode: HashMode = "stat",
    limit: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Walk ``drive.mount_path`` in-place (zero copy) and yield manifest rows."""
    if not drive.is_mounted:
        logger.info("external_drive_not_mounted", drive_id=drive.drive_id, mount=str(drive.mount_path))
        return

    scanned_at = datetime.now(UTC).isoformat()
    emitted = 0

    for root, dirs, files in os.walk(drive.mount_path, topdown=True, followlinks=False):
        # Prune OS metadata directories in-place so os.walk never descends into them
        dirs[:] = [
            d
            for d in dirs
            if d not in VOLUME_SKIP_NAMES and not d.startswith("._")
        ]
        root_path = Path(root)
        for name in files:
            if name in VOLUME_SKIP_NAMES or name.startswith("._"):
                continue
            full_path = root_path / name
            try:
                rel_path = full_path.relative_to(drive.mount_path).as_posix()
                stat = full_path.stat()
            except OSError:
                continue

            excluded = is_cloud_excluded(
                rel_path,
                sensitivity_tier=drive.sensitivity_tier,
                extra_excludes=drive.exclude_from_cloud_paths,
            )
            file_tier: SensitivityTier = "vault_local_only" if excluded else drive.sensitivity_tier
            ext = full_path.suffix.lower()
            sha256_val: str | None = None
            if hash_mode == "sha256":
                try:
                    sha256_val = compute_file_hash(full_path)
                except OSError:
                    sha256_val = None

            yield {
                "file_id": compute_manifest_file_id(drive.drive_id, rel_path),
                "drive_id": drive.drive_id,
                "volume_label": drive.volume_label,
                "relative_path": rel_path,
                "filename": name,
                "extension": ext,
                "file_type": get_file_type(full_path, DEFAULT_PATH_GRAMMAR),
                "size_bytes": stat.st_size,
                "mtime_utc": datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat(),
                "sha256": sha256_val,
                "gdrive_uri": None if excluded else blob_dest.build_remote_uri(drive.drive_id, rel_path),
                "sync_state": "skipped_vault_local_only" if excluded else "pending",
                "sensitivity_tier": file_tier,
                "sruth_candidates": infer_sruth_candidates(rel_path),
                "triage_status": "unassigned",
                "scanned_at_utc": scanned_at,
            }
            emitted += 1
            if limit is not None and emitted >= limit:
                return


@dlt.source(name="raw_external_drives")
def external_drives_source(
    drives: Sequence[ExternalDriveEntry] | None = None,
    *,
    config_path: Path | str | None = None,
    blob_dest: RcloneBlobDestination | None = None,
    hash_mode: HashMode = "stat",
    limit: int | None = None,
    sync_receipts: Sequence[RcloneRunReceipt] = (),
) -> Iterator[Any]:
    """General raw external drives DLT source (volumes + file manifest + sync runs)."""
    cfg = load_external_drives_config(config_path)
    resolved_drives = tuple(drives) if drives is not None else cfg.drives
    dest = blob_dest or RcloneBlobDestination(
        RcloneBlobConfig(remote_name=cfg.remote_name, remote_root=cfg.remote_root)
    )

    @dlt.resource(
        name="external_drive_volumes",
        write_disposition="merge",
        primary_key="drive_id",
    )
    def external_drive_volumes() -> Iterator[dict[str, Any]]:
        for drive in resolved_drives:
            yield build_volume_row(drive, dest)

    @dlt.resource(
        name="external_drive_manifest",
        write_disposition="merge",
        primary_key="file_id",
    )
    def external_drive_manifest() -> Iterator[dict[str, Any]]:
        for drive in resolved_drives:
            yield from iter_drive_manifest(drive, dest, hash_mode=hash_mode, limit=limit)

    @dlt.resource(
        name="external_drive_sync_runs",
        write_disposition="append",
        primary_key="run_id",
    )
    def external_drive_sync_runs() -> Iterator[dict[str, Any]]:
        for receipt in sync_receipts:
            yield receipt.to_row()

    yield external_drive_volumes
    yield external_drive_manifest
    if sync_receipts:
        yield external_drive_sync_runs


def create_external_drives_pipeline(
    *,
    local: bool = False,
    duckdb_path: str | None = None,
) -> dlt.Pipeline:
    """Create the canonical DLT pipeline for ``raw_external_drives``."""
    if local:
        dest_factory = named_destinations("duckdb_local")
        destination = dest_factory(database=duckdb_path) if duckdb_path else dest_factory()
    else:
        destination = named_destinations("ducklake_cianfhoghlaim")()

    return dlt.pipeline(
        pipeline_name="raw_external_drives",
        destination=destination,
        dataset_name="raw_external_drives",
    )


def sync_external_drive_to_gdrive(
    drive: ExternalDriveEntry,
    *,
    blob_dest: RcloneBlobDestination | None = None,
    dry_run: bool = False,
    log_path: Path | None = None,
    use_caffeinate: bool = True,
) -> RcloneRunReceipt:
    """Stream one external drive directly to Google Drive via ``rclone``."""
    if not drive.cloud_upload_allowed:
        raise PermissionError(
            f"Drive {drive.drive_id!r} has sensitivity_tier='vault_local_only' "
            "and is blocked from cloud upload."
        )
    dest = blob_dest or RcloneBlobDestination()
    return dest.sync_volume(
        drive.mount_path,
        drive.drive_id,
        extra_excludes=drive.exclude_from_cloud_paths,
        dry_run=dry_run,
        log_path=log_path,
        use_caffeinate=use_caffeinate,
    )


def verify_external_drive_on_gdrive(
    drive: ExternalDriveEntry,
    *,
    blob_dest: RcloneBlobDestination | None = None,
) -> RcloneVerifyReceipt:
    """Verify checksum parity between mounted drive and Google Drive."""
    if not drive.cloud_upload_allowed:
        raise PermissionError(
            f"Drive {drive.drive_id!r} has sensitivity_tier='vault_local_only' "
            "and is not synced to cloud."
        )
    dest = blob_dest or RcloneBlobDestination()
    return dest.verify_volume(
        drive.mount_path,
        drive.drive_id,
        extra_excludes=drive.exclude_from_cloud_paths,
    )


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="General Raw External Hard Drive scanner & zero-copy Google Drive uploader"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Scan a mounted drive into the manifest catalog")
    p_scan.add_argument("--drive", required=True, help="Drive ID or /Volumes/<name>")
    p_scan.add_argument("--mount-path", default=None, help="Explicit mount path override")
    p_scan.add_argument("--config", default=None, help="Path to external_drives.yaml")
    p_scan.add_argument("--hash-mode", choices=("stat", "sha256"), default="stat")
    p_scan.add_argument("--limit", type=int, default=None, help="Cap files scanned (for quick previews)")
    p_scan.add_argument("--dry-run", action="store_true", help="Print summary JSON without writing to DLT")
    p_scan.add_argument("--local", action="store_true", help="Write to local DuckDB instead of DuckLake")

    p_sync = sub.add_parser("sync", help="Stream a mounted drive directly to Google Drive via rclone")
    p_sync.add_argument("--drive", required=True, help="Drive ID or /Volumes/<name>")
    p_sync.add_argument("--mount-path", default=None, help="Explicit mount path override")
    p_sync.add_argument("--config", default=None, help="Path to external_drives.yaml")
    p_sync.add_argument("--dry-run", action="store_true", help="Pass --dry-run to rclone (or print command if rclone missing)")
    p_sync.add_argument("--log-file", default=None, help="Optional rclone JSON log file path")
    p_sync.add_argument("--no-caffeinate", action="store_true", help="Disable macOS caffeinate wrapper")

    p_verify = sub.add_parser("verify", help="Verify checksum parity with rclone check --one-way")
    p_verify.add_argument("--drive", required=True, help="Drive ID or /Volumes/<name>")
    p_verify.add_argument("--mount-path", default=None, help="Explicit mount path override")
    p_verify.add_argument("--config", default=None, help="Path to external_drives.yaml")

    args = parser.parse_args(argv)
    cfg = load_external_drives_config(args.config)
    drive = resolve_drive_entry(args.drive, mount_path=args.mount_path, config=cfg)
    blob_dest = RcloneBlobDestination(
        RcloneBlobConfig(remote_name=cfg.remote_name, remote_root=cfg.remote_root)
    )

    if args.command == "scan":
        vol_row = build_volume_row(drive, blob_dest)
        if args.dry_run:
            count = 0
            total_bytes = 0
            excluded_count = 0
            sruth_counts: dict[str, int] = {}
            sample_rows: list[dict[str, Any]] = []
            for row in iter_drive_manifest(drive, blob_dest, hash_mode=args.hash_mode, limit=args.limit):
                count += 1
                total_bytes += int(row["size_bytes"])
                if row["sync_state"] == "skipped_vault_local_only":
                    excluded_count += 1
                for tag in row["sruth_candidates"]:
                    sruth_counts[tag] = sruth_counts.get(tag, 0) + 1
                if len(sample_rows) < 5:
                    sample_rows.append(row)
            print(
                json.dumps(
                    {
                        "volume": vol_row,
                        "files_scanned": count,
                        "bytes_scanned": total_bytes,
                        "vault_excluded_files": excluded_count,
                        "sruth_candidate_counts": sruth_counts,
                        "sample_rows": sample_rows,
                    },
                    indent=2,
                )
            )
            return 0

        pipeline = create_external_drives_pipeline(local=args.local)
        info = pipeline.run(
            external_drives_source(
                drives=[drive],
                blob_dest=blob_dest,
                hash_mode=args.hash_mode,
                limit=args.limit,
            )
        )
        print(info)
        return 0

    if args.command == "sync":
        log_path = Path(args.log_file).expanduser() if args.log_file else None
        if args.dry_run and not blob_dest.is_available():
            cmd = blob_dest.build_copy_command(
                drive.mount_path,
                drive.drive_id,
                extra_excludes=drive.exclude_from_cloud_paths,
                dry_run=True,
                log_path=log_path,
                use_caffeinate=not args.no_caffeinate,
            )
            print(
                json.dumps(
                    {
                        "rclone_installed": False,
                        "drive_id": drive.drive_id,
                        "mount_path": str(drive.mount_path),
                        "remote_target": blob_dest.remote_target_for(drive.drive_id),
                        "planned_command": cmd,
                    },
                    indent=2,
                )
            )
            return 0

        receipt = sync_external_drive_to_gdrive(
            drive,
            blob_dest=blob_dest,
            dry_run=args.dry_run,
            log_path=log_path,
            use_caffeinate=not args.no_caffeinate,
        )
        print(json.dumps(receipt.to_row(), indent=2))
        return 0 if receipt.returncode == 0 or receipt.hit_upload_limit else receipt.returncode

    if args.command == "verify":
        receipt = verify_external_drive_on_gdrive(drive, blob_dest=blob_dest)
        print(json.dumps(receipt.to_row(), indent=2))
        return 0 if receipt.passed else receipt.returncode

    return 1


if __name__ == "__main__":
    raise SystemExit(_main())
