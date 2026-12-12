#!/usr/bin/env python3
"""Antigravity PreToolUse workspace safety guard for cianfhoghlaim.

Reads a camelCase protojson PreToolUse payload from stdin and writes a
strict camelCase decision JSON object to stdout:
  - {"decision": "allow"}
  - {"decision": "deny", "reason": "..."}

Enforces hard workspace boundaries from GEMINI.md / .agents/rules/sruth-boundaries.md:
  1. Never mutate files inside read-only `/Users/cianmacandeisigh/dev/leabharlann/`.
  2. Never hand-edit `.env` files (use `.infisical.env` + `mise` / `locket`).
  3. Never reintroduce retired artifacts (`opencode.json`, `.opencode/`, `CLAUDE.md`).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


RETIRED_NAMES = {"opencode.json", "CLAUDE.md"}


def evaluate_path(raw_path: str) -> tuple[str, str | None]:
    """Return ('allow', None) or ('deny', reason) for a target write/edit path."""
    if not raw_path:
        return "allow", None

    # Normalize without requiring the path to exist on disk yet.
    normalized = raw_path.replace("\\", "/")
    parts = [p for p in Path(normalized).parts if p not in ("", "/")]
    basename = Path(normalized).name

    # 1. Read-only research corpus boundary
    if "leabharlann" in parts:
        return (
            "deny",
            f"Blocked write/edit to read-only corpus path '{raw_path}'. "
            "Never mutate or delete files inside leabharlann/ (GEMINI.md boundary).",
        )

    # 2. Retired legacy agent configs
    if basename in RETIRED_NAMES or ".opencode" in parts:
        return (
            "deny",
            f"Blocked creation/edit of retired artifact '{raw_path}'. "
            "Use GEMINI.md, AGENTS.md, and .agents/ instead (scripts/_antigravity_validate.py).",
        )

    # 3. Direct .env hand-edits (allow .env.example, .env.template, .infisical.env)
    if basename == ".env":
        return (
            "deny",
            f"Blocked direct edit to '{raw_path}'. "
            "Never hand-edit .env; add infisical://dev-baile/... references to .infisical.env "
            "and hydrate via mise / locket / `bun run secrets:init`.",
        )

    return "allow", None


def evaluate_payload(payload: dict[str, Any]) -> dict[str, str]:
    """Evaluate a PreToolUse hook payload and return the protojson response dict."""
    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    raw_path = str(args.get("Path") or args.get("path") or args.get("file_path") or "")

    decision, reason = evaluate_path(raw_path)
    if decision == "deny" and reason:
        return {"decision": "deny", "reason": reason}
    return {"decision": "allow"}


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        # Fail open on malformed stdin so the hook never wedges normal edits
        print(json.dumps({"decision": "allow"}))
        return 0

    response = evaluate_payload(payload)
    print(json.dumps(response))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
