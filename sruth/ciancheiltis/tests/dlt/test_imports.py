"""Ciancheiltis DLT sub-tree smoke test — discover every top-level sub-tree of
`sruth/ciancheiltis/dlt_sources/` and verify `importlib.import_module("dlt_sources.<subtree>")`
succeeds with zero failures (`fail_count == 0`).

Persists a durable JSON summary under `stedding/sync-reports/dlt-smoke-run-ciancheiltis-*.json`.
"""

from __future__ import annotations

import importlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]
DLT_SOURCES_DIR = REPO_ROOT / "dlt_sources"
SYNC_REPORTS_DIR = REPO_ROOT / "stedding" / "sync-reports"

_SKIP_NAMES = frozenset({"__pycache__", ".DS_Store"})


def _discover_subtrees() -> list[str]:
    """Return every top-level sub-tree of `dlt_sources/` in alphabetical order."""
    if not DLT_SOURCES_DIR.is_dir():
        raise FileNotFoundError(f"dlt_sources directory missing: {DLT_SOURCES_DIR}")
    return [
        p.name
        for p in sorted(DLT_SOURCES_DIR.iterdir(), key=lambda p: p.name)
        if p.is_dir() and p.name not in _SKIP_NAMES and not p.name.startswith(".")
    ]


def _first_error_line(exc: BaseException) -> str:
    """Return a single, JSON-safe, deterministic first-line error message."""
    if isinstance(exc, ImportError):
        missing = getattr(exc, "name", None)
        msg = str(exc).splitlines()[0] if str(exc) else ""
        if missing:
            return f"ImportError: {missing}: {msg}".rstrip(": ").strip()
        return f"ImportError: {msg}".strip() if msg else "ImportError"
    first = str(exc).splitlines()[0] if str(exc) else ""
    return f"{type(exc).__name__}: {first}".strip()


def _run_smoke() -> dict:
    """Walk every discovered sub-tree under `sruth/ciancheiltis/dlt_sources`."""
    subtrees = _discover_subtrees()
    if not subtrees:
        raise RuntimeError(
            f"No sub-trees discovered under {DLT_SOURCES_DIR} — "
            "the ciancheiltis smoke test has nothing to report."
        )

    results: list[dict] = []
    ok_count = 0
    fail_count = 0
    total_duration_ms = 0

    repo_str = str(REPO_ROOT)
    saved_sys_path = list(sys.path)
    saved_scoped_modules: dict[str, ModuleType] = {
        k: v
        for k, v in list(sys.modules.items())
        if k in ("dlt_sources", "observability")
        or k.startswith(("dlt_sources.", "observability."))
    }

    overall_start = time.monotonic()
    try:
        for k in list(saved_scoped_modules):
            sys.modules.pop(k, None)
        sys.path.insert(0, repo_str)
        importlib.invalidate_caches()

        for name in subtrees:
            module_name = f"dlt_sources.{name}"
            start = time.monotonic()
            try:
                importlib.import_module(module_name)
                duration_ms = int((time.monotonic() - start) * 1000)
                results.append(
                    {
                        "subtree": name,
                        "status": "ok",
                        "error": None,
                        "duration_ms": duration_ms,
                    }
                )
                ok_count += 1
                total_duration_ms += duration_ms
            except BaseException as exc:  # noqa: BLE001
                duration_ms = int((time.monotonic() - start) * 1000)
                results.append(
                    {
                        "subtree": name,
                        "status": "fail",
                        "error": _first_error_line(exc),
                        "duration_ms": duration_ms,
                    }
                )
                fail_count += 1
                total_duration_ms += duration_ms
    finally:
        for k in [
            mod_name
            for mod_name in list(sys.modules)
            if mod_name in ("dlt_sources", "observability")
            or mod_name.startswith(("dlt_sources.", "observability."))
        ]:
            sys.modules.pop(k, None)
        sys.modules.update(saved_scoped_modules)
        sys.path[:] = saved_sys_path
        importlib.invalidate_caches()

    overall_duration_ms = int((time.monotonic() - overall_start) * 1000)

    return {
        "schema_version": 1,
        "change_id": "2026-09-25-ciancheiltis-init-v1",
        "phase": "4.0",
        "sister_repo": "ciancheiltis",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version.split()[0],
        "dlt_sources_dir": str(DLT_SOURCES_DIR.relative_to(REPO_ROOT)),
        "total_subtrees": len(subtrees),
        "ok_count": ok_count,
        "fail_count": fail_count,
        "total_duration_ms": total_duration_ms,
        "overall_duration_ms": overall_duration_ms,
        "results": results,
    }


def test_dlt_subtree_imports(tmp_path: Path) -> None:
    """Smoke-test every `dlt_sources.<subtree>` import and assert `fail_count == 0`."""
    SYNC_REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    summary = _run_smoke()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    report_path = SYNC_REPORTS_DIR / f"dlt-smoke-run-ciancheiltis-{timestamp}.json"
    report_path.write_text(json.dumps(summary, indent=2, sort_keys=False) + "\n")

    assert summary["overall_duration_ms"] < 60_000, (
        f"dlt ciancheiltis smoke walk exceeded the 60s budget "
        f"({summary['overall_duration_ms']}ms)"
    )
    assert report_path.is_file(), f"smoke report missing: {report_path}"
    reloaded = json.loads(report_path.read_text())
    assert reloaded["sister_repo"] == "ciancheiltis"
    assert reloaded["total_subtrees"] == summary["total_subtrees"]
    assert len(reloaded["results"]) == summary["total_subtrees"]
    assert {r["subtree"] for r in reloaded["results"]} == {
        r["subtree"] for r in summary["results"]
    }
    failures = [r for r in summary["results"] if r["status"] != "ok"]
    assert summary["fail_count"] == 0, (
        f"Expected 0 failed ciancheiltis DLT subtrees, got {summary['fail_count']}: {failures}"
    )

    print(
        f"\n[ciancheiltis:dlt:smoke-all] {summary['total_subtrees']} sub-trees "
        f"({summary['ok_count']} ok / {summary['fail_count']} fail) "
        f"in {summary['overall_duration_ms']}ms — "
        f"report: {report_path.relative_to(REPO_ROOT)}"
    )


if __name__ == "__main__":
    raise SystemExit(
        "Run via `uv run pytest tests/dlt/test_imports.py -q` "
        "(or `mise run ciancheiltis:smoke-all`)."
    )
