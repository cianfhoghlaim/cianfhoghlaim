#!/usr/bin/env python3
"""Synchronize canonical .gemini/mcp_config.template.json to ~/.gemini/config/mcp_config.json.

Copies `${ENV_VAR}` placeholders verbatim for runtime expansion and prints a
non-fatal summary of any referenced env-var **names** not yet present in the
current shell or repo `.env` (never prints secret values).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = REPO_ROOT / ".gemini" / "mcp_config.template.json"
GLOBAL_MCP_PATH = Path.home() / ".gemini" / "config" / "mcp_config.json"
ENV_FILE = REPO_ROOT / ".env"

_PLACEHOLDER_RE = re.compile(r"\$\{([A-Z][A-Z0-9_]*)(?::-[^}]*)?\}")
_IGNORED_VARS = {"REPO_ROOT"}


def _read_dotenv_keys(path: Path) -> set[str]:
    keys: set[str] = set()
    if not path.is_file():
        return keys
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if key and val.strip():
            keys.add(key)
    return keys


def _missing_env_keys(raw_template: str) -> list[str]:
    referenced = {m for m in _PLACEHOLDER_RE.findall(raw_template) if m not in _IGNORED_VARS}
    dotenv_keys = _read_dotenv_keys(ENV_FILE)
    present = dotenv_keys | {k for k, v in os.environ.items() if v}
    return sorted(referenced - present)


def main() -> int:
    if not TEMPLATE_PATH.is_file():
        print(f"ERROR: Missing template at {TEMPLATE_PATH}", file=sys.stderr)
        return 1

    raw = TEMPLATE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    servers = data.get("mcpServers", {})
    if not isinstance(servers, dict) or not servers:
        print("ERROR: mcpServers block empty or invalid", file=sys.stderr)
        return 1

    GLOBAL_MCP_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEMPLATE_PATH, GLOBAL_MCP_PATH)
    print(f"Synced {len(servers)} Antigravity MCP servers -> {GLOBAL_MCP_PATH}")

    missing = _missing_env_keys(raw)
    if missing:
        print(
            "INFO: Optional MCP env var names not currently set in shell/.env: "
            + ", ".join(missing)
        )
        print("      Hydrate locally via: mise run devops:infisical:bootstrap-local")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
