#!/usr/bin/env python3
"""Synchronize canonical .gemini/mcp_config.template.json to ~/.gemini/config/mcp_config.json."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = REPO_ROOT / ".gemini" / "mcp_config.template.json"
GLOBAL_MCP_PATH = Path.home() / ".gemini" / "config" / "mcp_config.json"


def main() -> int:
    if not TEMPLATE_PATH.is_file():
        print(f"ERROR: Missing template at {TEMPLATE_PATH}", file=sys.stderr)
        return 1

    data = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    servers = data.get("mcpServers", {})
    if not isinstance(servers, dict) or not servers:
        print("ERROR: mcpServers block empty or invalid", file=sys.stderr)
        return 1

    GLOBAL_MCP_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEMPLATE_PATH, GLOBAL_MCP_PATH)
    print(f"Synced {len(servers)} Antigravity MCP servers -> {GLOBAL_MCP_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
