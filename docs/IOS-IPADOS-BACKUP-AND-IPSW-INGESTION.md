# iOS & iPadOS Backup (`MobileSync`) and `.ipsw` Firmware Data Engineering Guide

> **Canonical Modules:** [`dlt_sources/local/ios_backups.py`](../dlt_sources/local/ios_backups.py) · [`dlt_sources/local/_ios_keybag.py`](../dlt_sources/local/_ios_keybag.py) · [`dlt_sources/local/_ios_backups.example.yaml`](../dlt_sources/local/_ios_backups.example.yaml)  
> **Orchestration & Infra:** [`orchestration/defs/1_ingestion/ios_backups/__init__.py`](../orchestration/defs/1_ingestion/ios_backups/__init__.py) · [`bonneagar/stacks/ios-backup/`](../bonneagar/stacks/ios-backup/README.md) · [`docs/stacks/ios-backup.md`](stacks/ios-backup.md)

This handbook documents the exact on-disk layout, cryptographic keybag architecture, domain database locations, and open-source software stack required to **create**, **decrypt**, **catalog**, **diff**, and **encrypted-offload** iPhone and iPad backups (as well as `.ipsw` firmware packages) inside the Cianfhoghlaim data platform.

---

## 1. Critical Format Distinction: `MobileSync` Device Backups vs. `.ipsw` Firmware Archives

A common source of confusion in Apple tooling is the difference between an **`.ipsw` file** and a **`MobileSync` backup folder**:

| Attribute | `MobileSync` Device Backup Directory (`<UDID>/`) | `.ipsw` Archive (`iPhone_..._Restore.ipsw`) |
| :--- | :--- | :--- |
| **What it actually is** | **User & application data backup** of a specific iPhone or iPad created via Finder, Apple Devices, `idevicebackup2`, or `pymobiledevice3`. | **Apple OS Firmware Restore Bundle** (a standard `.zip` archive signed by Apple containing iOS/iPadOS system images). |
| **Contains user data?** | **Yes** — Camera Roll & WGS84 GPS (`Photos.sqlite`), Notes, iMessage/SMS, Contacts, Safari history/bookmarks, Voice Memos, GoodNotes/Files.app documents, app containers, and settings. | **No (zero user data)** — contains `BuildManifest.plist`, `Restore.plist`, `SystemVersion.plist`, SEP/Baseband `.im4p` firmware, kernelcaches, and read-only APFS OS rootfs `.dmg` images. |
| **On-disk container** | Directory tree (`Info.plist`, `Manifest.plist`, `Status.plist`, `Manifest.db`, plus 256 two-hex shard directories `00/`..`ff/`). | Single `.ipsw` ZIP file (`4–10 GB`). |
| **Encryption** | Optional (strongly recommended) per-device **`BackupKeyBag`** (`AES-256-CBC` + RFC 3394 wrapped per-file keys unlocked by user backup password). | Publicly signed (`IMG4` / `SHSH2`), unencrypted top-level plists; firmware payloads may use Apple hardware/GID keys depending on generation. |
| **DLT Resource(s) in `ios_backups.py`** | `ios_backup_snapshots`, `ios_backup_apps`, `ios_backup_files`, `ios_backup_snapshot_diffs`, `ios_backup_photos_assets`, `ios_backup_notes`, `ios_backup_messages_chats`, `ios_backup_safari_items`, `ios_backup_app_documents`, `ios_backup_sync_runs` | `ios_ipsw_packages` (reads `BuildManifest.plist` & `Restore.plist` directly from the ZIP central directory without decompressing multi-GB DMGs). |

---

## 2. UDID Anatomy, Chip `CPID` Decoding & Snapshot Timestamping

Modern Apple Silicon iPhones and iPads (A12 Bionic / M1 and newer, 2018+) replaced legacy 40-character SHA-1 UDIDs with a **25-character hyphenated 24-hex UDID**:

```text
<8-hex-CPID>-<16-hex-ECID>[-YYYYMMDD-HHMMSS]
```

The three canonical external-volume sources registered in [`dlt_sources/local/ios_backups.py`](../dlt_sources/local/ios_backups.py) illustrate all three real-world backup directory patterns on `/Volumes/newvolume`:

| Registered DLT Source Slug | Path on External Volume | `CPID` (`8-hex`) | Hardware Family | Snapshot Type & `backup_id` |
| :--- | :--- | :--- | :--- | :--- |
| `ios_backup_00008140` | `/Volumes/newvolume/00008140-001611CC0102801C` | `00008140` (`0x8140`) | **Apple A18 / A18 Pro (iPhone)** | Rolling latest backup → `00008140-001611CC0102801C@rolling` |
| `ios_backup_00008112` | `/Volumes/newvolume/00008112-000E28510CA3601E` | `00008112` (`0x8112`) | **Apple M2 (iPad Pro / Air)** | Rolling latest backup → `00008112-000E28510CA3601E@rolling` |
| `ios_backup_00008112_20261120_012207` | `/Volumes/newvolume/00008112-000E28510CA3601E-20261120-012207` | `00008112` (`0x8112`) | **Apple M2 (iPad Pro / Air)** | Frozen point-in-time archive (`2026-11-20T01:22:07Z`) → `00008112-000E28510CA3601E@20261120-012207` |

### Why Separating `backup_id` from `device_udid` Matters

When an operator clicks **Archive** in macOS Finder (or runs `mise run ios:backup:create -- --archive-existing`), Apple renames the live `<UDID>` folder to `<UDID>-YYYYMMDD-HHMMSS` before writing a fresh `<UDID>` rolling backup. Both folders share `device_udid = "00008112-000E28510CA3601E"`:

- Keying DLT tables on `(backup_id, file_id)` prevents the rolling backup from overwriting historical snapshots.
- Grouping by `device_udid` allows `ios_backup_snapshot_diffs` to automatically compute every **`added`**, **`modified`**, and **`removed`** file between `2026-11-20T01:22:07Z` and the latest iPad backup.

---

## 3. Expected Directory & File Structure Inside a `MobileSync` Backup

```text
/Volumes/newvolume/00008112-000E28510CA3601E/
├── Info.plist          # Unencrypted XML/binary plist: Device Name, Product Type (e.g. iPad14,8),
│                       #   Product Version (e.g. 27.3.1), Build Version, Serial/IMEI, Installed Applications
├── Manifest.plist      # Cryptographic & lockdown state: IsEncrypted (bool), BackupKeyBag (TLV binary blob),
│                       #   ManifestKey (4-byte class + 40-byte RFC 3394 wrapped AES-256 key), Applications map
├── Status.plist        # Completion state: IsFullBackup, SnapshotState ("finished"), UUID, Version ("3.3"), Date
├── Manifest.db         # Master SQLite3 file catalog (plaintext if IsEncrypted=false; AES-256-CBC encrypted via
│                       #   ManifestKey if IsEncrypted=true)
├── 00/                 # 256 two-hex-character shard directories (00 .. ff)
│   └── 00a4f9...       # Raw or AES-256-CBC-encrypted file payload named strictly by 40-hex SHA-1 fileID
├── ...
├── 3d/
│   └── 3d0d7e5fb2ce288813306e4d4636395e047a3d28   # HomeDomain + Library/SMS/sms.db!
└── ff/
```

### How `fileID` Maps Human Paths to `00/`..`ff/` Shards

No human-readable filenames exist inside the `00/`..`ff/` subdirectories. Instead, Apple computes every file's 40-character SHA-1 `fileID` deterministically from its **Domain** and **Relative Path** joined by a single hyphen (`-`):

$$\text{fileID} = \operatorname{SHA1}(\text{domain} \mathbin{\Vert} \text{"-"} \mathbin{\Vert} \text{relativePath})$$

The physical file on disk is stored at `<backup_dir>/<fileID[:2]>/<fileID>`.

### `Manifest.db` SQLite Schema & `NSKeyedArchiver` `MBFile` Blob

`Manifest.db` contains a `Files` table:

```sql
CREATE TABLE Files (
    fileID TEXT PRIMARY KEY,   -- 40-char lowercase SHA-1 hex of "{domain}-{relativePath}"
    domain TEXT,               -- e.g. 'HomeDomain', 'CameraRollDomain', 'AppDomain-com.goodnotesapp.x'
    relativePath TEXT,         -- e.g. 'Media/PhotoData/Photos.sqlite'
    flags INTEGER,             -- 1 = regular file, 2 = directory, 4 = symlink
    file BLOB                  -- Binary NSKeyedArchiver plist encoding an Apple MBFile object
);
```

Unpacking the `Files.file` binary plist (`dlt_sources.local._ios_keybag.parse_mbfile_blob`) yields:
- `Size` (`int` — exact logical plaintext byte length before AES block padding)
- `Mode` (`int` — POSIX `st_mode` permissions & file type)
- `LastModified`, `LastStatusChange`, `Birth` (Unix epoch seconds)
- `ProtectionClass` (`1`–`11` — iOS Data Protection class)
- `Digest` (`20-byte` SHA-1 checksum)
- `EncryptionKey` (`44 bytes` when encrypted: `uint32_le` protection class + `40-byte` RFC 3394 wrapped per-file `AES-256` key)
- `Target` (`str` — target path when `flags == 4` symlink)

---

## 4. Where Expected User & Application Data Lives (Domain Reference Map)

> [!TIP]
> **Apple CoreData / Cocoa Timestamps & GPS Sentinels:**
> Almost all inner iOS SQLite databases measure time from **Apple's Cocoa Epoch (`2001-01-01T00:00:00Z`)**, which is **`978,307,200` seconds** after the Unix epoch (`1970-01-01T00:00:00Z`).
> - `Photos.sqlite`, `NoteStore.sqlite`, and Safari `History.db` store **floating-point seconds** since `2001-01-01`.
> - `sms.db` (iOS 11+) and `CallHistory.storedata` store **integer nanoseconds** (`÷ 10^9`) since `2001-01-01`.
> - In `Photos.sqlite`, missing GPS coordinates are stored as **`-180.0`** (not `NULL`). `ios_backups.py` retains valid WGS84 GPS coordinates by default (`include_gps: true`) and normalizes `-180.0` sentinels to `NULL`.

| Data Category | Apple `domain` | `relativePath` (and Canonical `fileID` SHA-1) | Key Inner Tables / Formats & DLT Target Table |
| :--- | :--- | :--- | :--- |
| **Photos & Camera Roll Metadata + WGS84 GPS** | `CameraRollDomain` | `Media/PhotoData/Photos.sqlite`<br>(`12b144c0bd44f2b3dffd9186d3f9c05b917cee25`) | `ZASSET` (`ZUUID`, `ZFILENAME`, `ZDIRECTORY`, `ZDATECREATED`, `ZWIDTH`, `ZHEIGHT`, `ZLATITUDE`, `ZLONGITUDE`, `ZFAVORITE`, `ZHIDDEN`) → **`ios_backup_photos_assets`** (`include_gps: true` default) |
| **Raw Photo / Video Media Files (HEIC/JPG/MOV)** | `CameraRollDomain` | `Media/DCIM/100APPLE/IMG_XXXX.HEIC` | Cataloged zero-copy in **`ios_backup_files`** & linked via `camera_roll_file_id` on **`ios_backup_photos_assets`** |
| **Apple Notes** | `AppDomainGroup-group.com.apple.notes` | `NoteStore.sqlite`<br>(`4f98687d8ab0d6d1a371110e6b7300f6e465bef2`) | `ZICCLOUDSYNCINGOBJECT` (titles, folders, timestamps) + `ZICNOTEDATA.ZDATA` (gzipped protobuf note body, opt-in via `include_note_bodies: true`) → **`ios_backup_notes`** |
| **iMessage & SMS** | `HomeDomain` | `Library/SMS/sms.db`<br>(`3d0d7e5fb2ce288813306e4d4636395e047a3d28`) | `chat`, `handle`, `message`, `attachment`, `chat_message_join` → **`ios_backup_messages_chats`** (bodies opt-in via `include_message_bodies: true`); attachments live in `MediaDomain` `Library/SMS/Attachments/...` |
| **Safari History & Bookmarks** | `AppDomain-com.apple.mobilesafari` or `HomeDomain` | `Library/Safari/History.db`<br>`Library/Safari/Bookmarks.db` | `history_items` + `history_visits` (`visit_time` Cocoa seconds) and `bookmarks` (`title`, `url`) → **`ios_backup_safari_items`** |
| **Contacts / Address Book** | `HomeDomain` | `Library/AddressBook/AddressBook.sqlitedb`<br>(`31bb7ba8914766d4ba40d6dfb6113c8b614be442`) | `ABPerson`, `ABMultiValue` (phone numbers, emails, postal addresses) → cataloged in **`ios_backup_files`** |
| **Call History** | `HomeDomain` | `Library/CallHistoryDB/CallHistory.storedata`<br>(`5a4935c78a5255723f707230a451d79c540d2741`) | `ZCALLRECORD` *(requires Encrypted Backup to be included by iOS!)* |
| **Calendar & Reminders** | `HomeDomain` | `Library/Calendar/Calendar.sqlitedb`<br>(`2041457d5fe04d39d0ab481178355df6781e6858`) | `CalendarItem`, `Calendar`, `Location`, `Participant` |
| **Voice Memos** | `MediaDomain` or `AppDomain-com.apple.VoiceMemos` | `Media/Recordings/*.m4a` & `Recordings/CloudRecordings.db` | `.m4a` audio shards surfaced in **`ios_backup_app_documents`** |
| **GoodNotes, Files.app (`On My iPad`), PDFs & Office Docs** | `AppDomain-*` & `AppDomainGroup-*` | `Documents/**/*.pdf`, `*.goodnotes`, `*.md`, `*.docx`, `*.xlsx`, `*.epub` | Surfaced directly in **`ios_backup_app_documents`** with `sruth_candidates` domain tags |
| **Health & Keychain** | `HealthDomain` & `KeychainDomain` | `Health/healthdb_secure.sqlite`<br>`KeychainBackup/keychain-backup.plist` | **Only exported by iOS when Encrypted Backup is enabled** (`idevicebackup2 encryption on`). Keychain items wrapped with `WRAP_PASSCODE` decrypt with the backup passphrase. |

---

## 5. Cryptographic Architecture: How Encrypted Backups Are Unlocked

> [!IMPORTANT]
> Always create **Encrypted Backups** (`idevicebackup2 -i encryption on` or Finder *"Encrypt local backup"*). Unencrypted backups omit `HealthDomain`, `KeychainDomain`, `CallHistory.storedata`, Safari saved state, and Wi-Fi credentials.

[`dlt_sources/local/_ios_keybag.py`](../dlt_sources/local/_ios_keybag.py) implements Apple's iOS 10.2–27+ `BackupKeyBag` decryption completely in memory / `0600` ephemeral temp files using `cryptography`:

1. **TLV Parsing**: Reads `Manifest.plist["BackupKeyBag"]` (4-byte ASCII tag + big-endian `uint32` length + payload) to extract `SALT`, `ITER`, `DPSL`, `DPIC`, and per-protection-class `(CLAS, WRAP, WPKY)` blocks.
2. **Double-PBKDF2 Key Derivation**:
   - Round 1: $\text{K}_1 = \operatorname{PBKDF2-HMAC-SHA256}(\text{passphrase}, \text{DPSL}, \text{DPIC}, 32\text{ B})$ (typically `DPIC = 10,000,000` iterations on modern iOS to resist GPU brute-forcing).
   - Round 2: $\text{KEK} = \operatorname{PBKDF2-HMAC-SHA1}(\text{K}_1, \text{SALT}, \text{ITER}, 32\text{ B})$ (typically `ITER = 10,000`).
3. **Protection Class Unwrapping (RFC 3394)**: Unwraps each `40-byte` `WPKY` where `WRAP & 2` (`WRAP_PASSCODE`) using `aes_key_unwrap(KEK, WPKY)` to obtain the `32-byte` AES-256 key for Protection Classes `1..11`.
4. **`Manifest.db` & Per-File Decryption**:
   - `Manifest.plist["ManifestKey"]` = `uint32_le(protection_class)` + `40-byte wrapped_key`. Unwrapping yields the `Manifest.db` AES-256 key, decrypted via `AES-256-CBC` with a `16-byte` zero IV (`0x00 * 16`).
   - Each inner SQLite shard (e.g. `Photos.sqlite`, `NoteStore.sqlite`) has its own unique `MBFile.EncryptionKey` (`uint32_le(class)` + `40-byte wrapped_key`), stream-decrypted to a `0600` temp file during DLT extraction and unlinked immediately afterward — **never mutating `/Volumes/newvolume/...`**.

---

## 6. Required Open-Source Software & Execution Workflows

### Open-Source Software Matrix

| Tool / Library | License | Role in Cianfhoghlaim | Where Installed |
| :--- | :--- | :--- | :--- |
| **`cryptography` + Python `stdlib` (`plistlib`, `sqlite3`, `zipfile`)** | Apache-2.0 / PSF | **Zero-binary DLT catalog & decryptor** (`_ios_keybag.py` + `ios_backups.py`): parses plists, unlocks `BackupKeyBag`, reads inner SQLite shards, diffs snapshots, and inspects `.ipsw` ZIPs. | Root `uv` workspace (`pyproject.toml`) + `bonneagar/stacks/ios-backup/` |
| **`libimobiledevice` (`idevicebackup2`, `ideviceinfo`, `idevicepair`)** | LGPL-2.1 | Native C Apple `usbmuxd` / `MobileBackup2` client for **creating** full or incremental USB/Wi-Fi backups onto `/Volumes/newvolume`. | macOS host (`brew install libimobiledevice`) + `bonneagar/stacks/ios-backup/Dockerfile` |
| **`pymobiledevice3`** | GPL-3.0 | Pure-Python iOS/iPadOS 17–27 `CoreDevice` tunnel, `backup2` client, and `.ipsw` metadata tool. | `bonneagar/stacks/ios-backup/Dockerfile` (or `uv tool install pymobiledevice3`) |
| **`iphone-backup-decrypt`** | MIT | Secondary standalone CLI/Python fallback inside the Bonneagar container for ad-hoc single-file extraction. | `bonneagar/stacks/ios-backup/Dockerfile` |
| **`blacktop/ipsw`** *(optional)* | MIT | Deep Mach-O / dyld_shared_cache / kernelcache reverse-engineering CLI when inspecting `.ipsw` binaries beyond `BuildManifest.plist`. | Optional host install (`brew install blacktop/tap/ipsw`) |
| **`rclone` (`archive-crypt:`)** | MIT | Streams raw backup directories directly from `/Volumes/newvolume` to 20 TB Google Drive with client-side XSalsa20+Poly1305 + AES-EME encryption (`0 B` local SSD overhead). | macOS host + `bonneagar/stacks/ios-backup/Dockerfile` |

### End-to-End Commands (`mise` + `cianfhoghlaim-dlt` + Bonneagar)

```bash
# 1. Store your encrypted backup passphrase in Infisical (never in plaintext files or Git)
#    Secret URI: infisical://dev-baile/ios-backup/passphrase

# 2. (Optional) Install host USB backup creation binary on macOS M4 Max (bunchloch)
brew install libimobiledevice

# 3. Create a new full backup on /Volumes/newvolume (archiving any prior <UDID> folder to <UDID>-YYYYMMDD-HHMMSS)
mise run ios:backup:create -- --target-dir /Volumes/newvolume --archive-existing

# 4. Dry-run DLT source verification (works even when /Volumes/newvolume is unplugged)
uv run python -m dlt_sources.cli run-pipeline --source ios_backups --dry-run
uv run python -m dlt_sources.cli run-pipeline --source ios_backup_00008140 --dry-run
uv run python -m dlt_sources.cli run-pipeline --source ios_backup_00008112 --dry-run
uv run python -m dlt_sources.cli run-pipeline --source ios_backup_00008112_20261120_012207 --dry-run

# 5. Ingest all mounted backups & IPSWs into local 0600 DuckDB (stedding/lakehouse/ios_backups_catalog.duckdb, GPS retained)
mise run ios:backup:scan

# 6. Compare archived M2 iPad snapshot (2026-11-20) against current rolling M2 iPad backup
mise run ios:backup:diff -- --base ios_backup_00008112_20261120_012207 --target ios_backup_00008112

# 7. Stream backups from /Volumes/newvolume to 20 TB Google Drive via archive-crypt: & verify parity
mise run ios:backup:sync -- --dry-run
mise run ios:backup:verify

# 8. Launch the self-hosted Bonneagar ios-backup inspector stack (:8096) with Locket tmpfs secrets
cd bonneagar/stacks/ios-backup && docker compose -f compose.yaml -f sidecar.yaml up -d
```
