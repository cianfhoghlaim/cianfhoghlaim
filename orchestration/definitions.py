"""Canonical Cianfhoghlaim Dagster 1.13+ Definitions (British Isles Primary & Secondary Focus).

Loads horizontal `orchestration.defs` and vertical `orchestration.pipelines` via `dg.load_defs()`,
deduplicates overlapping asset/job/sensor/schedule keys deterministically, injects `DagsterDltResource`,
and registers Tier-1 (`ie`, `eng`, `ni`, `sct` — RUNNING) vs Tier-2 (`wls`, `im`, `je`, `gg` — STOPPED)
British Isles curriculum schedules.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import dagster as dg
import structlog

_locket_env = Path("/run/secrets/locket/secrets.env")
_env_file = Path(__file__).parent.parent / ".env"
_locket_present = _locket_env.exists() or os.getenv("IN_DOCKER") == "1"

if _locket_env.exists():
    from dotenv import load_dotenv
    load_dotenv(_locket_env)
if _env_file.exists():
    from dotenv import load_dotenv
    # Keep Locket/container-injected secrets authoritative in Docker; only override locally.
    load_dotenv(_env_file, override=not _locket_present)

logger = structlog.get_logger(__name__)

# Initialize unified 5-pillar observability for Dagster code-servers & workers
try:
    from cianfhoghlaim.observability.logging import configure_logging as _cfg_obs_logging
    from cianfhoghlaim.observability.logfire_config import ensure_initialized as _init_dagster_logfire
    from cianfhoghlaim.observability.mlflow_config import init_mlflow as _init_dagster_mlflow

    _cfg_obs_logging(level=os.getenv("CIANFHOGHLAIM_LOG_LEVEL", "INFO"))
    os.environ.setdefault("OTEL_SERVICE_NAME", "cianfhoghlaim-dagster")
    _init_dagster_logfire()
    if os.getenv("MLFLOW_TRACKING_URI") or os.getenv("CIANFHOGHLAIM_MLFLOW_URL"):
        _init_dagster_mlflow(experiment_name="cianfhoghlaim-dagster-dlt")
except Exception:
    pass


def _dedupe_merge(base: dg.Definitions, extra: dg.Definitions) -> dg.Definitions:
    """Merge two Definitions objects while preventing duplicate asset/job/sensor/schedule key collisions."""
    seen_keys: set[dg.AssetKey] = set()
    clean_base_assets: list[Any] = []
    for a in [*(base.assets or []), *(extra.assets or [])]:
        if isinstance(a, dg.AssetsDefinition):
            if not (set(a.keys) & seen_keys):
                clean_base_assets.append(a)
                seen_keys.update(a.keys)
        elif isinstance(a, dg.AssetSpec):
            if a.key not in seen_keys:
                clean_base_assets.append(a)
                seen_keys.add(a.key)
        else:
            clean_base_assets.append(a)

    seen_jobs = {j.name for j in (base.jobs or [])}
    filtered_jobs = [j for j in (extra.jobs or []) if j.name not in seen_jobs]

    seen_sensors = {s.name for s in (base.sensors or [])}
    filtered_sensors = [s for s in (extra.sensors or []) if s.name not in seen_sensors]

    seen_schedules = {sc.name for sc in (base.schedules or [])}
    filtered_schedules = [sc for sc in (extra.schedules or []) if sc.name not in seen_schedules]

    seen_check_keys: set[dg.AssetCheckKey] = set()
    clean_asset_checks: list[Any] = []
    for chk in [*(base.asset_checks or []), *(extra.asset_checks or [])]:
        if isinstance(chk, dg.AssetChecksDefinition):
            if not (set(chk.check_keys) & seen_check_keys):
                clean_asset_checks.append(chk)
                seen_check_keys.update(chk.check_keys)
        else:
            clean_asset_checks.append(chk)

    merged_resources = {**(extra.resources or {}), **(base.resources or {})}

    return dg.Definitions(
        assets=clean_base_assets,
        asset_checks=clean_asset_checks,
        jobs=[*(base.jobs or []), *filtered_jobs],
        sensors=[*(base.sensors or []), *filtered_sensors],
        schedules=[*(base.schedules or []), *filtered_schedules],
        resources=merged_resources,
    )


_DEFS_LOADED_VIA = "unknown"
_DEFS_AVAILABLE = False
_PROJECT_ROOT = Path(__file__).resolve().parent.parent

try:
    if hasattr(dg, "load_from_defs_folder"):
        defs = dg.load_from_defs_folder(path_within_project=Path(__file__).resolve().parent)
        _DEFS_LOADED_VIA = "dg.load_from_defs_folder (Dagster 1.13+ canonical)"
    else:
        from orchestration import defs as _defs_pkg

        defs = dg.load_defs(defs_root=_defs_pkg)
        _DEFS_LOADED_VIA = "dg.load_defs (legacy fallback)"
    _DEFS_AVAILABLE = True
except Exception as _exc:
    logger.warning("dg.load_from_defs_folder_failed", error=str(_exc))
    from orchestration._defs_walker import load_defs_via_walker

    defs = load_defs_via_walker(defs_root=Path(__file__).parent / "defs")
    _DEFS_AVAILABLE = True
    _DEFS_LOADED_VIA = f"walker_fallback ({_exc})"

try:
    from dagster.components.core.component_tree import ComponentTree

    from orchestration import pipelines as _pipelines_pkg

    _pipe_defs = ComponentTree(
        defs_module=_pipelines_pkg,
        project_root=_PROJECT_ROOT,
    ).build_defs()
    defs = _dedupe_merge(defs, _pipe_defs)
    del _pipe_defs
    _DEFS_LOADED_VIA = f"{_DEFS_LOADED_VIA} + pipelines"
except Exception as _exc:
    logger.warning("dg.load_pipelines_partial", error=str(_exc))

try:
    from orchestration.resources import all_resources

    defs = _dedupe_merge(defs, dg.Definitions(resources=dict(all_resources)))
except Exception as _exc:
    logger.warning("all_resources_bind_failed", error=str(_exc))
    try:
        from dagster_dlt import DagsterDltResource

        defs = _dedupe_merge(defs, dg.Definitions(resources={"dlt": DagsterDltResource()}))
    except Exception as _dlt_exc:
        logger.warning("dagster_dlt_resource_failed", error=str(_dlt_exc))

try:
    import importlib as _importlib

    _sensors_pkg = _importlib.import_module("orchestration.defs.0_foundation.sensors")

    _sensor_objs = [
        getattr(_sensors_pkg, _name)
        for _name in getattr(_sensors_pkg, "__all__", [])
        if isinstance(getattr(_sensors_pkg, _name, None), dg.SensorDefinition)
    ]
    _sensor_jobs = [
        getattr(_sensors_pkg, _name)
        for _name in getattr(_sensors_pkg, "__all__", [])
        if not isinstance(getattr(_sensors_pkg, _name, None), dg.SensorDefinition)
        and (
            hasattr(getattr(_sensors_pkg, _name, None), "selection")
            or isinstance(getattr(_sensors_pkg, _name, None), dg.JobDefinition)
            or (hasattr(getattr(_sensors_pkg, _name, None), "name") and _name.endswith("_job"))
        )
    ]
    if _sensor_objs or _sensor_jobs:
        defs = _dedupe_merge(
            defs,
            dg.Definitions(sensors=_sensor_objs, jobs=_sensor_jobs),
        )
except Exception as _exc:
    logger.warning("sensors_load_failed", error=str(_exc))

# Tier-1 Active vs Tier-2 Paused British Isles Schedules
tier1_english_job = dg.define_asset_job(
    name="biep_tier1_english_primary_secondary_job",
    description="Priority Track 1: English Primary & Secondary pipelines for Republic of Ireland, England, Northern Ireland, and Scotland.",
    selection=dg.AssetSelection.tag("biep_tier", "tier1_english", include_sources=False),
)
tier1_vernacular_job = dg.define_asset_job(
    name="biep_tier1_vernacular_job",
    description="Priority Track 2: Irish (ga in IE/NI), Scottish Gaelic (gd) & Scots (sco) in SCT, and Ulster-Scots (uls) in NI.",
    selection=dg.AssetSelection.tag("biep_tier", "tier1_vernacular", include_sources=False),
)
tier2_foundation_job = dg.define_asset_job(
    name="biep_tier2_foundation_job",
    description="Tier-2 British Isles Foundation pipelines (Wales, Isle of Man, Jersey, Guernsey) — paused by default.",
    selection=dg.AssetSelection.tag("biep_tier", "tier2_foundation", include_sources=False),
)

biep_tier_schedules = dg.Definitions(
    jobs=[tier1_english_job, tier1_vernacular_job, tier2_foundation_job],
    schedules=[
        dg.ScheduleDefinition(
            name="biep_tier1_english_primary_secondary_daily",
            job=tier1_english_job,
            cron_schedule="0 4 * * *",
            default_status=dg.DefaultScheduleStatus.RUNNING,
        ),
        dg.ScheduleDefinition(
            name="biep_tier1_vernacular_daily",
            job=tier1_vernacular_job,
            cron_schedule="30 4 * * *",
            default_status=dg.DefaultScheduleStatus.RUNNING,
        ),
        dg.ScheduleDefinition(
            name="biep_tier2_foundation_weekly_paused",
            job=tier2_foundation_job,
            cron_schedule="0 5 * * 0",
            default_status=dg.DefaultScheduleStatus.STOPPED,
        ),
    ],
)
defs = _dedupe_merge(defs, biep_tier_schedules)
del biep_tier_schedules

try:
    from orchestration.assets import (
        WAVE4_MAINTENANCE_ASSETS,
        configure_otel_sdk,
    )

    if WAVE4_MAINTENANCE_ASSETS:
        defs = _dedupe_merge(defs, dg.Definitions(assets=WAVE4_MAINTENANCE_ASSETS))
    if configure_otel_sdk and Path("/run/secrets/locket/secrets.env").exists():
        configure_otel_sdk()
except Exception as _exc:
    logger.warning("wave4_assets_load_failed", error=str(_exc))

try:
    from orchestration.automation.sync_schedules import sync_schedules
    if sync_schedules:
        defs = _dedupe_merge(defs, dg.Definitions(schedules=sync_schedules))
except Exception as _exc:
    logger.warning("sync_schedules_failed", error=str(_exc))

__all__ = ["_DEFS_AVAILABLE", "_DEFS_LOADED_VIA", "defs"]
