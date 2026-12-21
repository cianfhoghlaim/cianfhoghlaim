"""Custom defs/ folder walker fallback & asset inventory helper."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import dagster as dg

REPO_ROOT = Path(__file__).resolve().parents[1]


def _discover_modules(defs_root: Path) -> list[ModuleType]:
    """Recursively find all Python modules under `defs_root` via `spec_from_file_location`."""
    modules: list[ModuleType] = []
    pkg_root = "orchestration.defs"
    for py_file in sorted(defs_root.rglob("*.py")):
        rel = (
            py_file.parent.relative_to(defs_root)
            if py_file.name == "__init__.py"
            else py_file.relative_to(defs_root).with_suffix("")
        )
        parts = list(rel.parts)
        if parts and parts[-1] == "__init__":
            parts = parts[:-1]
        mod_name = ".".join([pkg_root, *parts]) if parts else pkg_root
        if not mod_name:
            continue
        try:
            spec = importlib.util.spec_from_file_location(mod_name, py_file)
            if spec is None or spec.loader is None:
                continue
            m = importlib.util.module_from_spec(spec)
            sys.modules[mod_name] = m
            spec.loader.exec_module(m)
            modules.append(m)
        except SyntaxError as e:
            print(f"  [skip tokenizer-bug] {mod_name}: {str(e)[:80]}")
        except Exception as e:
            print(f"  [skip] {mod_name}: {e}")
    return modules


def load_defs_via_walker(defs_root: Path) -> dg.Definitions:
    """Walk `defs_root`, load all assets/checks/jobs/sensors/schedules."""
    modules = _discover_modules(defs_root)
    if not modules:
        return dg.Definitions()

    assets: list[Any] = []
    asset_checks: list[Any] = []
    jobs: list[Any] = []
    sensors: list[Any] = []
    schedules: list[Any] = []

    for mod in modules:
        try:
            result = dg.load_assets_from_modules(modules=[mod])
            mod_assets = list(result.values()) if isinstance(result, dict) else list(result)
            assets.extend(mod_assets)
        except Exception as e:
            print(f"  [skip assets] {mod.__name__}: {str(e)[:120]}")

    seen_check_keys: set[dg.AssetCheckKey] = set()
    for mod in modules:
        try:
            result = dg.load_asset_checks_from_modules(modules=[mod])
            mod_checks = list(result.values()) if isinstance(result, dict) else list(result)
            for chk in mod_checks:
                if isinstance(chk, dg.AssetChecksDefinition):
                    if not (set(chk.check_keys) & seen_check_keys):
                        asset_checks.append(chk)
                        seen_check_keys.update(chk.check_keys)
                else:
                    asset_checks.append(chk)
        except Exception as e:
            print(f"  [skip checks] {mod.__name__}: {str(e)[:120]}")

    for mod in modules:
        try:
            d = getattr(mod, "defs", None)
            if isinstance(d, dg.Definitions):
                jobs.extend(d.get_job_defs())
                sensors.extend(d.sensors or [])
                schedules.extend(d.schedules or [])
        except Exception:
            pass

    return dg.Definitions(
        assets=assets,
        asset_checks=asset_checks,
        jobs=jobs,
        sensors=sensors,
        schedules=schedules,
    )


def list_all_assets(defs_root: Path | None = None) -> list[str]:
    """Return sorted `AssetKey.to_user_string()` list across `orchestration.definitions.defs`."""
    try:
        from orchestration.definitions import defs

        keys: set[str] = set()
        for a in defs.assets or []:
            if isinstance(a, dg.AssetsDefinition):
                keys.update(k.to_user_string() for k in a.keys)
            elif isinstance(a, dg.AssetSpec):
                keys.add(a.key.to_user_string())
        return sorted(keys)
    except Exception:
        root = defs_root or (Path(__file__).resolve().parent / "defs")
        loaded = load_defs_via_walker(root)
        keys = set()
        for a in loaded.assets or []:
            if isinstance(a, dg.AssetsDefinition):
                keys.update(k.to_user_string() for k in a.keys)
            elif isinstance(a, dg.AssetSpec):
                keys.add(a.key.to_user_string())
        return sorted(keys)


__all__ = ["REPO_ROOT", "list_all_assets", "load_defs_via_walker"]
