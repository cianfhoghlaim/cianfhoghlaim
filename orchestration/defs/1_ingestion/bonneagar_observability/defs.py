"""Dagster L1 observability & source-plan assets (`orchestration/defs/1_ingestion/bonneagar_observability/`).

Read-only metadata assets wrapping the new `dlt_sources/bonneagar/` manifests:
- `stack_source_plans_asset` — 114 `bonneagar/stacks/*/` cross-referenced with `codeolas`
- `browser_sessions_manifest_asset` — sanitized Chrome CDP session recording manifest
- `game_captures_manifest_asset` — Tuatha game capture metadata (`shippable=False`)
- `stack_source_plans_health_check` — asserts stacks and OCI manifests are discoverable
"""

from datetime import UTC, datetime

import dagster as dg
from dagster import AssetExecutionContext

from dlt_sources.bonneagar.browser_sessions import load_browser_session_manifest
from dlt_sources.bonneagar.game_captures import load_game_capture_manifest
from dlt_sources.bonneagar.stack_source_plans import build_stack_source_plans


@dg.asset(
    name="stack_source_plans_asset",
    group_name="1_ingestion_bonneagar_observability",
    compute_kind="dlt",
    description="Scan bonneagar/stacks/*/ and cross-reference packages/codeolas/catalog/software_stack.yaml.",
)
def stack_source_plans_asset(context: AssetExecutionContext) -> dg.MaterializeResult:
    rows = build_stack_source_plans()
    oci_ready = sum(1 for r in rows if r["has_compose_oci"])
    gold_ok = sum(1 for r in rows if r["gold_standard_ok"])
    matched = sum(1 for r in rows if r["codeolas_source_ids"])
    context.log.info(
        "stack_source_plans: total=%d oci_ready=%d gold_ok=%d matched_codeolas=%d",
        len(rows),
        oci_ready,
        gold_ok,
        matched,
    )
    return dg.MaterializeResult(
        metadata={
            "total_stacks": len(rows),
            "oci_ready": oci_ready,
            "gold_standard_ok": gold_ok,
            "matched_to_codeolas": matched,
            "run_at": datetime.now(UTC).isoformat(),
        }
    )


@dg.asset(
    name="browser_sessions_manifest_asset",
    group_name="1_ingestion_bonneagar_observability",
    compute_kind="dlt",
    description="Read sanitized Chrome CDP session recording manifest (metadata only; zero raw .mp4).",
)
def browser_sessions_manifest_asset(context: AssetExecutionContext) -> dg.MaterializeResult:
    rows = load_browser_session_manifest()
    total_bytes = sum(int(r.get("size_bytes", 0)) for r in rows)
    context.log.info("browser_sessions_manifest: count=%d total_bytes=%d", len(rows), total_bytes)
    return dg.MaterializeResult(
        metadata={
            "recording_count": len(rows),
            "total_bytes": total_bytes,
            "run_at": datetime.now(UTC).isoformat(),
        }
    )


@dg.asset(
    name="game_captures_manifest_asset",
    group_name="1_ingestion_bonneagar_observability",
    compute_kind="dlt",
    description="Read Tuatha game capture metadata manifest (shippable=False enforced).",
)
def game_captures_manifest_asset(context: AssetExecutionContext) -> dg.MaterializeResult:
    rows = load_game_capture_manifest()
    context.log.info("game_captures_manifest: count=%d", len(rows))
    return dg.MaterializeResult(
        metadata={
            "capture_count": len(rows),
            "shippable": False,
            "run_at": datetime.now(UTC).isoformat(),
        }
    )


@dg.asset_check(
    asset=stack_source_plans_asset,
    description="Assert stack_source_plans discovers bonneagar stacks and OCI compose manifests.",
)
def stack_source_plans_health_check() -> dg.AssetCheckResult:
    rows = build_stack_source_plans()
    oci_ready = sum(1 for r in rows if r["has_compose_oci"])
    passed = len(rows) > 0 and oci_ready > 0
    return dg.AssetCheckResult(
        passed=passed,
        metadata={"total_stacks": len(rows), "oci_ready": oci_ready},
    )


defs = dg.Definitions(
    assets=[
        stack_source_plans_asset,
        browser_sessions_manifest_asset,
        game_captures_manifest_asset,
    ],
    asset_checks=[stack_source_plans_health_check],
)
