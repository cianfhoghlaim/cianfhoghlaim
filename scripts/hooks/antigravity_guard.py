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
import re
import sys
from pathlib import Path
from typing import Any


RETIRED_NAMES = {"opencode.json", "CLAUDE.md"}

_EXTERNAL_UPLOAD_RE = re.compile(
    r"\b(?:curl|wget|http|xh)\b.*(?:stedding/|/stedding\b)",
    re.IGNORECASE,
)
_LOCALHOST_RE = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0)\b", re.IGNORECASE)
_DESTRUCTIVE_CMD_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\bpulumi\s+destroy\b", re.IGNORECASE),
        "Blocked `pulumi destroy` without explicit operator execution (infra safety guard).",
    ),
    (
        re.compile(r"\brm\s+-[^\n]*r[^\n]*\s+[^\n]*(?:\bleabharlann\b|\bstedding/?\s*$)", re.IGNORECASE),
        "Blocked recursive deletion targeting protected workspace directories (`leabharlann/` or `stedding/`).",
    ),
    (
        re.compile(r"\bdocker\s+system\s+prune\s+.*--volumes\b", re.IGNORECASE),
        "Blocked `docker system prune --volumes` to protect local lakehouse/Pangolin volumes.",
    ),
]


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


def evaluate_command(command: str) -> tuple[str, str | None]:
    """Return ('allow', None) or ('deny', reason) for a run_command string."""
    if not command:
        return "allow", None

    # 1. Zero-egress vault rule: block curling/uploading stedding/ files to non-localhost URLs
    if _EXTERNAL_UPLOAD_RE.search(command) and "http" in command.lower() and not _LOCALHOST_RE.search(command):
        return (
            "deny",
            "Blocked command referencing `stedding/` with a non-local HTTP endpoint. "
            "Files inside `stedding/` must never leave the local machine (Zero-Egress Vault Rule).",
        )

    # 2. Destructive infrastructure or protected-directory deletion commands
    for pattern, reason in _DESTRUCTIVE_CMD_PATTERNS:
        if pattern.search(command):
            return "deny", reason

    return "allow", None


def evaluate_payload(payload: dict[str, Any]) -> dict[str, str]:
    """Evaluate a PreToolUse hook payload and return the protojson response dict."""
    tool_call = payload.get("toolCall") or {}
    tool_name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}

    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or args.get("command") or "")
        decision, reason = evaluate_command(cmd)
        if decision == "deny" and reason:
            return {"decision": "deny", "reason": reason}
        return {"decision": "allow"}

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
