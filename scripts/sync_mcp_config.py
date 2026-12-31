#!/usr/bin/env python3
"""Synchronize canonical .gemini/mcp_config.template.json to ~/.gemini/config/mcp_config.json.

Fixes two multi-workspace / macOS GUI pitfalls:
  1. Resolves `${REPO_ROOT}` and `${REPO_ROOT:-.}` to the absolute monorepo path
     so opening `/Users/cianmacandeisigh/dev` (parent bridge) or launching from
     macOS Dock/Spotlight never breaks `codeolas`, `design-system`, or
     `mcp_env_launcher.sh`.
  2. Never writes plaintext secrets into `~/.gemini/config/mcp_config.json`
     (stdio MCPs hydrate secrets at spawn via `scripts/mcp/mcp_env_launcher.sh`).

Pass `--with-optional` (or `--enable <name1,name2>`) to merge entries from
`.gemini/mcp_config.optional.json`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = REPO_ROOT / ".gemini" / "mcp_config.template.json"
OPTIONAL_PATH = REPO_ROOT / ".gemini" / "mcp_config.optional.json"
GLOBAL_MCP_PATH = Path.home() / ".gemini" / "config" / "mcp_config.json"
STALE_MCP_CACHES = (
    Path.home() / ".gemini" / "antigravity" / "mcp" / "chrome_devtools",
    Path.home() / ".gemini" / "antigravity" / "mcp" / "chrome-cdp",
    Path.home() / ".gemini" / "antigravity" / "mcp" / "firecrawl",
)
ENV_FILE = REPO_ROOT / ".env"

_PLACEHOLDER_RE = re.compile(r"\$\{([A-Z][A-Z0-9_]*)(?::-[^}]*)?\}")
_REPO_ROOT_RE = re.compile(r"\$\{REPO_ROOT(?::-([^}]*))?\}")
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


def _expand_repo_root(obj: object) -> object:
    if isinstance(obj, str):
        return _REPO_ROOT_RE.sub(str(REPO_ROOT), obj)
    if isinstance(obj, list):
        return [_expand_repo_root(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _expand_repo_root(v) for k, v in obj.items()}
    return obj


def _missing_env_keys(raw_template: str) -> list[str]:
    referenced = {m for m in _PLACEHOLDER_RE.findall(raw_template) if m not in _IGNORED_VARS}
    dotenv_keys = _read_dotenv_keys(ENV_FILE)
    present = dotenv_keys | {k for k, v in os.environ.items() if v}
    return sorted(referenced - present)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync canonical Antigravity MCP config")
    parser.add_argument(
        "--with-optional",
        action="store_true",
        help="Include all opt-in MCP servers from .gemini/mcp_config.optional.json",
    )
    parser.add_argument(
        "--enable",
        default="",
        help="Comma-separated optional MCP server names to include",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Fail if any unexpanded ${VAR} placeholder remains in rendered MCP config",
    )
    args = parser.parse_args()

    if not TEMPLATE_PATH.is_file():
        print(f"ERROR: Missing template at {TEMPLATE_PATH}", file=sys.stderr)
        return 1

    raw = TEMPLATE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    servers = data.get("mcpServers", {})
    if not isinstance(servers, dict) or not servers:
        print("ERROR: mcpServers block empty or invalid", file=sys.stderr)
        return 1

    if (args.with_optional or args.enable) and OPTIONAL_PATH.is_file():
        opt_data = json.loads(OPTIONAL_PATH.read_text(encoding="utf-8"))
        opt_servers = opt_data.get("mcpServers", {})
        wanted = (
            set(opt_servers.keys())
            if args.with_optional
            else {x.strip() for x in args.enable.split(",") if x.strip()}
        )
        for name in sorted(wanted):
            if name in opt_servers:
                servers[name] = opt_servers[name]
            else:
                print(f"WARN: Unknown optional MCP server '{name}'", file=sys.stderr)

    rendered = _expand_repo_root({"mcpServers": servers})
    rendered_text = json.dumps(rendered, indent=2) + "\n"
    unexpanded = _PLACEHOLDER_RE.findall(rendered_text)
    if args.verify and unexpanded:
        print(
            f"ERROR: Unexpanded placeholders in rendered MCP config: {sorted(set(unexpanded))}",
            file=sys.stderr,
        )
        return 1
    if args.verify:
        print(f"OK: {len(servers)} MCP server definitions verified (0 unexpanded placeholders)")
        return 0
    GLOBAL_MCP_PATH.parent.mkdir(parents=True, exist_ok=True)
    GLOBAL_MCP_PATH.write_text(rendered_text, encoding="utf-8")
    os.chmod(GLOBAL_MCP_PATH, 0o600)
    print(f"Synced {len(servers)} Antigravity MCP servers -> {GLOBAL_MCP_PATH} (mode 0600)")

    for stale in STALE_MCP_CACHES:
        if stale.is_dir() and stale.name not in servers:
            shutil.rmtree(stale, ignore_errors=True)
            print(f"Pruned duplicate/retired MCP schema cache: {stale.name}")

    missing = _missing_env_keys(json.dumps(rendered))
    if missing:
        print(
            "INFO: Optional header env var names not currently set in shell/.env: "
            + ", ".join(missing)
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
