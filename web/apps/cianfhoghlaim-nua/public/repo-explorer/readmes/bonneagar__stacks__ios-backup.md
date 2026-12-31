# iOS & iPadOS Backup & IPSW Appliance (`ios-backup`)

Self-hosted zero-egress Bonneagar container stack (`127.0.0.1:8096` → `https://ios-backup.cianfhoghlaim.ie` behind Pangolin Private HTTPS) bundling open-source Apple `MobileSync` backup creation, decryption, `.ipsw` firmware inspection, and Plane-3 `archive-crypt:` offload tools:

- **`libimobiledevice-utils`** (`idevicebackup2`, `ideviceinfo`, `idevicepair`, `idevice_id`) + **`libplist-utils`** (`plistutil`)
- **`pymobiledevice3`** (Apple Lockdown, iOS/iPadOS 17–27 CoreDevice, `backup2`, and `.ipsw` utilities)
- **`iphone-backup-decrypt`** + **`sqlite3`** + **`rclone`**
- **Locket Infisical `tmpfs` secret hydration** (`infisical://dev-baile/ios-backup/passphrase` → `/run/secrets/locket/secrets.env`, zero plaintext secrets on disk)
- **Read-only mount default**: Mounts `${IOS_BACKUP_VOLUME_ROOT:-/Volumes/newvolume}:/backups:ro` by default (covering `00008140-001611CC0102801C`, `00008112-000E28510CA3601E`, and `00008112-000E28510CA3601E-20261120-012207`), with an opt-in `--profile create` service (`ios-backup-creator`) when writing new backups.

## macOS Host `usbmuxd` Relay (Optional for Containerized USB Backups)

On macOS (`bunchloch`), native host backup creation works directly via `mise run ios:backup:create`. To expose macOS USB `usbmuxd` (`/var/run/usbmuxd`) into this Linux container over loopback TCP:

```bash
socat TCP-LISTEN:27015,bind=127.0.0.1,reuseaddr,fork UNIX-CONNECT:/var/run/usbmuxd
docker compose -f compose.yaml -f sidecar.yaml --profile create run --rm ios-backup-creator \
  idevicebackup2 backup --full /backups-rw
```

See [`../../../docs/IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md`](../../../docs/IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md) and [`../../../dlt_sources/local/ios_backups.py`](../../../dlt_sources/local/ios_backups.py) for the full DLT data engineering pipeline and Apple `BackupKeyBag` reference.
