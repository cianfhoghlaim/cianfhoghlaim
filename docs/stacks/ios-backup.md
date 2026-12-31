# `ios-backup` — Bonneagar iOS & iPadOS Backup & IPSW Appliance

- **Stack Path:** [`../../bonneagar/stacks/ios-backup/`](../../bonneagar/stacks/ios-backup/)
- **Komodo Definition:** [`../../bonneagar/komodo/stacks/ios-backup-bunchloch.toml`](../../bonneagar/komodo/stacks/ios-backup-bunchloch.toml)
- **Private Domain:** `https://ios-backup.cianfhoghlaim.ie` (`127.0.0.1:8096`, Pangolin Private HTTPS)
- **Zone & Sensitivity:** Zone-B Zero-Egress (`bunchloch` local appliance; `/Volumes/newvolume` mounted `:ro` by default)
- **Full Data Engineering Guide:** [`../IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md`](../IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md)

## Purpose & Why GitOps

Packages the open-source Apple `MobileSync` and `.ipsw` extraction & backup creation toolchain (`libimobiledevice-utils` / `idevicebackup2`, `pymobiledevice3`, `libplist-utils`, `iphone-backup-decrypt`, `sqlite3`, `rclone`, and a read-only FastAPI manifest inspector) into a reproducible 6-file `GOLD_STANDARD` Bonneagar stack.

Locket (`ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2`) hydrates `IOS_BACKUP_PASSPHRASE` (`infisical://dev-baile/ios-backup/passphrase`) and `archive-crypt:` credentials strictly into `tmpfs` (`/run/secrets/locket/secrets.env`), ensuring backup decryption passphrases never touch persistent disk.

## 6-File `GOLD_STANDARD` Inventory

| File | Role |
| :--- | :--- |
| [`compose.yaml`](../../bonneagar/stacks/ios-backup/compose.yaml) | Read-only inspector (`ios-backup` on `:8096`) + opt-in `--profile create` (`ios-backup-creator`) |
| [`sidecar.yaml`](../../bonneagar/stacks/ios-backup/sidecar.yaml) | Locket Infisical `v0.2.2` sidecar + `stack-secrets` `tmpfs` (`mode=755`) |
| [`secrets.env`](../../bonneagar/stacks/ios-backup/secrets.env) | Bare `infisical://dev-baile/...` references for backup passphrase & `rclone crypt` |
| [`pangolin.yaml`](../../bonneagar/stacks/ios-backup/pangolin.yaml) | Private Pangolin resource labels (`ios-backup.cianfhoghlaim.ie`) |
| [`blueprint.yaml`](../../bonneagar/stacks/ios-backup/blueprint.yaml) | Declarative Pangolin Private HTTPS resource blueprint |
| [`.env.example`](../../bonneagar/stacks/ios-backup/.env.example) | Default `IOS_BACKUP_VOLUME_ROOT=/Volumes/newvolume` & loopback `usbmuxd` relay config |
