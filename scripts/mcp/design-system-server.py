#!/usr/bin/env python3
"""Stdio MCP server #9: Design System, Formal SE Schematics & UoG Academic Foundations.

Preserves the pruned 9-server MCP budget while exposing:
  1. `list_design_system_components`    — @cianfhoghlaim/ui-kit & @cianfhoghlaim/a2ui
  2. `list_se_schematics_and_org_models`— All 8 canonical CT537/CT511/CT861 schematics & SDLC/org models
  3. `search_academic_foundations`      — Query UoG HDip CS + Honours Maths handwritten/assignment catalog
                                          (and optional local DuckDB academic_context.duckdb)
  4. `map_repo_path_to_academic_modules`— Return governing UoG modules & theorems for any repo path
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

UI_KIT_DIR = REPO_ROOT / "web" / "packages" / "ui-kit"
A2UI_DIR = REPO_ROOT / "web" / "packages" / "a2ui" / "src"
ACADEMIC_DUCKDB = REPO_ROOT / "stedding" / "lakehouse" / "academic_context.duckdb"


def _list_components() -> dict[str, list[str]]:
    ui_kit = (
        sorted(
            p.stem
            for p in UI_KIT_DIR.rglob("*.tsx")
            if "node_modules" not in p.parts and not p.name.endswith(".test.tsx")
        )
        if UI_KIT_DIR.is_dir()
        else []
    )
    a2ui = (
        sorted(p.stem for p in A2UI_DIR.rglob("*.tsx") if not p.name.endswith(".test.tsx"))
        if A2UI_DIR.is_dir()
        else []
    )
    return {"ui_kit": ui_kit, "a2ui": a2ui}


def _list_se_schematics() -> dict[str, Any]:
    from schemas_src.academic_foundations import CANONICAL_SE_SCHEMATICS

    return {
        "handbook": "docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md",
        "generator": "scripts/docs/generate_se_schematics_svgs.py",
        "count": len(CANONICAL_SE_SCHEMATICS),
        "schematics": [s.model_dump() for s in CANONICAL_SE_SCHEMATICS],
    }


def _search_academic_foundations(query: str, limit: int = 8) -> dict[str, Any]:
    from schemas_src.academic_foundations import search_academic_catalog

    result = search_academic_catalog(query, limit=limit)
    if ACADEMIC_DUCKDB.is_file() and query.strip():
        try:
            import duckdb

            with duckdb.connect(str(ACADEMIC_DUCKDB), read_only=True) as con:
                pattern = f"%{query.strip().lower()}%"
                rows = con.execute(
                    """
                    SELECT domain_id, source_module, rel_path, filename, year_hint, mirror_url
                    FROM academic_catalog.academic_resources
                    WHERE lower(filename) LIKE ? OR lower(rel_path) LIKE ? OR lower(domain_id) LIKE ?
                    LIMIT ?
                    """,
                    [pattern, pattern, pattern, limit],
                ).fetchall()
                result["duckdb_resource_hits"] = [
                    {
                        "domain_id": r[0],
                        "source_module": r[1],
                        "rel_path": r[2],
                        "filename": r[3],
                        "year_hint": r[4],
                        "mirror_url": r[5],
                    }
                    for r in rows
                ]
        except Exception as exc:  # pragma: no cover - optional DuckDB enrichment
            result["duckdb_note"] = f"offline catalog only ({exc})"
    return result


def _map_repo_path(repo_path: str) -> dict[str, Any]:
    from schemas_src.academic_foundations import map_repo_path_to_modules

    return {
        "repo_path": repo_path,
        "modules": map_repo_path_to_modules(repo_path),
    }


def _handle_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method")
    req_id = msg.get("id")
    if req_id is None:
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2025-03-26",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "cianfhoghlaim-design-system", "version": "2.0.0"},
            },
        }
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": [
                    {
                        "name": "list_design_system_components",
                        "description": "List available @cianfhoghlaim/ui-kit and @cianfhoghlaim/a2ui components.",
                        "inputSchema": {"type": "object", "properties": {}},
                    },
                    {
                        "name": "list_se_schematics_and_org_models",
                        "description": "List all 8 canonical CT537/CT511/CT861 UML, EERD, SDLC/PMBOK/CMMI, DFD & CAOS schematics and SVG paths.",
                        "inputSchema": {"type": "object", "properties": {}},
                    },
                    {
                        "name": "search_academic_foundations",
                        "description": "Search UoG HDip CS & Honours Mathematics handwritten study plans, assignments, schematics, and academic_context.duckdb.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "description": "Keyword(s), module code, or topic (e.g. 'UML state machine', 'CS402', 'EERD', 'Anailis')"},
                                "limit": {"type": "integer", "default": 8},
                            },
                            "required": ["query"],
                        },
                    },
                    {
                        "name": "map_repo_path_to_academic_modules",
                        "description": "Map a monorepo directory or file path to the governing UoG Mathematics & CS modules and theorems.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "repo_path": {"type": "string", "description": "Repo-relative path (e.g. 'sruth/crypteolas/', 'schemas_src/', 'bonneagar/')"},
                            },
                            "required": ["repo_path"],
                        },
                    },
                ]
            },
        }
    if method == "tools/call":
        params = msg.get("params") or {}
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name == "list_design_system_components":
            payload = json.dumps(_list_components(), indent=2)
        elif name == "list_se_schematics_and_org_models":
            payload = json.dumps(_list_se_schematics(), indent=2)
        elif name == "search_academic_foundations":
            payload = json.dumps(
                _search_academic_foundations(
                    str(arguments.get("query", "")),
                    int(arguments.get("limit", 8)),
                ),
                indent=2,
            )
        elif name == "map_repo_path_to_academic_modules":
            payload = json.dumps(_map_repo_path(str(arguments.get("repo_path", ""))), indent=2)
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": payload}]},
        }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {},
    }


def main() -> int:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = _handle_request(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
