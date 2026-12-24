"""Read-only Google ADK 2.16+ tools for repo, stack-plan, lakehouse & Prompt-as-IaC research.

All functions are strictly read-only and vault-safe:
- `query_lakehouse_catalog` enforces an explicit allowlist of non-vault DuckDB files
  under `stedding/lakehouse/` and rejects any statement not starting with SELECT/WITH.
- `search_code_semantic` wraps `ccc` with a strict timeout and graceful fallback.
- `get_iac_prompt` queries MLflow 3.18+ Prompt Registry when reachable, with graceful
  fallback to `bonneagar/scripts/register_iac_prompts.py` canonical templates.
"""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import duckdb

from dlt_sources.bonneagar.browser_sessions import load_browser_session_manifest
from dlt_sources.bonneagar.game_captures import load_game_capture_manifest
from dlt_sources.bonneagar.stack_source_plans import build_stack_source_plans

REPO_ROOT = Path(__file__).resolve().parents[3]
_WORKSPACE_STEDDING = REPO_ROOT.parent / "stedding"
STEDDING_ROOT = _WORKSPACE_STEDDING if _WORKSPACE_STEDDING.is_dir() else REPO_ROOT / "stedding"
LAKEHOUSE_DIR = STEDDING_ROOT / "lakehouse"

ALLOWED_LAKEHOUSE_DBS: frozenset[str] = frozenset(
    {
        "infra_catalog.duckdb",
        "local_lake.duckdb",
        "deep_research.duckdb",
        "source_registry_local.duckdb",
        "leabharlann_index.duckdb",
    }
)

_FORBIDDEN_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|COPY|PRAGMA|EXPORT|IMPORT)\b",
    re.IGNORECASE,
)


def query_stack_source_plans(
    stack_name: str = "",
    oci_only: bool = False,
) -> list[dict[str, Any]]:
    """Return `bonneagar` stack source-plan records cross-referenced with `codeolas`."""
    rows = build_stack_source_plans()
    needle = stack_name.strip().lower()
    if needle:
        rows = [r for r in rows if needle in str(r.get("stack_name", "")).lower()]
    if oci_only:
        rows = [r for r in rows if r.get("has_compose_oci")]
    return rows


def query_browser_sessions(limit: int = 20) -> list[dict[str, Any]]:
    """Return metadata-only Chrome CDP session recording rows from the local manifest."""
    rows = load_browser_session_manifest()
    cap = max(0, int(limit))
    return rows[:cap] if cap else []


def query_game_captures(limit: int = 20) -> list[dict[str, Any]]:
    """Return metadata-only Tuatha game capture rows (`shippable=False` enforced)."""
    rows = load_game_capture_manifest()
    cap = max(0, int(limit))
    return rows[:cap] if cap else []


def search_code_semantic(query: str, limit: int = 10) -> dict[str, Any]:
    """Run semantic code search via CocoIndex Code (`ccc`) with safe timeout & graceful fallback."""
    cleaned = query.strip()
    if not cleaned:
        return {"query": "", "available": False, "results": [], "note": "Empty query."}
    ccc_bin = shutil.which("ccc")
    if ccc_bin is None:
        return {
            "query": cleaned,
            "available": False,
            "results": [],
            "note": "`ccc` CLI not found on PATH; use MCP `cocoindex-code` or install ccc.",
        }
    cmd = [ccc_bin, "search", cleaned, "--limit", str(max(1, min(int(limit), 50)))]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        return {"query": cleaned, "available": True, "results": [], "error": str(exc)}
    if proc.returncode != 0:
        return {
            "query": cleaned,
            "available": True,
            "results": [],
            "error": (proc.stderr or proc.stdout).strip()[:400],
        }
    return {
        "query": cleaned,
        "available": True,
        "output": proc.stdout[:6000],
    }


def query_lakehouse_catalog(db_name: str, sql: str, limit: int = 50) -> dict[str, Any]:
    """Execute a strictly read-only SELECT/WITH query against an allowlisted non-vault DuckDB file."""
    target = db_name.strip()
    if not target.endswith(".duckdb"):
        target = f"{target}.duckdb"
    if target not in ALLOWED_LAKEHOUSE_DBS:
        raise PermissionError(
            f"Database {target!r} is not in ALLOWED_LAKEHOUSE_DBS "
            f"({sorted(ALLOWED_LAKEHOUSE_DBS)}). Vault DBs are strictly blocked."
        )

    stmt = sql.strip().rstrip(";")
    upper = stmt.upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        raise ValueError("Only read-only SELECT/WITH SQL statements are permitted.")
    if ";" in stmt or _FORBIDDEN_SQL_RE.search(stmt):
        raise ValueError("Mutating, DDL, or multi-statement SQL is strictly forbidden.")

    db_path = LAKEHOUSE_DIR / target
    if not db_path.is_file():
        return {"db_name": target, "exists": False, "rows": [], "columns": []}

    capped = max(1, min(int(limit), 200))
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        cur = con.execute(f"SELECT * FROM ({stmt}) AS _q LIMIT {capped}")
        columns = [desc[0] for desc in (cur.description or [])]
        raw_rows = cur.fetchall()
        rows = [dict(zip(columns, row, strict=False)) for row in raw_rows]
    finally:
        con.close()

    return {
        "db_name": target,
        "exists": True,
        "columns": columns,
        "row_count": len(rows),
        "rows": rows,
    }


def _load_local_iac_prompts() -> dict[str, str]:
    script_path = REPO_ROOT / "bonneagar" / "scripts" / "register_iac_prompts.py"
    if not script_path.is_file():
        return {}
    spec = importlib.util.spec_from_file_location("_register_iac_prompts", script_path)
    if spec is None or spec.loader is None:
        return {}
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    prompts = getattr(mod, "CANONICAL_PROMPTS", ())
    return {str(p.name): str(p.template) for p in prompts}


def get_iac_prompt(prompt_name: str, alias: str = "production") -> dict[str, Any]:
    """Fetch a Prompt-as-IaC template from MLflow 3.18+ Registry with local constant fallback."""
    name = prompt_name.strip()
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "").strip()
    if tracking_uri:
        try:
            import mlflow
            import mlflow.genai

            mlflow.set_tracking_uri(tracking_uri)
            loaded = mlflow.genai.load_prompt(f"prompts:/{name}@{alias}")
            return {
                "name": name,
                "alias": alias,
                "source": "mlflow_registry",
                "template": str(loaded.template),
            }
        except Exception as exc:
            note = f"MLflow fallback used ({type(exc).__name__})."
    else:
        note = "MLFLOW_TRACKING_URI unset; served canonical template from register_iac_prompts.py."

    local = _load_local_iac_prompts()
    if name in local:
        return {
            "name": name,
            "alias": alias,
            "source": "local_canonical",
            "note": note,
            "template": local[name],
        }
    return {
        "name": name,
        "alias": alias,
        "source": "not_found",
        "available_prompts": sorted(local),
        "template": "",
    }


REPO_RESEARCH_TOOLS = [
    query_stack_source_plans,
    query_browser_sessions,
    query_game_captures,
    search_code_semantic,
    query_lakehouse_catalog,
    get_iac_prompt,
]

__all__ = [
    "ALLOWED_LAKEHOUSE_DBS",
    "REPO_RESEARCH_TOOLS",
    "get_iac_prompt",
    "query_browser_sessions",
    "query_game_captures",
    "query_lakehouse_catalog",
    "query_stack_source_plans",
    "search_code_semantic",
]
