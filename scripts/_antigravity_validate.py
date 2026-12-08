#!/usr/bin/env python3
"""Validate Antigravity workspace configuration (GEMINI.md, AGENTS.md, rules, and MCP template).

Replaces retired scripts/_opencode_validate.py.
Verifies:
1. opencode.json, .opencode/, and CLAUDE.md are absent.
2. GEMINI.md, AGENTS.md, and sruth/*/GEMINI.md exist and are < 24,000 bytes.
3. .gemini/mcp_config.template.json defines valid Stdio or Streamable HTTP (non-SSE) MCP servers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RULE_BYTE_CAP = 24_000


def main() -> int:
    errors: list[str] = []

    for retired in ("opencode.json", ".opencode", "CLAUDE.md"):
        if (REPO_ROOT / retired).exists():
            errors.append(f"Retired legacy artifact still present: {retired}")

    rule_files = [
        REPO_ROOT / "GEMINI.md",
        REPO_ROOT / "AGENTS.md",
        *sorted((REPO_ROOT / "sruth").glob("*/GEMINI.md")),
    ]
    for rf in rule_files:
        if not rf.is_file():
            errors.append(f"Missing required rule file: {rf.relative_to(REPO_ROOT)}")
            continue
        sz = rf.stat().st_size
        if sz >= RULE_BYTE_CAP:
            errors.append(
                f"{rf.relative_to(REPO_ROOT)} is {sz} bytes (>= {RULE_BYTE_CAP} Antigravity truncation cap)"
            )

    mcp_path = REPO_ROOT / ".gemini" / "mcp_config.template.json"
    if not mcp_path.is_file():
        errors.append("Missing .gemini/mcp_config.template.json")
    else:
        cfg = json.loads(mcp_path.read_text(encoding="utf-8"))
        servers = cfg.get("mcpServers", {})
        if not servers:
            errors.append("No mcpServers defined in .gemini/mcp_config.template.json")
        for name, body in servers.items():
            url = body.get("url") or body.get("serverUrl") or ""
            if url.endswith("/sse"):
                errors.append(f"MCP '{name}' uses unsupported legacy SSE URL ({url}); use Streamable HTTP (/mcp)")
            env_str = json.dumps(body.get("env", {}))
            if "DEEPSEEK_API_KEY" in env_str or "OPENCODE" in env_str:
                errors.append(f"MCP '{name}' contains retired provider variable in env")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(
        f"Antigravity config: VALID ({len(rule_files)} rule files < 24 KB, "
        f"{len(servers)} MCP servers verified)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
