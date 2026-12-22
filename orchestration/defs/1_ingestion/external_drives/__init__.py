"""orchestration/defs/1_ingestion/external_drives — Layer 1 Dagster assets, check & mount sensor
for general raw external hard drives -> Google Drive (rclone) + DuckLake manifest catalog.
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
from dlt_sources.local.external_drives import (
    create_external_drives_pipeline,
    external_drives_source,
    load_external_drives_config,
    sync_external_drive_to_gdrive,
    verify_external_drive_on_gdrive,
)


def _mounted_registered_drives() -> tuple[Any, RcloneBlobDestination]:
    cfg = load_external_drives_config()
    blob_dest = RcloneBlobDestination(
        RcloneBlobConfig(remote_name=cfg.remote_name, remote_root=cfg.remote_root)
    )
    mounted = [d for d in cfg.drives if d.is_mounted]
    return mounted, blob_dest


@dg.asset(
    group_name="raw_external_drives",
    description=(
        "Scans mounted external hard drives in-place (zero local copy) and catalogs volume "
        "metadata + file manifests into raw_external_drives.* for future per-sruth triage."
    ),
)
def raw_external_drive_inventory(context: AssetExecutionContext) -> dict[str, Any]:
    mounted, blob_dest = _mounted_registered_drives()
    if not mounted:
        context.log.info("No registered external drives are currently mounted; skipping inventory.")
        return {"mounted_drives": [], "status": "no_mounted_drives"}

    use_local = os.getenv("CIANFHOGHLAIM_RAW_DRIVES_LOCAL_DUCKDB", "true").lower() == "true"
    pipeline = create_external_drives_pipeline(local=use_local)
    info = pipeline.run(external_drives_source(drives=mounted, blob_dest=blob_dest))
    drive_ids = [d.drive_id for d in mounted]
    context.log.info("Cataloged mounted external drives: %s", drive_ids)
    return {
        "mounted_drives": drive_ids,
        "load_id": str(getattr(info, "loads_ids", "")),
        "local_duckdb": use_local,
    }


@dg.asset(
    group_name="raw_external_drives",
    deps=[raw_external_drive_inventory],
    description=(
        "Streams mounted external hard drives directly to Google Drive (20 TB) via rclone "
        "with zero local disk staging and --drive-stop-on-upload-limit."
    ),
)
def raw_external_drive_gdrive_sync(context: AssetExecutionContext) -> dict[str, Any]:
    mounted, blob_dest = _mounted_registered_drives()
    cloud_drives = [d for d in mounted if d.cloud_upload_allowed]
    if not cloud_drives:
        context.log.info("No cloud-eligible mounted external drives found; skipping rclone sync.")
        return {"synced_drives": [], "status": "no_eligible_drives"}

    dry_run = os.getenv("CIANFHOGHLAIM_RAW_DRIVES_DRY_RUN", "false").lower() == "true"
    receipts = []
    for drive in cloud_drives:
        receipt = sync_external_drive_to_gdrive(
            drive,
            blob_dest=blob_dest,
            dry_run=dry_run,
            use_caffeinate=True,
        )
        receipts.append(receipt)
        context.log.info(
            "rclone sync %s -> %s: rc=%s bytes=%s files=%s hit_limit=%s",
            drive.drive_id,
            receipt.remote_target,
            receipt.returncode,
            receipt.bytes_transferred,
            receipt.files_transferred,
            receipt.hit_upload_limit,
        )

    use_local = os.getenv("CIANFHOGHLAIM_RAW_DRIVES_LOCAL_DUCKDB", "true").lower() == "true"
    pipeline = create_external_drives_pipeline(local=use_local)
    pipeline.run(
        external_drives_source(
            drives=cloud_drives,
            blob_dest=blob_dest,
            sync_receipts=receipts,
        ).with_resources("external_drive_sync_runs")
    )
    return {
        "synced_drives": [r.drive_id for r in receipts],
        "hit_upload_limit": any(r.hit_upload_limit for r in receipts),
        "bytes_transferred": sum(r.bytes_transferred for r in receipts),
        "files_transferred": sum(r.files_transferred for r in receipts),
        "dry_run": dry_run,
    }


@dg.asset_check(
    asset=raw_external_drive_gdrive_sync,
    description="Verifies one-way checksum parity between mounted external drives and Google Drive via rclone check.",
)
def raw_external_drive_gdrive_verify_check(
    context: AssetCheckExecutionContext,
) -> dg.AssetCheckResult:
    mounted, blob_dest = _mounted_registered_drives()
    cloud_drives = [d for d in mounted if d.cloud_upload_allowed]
    if not cloud_drives:
        return dg.AssetCheckResult(
            passed=True,
            metadata={"status": "no_mounted_cloud_drives"},
        )

    results = []
    all_passed = True
    for drive in cloud_drives:
        rec = verify_external_drive_on_gdrive(drive, blob_dest=blob_dest)
        results.append(rec.to_row())
        if not rec.passed:
            all_passed = False

    return dg.AssetCheckResult(
        passed=all_passed,
        metadata={
            "checked_drives": len(results),
            "results": dg.MetadataValue.json(results),
        },
    )


@dg.sensor(
    asset_selection=[raw_external_drive_inventory, raw_external_drive_gdrive_sync],
    minimum_interval_seconds=60,
    default_status=dg.DefaultSensorStatus.STOPPED,
    description="Detects newly mounted registered external drives under /Volumes/ and triggers inventory (and optional sync).",
)
def external_drive_mount_sensor(context: SensorEvaluationContext) -> Any:
    mounted, _ = _mounted_registered_drives()
    mounted_ids = sorted(d.drive_id for d in mounted)
    prev_ids = json.loads(context.cursor) if context.cursor else []
    newly_mounted = [d for d in mounted_ids if d not in prev_ids]
    context.update_cursor(json.dumps(mounted_ids))

    if not newly_mounted:
        return dg.SkipReason("No newly mounted registered external drives.")

    auto_sync = os.getenv("AUTO_SYNC_EXTERNAL_DRIVES", "false").lower() == "true"
    asset_keys = [raw_external_drive_inventory.key]
    if auto_sync:
        asset_keys.append(raw_external_drive_gdrive_sync.key)

    return dg.RunRequest(
        run_key=f"external_drives_{'_'.join(newly_mounted)}",
        asset_selection=asset_keys,
        tags={
            "mounted_drives": ",".join(newly_mounted),
            "auto_sync": str(auto_sync).lower(),
        },
    )
