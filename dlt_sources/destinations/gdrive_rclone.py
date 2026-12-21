"""dlt_sources.destinations.gdrive_rclone — Zero-local-copy Google Drive raw blob destination.

Streams arbitrary binary files directly from mounted external volumes
(e.g. ``/Volumes/<drive>``) to Google Drive (20 TB Google AI Ultra) via
``rclone`` without staging or duplicating multi-terabyte files onto the
local SSD.

Structured metadata and manifests belong in ``ducklake_cianfhoghlaim``
(or ``duckdb_local``); this destination handles the Tier-0 raw blob
archive plane so downstream ``sruth/*`` verticals can triage and pull
only the files they need later.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

DEFAULT_RCLONE_REMOTE = "gdrive"
DEFAULT_RCLONE_ROOT = "cianfhoghlaim_raw/external_drives"
DEFAULT_MACOS_EXCLUDES: tuple[str, ...] = (
    ".Spotlight-V100/**",
    ".Trashes/**",
    ".fseventsd/**",
    ".TemporaryItems/**",
    ".DocumentRevisions-V100/**",
    ".DS_Store",
    "._*",
    "Thumbs.db",
)

# Time Machine OS internals, transient caches, and reproducible dependency trees
# that flood Google Drive's per-second file-creation rate limit without adding user value.
DEFAULT_TIMEMACHINE_NOISE_EXCLUDES: tuple[str, ...] = (
    "**/*.inprogress/**",
    "**/Data/private/**",
    "**/Data/System/**",
    "**/Data/Library/Caches/**",
    "**/Library/Caches/**",
    "**/Library/Developer/CoreSimulator/**",
    "**/Library/Containers/**/Cache/**",
    "**/node_modules/**",
    "**/.venv/**",
    "**/__pycache__/**",
    "**/.cache/**",
)

# Vault / zero-egress patterns that MUST NEVER be uploaded to external cloud storage
# per GEMINI.md and sruth/README.md.
DEFAULT_VAULT_EXCLUDES: tuple[str, ...] = (
    "**/dlithe_vault/**",
    "**/chosaint_vault/**",
    "**/identity/**",
    "**/.gnupg/**",
    "**/*.key",
    "**/*.pem",
)


@dataclass(frozen=True)
class RcloneBlobConfig:
    """Configuration for streaming raw blobs to Google Drive via rclone."""

    remote_name: str = field(
        default_factory=lambda: os.getenv("CIANFHOGHLAIM_GDRIVE_REMOTE", DEFAULT_RCLONE_REMOTE)
    )
    remote_root: str = field(
        default_factory=lambda: os.getenv("CIANFHOGHLAIM_GDRIVE_RAW_ROOT", DEFAULT_RCLONE_ROOT)
    )
    transfers: int = 8
    checkers: int = 16
    drive_chunk_size: str = "128M"
    stop_on_upload_limit: bool = True
    fast_list: bool = True
    tpslimit: int = 10
    tpslimit_burst: int = 20
    order_by: str = "size,mixed,50"
    skip_links: bool = True
    stats_interval: str = "30s"
    default_excludes: tuple[str, ...] = DEFAULT_MACOS_EXCLUDES
    timemachine_excludes: tuple[str, ...] = DEFAULT_TIMEMACHINE_NOISE_EXCLUDES
    vault_excludes: tuple[str, ...] = DEFAULT_VAULT_EXCLUDES
    rclone_bin: str = "rclone"


@dataclass(frozen=True)
class RcloneRunReceipt:
    """Structured result from an ``rclone copy`` streaming upload."""

    run_id: str
    drive_id: str
    source_path: str
    remote_target: str
    started_at_utc: str
    finished_at_utc: str
    dry_run: bool
    returncode: int
    bytes_transferred: int
    files_transferred: int
    errors: int
    hit_upload_limit: bool
    command: tuple[str, ...]
    log_path: str | None = None
    stderr_tail: str = ""

    def to_row(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "drive_id": self.drive_id,
            "source_path": self.source_path,
            "remote_target": self.remote_target,
            "started_at_utc": self.started_at_utc,
            "finished_at_utc": self.finished_at_utc,
            "dry_run": self.dry_run,
            "returncode": self.returncode,
            "bytes_transferred": self.bytes_transferred,
            "files_transferred": self.files_transferred,
            "errors": self.errors,
            "hit_upload_limit": self.hit_upload_limit,
            "command": " ".join(self.command),
            "log_path": self.log_path,
            "stderr_tail": self.stderr_tail,
        }


@dataclass(frozen=True)
class RcloneVerifyReceipt:
    """Structured result from an ``rclone check --one-way`` parity check."""

    drive_id: str
    source_path: str
    remote_target: str
    checked_at_utc: str
    returncode: int
    passed: bool
    differences: int
    command: tuple[str, ...]
    stderr_tail: str = ""

    def to_row(self) -> dict[str, Any]:
        return {
            "drive_id": self.drive_id,
            "source_path": self.source_path,
            "remote_target": self.remote_target,
            "checked_at_utc": self.checked_at_utc,
            "returncode": self.returncode,
            "passed": self.passed,
            "differences": self.differences,
            "command": " ".join(self.command),
            "stderr_tail": self.stderr_tail,
        }


def _parse_rclone_json_logs(text: str) -> tuple[int, int, int, bool]:
    """Extract (bytes_transferred, files_transferred, errors, hit_upload_limit) from rclone JSON logs."""
    bytes_transferred = 0
    files_transferred = 0
    errors = 0
    hit_upload_limit = False

    for line in text.splitlines():
        line_str = line.strip()
        if not line_str:
            continue
        if "userRateLimitExceeded" in line_str or "upload limit" in line_str.lower():
            hit_upload_limit = True
        if not line_str.startswith("{"):
            continue
        try:
            payload = json.loads(line_str)
        except json.JSONDecodeError:
            continue
        stats = payload.get("stats")
        if isinstance(stats, dict):
            if isinstance(stats.get("bytes"), int):
                bytes_transferred = max(bytes_transferred, stats["bytes"])
            if isinstance(stats.get("transfers"), int):
                files_transferred = max(files_transferred, stats["transfers"])
            if isinstance(stats.get("errors"), int):
                errors = max(errors, stats["errors"])
        msg = str(payload.get("msg", ""))
        if "upload limit" in msg.lower() or "userratelimitexceeded" in msg.lower():
            hit_upload_limit = True
        if payload.get("level") == "error":
            errors = max(errors, 1)

    return bytes_transferred, files_transferred, errors, hit_upload_limit


class RcloneBlobDestination:
    """Zero-local-copy raw blob archive destination backed by ``rclone``."""

    def __init__(self, config: RcloneBlobConfig | None = None) -> None:
        self.config = config or RcloneBlobConfig()

    def remote_target_for(self, drive_id: str) -> str:
        clean_root = self.config.remote_root.strip("/")
        clean_drive = drive_id.strip("/")
        return f"{self.config.remote_name}:{clean_root}/{clean_drive}"

    def build_remote_uri(self, drive_id: str, relative_path: str) -> str:
        clean_root = self.config.remote_root.strip("/")
        clean_drive = drive_id.strip("/")
        clean_rel = relative_path.lstrip("/")
        return f"{self.config.remote_name}://{clean_root}/{clean_drive}/{clean_rel}"

    def is_available(self) -> bool:
        return shutil.which(self.config.rclone_bin) is not None

    def build_copy_command(
        self,
        source_path: Path,
        drive_id: str,
        *,
        extra_excludes: Sequence[str] = (),
        dry_run: bool = False,
        log_path: Path | None = None,
        use_caffeinate: bool = False,
    ) -> list[str]:
        """Build the exact ``rclone copy`` argv list without invoking it."""
        cmd: list[str] = []
        if use_caffeinate and shutil.which("caffeinate"):
            cmd.extend(["caffeinate", "-i"])

        cmd.extend(
            [
                self.config.rclone_bin,
                "copy",
                str(source_path),
                self.remote_target_for(drive_id),
                "--transfers",
                str(self.config.transfers),
                "--checkers",
                str(self.config.checkers),
                "--drive-chunk-size",
                self.config.drive_chunk_size,
                "--stats",
                self.config.stats_interval,
                "--use-json-log",
            ]
        )
        if self.config.stop_on_upload_limit:
            cmd.append("--drive-stop-on-upload-limit")
        if self.config.fast_list:
            cmd.append("--fast-list")
        if self.config.tpslimit > 0:
            cmd.extend(["--tpslimit", str(self.config.tpslimit), "--tpslimit-burst", str(self.config.tpslimit_burst)])
        if self.config.order_by:
            cmd.extend(["--order-by", self.config.order_by])
        if self.config.skip_links:
            cmd.append("--skip-links")
        if dry_run:
            cmd.append("--dry-run")
        if log_path is not None:
            cmd.extend(["--log-file", str(log_path)])

        for pattern in (
            *self.config.default_excludes,
            *self.config.timemachine_excludes,
            *self.config.vault_excludes,
            *extra_excludes,
        ):
            cmd.extend(["--exclude", pattern])

        return cmd

    def build_check_command(
        self,
        source_path: Path,
        drive_id: str,
        *,
        extra_excludes: Sequence[str] = (),
    ) -> list[str]:
        """Build the ``rclone check --one-way`` argv list."""
        cmd = [
            self.config.rclone_bin,
            "check",
            str(source_path),
            self.remote_target_for(drive_id),
            "--one-way",
            "--checkers",
            str(self.config.checkers),
            "--use-json-log",
        ]
        if self.config.fast_list:
            cmd.append("--fast-list")
        if self.config.skip_links:
            cmd.append("--skip-links")
        for pattern in (
            *self.config.default_excludes,
            *self.config.timemachine_excludes,
            *self.config.vault_excludes,
            *extra_excludes,
        ):
            cmd.extend(["--exclude", pattern])
        return cmd

    def sync_volume(
        self,
        source_path: Path,
        drive_id: str,
        *,
        extra_excludes: Sequence[str] = (),
        dry_run: bool = False,
        log_path: Path | None = None,
        use_caffeinate: bool = True,
    ) -> RcloneRunReceipt:
        """Stream files from ``source_path`` directly to Google Drive."""
        if not source_path.exists():
            raise FileNotFoundError(f"External volume mount not found: {source_path}")
        if not self.is_available():
            raise RuntimeError(
                f"{self.config.rclone_bin!r} binary not found on PATH. "
                "Install with: brew install rclone && rclone config"
            )

        started = datetime.now(UTC)
        run_id = f"{drive_id}_{started.strftime('%Y%m%dT%H%M%SZ')}"
        cmd = self.build_copy_command(
            source_path,
            drive_id,
            extra_excludes=extra_excludes,
            dry_run=dry_run,
            log_path=log_path,
            use_caffeinate=use_caffeinate,
        )
        logger.info(
            "rclone_sync_start",
            drive_id=drive_id,
            source=str(source_path),
            target=self.remote_target_for(drive_id),
            dry_run=dry_run,
        )
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        finished = datetime.now(UTC)

        combined_logs = proc.stderr or ""
        if log_path is not None and log_path.exists():
            combined_logs = log_path.read_text(encoding="utf-8", errors="replace")

        bytes_tx, files_tx, err_count, hit_limit = _parse_rclone_json_logs(combined_logs)
        tail = "\n".join((proc.stderr or "").splitlines()[-15:])

        return RcloneRunReceipt(
            run_id=run_id,
            drive_id=drive_id,
            source_path=str(source_path),
            remote_target=self.remote_target_for(drive_id),
            started_at_utc=started.isoformat(),
            finished_at_utc=finished.isoformat(),
            dry_run=dry_run,
            returncode=proc.returncode,
            bytes_transferred=bytes_tx,
            files_transferred=files_tx,
            errors=err_count,
            hit_upload_limit=hit_limit,
            command=tuple(cmd),
            log_path=str(log_path) if log_path is not None else None,
            stderr_tail=tail,
        )

    def verify_volume(
        self,
        source_path: Path,
        drive_id: str,
        *,
        extra_excludes: Sequence[str] = (),
    ) -> RcloneVerifyReceipt:
        """Verify checksum parity between mounted drive and Google Drive."""
        if not source_path.exists():
            raise FileNotFoundError(f"External volume mount not found: {source_path}")
        if not self.is_available():
            raise RuntimeError(
                f"{self.config.rclone_bin!r} binary not found on PATH. "
                "Install with: brew install rclone && rclone config"
            )

        checked = datetime.now(UTC)
        cmd = self.build_check_command(
            source_path,
            drive_id,
            extra_excludes=extra_excludes,
        )
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        _, _, errors, _ = _parse_rclone_json_logs(proc.stderr or "")
        tail = "\n".join((proc.stderr or "").splitlines()[-15:])

        return RcloneVerifyReceipt(
            drive_id=drive_id,
            source_path=str(source_path),
            remote_target=self.remote_target_for(drive_id),
            checked_at_utc=checked.isoformat(),
            returncode=proc.returncode,
            passed=proc.returncode == 0,
            differences=errors if proc.returncode != 0 else 0,
            command=tuple(cmd),
            stderr_tail=tail,
        )


def get_gdrive_rclone_destination(
    remote_name: str | None = None,
    remote_root: str | None = None,
    *,
    transfers: int = 4,
    checkers: int = 8,
    drive_chunk_size: str = "64M",
    stop_on_upload_limit: bool = True,
) -> RcloneBlobDestination:
    """Factory returning a configured :class:`RcloneBlobDestination`."""
    cfg = RcloneBlobConfig(
        remote_name=remote_name or os.getenv("CIANFHOGHLAIM_GDRIVE_REMOTE", DEFAULT_RCLONE_REMOTE),
        remote_root=remote_root or os.getenv("CIANFHOGHLAIM_GDRIVE_RAW_ROOT", DEFAULT_RCLONE_ROOT),
        transfers=transfers,
        checkers=checkers,
        drive_chunk_size=drive_chunk_size,
        stop_on_upload_limit=stop_on_upload_limit,
    )
    return RcloneBlobDestination(cfg)


__all__ = [
    "DEFAULT_MACOS_EXCLUDES",
    "DEFAULT_RCLONE_REMOTE",
    "DEFAULT_RCLONE_ROOT",
    "DEFAULT_VAULT_EXCLUDES",
    "RcloneBlobConfig",
    "RcloneBlobDestination",
    "RcloneRunReceipt",
    "RcloneVerifyReceipt",
    "get_gdrive_rclone_destination",
]
