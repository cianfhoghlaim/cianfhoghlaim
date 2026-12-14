"""
Python bridge for `/api/bonneagar/*` endpoints in `web/hono-api`.

Reads:
  - `stedding/lakehouse/infra_catalog.duckdb` (`infra.*` tables materialized by
    `dlt_sources/infrastructure/infra_catalog.py`)
  - `bonneagar/stacks/glance/config/glance.yml` (Glance dashboard config)

Emits JSON to stdout. Falls back cleanly when the DuckDB file or optional
dependencies are not yet present in the local environment.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[5]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))


def _query_duckdb_table(conn: Any, table_name: str, limit: int = 200) -> list[dict[str, Any]]:
    try:
        cursor = conn.execute(f"SELECT * FROM {table_name} LIMIT {int(limit)}")
        cols = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        result: list[dict[str, Any]] = []
        for row in rows:
            item: dict[str, Any] = {}
            for col, val in zip(cols, row, strict=False):
                if isinstance(val, (str, int, float, bool)) or val is None:
                    item[col] = val
                else:
                    item[col] = str(val)
            result.append(item)
        return result
    except Exception:
        return []


def cmd_catalog() -> int:
    db_path = _REPO_ROOT / "stedding" / "lakehouse" / "infra_catalog.duckdb"
    payload: dict[str, Any] = {
        "db_path": str(db_path),
        "db_exists": db_path.exists(),
        "stacks": [],
        "pangolin_sites": [],
        "pangolin_resources": [],
        "reconciliation_drift": [],
        "document_workflows": [],
        "sources": [],
    }

    if db_path.exists():
        try:
            import duckdb

            conn = duckdb.connect(str(db_path), read_only=True)
            try:
                payload["stacks"] = _query_duckdb_table(conn, "infra.infra_stacks", 250)
                payload["pangolin_sites"] = _query_duckdb_table(conn, "infra.infra_pangolin_sites", 100)
                payload["pangolin_resources"] = _query_duckdb_table(conn, "infra.infra_pangolin_resources", 250)
                payload["reconciliation_drift"] = _query_duckdb_table(conn, "infra.infra_reconciliation_drift", 250)
                payload["document_workflows"] = _query_duckdb_table(conn, "infra.infra_document_workflows", 100)
                payload["sources"] = _query_duckdb_table(conn, "infra.infra_sources", 250)
            finally:
                conn.close()
        except Exception as exc:
            payload["warning"] = f"duckdb read error: {exc}"

    if not payload["stacks"]:
        # Graceful fallback: scan bonneagar/stacks directly if DuckDB is empty
        stacks_dir = _REPO_ROOT / "bonneagar" / "stacks"
        if stacks_dir.exists():
            for entry in sorted(stacks_dir.iterdir()):
                if entry.is_dir() and not entry.name.startswith("."):
                    payload["stacks"].append(
                        {
                            "stack_name": entry.name,
                            "has_compose": (entry / "compose.yaml").exists()
                            or (entry / "docker-compose.yml").exists(),
                            "has_pangolin": (entry / "pangolin.yaml").exists(),
                            "has_sidecar": (entry / "sidecar.yaml").exists(),
                            "source": "filesystem_fallback",
                        }
                    )

    payload["summary"] = {
        "stacks_count": len(payload["stacks"]),
        "sites_count": len(payload["pangolin_sites"]),
        "resources_count": len(payload["pangolin_resources"]),
        "drift_count": sum(
            1
            for row in payload["reconciliation_drift"]
            if str(row.get("drift_status", row.get("status", ""))).lower()
            not in ("", "ok", "synced", "in_sync", "clean")
        ),
        "workflows_count": len(payload["document_workflows"]),
    }

    print(json.dumps(payload))
    return 0


def cmd_glance() -> int:
    glance_path = _REPO_ROOT / "bonneagar" / "stacks" / "glance" / "config" / "glance.yml"
    result: dict[str, Any] = {
        "config_path": str(glance_path),
        "exists": glance_path.exists(),
        "pages": [],
        "monitored_sites": [],
    }
    if glance_path.exists():
        text = glance_path.read_text(encoding="utf-8", errors="replace")
        try:
            import yaml

            parsed = yaml.safe_load(text) or {}
            pages = parsed.get("pages", []) if isinstance(parsed, dict) else []
            for page in pages:
                if not isinstance(page, dict):
                    continue
                page_name = str(page.get("name", "Home"))
                widgets: list[str] = []
                for col in page.get("columns", []) or []:
                    if not isinstance(col, dict):
                        continue
                    for w in col.get("widgets", []) or []:
                        if not isinstance(w, dict):
                            continue
                        wtype = str(w.get("type", "unknown"))
                        widgets.append(wtype)
                        if wtype == "monitor":
                            for site in w.get("sites", []) or []:
                                if isinstance(site, dict):
                                    result["monitored_sites"].append(
                                        {
                                            "title": site.get("title", ""),
                                            "url": site.get("url", ""),
                                            "check_url": site.get("check-url", site.get("url", "")),
                                        }
                                    )
                result["pages"].append({"name": page_name, "widgets": widgets})
        except Exception as exc:
            result["warning"] = f"yaml parse error: {exc}"
    print(json.dumps(result))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Bonneagar infra catalog bridge")
    parser.add_argument("command", choices=["catalog", "glance"])
    args = parser.parse_args()
    if args.command == "catalog":
        return cmd_catalog()
    return cmd_glance()


if __name__ == "__main__":
    raise SystemExit(main())
