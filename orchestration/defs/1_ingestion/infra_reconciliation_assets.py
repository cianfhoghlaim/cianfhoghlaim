"""orchestration/defs/1_ingestion/infra_reconciliation_assets.py — Dagster Asset & Drift Check
linking bonneagar 4-plane state (deployment-choice.yaml, Komodo, Docker, Pangolin 1.28.3)
into the DuckLake Lakehouse (`cianfhoghlaim.infra.*`).
"""
# Deliberately NOT `from __future__ import annotations` — Dagster 1.13 inspects
# runtime context annotations on `@dg.asset`.
import dagster as dg

from dlt_sources.bonneagar.infra_catalog import (
    DEFAULT_DUCKDB_PATH,
    collect_infra_stacks,
    collect_pangolin_live_state,
    collect_reconciliation_drift,
    infra_catalog_source,
)


@dg.asset(
    group_name="bonneagar_infrastructure",
    description="4-plane Bonneagar infrastructure, Pangolin live state, and deployment drift catalog in DuckLake.",
)
def bonneagar_infra_lakehouse_catalog(context: dg.AssetExecutionContext) -> dict:
    import os
    import dlt

    DEFAULT_DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if os.environ.get("DUCKLAKE_DESTINATION") or os.environ.get("CIANFHOGHLAIM_DUCKDB_PATH"):
        from dlt_sources.common.destinations.destinations import get_destination

        destination = get_destination()
    else:
        destination = dlt.destinations.duckdb(str(DEFAULT_DUCKDB_PATH))
    pipeline = dlt.pipeline(
        pipeline_name="infra_catalog",
        destination=destination,
        dataset_name="infra",
    )
    info = pipeline.run(infra_catalog_source(include_live_docker=True, include_live_pangolin=True))
    stacks = collect_infra_stacks(include_live_docker=True)
    sites, resources = collect_pangolin_live_state()
    drift = collect_reconciliation_drift(stacks=stacks, pangolin_sites=sites, pangolin_resources=resources)
    context.log.info(
        "Loaded %d stacks, %d live Pangolin resources, %d drift rows into %s",
        len(stacks),
        len(resources),
        len(drift),
        DEFAULT_DUCKDB_PATH,
    )
    return {
        "duckdb_path": str(DEFAULT_DUCKDB_PATH),
        "load_id": str(info.loads_ids[0]) if info.loads_ids else "",
        "stacks_total": len(stacks),
        "pangolin_resources_live": len(resources),
        "drift_count": len(drift),
    }


@dg.asset_check(
    asset=bonneagar_infra_lakehouse_catalog,
    description="Fails when enabled_stacks in deployment-choice.yaml have missing Pangolin routes or offline sites.",
)
def bonneagar_zero_deployment_drift_check() -> dg.AssetCheckResult:
    drift = collect_reconciliation_drift(include_live_docker=True, include_live_pangolin=True)
    critical = [
        d for d in drift if "missing_pangolin_route" in d["drift_kinds"] or "site_offline" in d["drift_kinds"]
    ]
    return dg.AssetCheckResult(
        passed=len(critical) == 0,
        metadata={
            "total_drift_rows": len(drift),
            "critical_routing_drift": len(critical),
            "drifted_stacks": [d["stack_name"] for d in critical],
        },
    )
