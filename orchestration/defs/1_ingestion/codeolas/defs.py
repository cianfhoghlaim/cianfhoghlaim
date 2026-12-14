"""Dagster L1/L2 ingestion + scheduling for Códeolas & CocoIndex 1.4 incremental indexing.

Provides:
- ``codeolas_sync_asset``: runs ``codeolas.sync.run_sync(load_catalog())``,
  prunes stale mirror files, and triggers ``CodeolasDocsIndex`` via CocoIndex
  1.3+ ``App.update(component_selector=...)`` for ONLY the changed/deleted paths.
- ``codeolas_motherduck_mirror_asset``: opt-in L2 mirror of non-private rows to
  ``md:cianfhoghlaim.codeolas`` (controlled by ``deployment-choice.yaml``
  ``codeolas.motherduck_mirror``; ``private: true`` sources stay strictly local).
- ``codeolas_clipping_freshness_check``: ``@asset_check`` flagging lineage /
  Celtic-history Wikipedia clippings edited upstream since they were clipped.
- ``codeolas_daily_schedule``: ``0 4 * * *`` UTC daily schedule.
"""

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import structlog
import yaml

logger = structlog.get_logger(__name__)

try:
    from dagster import (  # type: ignore[import-not-found]
        AssetCheckResult,
        AssetCheckSeverity,
        AssetExecutionContext,
        AssetSelection,
        Definitions,
        MaterializeResult,
        MetadataValue,
        ScheduleDefinition,
        asset,
        asset_check,
        define_asset_job,
    )

    DAGSTER_AVAILABLE = True
except ImportError:  # pragma: no cover - Dagster optional in slim envs
    DAGSTER_AVAILABLE = False


def _motherduck_mirror_enabled() -> bool:
    if os.getenv("CODEOLAS_MOTHERDUCK_MIRROR") == "1":
        return True
    cfg_path = Path(__file__).resolve().parents[4] / "deployment-choice.yaml"
    if cfg_path.is_file():
        data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        return bool((data.get("codeolas") or {}).get("motherduck_mirror", False))
    return False


if DAGSTER_AVAILABLE:

    @asset(
        group_name="codeolas",
        kinds={"dlt", "duckdb", "cocoindex"},
        description="Sync Códeolas source catalog, update mirror, and run targeted CocoIndex 1.4 indexing.",
    )
    def codeolas_sync_asset(context: AssetExecutionContext) -> MaterializeResult:
        from cianfhoghlaim.codeolas import index as coco_index
        from cianfhoghlaim.codeolas import mirror, store
        from cianfhoghlaim.codeolas.catalog import load_catalog
        from cianfhoghlaim.codeolas.report import write_report
        from cianfhoghlaim.codeolas.sync import run_sync

        catalog = load_catalog()
        started = datetime.now(UTC)
        res = run_sync(catalog)
        pruned = mirror.prune_mirror(catalog)
        changed = sorted(set(res.mirror_changed) | set(pruned))
        report_path = write_report(started - timedelta(seconds=1))

        indexed_count = 0
        if changed:
            coco_index.index_docs(changed)
            indexed_count = len(changed)
        if res.cloned_repos:
            coco_index.index_upstream_code()

        latest = store.latest_snapshots()
        stale_clippings = sum(
            1
            for row in latest.values()
            if isinstance(row.get("summary"), dict) and row["summary"].get("edited_since_clipped")
        )
        context.log.info(
            "codeolas_sync complete: checked=%d changes=%d indexed=%d errors=%d",
            res.checked,
            len(res.changes),
            indexed_count,
            len(res.errors),
        )
        return MaterializeResult(
            metadata={
                "sources_checked": MetadataValue.int(res.checked),
                "changes_recorded": MetadataValue.int(len(res.changes)),
                "mirror_docs_indexed": MetadataValue.int(indexed_count),
                "cloned_repos_updated": MetadataValue.int(len(res.cloned_repos)),
                "errors": MetadataValue.int(len(res.errors)),
                "stale_clippings": MetadataValue.int(stale_clippings),
                "report_path": MetadataValue.path(str(report_path)),
            }
        )

    @asset(
        deps=[codeolas_sync_asset],
        group_name="codeolas",
        kinds={"motherduck", "dlt"},
        description="Opt-in L2 mirror of non-private Códeolas tables to md:cianfhoghlaim.codeolas.",
    )
    def codeolas_motherduck_mirror_asset(context: AssetExecutionContext) -> MaterializeResult:
        if not _motherduck_mirror_enabled():
            context.log.info("codeolas_motherduck_mirror skipped (motherduck_mirror=false)")
            return MaterializeResult(metadata={"mirrored": MetadataValue.bool(False)})

        from cianfhoghlaim.codeolas import store
        from cianfhoghlaim.codeolas.catalog import load_catalog

        prev_dest = os.environ.get("CODEOLAS_DESTINATION")
        os.environ["CODEOLAS_DESTINATION"] = "motherduck"
        try:
            catalog = load_catalog()
            # Re-load catalog statuses with private redaction enforced by store._redact().
            statuses = {r["id"]: r for r in store.source_status()}
            store.load(catalog, statuses, [], [])
        finally:
            if prev_dest is None:
                os.environ.pop("CODEOLAS_DESTINATION", None)
            else:
                os.environ["CODEOLAS_DESTINATION"] = prev_dest
        return MaterializeResult(metadata={"mirrored": MetadataValue.bool(True)})

    @asset_check(
        asset=codeolas_sync_asset,
        description="Flag lineage/Celtic-history Wikipedia clippings edited upstream since they were clipped.",
    )
    def codeolas_clipping_freshness_check() -> AssetCheckResult:
        from cianfhoghlaim.codeolas import store
        from cianfhoghlaim.codeolas.catalog import load_catalog
        from cianfhoghlaim.codeolas.models import SourceKind

        latest = store.latest_snapshots()
        stale: list[dict[str, Any]] = []
        for s in load_catalog():
            if s.kind != SourceKind.WIKIPEDIA_PAGE or s.clipping is None:
                continue
            summ = (latest.get(s.id) or {}).get("summary") or {}
            if summ.get("edited_since_clipped"):
                edits = summ.get("edits_since_clipped") or []
                stale.append({"source_id": s.id, "title": s.title, "edits": len(edits)})
        return AssetCheckResult(
            passed=len(stale) == 0,
            severity=AssetCheckSeverity.WARN,
            metadata={
                "stale_count": MetadataValue.int(len(stale)),
                "stale_pages": MetadataValue.json(stale),
            },
        )

    codeolas_sync_job = define_asset_job(
        name="codeolas_daily_sync_job",
        selection=AssetSelection.assets(codeolas_sync_asset, codeolas_motherduck_mirror_asset),
    )

    codeolas_daily_schedule = ScheduleDefinition(
        name="codeolas_daily_schedule",
        job=codeolas_sync_job,
        cron_schedule="0 4 * * *",
        execution_timezone="UTC",
        description="Daily 04:00 UTC Códeolas sync + CocoIndex 1.4 targeted incremental indexing.",
    )

    defs = Definitions(
        assets=[codeolas_sync_asset, codeolas_motherduck_mirror_asset],
        asset_checks=[codeolas_clipping_freshness_check],
        jobs=[codeolas_sync_job],
        schedules=[codeolas_daily_schedule],
    )
else:  # pragma: no cover
    codeolas_sync_asset = None
    codeolas_motherduck_mirror_asset = None
    codeolas_clipping_freshness_check = None
    codeolas_daily_schedule = None
    defs = None


__all__ = [
    "DAGSTER_AVAILABLE",
    "codeolas_clipping_freshness_check",
    "codeolas_daily_schedule",
    "codeolas_motherduck_mirror_asset",
    "codeolas_sync_asset",
    "defs",
]
