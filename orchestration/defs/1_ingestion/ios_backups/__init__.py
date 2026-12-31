"""orchestration/defs/1_ingestion/ios_backups — Layer 1 Dagster assets, check & volume sensor
for iPhone & iPad MobileSync backups + IPSW archives -> local 0600 DuckDB + archive-crypt: (rclone).
"""

import json
import os
from typing import Any

import dagster as dg
from dagster import (
    AssetCheckExecutionContext,
    AssetExecutionContext,
    SensorEvaluationContext,
)

from dlt_sources.common.destinations.gdrive_rclone import RcloneBlobConfig, RcloneBlobDestination
from dlt_sources.local.ios_backups import (
    DEFAULT_IOS_BACKUPS_DUCKDB,
    IOSBackupsConfig,
    IOSBackupSourceEntry,
    create_ios_backups_pipeline,
    discover_all_sources,
    enforce_duckdb_0600_permissions,
    ios_backups_source,
    load_ios_backups_config,
    sync_ios_backup_to_archive_crypt,
    verify_ios_backup_on_archive_crypt,
)


def _mounted_registered_ios_backups() -> tuple[
    IOSBackupsConfig,
    list[IOSBackupSourceEntry],
    list[Any],
    RcloneBlobDestination,
]:
    cfg = load_ios_backups_config()
    backups, ipsws = discover_all_sources(cfg)
    mounted = [b for b in backups if b.exists_on_disk]
    mounted_ipsws = [p for p in ipsws if p.is_file()]
    blob_dest = RcloneBlobDestination(
        RcloneBlobConfig(remote_name=cfg.remote_name, remote_root=cfg.remote_root)
    )
    return cfg, mounted, mounted_ipsws, blob_dest


@dg.asset(
    group_name="ios_backups",
    description=(
        "Scans mounted iPhone & iPad MobileSync backups (unencrypted or BackupKeyBag-encrypted) "
        "and .ipsw firmware bundles in-place (zero local SSD duplication) into local 0600 DuckDB."
    ),
)
def ios_backup_inventory(context: AssetExecutionContext) -> dict[str, Any]:
    cfg, mounted, mounted_ipsws, blob_dest = _mounted_registered_ios_backups()
    if not mounted and not mounted_ipsws:
        context.log.info(
            "No registered iOS/iPadOS backup directories or IPSW files are currently mounted; skipping."
        )
        return {"mounted_backups": [], "ipsw_count": 0, "status": "no_mounted_backups"}

    use_local = os.getenv("CIANFHOGHLAIM_IOS_BACKUPS_LOCAL_DUCKDB", "true").lower() == "true"
    pipeline = create_ios_backups_pipeline(
        local=use_local,
        duckdb_path=DEFAULT_IOS_BACKUPS_DUCKDB,
        sensitivity_tier=cfg.privacy.sensitivity_tier,
    )
    info = pipeline.run(
        ios_backups_source(
            sources=mounted,
            config=cfg,
            blob_dest=blob_dest,
            ipsw_paths=mounted_ipsws,
        )
    )
    if use_local:
        enforce_duckdb_0600_permissions(DEFAULT_IOS_BACKUPS_DUCKDB)

    slugs = [b.source_slug for b in mounted]
    context.log.info("Cataloged mounted iOS/iPadOS backups: %s (ipsws=%d)", slugs, len(mounted_ipsws))
    return {
        "mounted_backups": slugs,
        "ipsw_count": len(mounted_ipsws),
        "load_id": str(getattr(info, "loads_ids", "")),
        "local_duckdb": use_local,
        "include_gps": cfg.privacy.include_gps,
    }


@dg.asset(
    group_name="ios_backups",
    deps=[ios_backup_inventory],
    description=(
        "Materializes longitudinal file-level diffs across point-in-time and rolling snapshots "
        "sharing a physical device_udid (e.g. 00008112-...-20261120-012207 -> 00008112-...)."
    ),
)
def ios_backup_snapshot_diff(context: AssetExecutionContext) -> dict[str, Any]:
    cfg, mounted, _, blob_dest = _mounted_registered_ios_backups()
    if len(mounted) < 2:
        context.log.info("Fewer than 2 mounted backup snapshots available; diff is a no-op.")
        return {"compared_snapshots": len(mounted), "status": "insufficient_snapshots"}

    use_local = os.getenv("CIANFHOGHLAIM_IOS_BACKUPS_LOCAL_DUCKDB", "true").lower() == "true"
    pipeline = create_ios_backups_pipeline(
        local=use_local,
        duckdb_path=DEFAULT_IOS_BACKUPS_DUCKDB,
        sensitivity_tier=cfg.privacy.sensitivity_tier,
    )
    info = pipeline.run(
        ios_backups_source(
            sources=mounted,
            config=cfg,
            blob_dest=blob_dest,
        ).with_resources("ios_backup_snapshot_diffs")
    )
    if use_local:
        enforce_duckdb_0600_permissions(DEFAULT_IOS_BACKUPS_DUCKDB)
    return {
        "compared_snapshots": [b.source_slug for b in mounted],
        "load_id": str(getattr(info, "loads_ids", "")),
    }


@dg.asset(
    group_name="ios_backups",
    deps=[ios_backup_inventory],
    description=(
        "Streams mounted iPhone & iPad backups directly from /Volumes/newvolume to 20 TB Google "
        "Drive via zero-knowledge archive-crypt: (XSalsa20+Poly1305 + AES-EME) with 0 B local copy."
    ),
)
def ios_backup_archive_crypt_sync(context: AssetExecutionContext) -> dict[str, Any]:
    cfg, mounted, _, blob_dest = _mounted_registered_ios_backups()
    if not mounted:
        context.log.info("No mounted iOS/iPadOS backups found; skipping archive-crypt sync.")
        return {"synced_backups": [], "status": "no_mounted_backups"}

    dry_run = os.getenv("CIANFHOGHLAIM_IOS_BACKUPS_DRY_RUN", "false").lower() == "true"
    receipts = []
    for src in mounted:
        receipt = sync_ios_backup_to_archive_crypt(
            src,
            blob_dest=blob_dest,
            dry_run=dry_run,
            use_caffeinate=True,
        )
        receipts.append(receipt)
        context.log.info(
            "archive-crypt sync %s -> %s: rc=%s bytes=%s files=%s",
            src.source_slug,
            receipt.remote_target,
            receipt.returncode,
            receipt.bytes_transferred,
            receipt.files_transferred,
        )

    use_local = os.getenv("CIANFHOGHLAIM_IOS_BACKUPS_LOCAL_DUCKDB", "true").lower() == "true"
    pipeline = create_ios_backups_pipeline(
        local=use_local,
        duckdb_path=DEFAULT_IOS_BACKUPS_DUCKDB,
        sensitivity_tier=cfg.privacy.sensitivity_tier,
    )
    pipeline.run(
        ios_backups_source(
            sources=mounted,
            config=cfg,
            blob_dest=blob_dest,
            sync_receipts=receipts,
        ).with_resources("ios_backup_sync_runs")
    )
    if use_local:
        enforce_duckdb_0600_permissions(DEFAULT_IOS_BACKUPS_DUCKDB)

    return {
        "synced_backups": [r.drive_id for r in receipts],
        "bytes_transferred": sum(r.bytes_transferred for r in receipts),
        "files_transferred": sum(r.files_transferred for r in receipts),
        "dry_run": dry_run,
    }


@dg.asset_check(
    asset=ios_backup_archive_crypt_sync,
    description="Verifies encrypted parity between mounted iOS/iPadOS backups and archive-crypt: via rclone.",
)
def ios_backup_archive_crypt_verify_check(
    context: AssetCheckExecutionContext,
) -> dg.AssetCheckResult:
    _, mounted, _, blob_dest = _mounted_registered_ios_backups()
    if not mounted:
        return dg.AssetCheckResult(
            passed=True,
            metadata={"status": "no_mounted_ios_backups"},
        )

    results = []
    all_passed = True
    for src in mounted:
        rec = verify_ios_backup_on_archive_crypt(src, blob_dest=blob_dest)
        results.append(rec.to_row())
        if not rec.passed:
            all_passed = False

    return dg.AssetCheckResult(
        passed=all_passed,
        metadata={
            "checked_backups": len(results),
            "results": dg.MetadataValue.json(results),
        },
    )


@dg.sensor(
    asset_selection=[
        ios_backup_inventory,
        ios_backup_snapshot_diff,
        ios_backup_archive_crypt_sync,
    ],
    minimum_interval_seconds=60,
    default_status=dg.DefaultSensorStatus.STOPPED,
    description=(
        "Detects newly mounted or newly snapshotted iPhone/iPad MobileSync backup directories "
        "(e.g. /Volumes/newvolume/<UDID> or <UDID>-YYYYMMDD-HHMMSS) and triggers inventory."
    ),
)
def ios_backup_volume_mount_sensor(context: SensorEvaluationContext) -> Any:
    _, mounted, _, _ = _mounted_registered_ios_backups()
    mounted_slugs = sorted(b.source_slug for b in mounted)
    prev_slugs = json.loads(context.cursor) if context.cursor else []
    newly_seen = [s for s in mounted_slugs if s not in prev_slugs]
    context.update_cursor(json.dumps(mounted_slugs))

    if not newly_seen:
        return dg.SkipReason("No newly mounted or newly created iOS/iPadOS backup snapshots.")

    auto_sync = os.getenv("AUTO_SYNC_IOS_BACKUPS", "false").lower() == "true"
    asset_keys = [ios_backup_inventory.key, ios_backup_snapshot_diff.key]
    if auto_sync:
        asset_keys.append(ios_backup_archive_crypt_sync.key)

    return dg.RunRequest(
        run_key=f"ios_backups_{'_'.join(newly_seen)}",
        asset_selection=asset_keys,
        tags={
            "mounted_ios_backups": ",".join(newly_seen),
            "auto_sync": str(auto_sync).lower(),
        },
    )
