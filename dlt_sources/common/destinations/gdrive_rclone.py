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
import re
import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

DEFAULT_RCLONE_REMOTE = "gdrive"
DEFAULT_RCLONE_ROOT = "cianfhoghlaim_raw/external_drives"

# Plane 3 encrypted remote contract for zero-egress private `dlithe_vault` backups.
# rclone `crypt` encrypts file contents with XSalsa20+Poly1305 and filenames with
# AES-EME (when `filename_encryption` is enabled, i.e. not `off`).
# Credentials are resolved exclusively via Infisical — never committed or echoed.
DLITHE_CRYPT_REMOTE = "dlithe-crypt:"
DLITHE_CRYPT_CONTENT_CIPHER = "XSalsa20+Poly1305"
DLITHE_CRYPT_FILENAME_CIPHER = "AES-EME"
DLITHE_CRYPT_PASSWORD_SECRET_URI = "infisical://dev-baile/ciandlithe/rclone_crypt_password"
DLITHE_CRYPT_SALT_SECRET_URI = "infisical://dev-baile/ciandlithe/rclone_crypt_salt"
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

# iCloud Drive stub placeholders and macOS custom-icon sentinel files that must
# never be uploaded as real user blobs.
DEFAULT_ICLOUD_EXCLUDES: tuple[str, ...] = (
    "*.icloud",
    "Icon\r",
    ".localized",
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

# Patterns scrubbed from stderr/log tails so OAuth tokens or secrets are never persisted.
_SECRET_REDACTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"""(["']?(?:access_token|refresh_token|client_secret|id_token|api_key|token)["']?\s*[:=]\s*["']?)([^"'\s,}]+)""",
        re.IGNORECASE,
    ),
    re.compile(r"(Authorization\s*:\s*Bearer\s+)([^\s\"']+)", re.IGNORECASE),
    re.compile(r"\bya29\.[A-Za-z0-9._-]+\b"),
)


def _redact_secrets(text: str) -> str:
    """Scrub common OAuth token / credential patterns from log or stderr output."""
    redacted = text
    for pattern in _SECRET_REDACTION_PATTERNS:
        if pattern.groups >= 2:
            redacted = pattern.sub(r"\1[REDACTED]", redacted)
        else:
            redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


def _dedupe_excludes(*groups: Sequence[str]) -> tuple[str, ...]:
    """Flatten exclude pattern sequences while preserving order and dropping duplicates."""
    seen: set[str] = set()
    ordered: list[str] = []
    for group in groups:
        for pattern in group:
            if pattern and pattern not in seen:
                seen.add(pattern)
                ordered.append(pattern)
    return tuple(ordered)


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
    tpslimit: float = 10
    tpslimit_burst: int = 20
    retries: int = 5
    low_level_retries: int = 10
    retries_sleep: str = "10s"
    bwlimit: str | None = None
    order_by: str = "size,mixed,50"
    skip_links: bool = True
    local_unicode_normalization: bool = False
    checksum: bool = False
    stats_interval: str = "30s"
    stats_log_level: str = "NOTICE"
    timeout_seconds: float | None = None
    default_excludes: tuple[str, ...] = DEFAULT_MACOS_EXCLUDES
    icloud_excludes: tuple[str, ...] = DEFAULT_ICLOUD_EXCLUDES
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


@dataclass(frozen=True)
class RcloneTransferReport:
    """Structured report combining an ``rclone copy`` run and optional parity check."""

    copy_receipt: RcloneRunReceipt
    verify_receipt: RcloneVerifyReceipt | None = None
    manifest_path: str | None = None
    included_files: int | None = None
    skipped_files: int | None = None

    @property
    def ok(self) -> bool:
        return self.copy_receipt.returncode == 0 and (
            self.verify_receipt is None or self.verify_receipt.passed
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "manifest_path": self.manifest_path,
            "included_files": self.included_files,
            "skipped_files": self.skipped_files,
            "copy": self.copy_receipt.to_row(),
            "verify": self.verify_receipt.to_row() if self.verify_receipt is not None else None,
        }

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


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

    def get_excludes(self, extra_excludes: Sequence[str] = ()) -> tuple[str, ...]:
        """Return deduplicated exclude patterns including macOS, iCloud, Time Machine, and vault rules."""
        return _dedupe_excludes(
            self.config.default_excludes,
            self.config.icloud_excludes,
            self.config.timemachine_excludes,
            self.config.vault_excludes,
            extra_excludes,
        )

    def build_copy_command(
        self,
        source_path: Path,
        drive_id: str,
        *,
        extra_excludes: Sequence[str] = (),
        dry_run: bool = False,
        log_path: Path | None = None,
        use_caffeinate: bool = False,
        files_from: Path | None = None,
        checksum: bool | None = None,
        local_unicode_normalization: bool | None = None,
    ) -> list[str]:
        """Build the exact ``rclone copy`` argv list without invoking it.

        Always uses resumable ``rclone copy`` (never ``move`` or ``sync --delete``).
        """
        cmd: list[str] = []
        if use_caffeinate and shutil.which("caffeinate"):
            cmd.extend(["caffeinate", "-i"])

        use_checksum = self.config.checksum if checksum is None else checksum
        use_unicode_norm = (
            self.config.local_unicode_normalization
            if local_unicode_normalization is None
            else local_unicode_normalization
        )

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
                "--stats-log-level",
                self.config.stats_log_level,
                "--use-json-log",
            ]
        )
        if self.config.stop_on_upload_limit:
            cmd.append("--drive-stop-on-upload-limit")
        if self.config.fast_list:
            cmd.append("--fast-list")
        if self.config.tpslimit > 0:
            cmd.extend(["--tpslimit", str(self.config.tpslimit), "--tpslimit-burst", str(self.config.tpslimit_burst)])
        if self.config.retries >= 0:
            cmd.extend(["--retries", str(self.config.retries)])
        if self.config.low_level_retries >= 0:
            cmd.extend(["--low-level-retries", str(self.config.low_level_retries)])
        if self.config.retries_sleep:
            cmd.extend(["--retries-sleep", self.config.retries_sleep])
        if self.config.bwlimit:
            cmd.extend(["--bwlimit", self.config.bwlimit])
        if self.config.order_by:
            cmd.extend(["--order-by", self.config.order_by])
        if self.config.skip_links:
            cmd.append("--skip-links")
        if use_unicode_norm:
            cmd.append("--local-unicode-normalization")
        if use_checksum:
            cmd.append("--checksum")
        if files_from is not None:
            cmd.extend(["--files-from-raw", str(files_from)])
        if dry_run:
            cmd.append("--dry-run")
        if log_path is not None:
            cmd.extend(["--log-file", str(log_path)])

        for pattern in self.get_excludes(extra_excludes):
            cmd.extend(["--exclude", pattern])

        return cmd

    def build_check_command(
        self,
        source_path: Path,
        drive_id: str,
        *,
        extra_excludes: Sequence[str] = (),
        files_from: Path | None = None,
        local_unicode_normalization: bool | None = None,
    ) -> list[str]:
        """Build the ``rclone check --one-way`` argv list."""
        use_unicode_norm = (
            self.config.local_unicode_normalization
            if local_unicode_normalization is None
            else local_unicode_normalization
        )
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
        if self.config.tpslimit > 0:
            cmd.extend(["--tpslimit", str(self.config.tpslimit), "--tpslimit-burst", str(self.config.tpslimit_burst)])
        if use_unicode_norm:
            cmd.append("--local-unicode-normalization")
        if files_from is not None:
            cmd.extend(["--files-from-raw", str(files_from)])
        for pattern in self.get_excludes(extra_excludes):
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
        files_from: Path | None = None,
        checksum: bool | None = None,
        local_unicode_normalization: bool | None = None,
        timeout_seconds: float | None = None,
    ) -> RcloneRunReceipt:
        """Stream files from ``source_path`` directly to Google Drive via ``rclone copy``."""
        if not source_path.exists():
            raise FileNotFoundError(f"External volume mount not found: {source_path}")
        if not self.is_available():
            raise RuntimeError(
                f"{self.config.rclone_bin!r} binary not found on PATH. "
                "Install with: brew install rclone && rclone config"
            )

        effective_timeout = self.config.timeout_seconds if timeout_seconds is None else timeout_seconds
        started = datetime.now(UTC)
        run_id = f"{drive_id}_{started.strftime('%Y%m%dT%H%M%SZ')}"
        cmd = self.build_copy_command(
            source_path,
            drive_id,
            extra_excludes=extra_excludes,
            dry_run=dry_run,
            log_path=log_path,
            use_caffeinate=use_caffeinate,
            files_from=files_from,
            checksum=checksum,
            local_unicode_normalization=local_unicode_normalization,
        )
        logger.info(
            "rclone_sync_start",
            drive_id=drive_id,
            source=str(source_path),
            target=self.remote_target_for(drive_id),
            dry_run=dry_run,
        )
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False,
                timeout=effective_timeout,
            )
            returncode = proc.returncode
            stderr_text = proc.stderr or ""
        except subprocess.TimeoutExpired as exc:
            finished = datetime.now(UTC)
            partial_stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            bytes_tx, files_tx, err_count, hit_limit = _parse_rclone_json_logs(partial_stderr)
            msg = f"rclone copy timed out after {effective_timeout}s"
            tail_lines = [*partial_stderr.splitlines()[-14:], msg]
            logger.warning("rclone_sync_timeout", drive_id=drive_id, timeout_seconds=effective_timeout)
            return RcloneRunReceipt(
                run_id=run_id,
                drive_id=drive_id,
                source_path=str(source_path),
                remote_target=self.remote_target_for(drive_id),
                started_at_utc=started.isoformat(),
                finished_at_utc=finished.isoformat(),
                dry_run=dry_run,
                returncode=124,
                bytes_transferred=bytes_tx,
                files_transferred=files_tx,
                errors=max(err_count, 1),
                hit_upload_limit=hit_limit,
                command=tuple(cmd),
                log_path=str(log_path) if log_path is not None else None,
                stderr_tail=_redact_secrets("\n".join(tail_lines)),
            )

        finished = datetime.now(UTC)

        combined_logs = stderr_text
        if log_path is not None and log_path.exists():
            combined_logs = log_path.read_text(encoding="utf-8", errors="replace")

        bytes_tx, files_tx, err_count, hit_limit = _parse_rclone_json_logs(combined_logs)
        tail = _redact_secrets("\n".join(stderr_text.splitlines()[-15:]))

        return RcloneRunReceipt(
            run_id=run_id,
            drive_id=drive_id,
            source_path=str(source_path),
            remote_target=self.remote_target_for(drive_id),
            started_at_utc=started.isoformat(),
            finished_at_utc=finished.isoformat(),
            dry_run=dry_run,
            returncode=returncode,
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
        files_from: Path | None = None,
        local_unicode_normalization: bool | None = None,
        timeout_seconds: float | None = None,
    ) -> RcloneVerifyReceipt:
        """Verify checksum/size parity between source directory and Google Drive."""
        if not source_path.exists():
            raise FileNotFoundError(f"External volume mount not found: {source_path}")
        if not self.is_available():
            raise RuntimeError(
                f"{self.config.rclone_bin!r} binary not found on PATH. "
                "Install with: brew install rclone && rclone config"
            )

        effective_timeout = self.config.timeout_seconds if timeout_seconds is None else timeout_seconds
        checked = datetime.now(UTC)
        cmd = self.build_check_command(
            source_path,
            drive_id,
            extra_excludes=extra_excludes,
            files_from=files_from,
            local_unicode_normalization=local_unicode_normalization,
        )
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False,
                timeout=effective_timeout,
            )
            returncode = proc.returncode
            stderr_text = proc.stderr or ""
        except subprocess.TimeoutExpired as exc:
            partial_stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            _, _, errors, _ = _parse_rclone_json_logs(partial_stderr)
            msg = f"rclone check timed out after {effective_timeout}s"
            tail_lines = [*partial_stderr.splitlines()[-14:], msg]
            return RcloneVerifyReceipt(
                drive_id=drive_id,
                source_path=str(source_path),
                remote_target=self.remote_target_for(drive_id),
                checked_at_utc=checked.isoformat(),
                returncode=124,
                passed=False,
                differences=max(errors, 1),
                command=tuple(cmd),
                stderr_tail=_redact_secrets("\n".join(tail_lines)),
            )

        _, _, errors, _ = _parse_rclone_json_logs(stderr_text)
        tail = _redact_secrets("\n".join(stderr_text.splitlines()[-15:]))

        return RcloneVerifyReceipt(
            drive_id=drive_id,
            source_path=str(source_path),
            remote_target=self.remote_target_for(drive_id),
            checked_at_utc=checked.isoformat(),
            returncode=returncode,
            passed=returncode == 0,
            differences=errors if returncode != 0 else 0,
            command=tuple(cmd),
            stderr_tail=tail,
        )


def _apply_config_overrides(
    config: RcloneBlobConfig | None,
    *,
    remote_name: str | None = None,
    remote_root: str | None = None,
    transfers: int | None = None,
    checkers: int | None = None,
    tpslimit: float | None = None,
    tpslimit_burst: int | None = None,
    drive_chunk_size: str | None = None,
    retries: int | None = None,
    low_level_retries: int | None = None,
    retries_sleep: str | None = None,
    bwlimit: str | None = None,
    fast_list: bool | None = None,
    checksum: bool | None = None,
    local_unicode_normalization: bool | None = None,
    timeout_seconds: float | None = None,
) -> RcloneBlobConfig:
    base = config or RcloneBlobConfig()
    overrides: dict[str, Any] = {}
    for key, val in (
        ("remote_name", remote_name),
        ("remote_root", remote_root),
        ("transfers", transfers),
        ("checkers", checkers),
        ("tpslimit", tpslimit),
        ("tpslimit_burst", tpslimit_burst),
        ("drive_chunk_size", drive_chunk_size),
        ("retries", retries),
        ("low_level_retries", low_level_retries),
        ("retries_sleep", retries_sleep),
        ("bwlimit", bwlimit),
        ("fast_list", fast_list),
        ("checksum", checksum),
        ("local_unicode_normalization", local_unicode_normalization),
        ("timeout_seconds", timeout_seconds),
    ):
        if val is not None:
            overrides[key] = val
    return replace(base, **overrides) if overrides else base


def sync_directory_to_gdrive(
    source_dir: Path,
    remote_subpath: str,
    *,
    config: RcloneBlobConfig | None = None,
    dry_run: bool = True,
    verify_after: bool = False,
    extra_excludes: Sequence[str] = (),
    log_path: Path | None = None,
    use_caffeinate: bool = True,
    remote_name: str | None = None,
    remote_root: str | None = None,
    transfers: int | None = None,
    checkers: int | None = None,
    tpslimit: float | None = None,
    tpslimit_burst: int | None = None,
    drive_chunk_size: str | None = None,
    retries: int | None = None,
    low_level_retries: int | None = None,
    retries_sleep: str | None = None,
    bwlimit: str | None = None,
    fast_list: bool | None = None,
    checksum: bool | None = None,
    local_unicode_normalization: bool | None = None,
    timeout_seconds: float | None = None,
) -> RcloneTransferReport:
    """Safely copy a local directory to Google Drive via resumable ``rclone copy``.

    Defaults to ``dry_run=True`` so callers must opt in explicitly to real uploads.
    Never performs destructive ``move`` or ``sync --delete`` operations.
    """
    cfg = _apply_config_overrides(
        config,
        remote_name=remote_name,
        remote_root=remote_root,
        transfers=transfers,
        checkers=checkers,
        tpslimit=tpslimit,
        tpslimit_burst=tpslimit_burst,
        drive_chunk_size=drive_chunk_size,
        retries=retries,
        low_level_retries=low_level_retries,
        retries_sleep=retries_sleep,
        bwlimit=bwlimit,
        fast_list=fast_list,
        checksum=checksum,
        local_unicode_normalization=local_unicode_normalization,
        timeout_seconds=timeout_seconds,
    )
    dest = RcloneBlobDestination(cfg)
    copy_receipt = dest.sync_volume(
        source_dir,
        remote_subpath,
        extra_excludes=extra_excludes,
        dry_run=dry_run,
        log_path=log_path,
        use_caffeinate=use_caffeinate,
        timeout_seconds=cfg.timeout_seconds,
    )
    verify_receipt: RcloneVerifyReceipt | None = None
    if verify_after and not dry_run and copy_receipt.returncode == 0:
        verify_receipt = dest.verify_volume(
            source_dir,
            remote_subpath,
            extra_excludes=extra_excludes,
            timeout_seconds=cfg.timeout_seconds,
        )
    return RcloneTransferReport(copy_receipt=copy_receipt, verify_receipt=verify_receipt)


def _extract_manifest_rel_paths(
    manifest_path: Path,
    *,
    include_evicted: bool = False,
) -> tuple[list[str], int]:
    """Parse a JSONL transfer manifest and return ``(included_rel_paths, skipped_count)``."""
    included: list[str] = []
    skipped = 0
    seen: set[str] = set()

    with manifest_path.open("r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line:
                continue
            entry = json.loads(line)
            if not isinstance(entry, dict):
                skipped += 1
                continue
            if entry.get("cloud_upload_allowed") is False or entry.get("sync_state") == "skipped_vault_local_only":
                skipped += 1
                continue
            if not include_evicted and (entry.get("is_evicted") is True or entry.get("is_local") is False):
                skipped += 1
                continue
            rel = entry.get("rel_path") or entry.get("relative_path") or entry.get("path")
            if not isinstance(rel, str) or not rel.strip():
                skipped += 1
                continue
            clean_rel = rel.lstrip("/")
            if clean_rel in seen:
                continue
            seen.add(clean_rel)
            included.append(clean_rel)

    return included, skipped


def transfer_manifest_to_gdrive(
    manifest_path: Path,
    source_root: Path,
    remote_subpath: str,
    *,
    config: RcloneBlobConfig | None = None,
    dry_run: bool = True,
    verify_after: bool = False,
    include_evicted: bool = False,
    extra_excludes: Sequence[str] = (),
    log_path: Path | None = None,
    use_caffeinate: bool = True,
    remote_name: str | None = None,
    remote_root: str | None = None,
    transfers: int | None = None,
    checkers: int | None = None,
    tpslimit: float | None = None,
    tpslimit_burst: int | None = None,
    drive_chunk_size: str | None = None,
    retries: int | None = None,
    low_level_retries: int | None = None,
    retries_sleep: str | None = None,
    bwlimit: str | None = None,
    fast_list: bool | None = None,
    checksum: bool | None = None,
    local_unicode_normalization: bool | None = None,
    timeout_seconds: float | None = None,
) -> RcloneTransferReport:
    """Copy only eligible files listed in a JSONL manifest via ``rclone copy --files-from-raw``.

    Compatible with manifests containing ``rel_path``, ``relative_path``, or ``path`` keys.
    Skips evicted/non-local entries (unless ``include_evicted=True``) and any entry marked
    ``cloud_upload_allowed=false`` or ``sync_state="skipped_vault_local_only"``.
    Defaults to ``dry_run=True``.
    """
    if not manifest_path.exists():
        raise FileNotFoundError(f"Transfer manifest not found: {manifest_path}")

    cfg = _apply_config_overrides(
        config,
        remote_name=remote_name,
        remote_root=remote_root,
        transfers=transfers,
        checkers=checkers,
        tpslimit=tpslimit,
        tpslimit_burst=tpslimit_burst,
        drive_chunk_size=drive_chunk_size,
        retries=retries,
        low_level_retries=low_level_retries,
        retries_sleep=retries_sleep,
        bwlimit=bwlimit,
        fast_list=fast_list,
        checksum=checksum,
        local_unicode_normalization=local_unicode_normalization,
        timeout_seconds=timeout_seconds,
    )
    dest = RcloneBlobDestination(cfg)
    included, skipped = _extract_manifest_rel_paths(
        manifest_path,
        include_evicted=include_evicted,
    )
    if not included:
        now_iso = datetime.now(UTC).isoformat()
        empty_receipt = RcloneRunReceipt(
            run_id=f"{remote_subpath}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}",
            drive_id=remote_subpath,
            source_path=str(source_root),
            remote_target=dest.remote_target_for(remote_subpath),
            started_at_utc=now_iso,
            finished_at_utc=now_iso,
            dry_run=dry_run,
            returncode=0,
            bytes_transferred=0,
            files_transferred=0,
            errors=0,
            hit_upload_limit=False,
            command=(),
            log_path=str(log_path) if log_path is not None else None,
            stderr_tail="",
        )
        return RcloneTransferReport(
            copy_receipt=empty_receipt,
            verify_receipt=None,
            manifest_path=str(manifest_path),
            included_files=0,
            skipped_files=skipped,
        )

    tmp_files_from: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".rclone_files_from.txt",
            delete=False,
        ) as tmp:
            for rel in included:
                tmp.write(f"{rel}\n")
            tmp_files_from = Path(tmp.name)

        copy_receipt = dest.sync_volume(
            source_root,
            remote_subpath,
            extra_excludes=extra_excludes,
            dry_run=dry_run,
            log_path=log_path,
            use_caffeinate=use_caffeinate,
            files_from=tmp_files_from,
            timeout_seconds=cfg.timeout_seconds,
        )
        verify_receipt: RcloneVerifyReceipt | None = None
        if verify_after and not dry_run and copy_receipt.returncode == 0:
            verify_receipt = dest.verify_volume(
                source_root,
                remote_subpath,
                extra_excludes=extra_excludes,
                files_from=tmp_files_from,
                timeout_seconds=cfg.timeout_seconds,
            )
    finally:
        if tmp_files_from is not None and tmp_files_from.exists():
            tmp_files_from.unlink(missing_ok=True)

    return RcloneTransferReport(
        copy_receipt=copy_receipt,
        verify_receipt=verify_receipt,
        manifest_path=str(manifest_path),
        included_files=len(included),
        skipped_files=skipped,
    )


def _parse_rclone_config_show(output: str) -> dict[str, str]:
    """Parse ``rclone config show <remote>`` INI output into lowercase key/value pairs."""
    parsed: dict[str, str] = {}
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(";") or line.startswith("["):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        parsed[key.strip().lower()] = value.strip()
    return parsed


def is_crypt_remote(remote_name: str, *, runner: Any = None) -> bool:
    """Return ``True`` only if ``remote_name`` is an rclone ``crypt`` remote with filename encryption enabled.

    Inspects ``rclone config show <remote>`` via ``runner`` (defaults to ``subprocess.run``).
    Never echoes or logs config output because it may contain obscured passwords.
    Fails closed (returns ``False``) if rclone is unavailable, the remote is missing,
    ``type`` is not ``crypt`` (case-insensitive), or ``filename_encryption`` is ``off``.
    """
    clean_name = remote_name.strip().split(":", 1)[0].strip()
    if not clean_name:
        return False

    cmd = ["rclone", "config", "show", clean_name]
    exec_runner = runner or subprocess.run
    try:
        proc = exec_runner(cmd, capture_output=True, text=True, check=False)
    except OSError:
        return False

    if getattr(proc, "returncode", 1) != 0:
        return False

    stdout = getattr(proc, "stdout", "") or ""
    cfg = _parse_rclone_config_show(stdout)
    if cfg.get("type", "").lower() != "crypt":
        return False

    # rclone defaults filename_encryption to "standard" when omitted.
    filename_encryption = cfg.get("filename_encryption", "standard").lower()
    if filename_encryption == "off":
        return False

    return True


def require_crypt_for_private_vault(remote_spec: str, *, runner: Any = None) -> str:
    """Validate that ``remote_spec`` targets an encrypted rclone ``crypt`` remote for ``dlithe_vault``.

    Expected Plane 3 remote contract:
    - Remote name: :data:`DLITHE_CRYPT_REMOTE` (``"dlithe-crypt:"``)
    - Content cipher: ``XSalsa20+Poly1305``
    - Filename cipher: ``AES-EME`` (``filename_encryption != "off"``)
    - Secrets: :data:`DLITHE_CRYPT_PASSWORD_SECRET_URI` and :data:`DLITHE_CRYPT_SALT_SECRET_URI`

    Raises ``ValueError`` if ``remote_spec`` is malformed or unencrypted; never falls back to plaintext.
    """
    spec = remote_spec.strip()
    if not spec or ":" not in spec:
        raise ValueError(
            f"Private dlithe_vault backup requires an rclone crypt remote spec with ':' "
            f"(e.g. {DLITHE_CRYPT_REMOTE!r}); got {remote_spec!r}."
        )
    remote_name = spec.split(":", 1)[0].strip()
    if not is_crypt_remote(remote_name, runner=runner):
        raise ValueError(
            f"Refusing unencrypted remote {remote_name!r} for private dlithe_vault backup. "
            f"Configure an rclone crypt remote ({DLITHE_CRYPT_CONTENT_CIPHER} content + "
            f"{DLITHE_CRYPT_FILENAME_CIPHER} filename encryption, filename_encryption != 'off') "
            f"backed by {DLITHE_CRYPT_PASSWORD_SECRET_URI} and {DLITHE_CRYPT_SALT_SECRET_URI}."
        )
    return spec


def build_cryptcheck_command(local_path: str, remote_spec: str) -> list[str]:
    """Build the ``rclone cryptcheck <local_path> <remote_spec> --one-way`` argv list."""
    return ["rclone", "cryptcheck", local_path, remote_spec, "--one-way"]


def verify_dlithe_crypt_backup(
    local_path: str,
    remote_spec: str = DLITHE_CRYPT_REMOTE,
    *,
    runner: Any = None,
) -> RcloneVerifyReceipt:
    """Verify a private ``dlithe_vault`` backup against an encrypted ``rclone crypt`` remote.

    Enforces :func:`require_crypt_for_private_vault` before invoking
    :func:`build_cryptcheck_command` so plaintext remotes are always rejected.
    """
    validated_remote = require_crypt_for_private_vault(remote_spec, runner=runner)
    cmd = build_cryptcheck_command(local_path, validated_remote)
    exec_runner = runner or subprocess.run
    checked = datetime.now(UTC)
    proc = exec_runner(cmd, capture_output=True, text=True, check=False)
    returncode = int(getattr(proc, "returncode", 1))
    stderr_text = getattr(proc, "stderr", "") or ""
    _, _, errors, _ = _parse_rclone_json_logs(stderr_text)
    tail = _redact_secrets("\n".join(stderr_text.splitlines()[-15:]))
    return RcloneVerifyReceipt(
        drive_id="dlithe_vault",
        source_path=local_path,
        remote_target=validated_remote,
        checked_at_utc=checked.isoformat(),
        returncode=returncode,
        passed=returncode == 0,
        differences=errors if returncode != 0 else 0,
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
    "DEFAULT_ICLOUD_EXCLUDES",
    "DEFAULT_MACOS_EXCLUDES",
    "DEFAULT_RCLONE_REMOTE",
    "DEFAULT_RCLONE_ROOT",
    "DEFAULT_TIMEMACHINE_NOISE_EXCLUDES",
    "DEFAULT_VAULT_EXCLUDES",
    "DLITHE_CRYPT_CONTENT_CIPHER",
    "DLITHE_CRYPT_FILENAME_CIPHER",
    "DLITHE_CRYPT_PASSWORD_SECRET_URI",
    "DLITHE_CRYPT_REMOTE",
    "DLITHE_CRYPT_SALT_SECRET_URI",
    "RcloneBlobConfig",
    "RcloneBlobDestination",
    "RcloneRunReceipt",
    "RcloneTransferReport",
    "RcloneVerifyReceipt",
    "build_cryptcheck_command",
    "get_gdrive_rclone_destination",
    "is_crypt_remote",
    "require_crypt_for_private_vault",
    "sync_directory_to_gdrive",
    "transfer_manifest_to_gdrive",
    "verify_dlithe_crypt_backup",
]
