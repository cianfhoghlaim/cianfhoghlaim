#!/usr/bin/env python3
"""scripts/lakehouse/verify_bridge.py — verifies the unified Lakehouse data-plane bridge end-to-end.

Checks:
1. Connect to lakehouse-postgres (localhost:5433 / ducklake_cianfhoghlaim) via DuckDB postgres extension
2. Verify hydrated schemas/tables in `ducklake_cianfhoghlaim` (and optional `--check-media` views)
3. Verify Lakehouse HTTP endpoints: Garage (:3904), Lakekeeper (:8181), Lance Namespace (:8182),
   LanceDB Viewer (:8088), Cognee (:8100), and Graphiti (:8101)
4. Verify local LanceDB directory (`data/lancedb`) is readable

Falls back to stub mode when the lakehouse is offline (development).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path
from typing import Any


def _print_status(check: str, ok: bool | None, detail: str = "") -> None:
    if ok is None:
        mark = "[SKIP]"
    else:
        mark = "[OK]" if ok else "[FAIL]"
    print(f"  {mark:6s} {check}{(': ' + detail) if detail else ''}")


def _http_ok(url: str, timeout: float = 3.0) -> tuple[bool, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return (200 <= resp.status < 400, f"HTTP {resp.status}")
    except Exception as exc:
        return (False, str(exc)[:80])


def _query_ducklake_postgres(
    host: str, port: int, dbname: str, user: str, password: str
) -> list[tuple[str, str]]:
    """Query non-system tables in lakehouse-postgres via DuckDB's built-in postgres extension."""
    import duckdb

    con = duckdb.connect()
    try:
        try:
            con.execute("LOAD postgres")
        except Exception:
            con.execute("INSTALL postgres; LOAD postgres")
        dsn = f"host={host} port={port} dbname={dbname} user={user} password={password}"
        con.execute(f"ATTACH '{dsn}' AS pg (TYPE POSTGRES, READ_ONLY)")
        rows = con.execute(
            "SELECT table_schema, table_name "
            "FROM information_schema.tables "
            "WHERE table_catalog = 'pg' "
            "  AND table_schema NOT IN ('pg_catalog', 'information_schema') "
            "ORDER BY 1, 2"
        ).fetchall()
        return [(str(s), str(t)) for s, t in rows]
    finally:
        con.close()


def verify(check_media: bool = False) -> dict[str, Any]:
    """Run the verification checks."""
    results: dict[str, Any] = {"checks": [], "ok": True, "stub": False}

    pg_host = os.environ.get("POSTGRES_HOST", "localhost")
    pg_port = int(os.environ.get("POSTGRES_PORT", "5433"))
    pg_user = os.environ.get("POSTGRES_USER", "lakekeeper")
    pg_password = os.environ.get("POSTGRES_PASSWORD", "devpassword")
    pg_db = os.environ.get("DUCKLAKE_POSTGRES_DB", "ducklake_cianfhoghlaim")

    # Check 1: lakehouse-postgres is reachable & ducklake_cianfhoghlaim queryable
    print(f"\n  CHECK 1: lakehouse-postgres ({pg_host}:{pg_port}/{pg_db})")
    tables: list[tuple[str, str]] = []
    try:
        tables = _query_ducklake_postgres(pg_host, pg_port, pg_db, pg_user, pg_password)
        schemas = sorted({s for s, _ in tables})
        _print_status(
            f"DuckDB->Postgres bridge ({pg_db})",
            True,
            f"{len(tables)} tables across schemas {schemas or ['(empty)']}",
        )
        results["checks"].append(
            {"name": "postgres_bridge", "ok": True, "tables": len(tables), "schemas": schemas}
        )
    except Exception as exc:
        _print_status(f"DuckDB->Postgres bridge ({pg_db})", False, str(exc)[:100])
        results["ok"] = False
        results["stub"] = True
        results["stub_note"] = "lakehouse-postgres not reachable; bridge verifier in stub mode"

    # Check 2: Optional media.image_gen_chunks_* tables (Tuatha Pillar 3)
    if check_media and not results["stub"]:
        print("\n  CHECK 2: media.image_gen_chunks_* tables")
        table_set = set(tables)
        for lang in ["ga", "cy", "gd", "gv", "kw", "br"]:
            exists = ("media", f"image_gen_chunks_{lang}") in table_set
            _print_status(f"media.image_gen_chunks_{lang}", exists)
            results["checks"].append({"name": f"table_{lang}", "ok": exists})
            if not exists:
                results["ok"] = False

    # Check 3: Lakehouse HTTP service plane
    print("\n  CHECK 3: Lakehouse HTTP service plane")
    try:
        from observability.env_config import COGNEE_URL, GRAPHITI_URL

        cognee_health = COGNEE_URL.rstrip("/") + "/health"
        graphiti_health = GRAPHITI_URL.rstrip("/") + "/healthcheck"
    except Exception:
        cognee_health = f"http://localhost:{os.environ.get('COGNEE_PORT', '8100')}/health"
        graphiti_health = f"http://localhost:{os.environ.get('GRAPHITI_PORT', '8101')}/healthcheck"

    endpoints = [
        ("garage_admin", os.environ.get("GARAGE_ADMIN_URL", "http://localhost:3904") + "/health"),
        ("lakekeeper", f"http://localhost:{os.environ.get('LAKEKEEPER_PORT', '8181')}/health"),
        ("lance_namespace", f"http://localhost:{os.environ.get('LANCE_NAMESPACE_PORT', '8182')}/health"),
        ("lancedb_viewer", f"http://localhost:{os.environ.get('LANCEDB_VIEWER_PORT', '8088')}/"),
        ("cognee", cognee_health),
        ("graphiti", graphiti_health),
    ]
    for name, url in endpoints:
        ok, detail = _http_ok(url)
        _print_status(f"{name} ({url})", ok, detail)
        results["checks"].append({"name": name, "ok": ok, "detail": detail})
        if not ok:
            results["ok"] = False

    # Check 4: Local LanceDB store
    print("\n  CHECK 4: Local LanceDB store (data/lancedb)")
    lancedb_dir = Path("data/lancedb")
    if lancedb_dir.exists():
        try:
            import lancedb

            db = lancedb.connect(str(lancedb_dir))
            listing = db.list_tables()
            table_names = list(getattr(listing, "tables", listing))
            _print_status("data/lancedb", True, f"{len(table_names)} table(s): {table_names}")
            results["checks"].append({"name": "local_lancedb", "ok": True, "tables": table_names})
        except Exception as exc:
            _print_status("data/lancedb", False, str(exc)[:100])
            results["ok"] = False
    else:
        _print_status("data/lancedb", None, "directory not present")

    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--json", action="store_true", help="Output the verification result as JSON")
    parser.add_argument("--stub", action="store_true", help="Force stub mode (skip live checks)")
    parser.add_argument(
        "--check-media",
        action="store_true",
        help="Also require media.image_gen_chunks_{ga,cy,gd,gv,kw,br} tables",
    )
    args = parser.parse_args()

    print("=" * 70)
    print("  LAKEHOUSE BRIDGE VERIFIER")
    print("=" * 70)

    if args.stub:
        results: dict[str, Any] = {
            "checks": [],
            "ok": True,
            "stub": True,
            "stub_note": "forced stub mode via --stub",
        }
    else:
        results = verify(check_media=args.check_media)

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(f"\n  Result: {'PASS' if results['ok'] else 'FAIL'} (stub={results['stub']})")
    return 0 if results["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
