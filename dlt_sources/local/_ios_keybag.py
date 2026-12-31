"""dlt_sources.local._ios_keybag — Pure-Python Apple MobileSync & IPSW binary parser.

Provides zero-C-build parsing and decryption primitives for iOS & iPadOS local
backups (``MobileSync/Backup/<UDID>/`` and archived ``<UDID>-YYYYMMDD-HHMMSS/``
snapshots) as well as ``.ipsw`` OS firmware restore bundles:

1. UDID & backup folder grammar (modern 24-hex ``<8-hex-CPID>-<16-hex-ECID>``,
   legacy 40-hex SHA-1 UDIDs, and ``-YYYYMMDD-HHMMSS`` Finder/idevicebackup2
   archived snapshot timestamps).
2. Apple ``BackupKeyBag`` TLV parser, iOS 10.2+ double-PBKDF2 key derivation
   (``DPSL``/``DPIC`` SHA-256 -> ``SALT``/``ITER`` SHA-1), RFC 3394 AES key
   unwrapping for Protection Classes 1..11, and streaming ``AES-256-CBC``
   decryption of ``Manifest.db`` and ``MBFile`` domain shards into ``0600``
   ephemeral temporary files (zero writes into the backup directory).
3. ``NSKeyedArchiver`` binary plist decoder for ``Manifest.db`` ``Files.file``
   (``MBFile`` metadata: ``Size``, ``Mode``, ``LastModified``, ``Birth``,
   ``ProtectionClass``, ``Digest``, ``EncryptionKey``, ``Target``).
4. Zero-extraction ``.ipsw`` firmware ZIP inspector reading ``BuildManifest.plist``,
   ``Restore.plist``, and ``SystemVersion.plist``.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import plistlib
import re
import stat
import struct
import tempfile
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.keywrap import InvalidUnwrap, aes_key_unwrap, aes_key_wrap

# Seconds between Unix epoch (1970-01-01T00:00:00Z) and Apple Cocoa/CoreData epoch (2001-01-01T00:00:00Z).
APPLE_COCOA_EPOCH_OFFSET_S: int = 978_307_200

# Apple BackupKeyBag WRAP bitmask constants.
WRAP_DEVICE: int = 1
WRAP_PASSCODE: int = 2

# Modern 24-hex Apple Silicon UDID: <8-hex-CPID>-<16-hex-ECID>[-YYYYMMDD-HHMMSS]
_MODERN_UDID_DIR_RE = re.compile(
    r"^(?P<cpid>[0-9A-Fa-f]{8})-(?P<ecid>[0-9A-Fa-f]{16})(?:-(?P<ts>\d{8}-\d{6}))?$"
)
# Legacy 40-hex SHA-1 UDID: <40-hex>[-YYYYMMDD-HHMMSS]
_LEGACY_UDID_DIR_RE = re.compile(
    r"^(?P<udid40>[0-9A-Fa-f]{40})(?:-(?P<ts>\d{8}-\d{6}))?$"
)

# Curated lookup of Apple Silicon CPIDs (8-hex prefix in modern 24-hex UDIDs).
APPLE_CPID_CATALOG: dict[str, tuple[str, str]] = {
    "00008020": ("Apple A12 Bionic", "iPhone/iPad"),
    "00008027": ("Apple A12X / A12Z Bionic", "iPad"),
    "00008030": ("Apple A13 Bionic", "iPhone/iPad"),
    "00008101": ("Apple A14 Bionic", "iPhone/iPad"),
    "00008103": ("Apple M1", "iPad"),
    "00008110": ("Apple A15 Bionic", "iPhone/iPad"),
    "00008112": ("Apple M2", "iPad"),
    "00008120": ("Apple A16 Bionic", "iPhone/iPad"),
    "00008122": ("Apple M3", "iPad"),
    "00008130": ("Apple A17 Pro", "iPhone/iPad"),
    "00008132": ("Apple M4", "iPad"),
    "00008140": ("Apple A18 / A18 Pro", "iPhone"),
    "00008142": ("Apple M5", "iPad"),
}

_KEYBAG_HEADER_TAGS: frozenset[str] = frozenset(
    {"VERS", "TYPE", "HMCK", "SALT", "ITER", "DPSL", "DPIC"}
)
_KEYBAG_INT_TAGS: frozenset[str] = frozenset(
    {"VERS", "TYPE", "WRAP", "ITER", "DPIC", "CLAS", "KTYP"}
)


class IOSBackupError(RuntimeError):
    """Base error for iOS/iPadOS MobileSync & IPSW parsing failures."""


class IOSBackupDecryptionError(IOSBackupError):
    """Raised when an encrypted MobileSync backup cannot be unlocked or decrypted."""


@dataclass(frozen=True)
class BackupDirIdentity:
    """Normalized physical device & point-in-time snapshot identity for a backup directory."""

    backup_id: str
    device_udid: str
    udid_format: str  # "modern_24hex" | "legacy_40hex" | "plist_fallback" | "custom_dir"
    chip_cpid: str | None
    chip_marketing_name: str | None
    inferred_device_family: str | None
    is_archived_snapshot: bool
    snapshot_tag: str
    snapshot_timestamp_utc: str | None
    directory_name: str


def _parse_archive_timestamp(ts_raw: str | None) -> str | None:
    if not ts_raw:
        return None
    try:
        dt = datetime.strptime(ts_raw, "%Y%m%d-%H%M%S").replace(tzinfo=UTC)
        return dt.isoformat()
    except ValueError:
        return None


def parse_backup_dir_identity(
    backup_path: Path,
    *,
    info_plist: dict[str, Any] | None = None,
    manifest_plist: dict[str, Any] | None = None,
) -> BackupDirIdentity:
    """Extract normalized ``device_udid`` and snapshot metadata from a MobileSync path.

    Separates rolling backup directories (e.g. ``00008112-000E28510CA3601E``) from
    archived point-in-time snapshots of the same device
    (e.g. ``00008112-000E28510CA3601E-20261120-012207``) so both coexist in DLT
    tables under distinct ``backup_id`` keys while sharing ``device_udid``.
    """
    dir_name = backup_path.name.strip()

    m_mod = _MODERN_UDID_DIR_RE.match(dir_name)
    if m_mod:
        cpid = m_mod.group("cpid").upper()
        ecid = m_mod.group("ecid").upper()
        ts_raw = m_mod.group("ts")
        device_udid = f"{cpid}-{ecid}"
        chip_name, family = APPLE_CPID_CATALOG.get(cpid, (None, None))
        snapshot_tag = ts_raw if ts_raw else "rolling"
        return BackupDirIdentity(
            backup_id=f"{device_udid}@{snapshot_tag}",
            device_udid=device_udid,
            udid_format="modern_24hex",
            chip_cpid=cpid,
            chip_marketing_name=chip_name,
            inferred_device_family=family,
            is_archived_snapshot=ts_raw is not None,
            snapshot_tag=snapshot_tag,
            snapshot_timestamp_utc=_parse_archive_timestamp(ts_raw),
            directory_name=dir_name,
        )

    m_leg = _LEGACY_UDID_DIR_RE.match(dir_name)
    if m_leg:
        udid40 = m_leg.group("udid40").lower()
        ts_raw = m_leg.group("ts")
        snapshot_tag = ts_raw if ts_raw else "rolling"
        return BackupDirIdentity(
            backup_id=f"{udid40}@{snapshot_tag}",
            device_udid=udid40,
            udid_format="legacy_40hex",
            chip_cpid=None,
            chip_marketing_name=None,
            inferred_device_family=None,
            is_archived_snapshot=ts_raw is not None,
            snapshot_tag=snapshot_tag,
            snapshot_timestamp_utc=_parse_archive_timestamp(ts_raw),
            directory_name=dir_name,
        )

    plist_udid: str | None = None
    if info_plist:
        raw_u = info_plist.get("Unique Identifier") or info_plist.get("Target Identifier")
        if isinstance(raw_u, str) and raw_u.strip():
            plist_udid = raw_u.strip()
    if not plist_udid and manifest_plist:
        lockdown = manifest_plist.get("Lockdown")
        if isinstance(lockdown, dict):
            raw_u = lockdown.get("UniqueDeviceID")
            if isinstance(raw_u, str) and raw_u.strip():
                plist_udid = raw_u.strip()

    if plist_udid:
        nested = parse_backup_dir_identity(Path(plist_udid))
        return BackupDirIdentity(
            backup_id=f"{nested.device_udid}@{dir_name}",
            device_udid=nested.device_udid,
            udid_format="plist_fallback",
            chip_cpid=nested.chip_cpid,
            chip_marketing_name=nested.chip_marketing_name,
            inferred_device_family=nested.inferred_device_family,
            is_archived_snapshot=False,
            snapshot_tag=dir_name,
            snapshot_timestamp_utc=None,
            directory_name=dir_name,
        )

    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", dir_name) or "unknown_backup"
    return BackupDirIdentity(
        backup_id=f"{slug}@rolling",
        device_udid=slug,
        udid_format="custom_dir",
        chip_cpid=None,
        chip_marketing_name=None,
        inferred_device_family=None,
        is_archived_snapshot=False,
        snapshot_tag="rolling",
        snapshot_timestamp_utc=None,
        directory_name=dir_name,
    )


def compute_manifest_file_id(domain: str, relative_path: str) -> str:
    """Compute Apple's canonical 40-char SHA-1 ``fileID`` from ``domain`` and ``relativePath``."""
    token = f"{domain}-{relative_path}".encode()
    return hashlib.sha1(token).hexdigest()


def resolve_shard_path(backup_dir: Path, file_id: str) -> Path:
    """Return the physical shard path ``<backup_dir>/<fileID[:2]>/<fileID>`` (with legacy flat fallback)."""
    sharded = backup_dir / file_id[:2] / file_id
    if sharded.exists():
        return sharded
    flat = backup_dir / file_id
    if flat.exists():
        return flat
    return sharded


def unix_seconds_to_iso_utc(ts: int | float | None) -> str | None:
    """Convert Unix epoch seconds to an ISO-8601 UTC string."""
    if ts is None:
        return None
    try:
        val = float(ts)
        if val <= 0:
            return None
        return datetime.fromtimestamp(val, tz=UTC).isoformat()
    except (OverflowError, OSError, TypeError, ValueError):
        return None


def cocoa_timestamp_to_iso_utc(ts: int | float | None) -> str | None:
    """Convert an Apple CoreData/Cocoa timestamp (seconds or nanoseconds since 2001-01-01 UTC) to ISO-8601."""
    if ts is None:
        return None
    try:
        val = float(ts)
    except (TypeError, ValueError):
        return None
    if val == 0.0:
        return None
    # iOS 11+ sms.db and CallHistory store nanoseconds since 2001-01-01 (~7e17 in 2023-2027),
    # whereas Photos.sqlite / NoteStore.sqlite / Safari store seconds (~7e8).
    if abs(val) > 1e14:
        seconds = val / 1_000_000_000.0
    elif abs(val) > 1e11:
        seconds = val / 1_000_000.0
    else:
        seconds = val
    return unix_seconds_to_iso_utc(seconds + APPLE_COCOA_EPOCH_OFFSET_S)


def normalize_apple_gps(
    latitude: int | float | None,
    longitude: int | float | None,
) -> tuple[float | None, float | None]:
    """Normalize Apple CoreData ``ZLATITUDE``/``ZLONGITUDE`` (filtering ``-180.0`` no-fix sentinels)."""
    if latitude is None or longitude is None:
        return (None, None)
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        return (None, None)
    if lat <= -180.0 or lon <= -180.0:
        return (None, None)
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
        return (None, None)
    return (round(lat, 7), round(lon, 7))


@dataclass(frozen=True)
class MBFileRecord:
    """Decoded ``NSKeyedArchiver`` ``MBFile`` metadata stored in ``Manifest.db`` ``Files.file``."""

    size_bytes: int
    mode: int
    entry_type: str  # "file" | "directory" | "symlink" | "other"
    inode_number: int | None
    user_id: int | None
    group_id: int | None
    mtime_epoch: int | None
    mtime_utc: str | None
    birth_epoch: int | None
    birth_utc: str | None
    protection_class: int | None
    sha1_digest: str | None
    encryption_key: bytes | None
    symlink_target: str | None


def _resolve_nskeyed_uid(objects: list[Any], value: Any, *, depth: int = 0) -> Any:
    """Recursively dereference ``plistlib.UID`` pointers in an ``NSKeyedArchiver`` ``$objects`` array."""
    if depth > 12:
        return None
    if isinstance(value, plistlib.UID):
        idx = int(value)
        if 0 <= idx < len(objects):
            resolved = objects[idx]
            if resolved == "$null":
                return None
            return _resolve_nskeyed_uid(objects, resolved, depth=depth + 1)
        return None
    if isinstance(value, dict):
        if "NS.data" in value:
            raw_data = _resolve_nskeyed_uid(objects, value["NS.data"], depth=depth + 1)
            return raw_data if isinstance(raw_data, bytes) else None
        if "NS.string" in value:
            raw_str = _resolve_nskeyed_uid(objects, value["NS.string"], depth=depth + 1)
            return str(raw_str) if raw_str is not None else None
        return {
            str(k): _resolve_nskeyed_uid(objects, v, depth=depth + 1)
            for k, v in value.items()
            if k != "$class"
        }
    return value


def _classify_posix_mode(mode_val: int, flags: int | None = None) -> str:
    if stat.S_ISREG(mode_val):
        return "file"
    if stat.S_ISDIR(mode_val):
        return "directory"
    if stat.S_ISLNK(mode_val):
        return "symlink"
    if flags == 1:
        return "file"
    if flags == 2:
        return "directory"
    if flags == 4:
        return "symlink"
    return "other"


def parse_mbfile_blob(blob: bytes | None, *, flags: int | None = None) -> MBFileRecord:
    """Unpack an ``NSKeyedArchiver`` ``MBFile`` binary plist from ``Manifest.db``."""
    if not blob:
        return MBFileRecord(
            size_bytes=0,
            mode=0,
            entry_type=_classify_posix_mode(0, flags),
            inode_number=None,
            user_id=None,
            group_id=None,
            mtime_epoch=None,
            mtime_utc=None,
            birth_epoch=None,
            birth_utc=None,
            protection_class=None,
            sha1_digest=None,
            encryption_key=None,
            symlink_target=None,
        )

    parsed = plistlib.loads(blob)
    root: dict[str, Any] = {}
    if isinstance(parsed, dict) and "$objects" in parsed and isinstance(parsed["$objects"], list):
        objects = parsed["$objects"]
        top_uid = parsed.get("$top", {}).get("root")
        resolved = _resolve_nskeyed_uid(objects, top_uid)
        if isinstance(resolved, dict):
            root = resolved
    elif isinstance(parsed, dict):
        root = parsed

    size_bytes = int(root.get("Size") or 0)
    mode_val = int(root.get("Mode") or 0)
    mtime_epoch = int(root["LastModified"]) if root.get("LastModified") is not None else None
    birth_epoch = int(root["Birth"]) if root.get("Birth") is not None else None
    pclass = int(root["ProtectionClass"]) if root.get("ProtectionClass") is not None else None

    digest_raw = root.get("Digest")
    sha1_hex = digest_raw.hex() if isinstance(digest_raw, bytes) else None

    enc_key_raw = root.get("EncryptionKey")
    enc_key = enc_key_raw if isinstance(enc_key_raw, bytes) else None

    target_raw = root.get("Target")
    symlink_target = str(target_raw) if isinstance(target_raw, str) else None

    return MBFileRecord(
        size_bytes=size_bytes,
        mode=mode_val,
        entry_type=_classify_posix_mode(mode_val, flags),
        inode_number=int(root["InodeNumber"]) if root.get("InodeNumber") is not None else None,
        user_id=int(root["UserID"]) if root.get("UserID") is not None else None,
        group_id=int(root["GroupID"]) if root.get("GroupID") is not None else None,
        mtime_epoch=mtime_epoch,
        mtime_utc=unix_seconds_to_iso_utc(mtime_epoch),
        birth_epoch=birth_epoch,
        birth_utc=unix_seconds_to_iso_utc(birth_epoch),
        protection_class=pclass,
        sha1_digest=sha1_hex,
        encryption_key=enc_key,
        symlink_target=symlink_target,
    )


@dataclass
class AppleBackupKeybag:
    """Parser and key-unwrapper for Apple's ``Manifest.plist['BackupKeyBag']`` binary TLV blob."""

    attrs: dict[str, int | bytes] = field(default_factory=dict)
    class_entries: dict[int, dict[str, int | bytes]] = field(default_factory=dict)
    unlocked_class_keys: dict[int, bytes] = field(default_factory=dict)

    @classmethod
    def from_bytes(cls, raw_blob: bytes) -> AppleBackupKeybag:
        """Parse a 4-byte-tag + big-endian-uint32-length TLV ``BackupKeyBag`` buffer."""
        if len(raw_blob) < 8:
            raise IOSBackupDecryptionError("BackupKeyBag buffer is truncated (< 8 bytes)")

        attrs: dict[str, int | bytes] = {}
        class_entries: dict[int, dict[str, int | bytes]] = {}
        current_block: dict[str, int | bytes] | None = None
        seen_bag_uuid = False

        offset = 0
        limit = len(raw_blob)
        while offset + 8 <= limit:
            tag = raw_blob[offset : offset + 4].decode("ascii", errors="replace")
            (length,) = struct.unpack(">I", raw_blob[offset + 4 : offset + 8])
            offset += 8
            if offset + length > limit:
                raise IOSBackupDecryptionError(
                    f"BackupKeyBag TLV tag {tag!r} length {length} exceeds buffer size {limit}"
                )
            val_bytes = raw_blob[offset : offset + length]
            offset += length

            val: int | bytes
            if tag in _KEYBAG_INT_TAGS and length == 4:
                (val,) = struct.unpack(">I", val_bytes)
            else:
                val = val_bytes

            if tag == "UUID":
                if not seen_bag_uuid and current_block is None:
                    attrs["UUID"] = val
                    seen_bag_uuid = True
                else:
                    if current_block is not None and "CLAS" in current_block:
                        clas_id = int(current_block["CLAS"])  # type: ignore[arg-type]
                        class_entries[clas_id] = current_block
                    current_block = {"UUID": val}
            elif tag in _KEYBAG_HEADER_TAGS and current_block is None:
                attrs[tag] = val
            elif current_block is not None:
                current_block[tag] = val
            else:
                attrs[tag] = val

        if current_block is not None and "CLAS" in current_block:
            clas_id = int(current_block["CLAS"])  # type: ignore[arg-type]
            class_entries[clas_id] = current_block

        return cls(attrs=attrs, class_entries=class_entries)

    @property
    def is_unlocked(self) -> bool:
        return bool(self.unlocked_class_keys)

    def unlock(self, passphrase: str | bytes) -> dict[int, bytes]:
        """Derive KEK via double-PBKDF2 (iOS 10.2+) and unwrap all passcode-protected class keys."""
        pw_bytes = passphrase.encode("utf-8") if isinstance(passphrase, str) else passphrase
        salt = self.attrs.get("SALT")
        iterations = self.attrs.get("ITER")
        if not isinstance(salt, bytes) or not isinstance(iterations, int) or iterations <= 0:
            raise IOSBackupDecryptionError("BackupKeyBag is missing valid SALT/ITER parameters")

        dpsl = self.attrs.get("DPSL")
        dpic = self.attrs.get("DPIC")
        if isinstance(dpsl, bytes) and isinstance(dpic, int) and dpic > 0:
            stage1 = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=dpsl,
                iterations=dpic,
            ).derive(pw_bytes)
        else:
            stage1 = pw_bytes

        kek = PBKDF2HMAC(
            algorithm=hashes.SHA1(),
            length=32,
            salt=salt,
            iterations=iterations,
        ).derive(stage1)

        unlocked: dict[int, bytes] = {}
        passcode_wrapped_count = 0
        for clas_id, entry in self.class_entries.items():
            wrap_flags = int(entry.get("WRAP", 0))  # type: ignore[arg-type]
            wpky = entry.get("WPKY")
            if not (wrap_flags & WRAP_PASSCODE) or not isinstance(wpky, bytes):
                continue
            passcode_wrapped_count += 1
            try:
                unlocked[clas_id] = aes_key_unwrap(kek, wpky)
            except InvalidUnwrap:
                continue

        if passcode_wrapped_count > 0 and not unlocked:
            raise IOSBackupDecryptionError(
                "Failed to unwrap any BackupKeyBag protection classes (incorrect backup passphrase)"
            )

        self.unlocked_class_keys = unlocked
        return unlocked

    def unwrap_key_for_class(self, protection_class: int, wrapped_key: bytes) -> bytes:
        """Unwrap a 40-byte RFC 3394 wrapped file/manifest AES-256 key under ``protection_class``."""
        class_key = self.unlocked_class_keys.get(protection_class)
        if class_key is None:
            raise IOSBackupDecryptionError(
                f"Protection class {protection_class} is not unlocked in BackupKeyBag "
                f"(unlocked classes: {sorted(self.unlocked_class_keys)})"
            )
        try:
            return aes_key_unwrap(class_key, wrapped_key)
        except InvalidUnwrap as exc:
            raise IOSBackupDecryptionError(
                f"RFC 3394 AES key unwrap failed for protection class {protection_class}"
            ) from exc

    def unwrap_prefixed_key(self, prefixed_blob: bytes) -> bytes:
        """Unwrap an Apple ``ManifestKey`` or ``MBFile.EncryptionKey`` (4-byte LE class + 40-byte key)."""
        if len(prefixed_blob) < 44:
            raise IOSBackupDecryptionError(
                f"Expected >= 44-byte class-prefixed wrapped key, got {len(prefixed_blob)} bytes"
            )
        (protection_class,) = struct.unpack("<I", prefixed_blob[:4])
        wrapped_key = prefixed_blob[4:44]
        return self.unwrap_key_for_class(protection_class, wrapped_key)


def build_synthetic_backup_keybag(
    passphrase: str,
    class_keys: dict[int, bytes],
    *,
    dpsl: bytes = b"0123456789abcdef0123",
    dpic: int = 1_000,
    salt: bytes = b"fedcba9876543210fedc",
    iterations: int = 500,
) -> bytes:
    """Construct a valid Apple TLV ``BackupKeyBag`` binary blob for deterministic offline tests."""

    def _tlv(tag: str, payload: bytes) -> bytes:
        return tag.encode("ascii") + struct.pack(">I", len(payload)) + payload

    def _tlv_u32(tag: str, num: int) -> bytes:
        return _tlv(tag, struct.pack(">I", num))

    stage1 = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=dpsl,
        iterations=dpic,
    ).derive(passphrase.encode("utf-8"))
    kek = PBKDF2HMAC(
        algorithm=hashes.SHA1(),
        length=32,
        salt=salt,
        iterations=iterations,
    ).derive(stage1)

    chunks: list[bytes] = [
        _tlv_u32("VERS", 3),
        _tlv_u32("TYPE", 1),
        _tlv("UUID", b"\x11" * 16),
        _tlv("HMCK", b"\x22" * 20),
        _tlv_u32("WRAP", 0),
        _tlv("SALT", salt),
        _tlv_u32("ITER", iterations),
        _tlv("DPSL", dpsl),
        _tlv_u32("DPIC", dpic),
    ]
    for clas_id, raw_key in sorted(class_keys.items()):
        if len(raw_key) != 32:
            raise ValueError(f"Protection class {clas_id} key must be 32 bytes (AES-256)")
        wrapped = aes_key_wrap(kek, raw_key)
        chunks.extend(
            [
                _tlv("UUID", bytes([clas_id & 0xFF]) * 16),
                _tlv_u32("CLAS", clas_id),
                _tlv_u32("WRAP", WRAP_PASSCODE),
                _tlv_u32("KTYP", 0),
                _tlv("WPKY", wrapped),
            ]
        )
    return b"".join(chunks)


def wrap_prefixed_file_key(protection_class: int, class_key: bytes, file_key: bytes) -> bytes:
    """Create a 44-byte Apple ``ManifestKey`` / ``MBFile.EncryptionKey`` (4-byte LE class + wrapped key)."""
    return struct.pack("<I", protection_class) + aes_key_wrap(class_key, file_key)


def encrypt_aes256_cbc_apple(plaintext: bytes, file_key: bytes) -> bytes:
    """Encrypt ``plaintext`` with Apple MobileBackup's AES-256-CBC (zero IV, PKCS#7 padding)."""
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plaintext) + padder.finalize()
    cipher = Cipher(algorithms.AES(file_key), modes.CBC(b"\x00" * 16))
    enc = cipher.encryptor()
    return enc.update(padded) + enc.finalize()


def decrypt_aes256_cbc_apple(
    ciphertext: bytes,
    file_key: bytes,
    *,
    logical_size: int | None = None,
) -> bytes:
    """Decrypt Apple MobileBackup AES-256-CBC ciphertext (zero IV)."""
    if not ciphertext:
        return b""
    if len(ciphertext) % 16 != 0:
        raise IOSBackupDecryptionError(
            f"AES-256-CBC ciphertext length {len(ciphertext)} is not a 16-byte block multiple"
        )
    cipher = Cipher(algorithms.AES(file_key), modes.CBC(b"\x00" * 16))
    dec = cipher.decryptor()
    raw = dec.update(ciphertext) + dec.finalize()

    if logical_size is not None and 0 <= logical_size <= len(raw):
        return raw[:logical_size]

    try:
        unpadder = padding.PKCS7(128).unpadder()
        return unpadder.update(raw) + unpadder.finalize()
    except ValueError:
        return raw


@contextlib.contextmanager
def decrypt_file_to_secure_temp(
    encrypted_path: Path,
    file_key: bytes,
    *,
    logical_size: int | None = None,
    suffix: str = ".sqlite",
) -> Iterator[Path]:
    """Stream-decrypt an encrypted MobileBackup file into a ``0600`` temporary file and unlink on exit."""
    fd, tmp_name = tempfile.mkstemp(prefix="cian_ios_dec_", suffix=suffix)
    tmp_path = Path(tmp_name)
    try:
        os.fchmod(fd, 0o600)
        cipher = Cipher(algorithms.AES(file_key), modes.CBC(b"\x00" * 16))
        dec = cipher.decryptor()
        remaining = logical_size

        with os.fdopen(fd, "wb") as out_f, encrypted_path.open("rb") as in_f:
            if remaining is not None:
                while True:
                    chunk = in_f.read(1024 * 1024)
                    if not chunk:
                        break
                    plain = dec.update(chunk)
                    if plain:
                        to_write = plain[:remaining] if remaining < len(plain) else plain
                        out_f.write(to_write)
                        remaining -= len(to_write)
                        if remaining <= 0:
                            break
                tail = dec.finalize()
                if tail and remaining > 0:
                    out_f.write(tail[:remaining])
            else:
                ciphertext = in_f.read()
                out_f.write(decrypt_aes256_cbc_apple(ciphertext, file_key))

        yield tmp_path
    finally:
        with contextlib.suppress(OSError):
            tmp_path.unlink(missing_ok=True)


@dataclass(frozen=True)
class IPSWPackageMetadata:
    """Metadata extracted read-only from an Apple ``.ipsw`` firmware ZIP archive."""

    ipsw_id: str
    file_name: str
    file_path: str
    archive_size_bytes: int
    product_version: str | None
    product_build_version: str | None
    supported_product_types: tuple[str, ...]
    device_classes: tuple[str, ...]
    system_restore_images: tuple[str, ...]
    kernelcaches: tuple[str, ...]
    sep_firmwares: tuple[str, ...]
    member_count: int
    total_uncompressed_bytes: int
    inspected_at_utc: str


def inspect_ipsw_archive(ipsw_path: Path) -> IPSWPackageMetadata:
    """Read ``BuildManifest.plist`` and ``Restore.plist`` from an ``.ipsw`` ZIP without extracting DMGs."""
    if not ipsw_path.is_file():
        raise IOSBackupError(f"IPSW file does not exist: {ipsw_path}")

    stat_res = ipsw_path.stat()
    with zipfile.ZipFile(ipsw_path, "r") as zf:
        infos = zf.infolist()
        names = {info.filename for info in infos}
        total_uncompressed = sum(info.file_size for info in infos)

        build_manifest: dict[str, Any] = {}
        restore_plist: dict[str, Any] = {}
        sys_version: dict[str, Any] = {}

        if "BuildManifest.plist" in names:
            loaded = plistlib.loads(zf.read("BuildManifest.plist"))
            if isinstance(loaded, dict):
                build_manifest = loaded
        if "Restore.plist" in names:
            loaded = plistlib.loads(zf.read("Restore.plist"))
            if isinstance(loaded, dict):
                restore_plist = loaded
        if "SystemVersion.plist" in names:
            loaded = plistlib.loads(zf.read("SystemVersion.plist"))
            if isinstance(loaded, dict):
                sys_version = loaded

    product_version = (
        build_manifest.get("ProductVersion")
        or restore_plist.get("ProductVersion")
        or sys_version.get("ProductVersion")
    )
    build_version = (
        build_manifest.get("ProductBuildVersion")
        or restore_plist.get("ProductBuildVersion")
        or sys_version.get("ProductBuildVersion")
    )

    prod_types: set[str] = set()
    for raw_list in (
        build_manifest.get("SupportedProductTypes"),
        restore_plist.get("SupportedProductTypes"),
    ):
        if isinstance(raw_list, list):
            prod_types.update(str(x) for x in raw_list if x)

    device_classes: set[str] = set()
    restore_images: set[str] = set()
    dev_map = restore_plist.get("DeviceMap")
    if isinstance(dev_map, list):
        for entry in dev_map:
            if isinstance(entry, dict) and entry.get("DeviceClass"):
                device_classes.add(str(entry["DeviceClass"]))
    sys_images = restore_plist.get("SystemRestoreImageFileSystems")
    if isinstance(sys_images, dict):
        restore_images.update(str(k) for k in sys_images)

    kernelcaches = sorted(
        info.filename for info in infos if "kernelcache" in info.filename.lower()
    )
    sep_firmwares = sorted(
        info.filename
        for info in infos
        if "sep-firmware" in info.filename.lower() or info.filename.lower().endswith(".im4p")
    )

    id_seed = f"{ipsw_path.name}:{product_version}:{build_version}:{stat_res.st_size}"
    ipsw_id = hashlib.sha256(id_seed.encode("utf-8")).hexdigest()[:24]

    return IPSWPackageMetadata(
        ipsw_id=ipsw_id,
        file_name=ipsw_path.name,
        file_path=str(ipsw_path),
        archive_size_bytes=stat_res.st_size,
        product_version=str(product_version) if product_version else None,
        product_build_version=str(build_version) if build_version else None,
        supported_product_types=tuple(sorted(prod_types)),
        device_classes=tuple(sorted(device_classes)),
        system_restore_images=tuple(sorted(restore_images)),
        kernelcaches=tuple(kernelcaches[:32]),
        sep_firmwares=tuple(sep_firmwares[:32]),
        member_count=len(infos),
        total_uncompressed_bytes=total_uncompressed,
        inspected_at_utc=datetime.now(UTC).isoformat(),
    )
