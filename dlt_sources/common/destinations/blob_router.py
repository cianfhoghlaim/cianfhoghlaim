"""Unified blob-storage destination router (``local`` | ``gdrive`` | ``garage``).

Switches raw PDF/blob targets via ``CIANFHOGHLAIM_BLOB_BACKEND`` without
changing DLT source code:

- ``local``  — writes under ``stedding/ingest_queue/`` (offline dev default).
- ``gdrive`` — delegates to :class:`RcloneBlobDestination` with Google
  Drive-specific flags (``--drive-chunk-size 128M``, ``--tpslimit 10``).
- ``garage`` — targets self-hosted Garage S3 (``GARAGE_S3_ENDPOINT`` +
  ``GARAGE_BUCKET``, default ``public-pdfs``) using S3-compatible ``rclone``
  flags (no Drive-only flags).

All three backends unconditionally enforce ``DEFAULT_VAULT_EXCLUDES`` so
private vault corpora (``dlithe_vault``, ``chosaint_vault``, ``identity``,
``.gnupg``, ``*.key``, ``*.pem``) can never be uploaded.
"""
from __future__ import annotations

import os
import shutil
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from .gdrive_rclone import (
    DEFAULT_MACOS_EXCLUDES,
    DEFAULT_RCLONE_ROOT,
    DEFAULT_RCLONE_REMOTE,
    DEFAULT_VAULT_EXCLUDES,
    RcloneBlobConfig,
    RcloneBlobDestination,
)

BlobBackend = Literal["local", "gdrive", "garage"]
VALID_BLOB_BACKENDS: tuple[BlobBackend, ...] = ("local", "gdrive", "garage")

DEFAULT_LOCAL_BLOB_ROOT = "stedding/ingest_queue"
DEFAULT_GARAGE_BUCKET = "public-pdfs"
DEFAULT_GARAGE_REGION = "garage"
DEFAULT_GARAGE_REMOTE = "garage"
DEFAULT_GARAGE_PREFIX = "british_isles"


def resolve_garage_s3_endpoint(explicit: str | None = None) -> str:
    """Resolve Garage S3 endpoint honoring local, Docker, and SSH-tunnel env vars."""
    if explicit:
        return explicit.rstrip("/")
    env_val = os.getenv("GARAGE_S3_ENDPOINT") or os.getenv("AWS_ENDPOINT_URL")
    if env_val:
        return env_val.rstrip("/")
    in_docker = Path("/.dockerenv").exists() or os.getenv("IN_DOCKER") == "1"
    return "http://garage:3900" if in_docker else "http://127.0.0.1:3900"


def resolve_garage_bucket(explicit: str | None = None) -> str:
    """Resolve Garage S3 bucket (defaults to ``public-pdfs``)."""
    raw = (
        explicit
        or os.getenv("GARAGE_BUCKET")
        or DEFAULT_GARAGE_BUCKET
    ).strip()
    if raw.startswith("s3://"):
        raw = raw[5:]
    return raw.strip("/") or DEFAULT_GARAGE_BUCKET


def resolve_blob_backend(explicit: str | None = None) -> BlobBackend:
    """Resolve active blob backend from arg or ``CIANFHOGHLAIM_BLOB_BACKEND``."""
    raw = (explicit or os.getenv("CIANFHOGHLAIM_BLOB_BACKEND") or "local").strip().lower()
    if raw not in VALID_BLOB_BACKENDS:
        raise ValueError(
            f"Unknown blob backend {raw!r}; expected one of {VALID_BLOB_BACKENDS}"
        )
    return raw  # type: ignore[return-value]


@dataclass(frozen=True)
class BlobRouterConfig:
    """Configuration shared across ``local``, ``gdrive``, and ``garage`` backends."""

    backend: BlobBackend = field(default_factory=resolve_blob_backend)
    local_root: str = field(
        default_factory=lambda: os.getenv("CIANFHOGHLAIM_LOCAL_BLOB_ROOT", DEFAULT_LOCAL_BLOB_ROOT)
    )
    gdrive_remote: str = field(
        default_factory=lambda: os.getenv("CIANFHOGHLAIM_GDRIVE_REMOTE", DEFAULT_RCLONE_REMOTE)
    )
    gdrive_root: str = field(
        default_factory=lambda: os.getenv("CIANFHOGHLAIM_GDRIVE_RAW_ROOT", DEFAULT_RCLONE_ROOT)
    )
    garage_remote: str = field(
        default_factory=lambda: os.getenv("GARAGE_RCLONE_REMOTE", DEFAULT_GARAGE_REMOTE)
    )
    garage_endpoint: str = field(default_factory=resolve_garage_s3_endpoint)
    garage_bucket: str = field(default_factory=resolve_garage_bucket)
    garage_region: str = field(
        default_factory=lambda: os.getenv("GARAGE_REGION") or os.getenv("AWS_REGION") or DEFAULT_GARAGE_REGION
    )
    garage_prefix: str = field(
        default_factory=lambda: os.getenv("GARAGE_PDF_PREFIX", DEFAULT_GARAGE_PREFIX)
    )
    default_excludes: tuple[str, ...] = DEFAULT_MACOS_EXCLUDES
    vault_excludes: tuple[str, ...] = DEFAULT_VAULT_EXCLUDES
    rclone_bin: str = "rclone"
    transfers: int = 8
    checkers: int = 16
    s3_chunk_size: str = "16M"


class LocalBlobDestination:
    """Offline/local filesystem blob destination under ``stedding/ingest_queue/``."""

    def __init__(self, config: BlobRouterConfig) -> None:
        self.config = config
        self.backend: BlobBackend = "local"

    def remote_target_for(self, namespace: str) -> str:
        clean_root = self.config.local_root.rstrip("/")
        clean_ns = namespace.strip("/")
        return f"{clean_root}/{clean_ns}" if clean_ns else clean_root

    def build_remote_uri(self, namespace: str, relative_path: str) -> str:
        target = self.remote_target_for(namespace)
        return f"file://{target}/{relative_path.lstrip('/')}"

    def is_available(self) -> bool:
        return True

    def get_excludes(self, extra_excludes: Sequence[str] = ()) -> tuple[str, ...]:
        return (*self.config.default_excludes, *self.config.vault_excludes, *extra_excludes)

    def build_copy_command(
        self,
        source_path: Path,
        namespace: str,
        *,
        extra_excludes: Sequence[str] = (),
        dry_run: bool = False,
    ) -> list[str]:
        cmd = [
            self.config.rclone_bin,
            "copy",
            str(source_path),
            self.remote_target_for(namespace),
            "--transfers",
            str(self.config.transfers),
            "--checkers",
            str(self.config.checkers),
        ]
        for pattern in self.get_excludes(extra_excludes):
            cmd.extend(["--exclude", pattern])
        if dry_run:
            cmd.append("--dry-run")
        return cmd


class GarageS3BlobDestination:
    """S3-compatible Garage blob destination via ``rclone`` (zero Drive-only flags)."""

    def __init__(self, config: BlobRouterConfig) -> None:
        self.config = config
        self.backend: BlobBackend = "garage"

    def remote_target_for(self, namespace: str) -> str:
        parts = [self.config.garage_bucket.strip("/")]
        if self.config.garage_prefix.strip("/"):
            parts.append(self.config.garage_prefix.strip("/"))
        if namespace.strip("/"):
            parts.append(namespace.strip("/"))
        return f"{self.config.garage_remote}:{'/'.join(parts)}"

    def build_remote_uri(self, namespace: str, relative_path: str) -> str:
        target = self.remote_target_for(namespace).split(":", 1)[1]
        return f"s3://{target}/{relative_path.lstrip('/')}"

    def is_available(self) -> bool:
        return shutil.which(self.config.rclone_bin) is not None

    def get_excludes(self, extra_excludes: Sequence[str] = ()) -> tuple[str, ...]:
        return (*self.config.default_excludes, *self.config.vault_excludes, *extra_excludes)

    def build_copy_command(
        self,
        source_path: Path,
        namespace: str,
        *,
        extra_excludes: Sequence[str] = (),
        dry_run: bool = False,
    ) -> list[str]:
        cmd = [
            self.config.rclone_bin,
            "copy",
            str(source_path),
            self.remote_target_for(namespace),
            "--s3-provider",
            "Other",
            "--s3-endpoint",
            self.config.garage_endpoint,
            "--s3-region",
            self.config.garage_region,
            "--s3-force-path-style",
            "--s3-chunk-size",
            self.config.s3_chunk_size,
            "--transfers",
            str(self.config.transfers),
            "--checkers",
            str(self.config.checkers),
            "--use-json-log",
        ]
        for pattern in self.get_excludes(extra_excludes):
            cmd.extend(["--exclude", pattern])
        if dry_run:
            cmd.append("--dry-run")
        return cmd


def get_blob_destination(
    backend: str | None = None,
    *,
    config: BlobRouterConfig | None = None,
) -> LocalBlobDestination | RcloneBlobDestination | GarageS3BlobDestination:
    """Return the active blob destination for ``local``, ``gdrive``, or ``garage``."""
    resolved = resolve_blob_backend(backend or (config.backend if config else None))
    cfg = config or BlobRouterConfig(backend=resolved)

    if resolved == "local":
        return LocalBlobDestination(cfg)
    if resolved == "gdrive":
        rclone_cfg = RcloneBlobConfig(
            remote_name=cfg.gdrive_remote,
            remote_root=cfg.gdrive_root,
            transfers=cfg.transfers,
            checkers=cfg.checkers,
            default_excludes=cfg.default_excludes,
            vault_excludes=cfg.vault_excludes,
            rclone_bin=cfg.rclone_bin,
        )
        return RcloneBlobDestination(rclone_cfg)
    return GarageS3BlobDestination(cfg)


__all__ = [
    "DEFAULT_GARAGE_BUCKET",
    "DEFAULT_GARAGE_PREFIX",
    "DEFAULT_GARAGE_REGION",
    "DEFAULT_GARAGE_REMOTE",
    "DEFAULT_LOCAL_BLOB_ROOT",
    "VALID_BLOB_BACKENDS",
    "BlobBackend",
    "BlobRouterConfig",
    "GarageS3BlobDestination",
    "LocalBlobDestination",
    "get_blob_destination",
    "resolve_blob_backend",
    "resolve_garage_bucket",
    "resolve_garage_s3_endpoint",
]
