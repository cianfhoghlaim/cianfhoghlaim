#!/usr/bin/env python3
"""Lightweight Stdio MCP server exposing @cianfhoghlaim/ui-kit and @cianfhoghlaim/a2ui catalogs."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UI_KIT_DIR = REPO_ROOT / "web" / "packages" / "ui-kit"
A2UI_DIR = REPO_ROOT / "web" / "packages" / "a2ui" / "src"


def _list_components() -> dict[str, list[str]]:
    ui_kit = sorted(
        p.stem
        for p in UI_KIT_DIR.rglob("*.tsx")
        if "node_modules" not in p.parts and not p.name.endswith(".test.tsx")
    ) if UI_KIT_DIR.is_dir() else []
    a2ui = sorted(
        p.stem
        for p in A2UI_DIR.rglob("*.tsx")
        if not p.name.endswith(".test.tsx")
    ) if A2UI_DIR.is_dir() else []
    return {"ui_kit": ui_kit, "a2ui": a2ui}


def _handle_request(msg: dict) -> dict | None:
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
                "serverInfo": {"name": "cianfhoghlaim-design-system", "version": "1.0.0"},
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
                    }
                ]
            },
        }
    if method == "tools/call":
        name = msg.get("params", {}).get("name")
        if name == "list_design_system_components":
            payload = json.dumps(_list_components(), indent=2)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": payload}]},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Unknown tool: {name}"},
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
