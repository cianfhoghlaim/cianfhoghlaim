"""dlt_sources.local.ios_backups — Generalized iOS / iPadOS MobileSync Backup & IPSW DLT Source.

Reads unencrypted and Apple-encrypted iPhone & iPad local backups
(``MobileSync/Backup/<UDID>/`` and archived ``<UDID>-YYYYMMDD-HHMMSS/`` snapshots)
plus ``.ipsw`` OS firmware restore bundles directly in-place (zero local SSD copy).

Implements both:
1. A generalized YAML / auto-discovery DLT source (``ios_backups_source``) that works
   for any macOS, Linux, or removable-volume Apple backup directory tree.
2. Three concrete pre-configured external-volume sources:
   - ``ios_backup_00008140_source`` -> ``/Volumes/newvolume/00008140-001611CC0102801C`` (A18 iPhone)
   - ``ios_backup_00008112_source`` -> ``/Volumes/newvolume/00008112-000E28510CA3601E`` (M2 iPad)
   - ``ios_backup_00008112_20261120_012207_source`` ->
     ``/Volumes/newvolume/00008112-000E28510CA3601E-20261120-012207`` (M2 iPad archived snapshot)

Zero-egress & Plane-3 contract:
- Personal backups default to local ``0600`` DuckDB (``stedding/lakehouse/ios_backups_catalog.duckdb``).
- Raw backup offloads require ``archive-crypt`` (XSalsa20+Poly1305 + AES-EME) via
  :class:`RcloneBlobDestination` and fail closed on plaintext cloud remotes.
- Retains valid WGS84 ``Photos.sqlite`` GPS coordinates by default (``include_gps=True``),
  normalizing Apple CoreData's ``-180.0`` no-fix sentinel to ``None``.
"""

from __future__ import annotations

import argparse
import contextlib
import gzip
import hashlib
import itertools
import json
import os
import plistlib
import re
import shutil
import sqlite3
import subprocess
import zlib
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import dlt
import structlog
import yaml

from dlt_sources.common.destinations import named_destinations
from dlt_sources.common.destinations.gdrive_rclone import (
    RcloneBlobConfig,
    RcloneBlobDestination,
    RcloneRunReceipt,
    RcloneVerifyReceipt,
)

from ._ios_keybag import (
    AppleBackupKeybag,
    BackupDirIdentity,
    MBFileRecord,
    cocoa_timestamp_to_iso_utc,
    compute_manifest_file_id,
    decrypt_file_to_secure_temp,
    inspect_ipsw_archive,
    normalize_apple_gps,
    parse_backup_dir_identity,
    parse_mbfile_blob,
    resolve_shard_path,
)
from .external_drives import SRUTH_PATH_HINTS, SensitivityTier

logger = structlog.get_logger(__name__)

SourceKind = Literal["mobilesync_backup", "ipsw_firmware"]

DEFAULT_IOS_BACKUPS_DUCKDB: Path = Path("stedding/lakehouse/ios_backups_catalog.duckdb")
DEFAULT_ARCHIVE_CRYPT_REMOTE: str = "archive-crypt"
DEFAULT_ARCHIVE_CRYPT_ROOT: str = "personal_media/ios_backups"
DEFAULT_PASSPHRASE_ENV_VAR: str = "IOS_BACKUP_PASSPHRASE"

DEFAULT_CONFIG_CANDIDATES: tuple[Path, ...] = (
    Path("stedding/ios_backups.yaml"),
    Path("ios_backups.yaml"),
)

# File extensions surfaced in the `ios_backup_app_documents` user-authored document view.
APP_DOCUMENT_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".pdf",
        ".goodnotes",
        ".notability",
        ".md",
        ".markdown",
        ".txt",
        ".rtf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".csv",
        ".tsv",
        ".ppt",
        ".pptx",
        ".pages",
        ".numbers",
        ".key",
        ".epub",
        ".m4a",
        ".mp3",
        ".wav",
        ".caf",
    }
)

# Plaintext cloud remote names blocked for non-public personal/vault backups.
_PLAINTEXT_CLOUD_REMOTES: frozenset[str] = frozenset(
    {"gdrive", "archive-raw", "onedrive", "s3", "r2"}
)


@dataclass(frozen=True)
class IOSBackupPrivacyConfig:
    """Privacy & field-extraction policy for iOS/iPadOS backup ingestion."""

    sensitivity_tier: SensitivityTier = "personal"
    include_gps: bool = True
    include_message_bodies: bool = False
    include_note_bodies: bool = False
    redact_hardware_serials: bool = False


@dataclass(frozen=True)
class IOSBackupSourceEntry:
    """One configured iPhone/iPad MobileSync backup directory or IPSW archive."""

    source_slug: str
    path: Path
    device_label: str = ""
    source_kind: SourceKind = "mobilesync_backup"
    expected_device_family: str | None = None
    sensitivity_tier: SensitivityTier = "personal"
    notes: str = ""

    @property
    def exists_on_disk(self) -> bool:
        if self.source_kind == "ipsw_firmware":
            return self.path.is_file()
        return self.path.is_dir()


# The three canonical external-volume backup sources on `/Volumes/newvolume`.
CANONICAL_IOS_BACKUP_00008140 = IOSBackupSourceEntry(
    source_slug="ios_backup_00008140",
    device_label="iphone_a18_primary",
    path=Path("/Volumes/newvolume/00008140-001611CC0102801C"),
    source_kind="mobilesync_backup",
    expected_device_family="iPhone",
    sensitivity_tier="personal",
    notes="Primary iPhone (CPID 0x8140 Apple A18 / A18 Pro) rolling MobileSync backup",
)

CANONICAL_IOS_BACKUP_00008112 = IOSBackupSourceEntry(
    source_slug="ios_backup_00008112",
    device_label="ipad_m2_primary",
    path=Path("/Volumes/newvolume/00008112-000E28510CA3601E"),
    source_kind="mobilesync_backup",
    expected_device_family="iPad",
    sensitivity_tier="personal",
    notes="Primary iPad (CPID 0x8112 Apple M2) rolling MobileSync backup",
)

CANONICAL_IOS_BACKUP_00008112_SNAPSHOT_20261120 = IOSBackupSourceEntry(
    source_slug="ios_backup_00008112_20261120_012207",
    device_label="ipad_m2_primary",
    path=Path("/Volumes/newvolume/00008112-000E28510CA3601E-20261120-012207"),
    source_kind="mobilesync_backup",
    expected_device_family="iPad",
    sensitivity_tier="personal",
    notes="Archived point-in-time Apple M2 iPad MobileSync snapshot (2026-11-20T01:22:07Z)",
)

DEFAULT_THREE_VOLUME_SOURCES: tuple[IOSBackupSourceEntry, ...] = (
    CANONICAL_IOS_BACKUP_00008140,
    CANONICAL_IOS_BACKUP_00008112,
    CANONICAL_IOS_BACKUP_00008112_SNAPSHOT_20261120,
)


@dataclass(frozen=True)
class SnapshotDiffPair:
    """Explicit `(base, target)` backup source slug pair for longitudinal diffing."""

    base_source_slug: str
    target_source_slug: str


@dataclass(frozen=True)
class IOSBackupsConfig:
    """Top-level configuration loaded from ``stedding/ios_backups.yaml`` or defaults."""

    remote_name: str = DEFAULT_ARCHIVE_CRYPT_REMOTE
    remote_root: str = DEFAULT_ARCHIVE_CRYPT_ROOT
    passphrase_env_var: str = DEFAULT_PASSPHRASE_ENV_VAR
    privacy: IOSBackupPrivacyConfig = field(default_factory=IOSBackupPrivacyConfig)
    auto_discover_roots: tuple[Path, ...] = (Path("/Volumes/newvolume"),)
    sources: tuple[IOSBackupSourceEntry, ...] = DEFAULT_THREE_VOLUME_SOURCES
    diff_pairs: tuple[SnapshotDiffPair, ...] = (
        SnapshotDiffPair(
            base_source_slug="ios_backup_00008112_20261120_012207",
            target_source_slug="ios_backup_00008112",
        ),
    )
    ipsw_paths: tuple[Path, ...] = ()


def load_ios_backups_config(config_path: str | Path | None = None) -> IOSBackupsConfig:
    """Load ``IOSBackupsConfig`` from YAML or return the canonical three-source defaults."""
    resolved_path: Path | None = None
    if config_path is not None:
        candidate = Path(config_path).expanduser()
        if candidate.is_file():
            resolved_path = candidate
    else:
        for cand in DEFAULT_CONFIG_CANDIDATES:
            if cand.is_file():
                resolved_path = cand
                break

    if resolved_path is None:
        return IOSBackupsConfig()

    raw = yaml.safe_load(resolved_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        return IOSBackupsConfig()

    priv_raw = raw.get("privacy") if isinstance(raw.get("privacy"), dict) else {}
    privacy = IOSBackupPrivacyConfig(
        sensitivity_tier=priv_raw.get("sensitivity_tier", "personal"),
        include_gps=bool(priv_raw.get("include_gps", True)),
        include_message_bodies=bool(priv_raw.get("include_message_bodies", False)),
        include_note_bodies=bool(priv_raw.get("include_note_bodies", False)),
        redact_hardware_serials=bool(priv_raw.get("redact_hardware_serials", False)),
    )

    auto_roots = tuple(
        Path(str(p)).expanduser()
        for p in (raw.get("auto_discover_roots") or [])
        if str(p).strip()
    )

    entries: list[IOSBackupSourceEntry] = []
    for item in raw.get("sources") or []:
        if not isinstance(item, dict) or not item.get("path"):
            continue
        p = Path(str(item["path"])).expanduser()
        slug = str(item.get("source_slug") or re.sub(r"[^A-Za-z0-9_]+", "_", p.name).lower())
        entries.append(
            IOSBackupSourceEntry(
                source_slug=slug,
                path=p,
                device_label=str(item.get("device_label") or slug),
                source_kind=item.get("source_kind", "mobilesync_backup"),
                expected_device_family=item.get("expected_device_family"),
                sensitivity_tier=item.get("sensitivity_tier", privacy.sensitivity_tier),
                notes=str(item.get("notes") or ""),
            )
        )

    diff_pairs: list[SnapshotDiffPair] = []
    for dp in raw.get("diff_pairs") or []:
        if isinstance(dp, dict) and dp.get("base_source_slug") and dp.get("target_source_slug"):
            diff_pairs.append(
                SnapshotDiffPair(
                    base_source_slug=str(dp["base_source_slug"]),
                    target_source_slug=str(dp["target_source_slug"]),
                )
            )

    ipsw_paths = tuple(
        Path(str(p)).expanduser() for p in (raw.get("ipsw_paths") or []) if str(p).strip()
    )

    return IOSBackupsConfig(
        remote_name=str(raw.get("remote_name") or DEFAULT_ARCHIVE_CRYPT_REMOTE),
        remote_root=str(raw.get("remote_root") or DEFAULT_ARCHIVE_CRYPT_ROOT),
        passphrase_env_var=str(raw.get("passphrase_env_var") or DEFAULT_PASSPHRASE_ENV_VAR),
        privacy=privacy,
        auto_discover_roots=auto_roots,
        sources=tuple(entries) if entries else DEFAULT_THREE_VOLUME_SOURCES,
        diff_pairs=tuple(diff_pairs),
        ipsw_paths=ipsw_paths,
    )


def is_mobilesync_backup_dir(path: Path) -> bool:
    """Return True if ``path`` looks like an Apple MobileSync backup folder."""
    if not path.is_dir():
        return False
    return any(
        (path / marker).is_file()
        for marker in ("Manifest.plist", "Info.plist", "Status.plist", "Manifest.db")
    )


def discover_all_sources(cfg: IOSBackupsConfig) -> tuple[list[IOSBackupSourceEntry], list[Path]]:
    """Combine explicitly configured backup sources with auto-discovered backups & IPSWs."""
    seen_paths: set[Path] = set()
    backups: list[IOSBackupSourceEntry] = []
    ipsws: list[Path] = []
    seen_ipsws: set[Path] = set()

    for src in cfg.sources:
        if src.source_kind == "ipsw_firmware":
            if src.path not in seen_ipsws:
                seen_ipsws.add(src.path)
                ipsws.append(src.path)
        else:
            seen_paths.add(src.path)
            backups.append(src)

    for ipsw_p in cfg.ipsw_paths:
        if ipsw_p not in seen_ipsws:
            seen_ipsws.add(ipsw_p)
            ipsws.append(ipsw_p)

    for root in cfg.auto_discover_roots:
        if not root.is_dir():
            continue
        try:
            children = sorted(root.iterdir())
        except OSError:
            continue
        for child in children:
            if child.suffix.lower() == ".ipsw" and child.is_file() and child not in seen_ipsws:
                seen_ipsws.add(child)
                ipsws.append(child)
            elif child not in seen_paths and is_mobilesync_backup_dir(child):
                seen_paths.add(child)
                slug = "ios_backup_" + re.sub(r"[^A-Za-z0-9]+", "_", child.name).strip("_").lower()
                backups.append(
                    IOSBackupSourceEntry(
                        source_slug=slug,
                        path=child,
                        device_label=child.name,
                        source_kind="mobilesync_backup",
                        sensitivity_tier=cfg.privacy.sensitivity_tier,
                        notes=f"Auto-discovered under {root}",
                    )
                )

    return backups, ipsws


def _maybe_redact_identifier(value: str | None, *, redact: bool) -> str | None:
    if not value:
        return None
    if not redact:
        return value
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]
    return f"sha256:{digest}"


def _read_plist_safe(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        with path.open("rb") as fh:
            loaded = plistlib.load(fh)
            return loaded if isinstance(loaded, dict) else {}
    except Exception as exc:
        logger.warning("ios_backup_plist_parse_failed", path=str(path), error=str(exc))
        return {}


def _classify_apple_domain(domain: str) -> tuple[str, str | None]:
    """Split an Apple MobileBackup ``domain`` into ``(domain_category, app_bundle_id)``."""
    if domain.startswith("AppDomain-"):
        return ("app_container", domain.removeprefix("AppDomain-"))
    if domain.startswith("AppDomainGroup-"):
        return ("app_group", domain.removeprefix("AppDomainGroup-"))
    if domain.startswith("AppDomainPlugin-"):
        return ("app_plugin", domain.removeprefix("AppDomainPlugin-"))
    if domain.startswith("SysContainerDomain-"):
        return ("system_container", domain.removeprefix("SysContainerDomain-"))
    if domain.startswith("SysSharedContainerDomain-"):
        return ("system_shared_container", domain.removeprefix("SysSharedContainerDomain-"))
    if domain in {
        "HomeDomain",
        "CameraRollDomain",
        "MediaDomain",
        "RootDomain",
        "SystemPreferencesDomain",
        "WirelessDomain",
        "KeychainDomain",
        "HealthDomain",
        "KeyboardDomain",
        "DatabaseDomain",
        "ManagedPreferencesDomain",
    }:
        return (domain, None)
    return ("other_domain", None)


def _infer_sruth_candidates(domain: str, relative_path: str) -> list[str]:
    lowered = f"{domain}/{relative_path}".lower()
    matched = [
        sruth
        for sruth, keywords in SRUTH_PATH_HINTS.items()
        if any(kw in lowered for kw in keywords)
    ]
    return sorted(matched)


def _sqlite_table_columns(conn: sqlite3.Connection, table_name: str) -> set[str]:
    try:
        cur = conn.execute(f"PRAGMA table_info({table_name})")
        return {str(row[1]) for row in cur.fetchall()}
    except sqlite3.Error:
        return set()


def _sqlite_tables(conn: sqlite3.Connection) -> set[str]:
    try:
        cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        return {str(row[0]) for row in cur.fetchall()}
    except sqlite3.Error:
        return set()


@contextlib.contextmanager
def _open_sqlite_readonly(db_path: Path) -> Iterator[sqlite3.Connection]:
    uri = f"file:{db_path.as_posix()}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


@dataclass
class _OpenedBackupSession:
    """Ephemeral read-only session over one MobileSync backup directory."""

    source: IOSBackupSourceEntry
    identity: BackupDirIdentity
    info_plist: dict[str, Any]
    manifest_plist: dict[str, Any]
    status_plist: dict[str, Any]
    is_encrypted: bool
    keybag: AppleBackupKeybag | None
    manifest_db_path: Path | None
    unlock_status: str
    file_index: dict[tuple[str, str], tuple[str, MBFileRecord]] = field(default_factory=dict)


@contextlib.contextmanager
def _open_backup_session(
    source: IOSBackupSourceEntry,
    *,
    passphrase: str | None = None,
) -> Iterator[_OpenedBackupSession]:
    """Open control plists and (if unencrypted or passphrase-unlocked) ``Manifest.db``."""
    bdir = source.path
    info_plist = _read_plist_safe(bdir / "Info.plist")
    manifest_plist = _read_plist_safe(bdir / "Manifest.plist")
    status_plist = _read_plist_safe(bdir / "Status.plist")
    identity = parse_backup_dir_identity(
        bdir, info_plist=info_plist, manifest_plist=manifest_plist
    )

    is_encrypted = bool(manifest_plist.get("IsEncrypted", False))
    raw_manifest_db = bdir / "Manifest.db"

    if not raw_manifest_db.is_file():
        yield _OpenedBackupSession(
            source=source,
            identity=identity,
            info_plist=info_plist,
            manifest_plist=manifest_plist,
            status_plist=status_plist,
            is_encrypted=is_encrypted,
            keybag=None,
            manifest_db_path=None,
            unlock_status="MISSING_MANIFEST_DB",
        )
        return

    if not is_encrypted:
        yield _OpenedBackupSession(
            source=source,
            identity=identity,
            info_plist=info_plist,
            manifest_plist=manifest_plist,
            status_plist=status_plist,
            is_encrypted=False,
            keybag=None,
            manifest_db_path=raw_manifest_db,
            unlock_status="UNENCRYPTED_READY",
        )
        return

    keybag_bytes = manifest_plist.get("BackupKeyBag")
    manifest_key_blob = manifest_plist.get("ManifestKey")
    if not isinstance(keybag_bytes, bytes) or not isinstance(manifest_key_blob, bytes):
        yield _OpenedBackupSession(
            source=source,
            identity=identity,
            info_plist=info_plist,
            manifest_plist=manifest_plist,
            status_plist=status_plist,
            is_encrypted=True,
            keybag=None,
            manifest_db_path=None,
            unlock_status="ENCRYPTED_MISSING_KEYBAG",
        )
        return

    if not passphrase:
        yield _OpenedBackupSession(
            source=source,
            identity=identity,
            info_plist=info_plist,
            manifest_plist=manifest_plist,
            status_plist=status_plist,
            is_encrypted=True,
            keybag=None,
            manifest_db_path=None,
            unlock_status="ENCRYPTED_LOCKED_NO_PASSPHRASE",
        )
        return

    keybag = AppleBackupKeybag.from_bytes(keybag_bytes)
    keybag.unlock(passphrase)
    manifest_aes_key = keybag.unwrap_prefixed_key(manifest_key_blob)

    with decrypt_file_to_secure_temp(
        raw_manifest_db, manifest_aes_key, suffix=".manifest.sqlite"
    ) as dec_manifest_path:
        yield _OpenedBackupSession(
            source=source,
            identity=identity,
            info_plist=info_plist,
            manifest_plist=manifest_plist,
            status_plist=status_plist,
            is_encrypted=True,
            keybag=keybag,
            manifest_db_path=dec_manifest_path,
            unlock_status="ENCRYPTED_UNLOCKED",
        )


@contextlib.contextmanager
def _open_domain_sqlite(
    session: _OpenedBackupSession,
    domain: str,
    relative_path: str,
) -> Iterator[sqlite3.Connection | None]:
    """Open an inner iOS SQLite database shard (decrypting to ``0600`` temp if encrypted)."""
    lookup = session.file_index.get((domain, relative_path))
    if lookup is not None:
        file_id, mbfile = lookup
    else:
        file_id = compute_manifest_file_id(domain, relative_path)
        mbfile = None

    shard_path = resolve_shard_path(session.source.path, file_id)
    if not shard_path.is_file():
        yield None
        return

    if not session.is_encrypted:
        with _open_sqlite_readonly(shard_path) as conn:
            yield conn
        return

    if session.keybag is None or mbfile is None or not mbfile.encryption_key:
        yield None
        return

    file_aes_key = session.keybag.unwrap_prefixed_key(mbfile.encryption_key)
    with (
        decrypt_file_to_secure_temp(
            shard_path,
            file_aes_key,
            logical_size=mbfile.size_bytes if mbfile.size_bytes > 0 else None,
            suffix=".domain.sqlite",
        ) as dec_db_path,
        _open_sqlite_readonly(dec_db_path) as conn,
    ):
        yield conn


def _iter_manifest_files_from_session(
    session: _OpenedBackupSession,
    *,
    limit: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Stream decoded ``Manifest.db`` ``Files`` rows and populate ``session.file_index``."""
    if session.manifest_db_path is None:
        return

    with _open_sqlite_readonly(session.manifest_db_path) as conn:
        if "Files" not in _sqlite_tables(conn):
            return
        sql = "SELECT fileID, domain, relativePath, flags, file FROM Files"
        params: tuple[Any, ...] = ()
        if limit is not None and limit > 0:
            sql += " LIMIT ?"
            params = (limit,)

        for row in conn.execute(sql, params):
            file_id = str(row["fileID"])
            domain = str(row["domain"] or "")
            rel_path = str(row["relativePath"] or "")
            flags = int(row["flags"]) if row["flags"] is not None else 0
            blob = bytes(row["file"]) if row["file"] is not None else None

            mbfile = parse_mbfile_blob(blob, flags=flags)
            session.file_index[(domain, rel_path)] = (file_id, mbfile)

            domain_cat, bundle_id = _classify_apple_domain(domain)
            shard_path = resolve_shard_path(session.source.path, file_id)
            shard_subpath = f"{file_id[:2]}/{file_id}"

            yield {
                "backup_id": session.identity.backup_id,
                "source_slug": session.source.source_slug,
                "device_udid": session.identity.device_udid,
                "file_id": file_id,
                "domain": domain,
                "domain_category": domain_cat,
                "app_bundle_id": bundle_id,
                "relative_path": rel_path,
                "file_extension": Path(rel_path).suffix.lower() if rel_path else "",
                "shard_subpath": shard_subpath,
                "flags": flags,
                "entry_type": mbfile.entry_type,
                "size_bytes": mbfile.size_bytes,
                "posix_mode": mbfile.mode,
                "mtime_epoch": mbfile.mtime_epoch,
                "mtime_utc": mbfile.mtime_utc,
                "birth_utc": mbfile.birth_utc,
                "protection_class": mbfile.protection_class,
                "sha1_digest": mbfile.sha1_digest,
                "is_encrypted_blob": mbfile.encryption_key is not None,
                "symlink_target": mbfile.symlink_target,
                "blob_present_on_disk": shard_path.is_file(),
                "sruth_candidates": _infer_sruth_candidates(domain, rel_path),
            }


def _build_snapshot_row(
    session: _OpenedBackupSession,
    *,
    privacy: IOSBackupPrivacyConfig,
    blob_dest: RcloneBlobDestination,
    manifest_file_count: int,
    total_logical_bytes: int,
) -> dict[str, Any]:
    info = session.info_plist
    manifest = session.manifest_plist
    status = session.status_plist
    lockdown = manifest.get("Lockdown") if isinstance(manifest.get("Lockdown"), dict) else {}

    product_type = (
        info.get("Product Type")
        or lockdown.get("ProductType")
        or session.identity.inferred_device_family
    )
    product_version = info.get("Product Version") or lockdown.get("ProductVersion")
    build_version = info.get("Build Version") or lockdown.get("BuildVersion")
    device_name = info.get("Device Name") or info.get("Display Name") or lockdown.get("DeviceName")

    installed_apps = info.get("Installed Applications")
    manifest_apps = manifest.get("Applications")
    app_count = (
        len(installed_apps)
        if isinstance(installed_apps, list)
        else (len(manifest_apps) if isinstance(manifest_apps, dict) else 0)
    )

    last_backup_dt = info.get("Last Backup Date") or status.get("Date") or manifest.get("Date")
    last_backup_utc = (
        last_backup_dt.replace(tzinfo=UTC).isoformat()
        if isinstance(last_backup_dt, datetime) and last_backup_dt.tzinfo is None
        else (last_backup_dt.isoformat() if isinstance(last_backup_dt, datetime) else None)
    )

    redact = privacy.redact_hardware_serials
    udid_out = (
        _maybe_redact_identifier(session.identity.device_udid, redact=redact)
        or session.identity.device_udid
    )

    return {
        "backup_id": session.identity.backup_id,
        "source_slug": session.source.source_slug,
        "device_label": session.source.device_label or session.source.source_slug,
        "backup_path": str(session.source.path),
        "mounted_online": True,
        "device_udid": udid_out,
        "udid_format": session.identity.udid_format,
        "chip_cpid": session.identity.chip_cpid,
        "chip_marketing_name": session.identity.chip_marketing_name,
        "device_family": (
            session.source.expected_device_family
            or session.identity.inferred_device_family
            or ("iPad" if str(product_type or "").startswith("iPad") else "iPhone")
        ),
        "is_archived_snapshot": session.identity.is_archived_snapshot,
        "snapshot_tag": session.identity.snapshot_tag,
        "snapshot_timestamp_utc": session.identity.snapshot_timestamp_utc,
        "device_name": str(device_name) if device_name else None,
        "product_type": str(product_type) if product_type else None,
        "product_version": str(product_version) if product_version else None,
        "build_version": str(build_version) if build_version else None,
        "serial_number": _maybe_redact_identifier(
            str(info.get("Serial Number") or lockdown.get("SerialNumber") or "") or None,
            redact=redact,
        ),
        "imei": _maybe_redact_identifier(
            str(info.get("IMEI") or "") or None,
            redact=redact,
        ),
        "is_encrypted": session.is_encrypted,
        "keybag_unlock_status": session.unlock_status,
        "was_passcode_set": bool(manifest.get("WasPasscodeSet", False)),
        "is_full_backup": bool(status.get("IsFullBackup", False)),
        "snapshot_state": str(status.get("SnapshotState") or "unknown"),
        "backup_protocol_version": str(status.get("Version") or manifest.get("Version") or ""),
        "last_backup_utc": last_backup_utc,
        "installed_app_count": app_count,
        "manifest_file_count": manifest_file_count,
        "total_logical_bytes": total_logical_bytes,
        "sensitivity_tier": session.source.sensitivity_tier,
        "archive_crypt_uri": blob_dest.remote_target_for(session.source.source_slug),
        "cataloged_at_utc": datetime.now(UTC).isoformat(),
    }


def _iter_apps_from_session(session: _OpenedBackupSession) -> Iterator[dict[str, Any]]:
    manifest_apps = session.manifest_plist.get("Applications")
    manifest_map = manifest_apps if isinstance(manifest_apps, dict) else {}
    installed_list = session.info_plist.get("Installed Applications")
    bundle_ids: set[str] = set(str(k) for k in manifest_map)
    if isinstance(installed_list, list):
        bundle_ids.update(str(b) for b in installed_list if b)

    for bundle_id in sorted(bundle_ids):
        meta = manifest_map.get(bundle_id)
        meta_dict = meta if isinstance(meta, dict) else {}
        yield {
            "backup_id": session.identity.backup_id,
            "source_slug": session.source.source_slug,
            "device_udid": session.identity.device_udid,
            "bundle_id": bundle_id,
            "bundle_version": str(meta_dict.get("CFBundleVersion") or "") or None,
            "short_version": str(meta_dict.get("CFBundleShortVersionString") or "") or None,
            "container_path": str(meta_dict.get("Path") or "") or None,
            "is_listed_in_info_plist": (
                bundle_id in installed_list if isinstance(installed_list, list) else False
            ),
        }


def _iter_photos_from_session(
    session: _OpenedBackupSession,
    *,
    include_gps: bool = True,
) -> Iterator[dict[str, Any]]:
    """Extract Camera Roll metadata from ``CameraRollDomain`` ``Media/PhotoData/Photos.sqlite``."""
    with _open_domain_sqlite(session, "CameraRollDomain", "Media/PhotoData/Photos.sqlite") as conn:
        if conn is None or "ZASSET" not in _sqlite_tables(conn):
            return

        cols = _sqlite_table_columns(conn, "ZASSET")
        select_exprs = [
            "Z_PK AS z_pk",
            "ZUUID AS asset_uuid" if "ZUUID" in cols else "CAST(Z_PK AS TEXT) AS asset_uuid",
            "ZFILENAME AS filename" if "ZFILENAME" in cols else "NULL AS filename",
            "ZDIRECTORY AS directory" if "ZDIRECTORY" in cols else "NULL AS directory",
            "ZDATECREATED AS date_created" if "ZDATECREATED" in cols else "NULL AS date_created",
            "ZMODIFICATIONDATE AS mod_date" if "ZMODIFICATIONDATE" in cols else "NULL AS mod_date",
            "ZWIDTH AS width" if "ZWIDTH" in cols else "NULL AS width",
            "ZHEIGHT AS height" if "ZHEIGHT" in cols else "NULL AS height",
            "ZKIND AS media_kind" if "ZKIND" in cols else "0 AS media_kind",
            "ZFAVORITE AS is_favorite" if "ZFAVORITE" in cols else "0 AS is_favorite",
            "ZHIDDEN AS is_hidden" if "ZHIDDEN" in cols else "0 AS is_hidden",
            "ZLATITUDE AS latitude" if "ZLATITUDE" in cols else "NULL AS latitude",
            "ZLONGITUDE AS longitude" if "ZLONGITUDE" in cols else "NULL AS longitude",
            (
                "ZUNIFORMTYPEIDENTIFIER AS uti"
                if "ZUNIFORMTYPEIDENTIFIER" in cols
                else "NULL AS uti"
            ),
        ]
        sql = f"SELECT {', '.join(select_exprs)} FROM ZASSET"
        for row in conn.execute(sql):
            uuid_val = str(row["asset_uuid"] or f"zpk_{row['z_pk']}")
            if include_gps:
                lat, lon = normalize_apple_gps(row["latitude"], row["longitude"])
            else:
                lat, lon = (None, None)

            directory = str(row["directory"] or "")
            filename = str(row["filename"] or "")
            rel_media_path = f"Media/{directory}/{filename}".strip("/") if filename else None
            media_file_id = (
                compute_manifest_file_id("CameraRollDomain", rel_media_path)
                if rel_media_path
                else None
            )

            yield {
                "backup_id": session.identity.backup_id,
                "source_slug": session.source.source_slug,
                "device_udid": session.identity.device_udid,
                "asset_uuid": uuid_val,
                "filename": filename or None,
                "directory": directory or None,
                "camera_roll_file_id": media_file_id,
                "captured_at_utc": cocoa_timestamp_to_iso_utc(row["date_created"]),
                "modified_at_utc": cocoa_timestamp_to_iso_utc(row["mod_date"]),
                "width": int(row["width"]) if row["width"] is not None else None,
                "height": int(row["height"]) if row["height"] is not None else None,
                "media_kind": "video" if row["media_kind"] == 1 else "photo",
                "uniform_type_identifier": str(row["uti"]) if row["uti"] else None,
                "is_favorite": bool(row["is_favorite"]),
                "is_hidden": bool(row["is_hidden"]),
                "latitude": lat,
                "longitude": lon,
                "has_valid_gps": lat is not None and lon is not None,
            }


def _extract_printable_note_preview(compressed_blob: bytes | None) -> str | None:
    """Decompress an Apple Notes ``ZICNOTEDATA.ZDATA`` gzip/zlib protobuf payload into printable text."""
    if not compressed_blob:
        return None
    raw: bytes | None = None
    with contextlib.suppress(OSError, zlib.error):
        raw = gzip.decompress(compressed_blob)
    if raw is None:
        with contextlib.suppress(zlib.error):
            raw = zlib.decompress(compressed_blob)
    if not raw:
        return None
    decoded = raw.decode("utf-8", errors="ignore")
    runs = re.findall(r"[\w\s.,;:!?'\"()\-/€£$@#%&+=]{4,}", decoded)
    cleaned = " ".join(part.strip() for part in runs if part.strip())
    return cleaned[:4000] if cleaned else None


def _iter_notes_from_session(
    session: _OpenedBackupSession,
    *,
    include_note_bodies: bool = False,
) -> Iterator[dict[str, Any]]:
    """Extract structured note metadata from ``AppDomainGroup-group.com.apple.notes`` ``NoteStore.sqlite``."""
    with _open_domain_sqlite(
        session, "AppDomainGroup-group.com.apple.notes", "NoteStore.sqlite"
    ) as conn:
        if conn is None:
            return
        tables = _sqlite_tables(conn)
        if "ZICCLOUDSYNCINGOBJECT" not in tables:
            return

        cols = _sqlite_table_columns(conn, "ZICCLOUDSYNCINGOBJECT")
        title_col = (
            "ZTITLE1" if "ZTITLE1" in cols else ("ZTITLE2" if "ZTITLE2" in cols else "NULL")
        )
        snippet_col = "ZSNIPPET" if "ZSNIPPET" in cols else "NULL"
        ident_col = (
            "ZIDENTIFIER"
            if "ZIDENTIFIER" in cols
            else "CAST(Z_PK AS TEXT)"
        )
        cdate_col = (
            "ZCREATIONDATE3"
            if "ZCREATIONDATE3" in cols
            else ("ZCREATIONDATE1" if "ZCREATIONDATE1" in cols else "NULL")
        )
        mdate_col = (
            "ZMODIFICATIONDATE1"
            if "ZMODIFICATIONDATE1" in cols
            else ("ZMODIFICATIONDATE" if "ZMODIFICATIONDATE" in cols else "NULL")
        )
        notedata_fk = "ZNOTEDATA" if "ZNOTEDATA" in cols else None

        has_notedata_table = "ZICNOTEDATA" in tables and notedata_fk is not None
        if include_note_bodies and has_notedata_table:
            sql = (
                f"SELECT o.Z_PK AS z_pk, o.{ident_col} AS note_id, o.{title_col} AS title, "
                f"o.{snippet_col} AS snippet, o.{cdate_col} AS created_ts, "
                f"o.{mdate_col} AS modified_ts, nd.ZDATA AS zdata "
                f"FROM ZICCLOUDSYNCINGOBJECT o "
                f"LEFT JOIN ZICNOTEDATA nd ON o.{notedata_fk} = nd.Z_PK "
                f"WHERE o.{title_col} IS NOT NULL OR nd.ZDATA IS NOT NULL"
            )
        else:
            sql = (
                f"SELECT Z_PK AS z_pk, {ident_col} AS note_id, {title_col} AS title, "
                f"{snippet_col} AS snippet, {cdate_col} AS created_ts, "
                f"{mdate_col} AS modified_ts, NULL AS zdata "
                f"FROM ZICCLOUDSYNCINGOBJECT WHERE {title_col} IS NOT NULL"
            )

        for row in conn.execute(sql):
            note_id = str(row["note_id"] or f"note_{row['z_pk']}")
            body_preview = (
                _extract_printable_note_preview(bytes(row["zdata"]))
                if include_note_bodies and row["zdata"] is not None
                else None
            )
            yield {
                "backup_id": session.identity.backup_id,
                "source_slug": session.source.source_slug,
                "device_udid": session.identity.device_udid,
                "note_identifier": note_id,
                "title": str(row["title"]) if row["title"] is not None else None,
                "snippet": (
                    str(row["snippet"])
                    if include_note_bodies and row["snippet"] is not None
                    else None
                ),
                "created_at_utc": cocoa_timestamp_to_iso_utc(row["created_ts"]),
                "modified_at_utc": cocoa_timestamp_to_iso_utc(row["modified_ts"]),
                "body_preview": body_preview,
            }


def _iter_messages_chats_from_session(
    session: _OpenedBackupSession,
    *,
    include_message_bodies: bool = False,
) -> Iterator[dict[str, Any]]:
    """Extract iMessage / SMS conversation summaries from ``HomeDomain`` ``Library/SMS/sms.db``."""
    with _open_domain_sqlite(session, "HomeDomain", "Library/SMS/sms.db") as conn:
        if conn is None:
            return
        tables = _sqlite_tables(conn)
        if "chat" not in tables:
            return

        has_join = "chat_message_join" in tables and "message" in tables
        if has_join:
            msg_cols = _sqlite_table_columns(conn, "message")
            text_expr = "MAX(m.text)" if (include_message_bodies and "text" in msg_cols) else "NULL"
            sql = (
                "SELECT c.ROWID AS chat_rowid, c.guid AS chat_guid, "
                "c.chat_identifier AS chat_identifier, c.service_name AS service_name, "
                "c.display_name AS display_name, COUNT(m.ROWID) AS message_count, "
                "MIN(m.date) AS first_msg_date, MAX(m.date) AS last_msg_date, "
                f"{text_expr} AS sample_message_text "
                "FROM chat c "
                "LEFT JOIN chat_message_join cmj ON c.ROWID = cmj.chat_id "
                "LEFT JOIN message m ON cmj.message_id = m.ROWID "
                "GROUP BY c.ROWID, c.guid, c.chat_identifier, c.service_name, c.display_name"
            )
        else:
            sql = (
                "SELECT ROWID AS chat_rowid, guid AS chat_guid, "
                "chat_identifier, service_name, display_name, "
                "0 AS message_count, NULL AS first_msg_date, NULL AS last_msg_date, "
                "NULL AS sample_message_text FROM chat"
            )

        for row in conn.execute(sql):
            guid = str(row["chat_guid"] or f"chat_{row['chat_rowid']}")
            yield {
                "backup_id": session.identity.backup_id,
                "source_slug": session.source.source_slug,
                "device_udid": session.identity.device_udid,
                "chat_guid": guid,
                "chat_identifier": str(row["chat_identifier"] or "") or None,
                "service_name": str(row["service_name"] or "") or None,
                "display_name": str(row["display_name"] or "") or None,
                "message_count": int(row["message_count"] or 0),
                "first_message_utc": cocoa_timestamp_to_iso_utc(row["first_msg_date"]),
                "last_message_utc": cocoa_timestamp_to_iso_utc(row["last_msg_date"]),
                "latest_message_preview": (
                    str(row["sample_message_text"])[:500]
                    if include_message_bodies and row["sample_message_text"]
                    else None
                ),
            }


def _iter_safari_items_from_session(session: _OpenedBackupSession) -> Iterator[dict[str, Any]]:
    """Extract Safari history & bookmarks from ``HomeDomain`` / ``AppDomain-com.apple.mobilesafari``."""
    history_candidates = (
        ("AppDomain-com.apple.mobilesafari", "Library/Safari/History.db"),
        ("HomeDomain", "Library/Safari/History.db"),
    )
    for domain, rel_path in history_candidates:
        with _open_domain_sqlite(session, domain, rel_path) as conn:
            if conn is None:
                continue
            tables = _sqlite_tables(conn)
            if "history_items" not in tables:
                continue
            if "history_visits" in tables:
                sql = (
                    "SELECT hi.id AS item_pk, hi.url AS url, hi.visit_count AS visit_count, "
                    "MAX(hv.title) AS title, MAX(hv.visit_time) AS last_visit_ts "
                    "FROM history_items hi "
                    "LEFT JOIN history_visits hv ON hv.history_item = hi.id "
                    "GROUP BY hi.id, hi.url, hi.visit_count"
                )
            else:
                sql = (
                    "SELECT id AS item_pk, url, visit_count, NULL AS title, "
                    "NULL AS last_visit_ts FROM history_items"
                )
            for row in conn.execute(sql):
                url = str(row["url"] or "")
                item_hash = hashlib.sha256(f"history:{url}".encode()).hexdigest()[:24]
                yield {
                    "backup_id": session.identity.backup_id,
                    "source_slug": session.source.source_slug,
                    "device_udid": session.identity.device_udid,
                    "item_id": f"hist_{item_hash}",
                    "item_kind": "history",
                    "url": url,
                    "title": str(row["title"]) if row["title"] else None,
                    "visit_count": int(row["visit_count"] or 0),
                    "last_visited_utc": cocoa_timestamp_to_iso_utc(row["last_visit_ts"]),
                }
            break

    with _open_domain_sqlite(session, "HomeDomain", "Library/Safari/Bookmarks.db") as conn:
        if conn is not None and "bookmarks" in _sqlite_tables(conn):
            bcols = _sqlite_table_columns(conn, "bookmarks")
            if "url" in bcols and "title" in bcols:
                for row in conn.execute(
                    "SELECT id, title, url FROM bookmarks WHERE url IS NOT NULL AND url != ''"
                ):
                    url = str(row["url"])
                    bm_hash = hashlib.sha256(
                        f"bookmark:{row['id']}:{url}".encode()
                    ).hexdigest()[:24]
                    yield {
                        "backup_id": session.identity.backup_id,
                        "source_slug": session.source.source_slug,
                        "device_udid": session.identity.device_udid,
                        "item_id": f"bm_{bm_hash}",
                        "item_kind": "bookmark",
                        "url": url,
                        "title": str(row["title"]) if row["title"] else None,
                        "visit_count": 0,
                        "last_visited_utc": None,
                    }


def compute_snapshot_file_diffs(
    base_backup_id: str,
    base_files: dict[str, dict[str, Any]],
    target_backup_id: str,
    target_files: dict[str, dict[str, Any]],
    *,
    device_udid: str,
) -> Iterator[dict[str, Any]]:
    """Compute file-level longitudinal delta rows (`added`, `modified`, `removed`) across two snapshots."""
    all_file_ids = sorted(set(base_files) | set(target_files))
    for fid in all_file_ids:
        b_row = base_files.get(fid)
        t_row = target_files.get(fid)
        if b_row is None and t_row is not None:
            yield {
                "base_backup_id": base_backup_id,
                "target_backup_id": target_backup_id,
                "device_udid": device_udid,
                "file_id": fid,
                "change_kind": "added",
                "domain": t_row["domain"],
                "relative_path": t_row["relative_path"],
                "base_size_bytes": None,
                "target_size_bytes": t_row["size_bytes"],
                "size_delta_bytes": t_row["size_bytes"],
                "base_sha1_digest": None,
                "target_sha1_digest": t_row["sha1_digest"],
                "target_mtime_utc": t_row["mtime_utc"],
            }
        elif b_row is not None and t_row is None:
            yield {
                "base_backup_id": base_backup_id,
                "target_backup_id": target_backup_id,
                "device_udid": device_udid,
                "file_id": fid,
                "change_kind": "removed",
                "domain": b_row["domain"],
                "relative_path": b_row["relative_path"],
                "base_size_bytes": b_row["size_bytes"],
                "target_size_bytes": None,
                "size_delta_bytes": -int(b_row["size_bytes"]),
                "base_sha1_digest": b_row["sha1_digest"],
                "target_sha1_digest": None,
                "target_mtime_utc": b_row["mtime_utc"],
            }
        elif b_row is not None and t_row is not None:
            changed = (
                b_row.get("sha1_digest") != t_row.get("sha1_digest")
                or b_row.get("size_bytes") != t_row.get("size_bytes")
                or b_row.get("mtime_epoch") != t_row.get("mtime_epoch")
            )
            if changed:
                yield {
                    "base_backup_id": base_backup_id,
                    "target_backup_id": target_backup_id,
                    "device_udid": device_udid,
                    "file_id": fid,
                    "change_kind": "modified",
                    "domain": t_row["domain"],
                    "relative_path": t_row["relative_path"],
                    "base_size_bytes": b_row["size_bytes"],
                    "target_size_bytes": t_row["size_bytes"],
                    "size_delta_bytes": int(t_row["size_bytes"]) - int(b_row["size_bytes"]),
                    "base_sha1_digest": b_row["sha1_digest"],
                    "target_sha1_digest": t_row["sha1_digest"],
                    "target_mtime_utc": t_row["mtime_utc"],
                }


@dlt.source(name="ios_backups_source")
def ios_backups_source(
    sources: Sequence[IOSBackupSourceEntry] | None = None,
    *,
    config: IOSBackupsConfig | None = None,
    passphrase: str | None = None,
    blob_dest: RcloneBlobDestination | None = None,
    ipsw_paths: Sequence[Path] | None = None,
    sync_receipts: Sequence[RcloneRunReceipt] = (),
    limit: int | None = None,
) -> Iterator[Any]:
    """Generalized DLT source for iPhone & iPad MobileSync backups and ``.ipsw`` archives."""
    cfg = config or load_ios_backups_config()
    resolved_passphrase = (
        passphrase if passphrase is not None else os.getenv(cfg.passphrase_env_var)
    )
    dest = blob_dest or RcloneBlobDestination(
        RcloneBlobConfig(remote_name=cfg.remote_name, remote_root=cfg.remote_root)
    )

    if sources is not None:
        resolved_backups = list(sources)
        resolved_ipsws = list(ipsw_paths) if ipsw_paths is not None else list(cfg.ipsw_paths)
    else:
        resolved_backups, auto_ipsws = discover_all_sources(cfg)
        resolved_ipsws = list(ipsw_paths) if ipsw_paths is not None else auto_ipsws

    snapshot_rows: list[dict[str, Any]] = []
    app_rows: list[dict[str, Any]] = []
    file_rows: list[dict[str, Any]] = []
    doc_rows: list[dict[str, Any]] = []
    photo_rows: list[dict[str, Any]] = []
    note_rows: list[dict[str, Any]] = []
    message_rows: list[dict[str, Any]] = []
    safari_rows: list[dict[str, Any]] = []

    # Map backup_id -> (slug, device_udid, sort_ts, {file_id: file_row}) for cross-snapshot diffing
    files_by_backup: dict[str, tuple[str, str, str, dict[str, dict[str, Any]]]] = {}
    backup_id_by_slug: dict[str, str] = {}

    for src in resolved_backups:
        if not src.exists_on_disk:
            ident = parse_backup_dir_identity(src.path)
            logger.info(
                "ios_backup_path_offline_skipping",
                source_slug=src.source_slug,
                path=str(src.path),
            )
            snapshot_rows.append(
                {
                    "backup_id": ident.backup_id,
                    "source_slug": src.source_slug,
                    "device_label": src.device_label or src.source_slug,
                    "backup_path": str(src.path),
                    "mounted_online": False,
                    "device_udid": (
                        _maybe_redact_identifier(
                            ident.device_udid, redact=cfg.privacy.redact_hardware_serials
                        )
                        or ident.device_udid
                    ),
                    "udid_format": ident.udid_format,
                    "chip_cpid": ident.chip_cpid,
                    "chip_marketing_name": ident.chip_marketing_name,
                    "device_family": src.expected_device_family or ident.inferred_device_family,
                    "is_archived_snapshot": ident.is_archived_snapshot,
                    "snapshot_tag": ident.snapshot_tag,
                    "snapshot_timestamp_utc": ident.snapshot_timestamp_utc,
                    "device_name": None,
                    "product_type": None,
                    "product_version": None,
                    "build_version": None,
                    "serial_number": None,
                    "imei": None,
                    "is_encrypted": None,
                    "keybag_unlock_status": "VOLUME_NOT_MOUNTED",
                    "was_passcode_set": None,
                    "is_full_backup": None,
                    "snapshot_state": "offline",
                    "backup_protocol_version": None,
                    "last_backup_utc": None,
                    "installed_app_count": 0,
                    "manifest_file_count": 0,
                    "total_logical_bytes": 0,
                    "sensitivity_tier": src.sensitivity_tier,
                    "archive_crypt_uri": dest.remote_target_for(src.source_slug),
                    "cataloged_at_utc": datetime.now(UTC).isoformat(),
                }
            )
            continue

        with _open_backup_session(src, passphrase=resolved_passphrase) as session:
            per_backup_files: dict[str, dict[str, Any]] = {}
            total_bytes = 0
            for f_row in _iter_manifest_files_from_session(session, limit=limit):
                file_rows.append(f_row)
                per_backup_files[f_row["file_id"]] = f_row
                total_bytes += int(f_row["size_bytes"] or 0)
                if (
                    f_row["entry_type"] == "file"
                    and f_row["file_extension"] in APP_DOCUMENT_EXTENSIONS
                ):
                    doc_rows.append(
                        {
                            "backup_id": f_row["backup_id"],
                            "source_slug": f_row["source_slug"],
                            "device_udid": f_row["device_udid"],
                            "file_id": f_row["file_id"],
                            "domain": f_row["domain"],
                            "app_bundle_id": f_row["app_bundle_id"],
                            "relative_path": f_row["relative_path"],
                            "file_extension": f_row["file_extension"],
                            "size_bytes": f_row["size_bytes"],
                            "mtime_utc": f_row["mtime_utc"],
                            "sha1_digest": f_row["sha1_digest"],
                            "shard_subpath": f_row["shard_subpath"],
                            "sruth_candidates": f_row["sruth_candidates"],
                        }
                    )

            snap_row = _build_snapshot_row(
                session,
                privacy=cfg.privacy,
                blob_dest=dest,
                manifest_file_count=len(per_backup_files),
                total_logical_bytes=total_bytes,
            )
            snapshot_rows.append(snap_row)
            app_rows.extend(_iter_apps_from_session(session))
            photo_rows.extend(
                _iter_photos_from_session(session, include_gps=cfg.privacy.include_gps)
            )
            note_rows.extend(
                _iter_notes_from_session(
                    session, include_note_bodies=cfg.privacy.include_note_bodies
                )
            )
            message_rows.extend(
                _iter_messages_chats_from_session(
                    session, include_message_bodies=cfg.privacy.include_message_bodies
                )
            )
            safari_rows.extend(_iter_safari_items_from_session(session))

            sort_key = (
                session.identity.snapshot_timestamp_utc
                or snap_row.get("last_backup_utc")
                or "9999-12-31T23:59:59+00:00"
            )
            files_by_backup[session.identity.backup_id] = (
                src.source_slug,
                session.identity.device_udid,
                str(sort_key),
                per_backup_files,
            )
            backup_id_by_slug[src.source_slug] = session.identity.backup_id

    # Compute longitudinal snapshot diffs (explicit diff_pairs + same-UDID multi-snapshot pairs)
    diff_rows: list[dict[str, Any]] = []
    executed_pairs: set[tuple[str, str]] = set()

    for dp in cfg.diff_pairs:
        base_bid = backup_id_by_slug.get(dp.base_source_slug)
        targ_bid = backup_id_by_slug.get(dp.target_source_slug)
        if base_bid and targ_bid and base_bid != targ_bid and (base_bid, targ_bid) not in executed_pairs:
            executed_pairs.add((base_bid, targ_bid))
            _, dev_udid, _, b_map = files_by_backup[base_bid]
            _, _, _, t_map = files_by_backup[targ_bid]
            diff_rows.extend(
                compute_snapshot_file_diffs(
                    base_bid, b_map, targ_bid, t_map, device_udid=dev_udid
                )
            )

    by_device: dict[str, list[tuple[str, str]]] = {}
    for bid, (_, dev_udid, sort_ts, _) in files_by_backup.items():
        by_device.setdefault(dev_udid, []).append((sort_ts, bid))
    for dev_udid, items in by_device.items():
        if len(items) < 2:
            continue
        ordered = [bid for _, bid in sorted(items)]
        for base_bid, targ_bid in itertools.pairwise(ordered):
            if (base_bid, targ_bid) not in executed_pairs:
                executed_pairs.add((base_bid, targ_bid))
                diff_rows.extend(
                    compute_snapshot_file_diffs(
                        base_bid,
                        files_by_backup[base_bid][3],
                        targ_bid,
                        files_by_backup[targ_bid][3],
                        device_udid=dev_udid,
                    )
                )

    ipsw_rows: list[dict[str, Any]] = []
    for ipsw_file in resolved_ipsws:
        if not ipsw_file.is_file():
            continue
        meta = inspect_ipsw_archive(ipsw_file)
        ipsw_rows.append(
            {
                "ipsw_id": meta.ipsw_id,
                "file_name": meta.file_name,
                "file_path": meta.file_path,
                "archive_size_bytes": meta.archive_size_bytes,
                "product_version": meta.product_version,
                "product_build_version": meta.product_build_version,
                "supported_product_types": list(meta.supported_product_types),
                "device_classes": list(meta.device_classes),
                "system_restore_images": list(meta.system_restore_images),
                "kernelcaches": list(meta.kernelcaches),
                "sep_firmwares": list(meta.sep_firmwares),
                "member_count": meta.member_count,
                "total_uncompressed_bytes": meta.total_uncompressed_bytes,
                "inspected_at_utc": meta.inspected_at_utc,
            }
        )

    @dlt.resource(
        name="ios_backup_snapshots",
        write_disposition="merge",
        primary_key="backup_id",
    )
    def ios_backup_snapshots() -> Iterator[dict[str, Any]]:
        yield from snapshot_rows

    @dlt.resource(
        name="ios_backup_apps",
        write_disposition="merge",
        primary_key=["backup_id", "bundle_id"],
    )
    def ios_backup_apps() -> Iterator[dict[str, Any]]:
        yield from app_rows

    @dlt.resource(
        name="ios_backup_files",
        write_disposition="merge",
        primary_key=["backup_id", "file_id"],
    )
    def ios_backup_files() -> Iterator[dict[str, Any]]:
        yield from file_rows

    @dlt.resource(
        name="ios_backup_snapshot_diffs",
        write_disposition="merge",
        primary_key=["base_backup_id", "target_backup_id", "file_id"],
    )
    def ios_backup_snapshot_diffs() -> Iterator[dict[str, Any]]:
        yield from diff_rows

    @dlt.resource(
        name="ios_backup_photos_assets",
        write_disposition="merge",
        primary_key=["backup_id", "asset_uuid"],
    )
    def ios_backup_photos_assets() -> Iterator[dict[str, Any]]:
        yield from photo_rows

    @dlt.resource(
        name="ios_backup_notes",
        write_disposition="merge",
        primary_key=["backup_id", "note_identifier"],
    )
    def ios_backup_notes() -> Iterator[dict[str, Any]]:
        yield from note_rows

    @dlt.resource(
        name="ios_backup_messages_chats",
        write_disposition="merge",
        primary_key=["backup_id", "chat_guid"],
    )
    def ios_backup_messages_chats() -> Iterator[dict[str, Any]]:
        yield from message_rows

    @dlt.resource(
        name="ios_backup_safari_items",
        write_disposition="merge",
        primary_key=["backup_id", "item_id"],
    )
    def ios_backup_safari_items() -> Iterator[dict[str, Any]]:
        yield from safari_rows

    @dlt.resource(
        name="ios_backup_app_documents",
        write_disposition="merge",
        primary_key=["backup_id", "file_id"],
    )
    def ios_backup_app_documents() -> Iterator[dict[str, Any]]:
        yield from doc_rows

    @dlt.resource(
        name="ios_ipsw_packages",
        write_disposition="merge",
        primary_key="ipsw_id",
    )
    def ios_ipsw_packages() -> Iterator[dict[str, Any]]:
        yield from ipsw_rows

    @dlt.resource(
        name="ios_backup_sync_runs",
        write_disposition="merge",
        primary_key="run_id",
    )
    def ios_backup_sync_runs() -> Iterator[dict[str, Any]]:
        for rec in sync_receipts:
            yield rec.to_row()

    yield ios_backup_snapshots
    yield ios_backup_apps
    yield ios_backup_files
    yield ios_backup_snapshot_diffs
    yield ios_backup_photos_assets
    yield ios_backup_notes
    yield ios_backup_messages_chats
    yield ios_backup_safari_items
    yield ios_backup_app_documents
    yield ios_ipsw_packages
    if sync_receipts:
        yield ios_backup_sync_runs


def ios_backup_00008140_source(**kwargs: Any) -> Any:
    """Concrete DLT source bound to ``/Volumes/newvolume/00008140-001611CC0102801C`` (A18 iPhone)."""
    return ios_backups_source(sources=[CANONICAL_IOS_BACKUP_00008140], **kwargs)


def ios_backup_00008112_source(**kwargs: Any) -> Any:
    """Concrete DLT source bound to ``/Volumes/newvolume/00008112-000E28510CA3601E`` (M2 iPad)."""
    return ios_backups_source(sources=[CANONICAL_IOS_BACKUP_00008112], **kwargs)


def ios_backup_00008112_20261120_012207_source(**kwargs: Any) -> Any:
    """Concrete DLT source bound to ``/Volumes/newvolume/00008112-000E28510CA3601E-20261120-012207``."""
    return ios_backups_source(sources=[CANONICAL_IOS_BACKUP_00008112_SNAPSHOT_20261120], **kwargs)


def create_ios_backups_pipeline(
    *,
    local: bool = True,
    duckdb_path: str | Path | None = None,
    pipelines_dir: str | Path | None = None,
    pipeline_name: str = "ios_backups",
    dataset_name: str = "ios_backups",
    sensitivity_tier: SensitivityTier = "personal",
) -> dlt.Pipeline:
    """Create the zero-egress DLT pipeline for ``ios_backups`` (local ``0600`` DuckDB by default)."""
    if not local and sensitivity_tier != "public":
        raise PermissionError(
            f"iOS/iPadOS backup pipeline has sensitivity_tier={sensitivity_tier!r} (Zone-B); "
            "cloud DuckLake writes are blocked. Keep local=True for local 0600 DuckDB."
        )

    if local:
        db_file = Path(duckdb_path) if duckdb_path else DEFAULT_IOS_BACKUPS_DUCKDB
        if db_file.stem == dataset_name:
            raise ValueError(
                f"DuckDB filename stem {db_file.stem!r} cannot equal dataset_name={dataset_name!r} "
                "(DuckDB 1.5+ raises BinderException on ambiguous catalog vs schema name). "
                "Use e.g. 'ios_backups_catalog.duckdb'."
            )
        db_file.parent.mkdir(parents=True, exist_ok=True)
        dest_factory = named_destinations("duckdb_local")
        destination = dest_factory(database=str(db_file))
    else:
        destination = named_destinations("ducklake_cianfhoghlaim")()

    kwargs: dict[str, Any] = {
        "pipeline_name": pipeline_name,
        "destination": destination,
        "dataset_name": dataset_name,
    }
    if pipelines_dir is not None:
        kwargs["pipelines_dir"] = str(pipelines_dir)
    return dlt.pipeline(**kwargs)


def enforce_duckdb_0600_permissions(duckdb_path: Path = DEFAULT_IOS_BACKUPS_DUCKDB) -> None:
    """Ensure local Zone-B ``ios_backups.duckdb`` is owner-read/write only (``0600``)."""
    if duckdb_path.is_file():
        with contextlib.suppress(OSError):
            os.chmod(duckdb_path, 0o600)


def _assert_encrypted_archive_remote(
    source: IOSBackupSourceEntry,
    blob_dest: RcloneBlobDestination,
) -> None:
    remote_clean = blob_dest.config.remote_name.rstrip(":").lower()
    if source.sensitivity_tier != "public" and (
        remote_clean in _PLAINTEXT_CLOUD_REMOTES or "crypt" not in remote_clean
    ):
        raise PermissionError(
            f"Backup source {source.source_slug!r} (sensitivity_tier={source.sensitivity_tier!r}) "
            f"must stream exclusively to an encrypted rclone crypt remote (e.g. 'archive-crypt'), "
            f"never plaintext remote {blob_dest.config.remote_name!r}."
        )


def sync_ios_backup_to_archive_crypt(
    source: IOSBackupSourceEntry,
    *,
    blob_dest: RcloneBlobDestination | None = None,
    dry_run: bool = False,
    log_path: Path | None = None,
    use_caffeinate: bool = True,
) -> RcloneRunReceipt:
    """Stream one iPhone/iPad backup directory directly from external volume to ``archive-crypt:``."""
    dest = blob_dest or RcloneBlobDestination(
        RcloneBlobConfig(
            remote_name=DEFAULT_ARCHIVE_CRYPT_REMOTE,
            remote_root=DEFAULT_ARCHIVE_CRYPT_ROOT,
        )
    )
    _assert_encrypted_archive_remote(source, dest)
    return dest.sync_volume(
        source.path,
        source.source_slug,
        dry_run=dry_run,
        log_path=log_path,
        use_caffeinate=use_caffeinate,
    )


def verify_ios_backup_on_archive_crypt(
    source: IOSBackupSourceEntry,
    *,
    blob_dest: RcloneBlobDestination | None = None,
) -> RcloneVerifyReceipt:
    """Verify parity of an offloaded iPhone/iPad backup on ``archive-crypt:``."""
    dest = blob_dest or RcloneBlobDestination(
        RcloneBlobConfig(
            remote_name=DEFAULT_ARCHIVE_CRYPT_REMOTE,
            remote_root=DEFAULT_ARCHIVE_CRYPT_ROOT,
        )
    )
    _assert_encrypted_archive_remote(source, dest)
    return dest.verify_volume(source.path, source.source_slug)


def build_backup_creation_command(
    target_dir: Path,
    *,
    udid: str | None = None,
    tool: Literal["auto", "idevicebackup2", "pymobiledevice3"] = "auto",
    full: bool = True,
    network: bool = False,
) -> list[str]:
    """Construct the open-source CLI command to create a MobileSync backup into ``target_dir``."""
    chosen = tool
    if chosen == "auto":
        if shutil.which("idevicebackup2"):
            chosen = "idevicebackup2"
        elif shutil.which("pymobiledevice3"):
            chosen = "pymobiledevice3"
        else:
            chosen = "idevicebackup2"

    if chosen == "idevicebackup2":
        cmd = ["idevicebackup2"]
        if udid:
            cmd.extend(["-u", udid])
        if network:
            cmd.append("-n")
        cmd.append("backup")
        if full:
            cmd.append("--full")
        cmd.append(str(target_dir))
        return cmd

    cmd = ["pymobiledevice3", "backup2"]
    if udid:
        cmd.extend(["--udid", udid])
    if network:
        cmd.append("--network")
    cmd.append("backup")
    if full:
        cmd.append("--full")
    cmd.append(str(target_dir))
    return cmd


def archive_existing_backup_dir(backup_dir: Path, *, now: datetime | None = None) -> Path:
    """Rename ``<target>/<UDID>`` -> ``<target>/<UDID>-YYYYMMDD-HHMMSS`` (Finder Archive convention)."""
    if not backup_dir.is_dir():
        raise FileNotFoundError(f"Backup directory to archive does not exist: {backup_dir}")
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%d-%H%M%S")
    archived = backup_dir.parent / f"{backup_dir.name}-{stamp}"
    backup_dir.rename(archived)
    return archived


def _resolve_selected_sources(
    cfg: IOSBackupsConfig,
    source_selector: str | None,
) -> list[IOSBackupSourceEntry]:
    all_backups, _ = discover_all_sources(cfg)
    if not source_selector:
        return all_backups
    for s in all_backups:
        if s.source_slug == source_selector or str(s.path) == source_selector or s.path.name == source_selector:
            return [s]
    p = Path(source_selector).expanduser()
    slug = "ios_backup_" + re.sub(r"[^A-Za-z0-9]+", "_", p.name).strip("_").lower()
    return [IOSBackupSourceEntry(source_slug=slug, path=p, device_label=p.name)]


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generalized iOS/iPadOS MobileSync Backup & IPSW DLT Ingestion + Encrypted Offload CLI"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_create = sub.add_parser("create", help="Create a new iPhone/iPad MobileSync backup onto target volume")
    p_create.add_argument("--target-dir", default="/Volumes/newvolume", help="Destination volume/directory")
    p_create.add_argument("--udid", default=None, help="Specific device UDID (optional if 1 device attached)")
    p_create.add_argument("--tool", choices=("auto", "idevicebackup2", "pymobiledevice3"), default="auto")
    p_create.add_argument("--archive-existing", action="store_true", help="Archive existing <UDID> to <UDID>-YYYYMMDD-HHMMSS first")
    p_create.add_argument("--network", action="store_true", help="Use Wi-Fi network mux/lockdown instead of USB")
    p_create.add_argument("--dry-run", action="store_true", help="Print planned command without executing")

    p_scan = sub.add_parser("scan", help="Catalog iOS/iPadOS backups into local 0600 zero-egress DuckDB")
    p_scan.add_argument("--source", default=None, help="Source slug or backup directory path (default: all)")
    p_scan.add_argument("--config", default=None, help="Optional path to ios_backups.yaml")
    p_scan.add_argument("--duckdb-path", default=None, help="Override local DuckDB file path")
    p_scan.add_argument("--limit", type=int, default=None, help="Cap Manifest.db files per backup")
    p_scan.add_argument("--summary", action="store_true", help="Print JSON summary without running DLT load")
    p_scan.add_argument("--dry-run", action="store_true", help="Alias for --summary")

    p_diff = sub.add_parser("diff", help="Compute longitudinal file diffs between two snapshots of a device")
    p_diff.add_argument("--base", required=True, help="Base snapshot slug or path (e.g. ios_backup_00008112_20261120_012207)")
    p_diff.add_argument("--target", required=True, help="Target snapshot slug or path (e.g. ios_backup_00008112)")
    p_diff.add_argument("--config", default=None)

    p_ipsw = sub.add_parser("inspect-ipsw", help="Inspect an Apple .ipsw firmware bundle without extracting DMGs")
    p_ipsw.add_argument("ipsw_path", help="Path to .ipsw file")

    p_sync = sub.add_parser("sync", help="Stream iOS/iPadOS backup(s) directly to archive-crypt: via rclone")
    p_sync.add_argument("--source", default=None, help="Source slug or path (default: all mounted)")
    p_sync.add_argument("--config", default=None)
    p_sync.add_argument("--dry-run", action="store_true")
    p_sync.add_argument("--no-caffeinate", action="store_true")

    p_verify = sub.add_parser("verify", help="Verify parity on archive-crypt: via rclone")
    p_verify.add_argument("--source", default=None, help="Source slug or path (default: all mounted)")
    p_verify.add_argument("--config", default=None)

    args = parser.parse_args(argv)

    if args.command == "create":
        target_dir = Path(args.target_dir).expanduser()
        cmd = build_backup_creation_command(
            target_dir,
            udid=args.udid,
            tool=args.tool,
            network=args.network,
        )
        if args.dry_run:
            print(
                json.dumps(
                    {
                        "target_dir": str(target_dir),
                        "target_mounted": target_dir.is_dir(),
                        "archive_existing": args.archive_existing,
                        "planned_command": cmd,
                    },
                    indent=2,
                )
            )
            return 0
        if not target_dir.is_dir():
            raise FileNotFoundError(f"Target backup volume/directory is not mounted: {target_dir}")
        if args.archive_existing and args.udid:
            existing = target_dir / args.udid
            if existing.is_dir():
                archived = archive_existing_backup_dir(existing)
                print(f"Archived existing backup to {archived}")
        proc = subprocess.run(cmd, check=False)
        return proc.returncode

    if args.command == "inspect-ipsw":
        meta = inspect_ipsw_archive(Path(args.ipsw_path).expanduser())
        print(json.dumps(meta.__dict__, indent=2))
        return 0

    cfg = load_ios_backups_config(getattr(args, "config", None))
    blob_dest = RcloneBlobDestination(
        RcloneBlobConfig(remote_name=cfg.remote_name, remote_root=cfg.remote_root)
    )

    if args.command == "scan":
        selected = _resolve_selected_sources(cfg, args.source)
        if args.summary or args.dry_run:
            passphrase = os.getenv(cfg.passphrase_env_var)
            summaries: list[dict[str, Any]] = []
            for src in selected:
                if not src.exists_on_disk:
                    ident = parse_backup_dir_identity(src.path)
                    summaries.append(
                        {
                            "source_slug": src.source_slug,
                            "backup_id": ident.backup_id,
                            "device_udid": ident.device_udid,
                            "path": str(src.path),
                            "mounted_online": False,
                        }
                    )
                    continue
                with _open_backup_session(src, passphrase=passphrase) as sess:
                    f_count = 0
                    b_total = 0
                    for f_row in _iter_manifest_files_from_session(sess, limit=args.limit):
                        f_count += 1
                        b_total += int(f_row["size_bytes"] or 0)
                    summaries.append(
                        _build_snapshot_row(
                            sess,
                            privacy=cfg.privacy,
                            blob_dest=blob_dest,
                            manifest_file_count=f_count,
                            total_logical_bytes=b_total,
                        )
                    )
            print(json.dumps({"sources": summaries}, indent=2))
            return 0

        db_path = Path(args.duckdb_path).expanduser() if args.duckdb_path else DEFAULT_IOS_BACKUPS_DUCKDB
        pipeline = create_ios_backups_pipeline(
            local=True,
            duckdb_path=db_path,
            sensitivity_tier=cfg.privacy.sensitivity_tier,
        )
        info = pipeline.run(
            ios_backups_source(
                sources=selected,
                config=cfg,
                blob_dest=blob_dest,
                limit=args.limit,
            )
        )
        enforce_duckdb_0600_permissions(db_path)
        print(info)
        return 0

    if args.command == "diff":
        base_src = _resolve_selected_sources(cfg, args.base)[0]
        targ_src = _resolve_selected_sources(cfg, args.target)[0]
        passphrase = os.getenv(cfg.passphrase_env_var)
        with (
            _open_backup_session(base_src, passphrase=passphrase) as b_sess,
            _open_backup_session(targ_src, passphrase=passphrase) as t_sess,
        ):
            b_map = {r["file_id"]: r for r in _iter_manifest_files_from_session(b_sess)}
            t_map = {r["file_id"]: r for r in _iter_manifest_files_from_session(t_sess)}
            diffs = list(
                compute_snapshot_file_diffs(
                    b_sess.identity.backup_id,
                    b_map,
                    t_sess.identity.backup_id,
                    t_map,
                    device_udid=t_sess.identity.device_udid,
                )
            )
            counts = {
                k: sum(1 for d in diffs if d["change_kind"] == k)
                for k in ("added", "modified", "removed")
            }
            print(
                json.dumps(
                    {
                        "base_backup_id": b_sess.identity.backup_id,
                        "target_backup_id": t_sess.identity.backup_id,
                        "device_udid": t_sess.identity.device_udid,
                        "counts": counts,
                        "sample_changes": diffs[:20],
                    },
                    indent=2,
                )
            )
        return 0

    if args.command == "sync":
        selected = [s for s in _resolve_selected_sources(cfg, args.source) if s.exists_on_disk]
        results = []
        for src in selected:
            if args.dry_run and not blob_dest.is_available():
                _assert_encrypted_archive_remote(src, blob_dest)
                results.append(
                    {
                        "source_slug": src.source_slug,
                        "remote_target": blob_dest.remote_target_for(src.source_slug),
                        "planned_command": blob_dest.build_copy_command(
                            src.path,
                            src.source_slug,
                            dry_run=True,
                            use_caffeinate=not args.no_caffeinate,
                        ),
                    }
                )
            else:
                rec = sync_ios_backup_to_archive_crypt(
                    src,
                    blob_dest=blob_dest,
                    dry_run=args.dry_run,
                    use_caffeinate=not args.no_caffeinate,
                )
                results.append(rec.to_row())
        print(json.dumps({"sync_results": results}, indent=2))
        return 0

    if args.command == "verify":
        selected = [s for s in _resolve_selected_sources(cfg, args.source) if s.exists_on_disk]
        results = [
            verify_ios_backup_on_archive_crypt(src, blob_dest=blob_dest).to_row()
            for src in selected
        ]
        print(json.dumps({"verify_results": results}, indent=2))
        return 0 if all(r.get("passed", True) for r in results) else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(_main())
