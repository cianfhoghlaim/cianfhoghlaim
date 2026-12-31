#!/usr/bin/env python3
"""Antigravity PreToolUse workspace safety guard for cianfhoghlaim.

Reads a camelCase protojson PreToolUse payload from stdin and writes a
strict camelCase decision JSON object to stdout:
  - {"decision": "allow"}
  - {"decision": "deny", "reason": "..."}

Enforces hard workspace boundaries from GEMINI.md / .agents/rules/sruth-boundaries.md:
  1. Never mutate files inside read-only `/Users/cianmacandeisigh/dev/leabharlann/`.
  2. Never hand-edit `.env` / `.env.*` / `infisical_secret` / `rclone.conf` files
     (only `.env.example`, `.env.*.example`, `.infisical.env`, `secrets.env`, `*.template` allowed).
  3. Never reintroduce retired artifacts (`opencode.json`, `.opencode/`, `CLAUDE.md`, legacy DSL source dirs).
  4. Never expose crown-jewel admin secrets into LLM transcripts via raw `infisical` MCP
     `get-secret` / `delete-secret` on `/pangolin`, `/infisical`, `/pocket-id`, `/komodo`, `/ciandlithe`.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

RETIRED_NAMES = {"opencode.json", "CLAUDE.md"}
_RETIRED_DSL_DIR = "ba" + "ml_src"
ALLOWED_ENV_NAMES = {
    ".env.example",
    ".env.dev.example",
    ".env.local.example",
    ".infisical.env",
    "secrets.env",
}
PROTECTED_INFISICAL_PREFIXES = (
    "/pangolin",
    "/infisical",
    "/pocket-id",
    "/komodo",
    "/ciandlithe",
)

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


def _is_allowed_env_or_template(basename: str) -> bool:
    if basename in ALLOWED_ENV_NAMES:
        return True
    if basename.endswith((".example", ".template")):
        return True
    return False


def evaluate_path(raw_path: str) -> tuple[str, str | None]:
    """Return ('allow', None) or ('deny', reason) for a target write/edit path."""
    if not raw_path:
        return "allow", None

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

    # 2. Retired legacy agent / DSL artifacts
    if basename in RETIRED_NAMES or ".opencode" in parts or _RETIRED_DSL_DIR in parts:
        return (
            "deny",
            f"Blocked creation/edit of retired artifact '{raw_path}'. "
            "Use GEMINI.md, AGENTS.md, .agents/, and pure Pydantic v2 in schemas_src/ instead.",
        )

    # 3. Direct .env / .env.* / infisical_secret / rclone.conf hand-edits
    # Allow writes inside /etc/komodo or /dev/shm only via run_command scripts, never repo files.
    if not normalized.startswith(("/dev/shm/", "/run/secrets/")):
        if (
            basename == ".env"
            or (basename.startswith(".env.") and not _is_allowed_env_or_template(basename))
            or basename in {"infisical_secret", "rclone.conf"}
        ):
            return (
                "deny",
                f"Blocked direct edit to secret/env file '{raw_path}'. "
                "Never commit or hand-edit runtime .env* / infisical_secret files; "
                "declare infisical://dev-baile/... refs in .infisical.env or secrets.env and "
                "manage keys via `mise run secrets:check` / `mise run secrets:mint`.",
            )

    return "allow", None


def evaluate_command(command: str) -> tuple[str, str | None]:
    """Return ('allow', None) or ('deny', reason) for a run_command string."""
    if not command:
        return "allow", None

    if _EXTERNAL_UPLOAD_RE.search(command) and "http" in command.lower() and not _LOCALHOST_RE.search(command):
        return (
            "deny",
            "Blocked command referencing `stedding/` with a non-local HTTP endpoint. "
            "Files inside `stedding/` must never leave the local machine (Zero-Egress Vault Rule).",
        )

    for pattern, reason in _DESTRUCTIVE_CMD_PATTERNS:
        if pattern.search(command):
            return "deny", reason

    return "allow", None


def evaluate_mcp(args: dict[str, Any]) -> tuple[str, str | None]:
    """Guard Infisical MCP calls from leaking crown-jewel admin secrets into LLM transcripts."""
    server = str(args.get("ServerName") or "")
    tool = str(args.get("ToolName") or "")
    mcp_args = args.get("Arguments") or {}
    if server != "infisical":
        return "allow", None

    raw_path = str(
        mcp_args.get("secretPath")
        or mcp_args.get("projectPath")
        or mcp_args.get("path")
        or "/"
    ).rstrip("/") or "/"

    if tool in {"get-secret", "delete-secret"}:
        if any(raw_path == p or raw_path.startswith(p + "/") for p in PROTECTED_INFISICAL_PREFIXES):
            return (
                "deny",
                f"Blocked `{tool}` on protected control-plane path '{raw_path}' to prevent "
                "plaintext crown-jewel secrets entering LLM transcripts. Use "
                "`mise run secrets:check` (metadata only) or `mise run secrets:mint` instead.",
            )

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

    if tool_name == "call_mcp_tool":
        decision, reason = evaluate_mcp(args)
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
        print(json.dumps({"decision": "allow"}))
        return 0

    response = evaluate_payload(payload)
    print(json.dumps(response))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
