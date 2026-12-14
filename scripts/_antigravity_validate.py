#!/usr/bin/env python3
"""Validate Antigravity workspace configuration (GEMINI.md, AGENTS.md, rules, subagents, hooks, and MCP template).

Replaces retired scripts/_opencode_validate.py.
Verifies:
1. opencode.json, .opencode/, and CLAUDE.md are absent.
2. GEMINI.md, AGENTS.md, and sruth/*/GEMINI.md exist and are < 24,000 bytes.
3. .gemini/mcp_config.template.json defines valid Stdio or Streamable HTTP (non-SSE) MCP servers.
4. .agents/agents/*.md custom subagents have valid frontmatter and verified tool names.
5. .agents/hooks.json uses valid lifecycle events and references existing hook scripts.
"""

from __future__ import annotations

import json
import re
import shlex
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RULE_BYTE_CAP = 24_000

VALID_AGENT_TOOLS = {
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "send_message",
    "search_web",
    "invoke_subagent",
    "define_subagent",
    "manage_subagents",
    "manage_task",
    "list_resources",
    "read_resource",
    "ask_question",
    "update_focus",
    "update_steps",
    "run_workflow",
    "schedule",
    "search_marketplace",
    "list_plugin_accounts",
    "call_mcp_tool",
}

VALID_HOOK_EVENTS = {
    "SessionStart",
    "PreToolUse",
    "PostToolUse",
    "PreInvocation",
    "PostInvocation",
    "Stop",
}


def _parse_simple_frontmatter(text: str) -> dict[str, object] | None:
    """Parse minimal YAML frontmatter (scalars + simple '- item' lists) without PyYAML."""
    if not text.startswith("---\n"):
        return None
    end_idx = text.find("\n---", 4)
    if end_idx == -1:
        return None
    block = text[4:end_idx]
    data: dict[str, object] = {}
    current_list_key: str | None = None
    for raw_line in block.splitlines():
        line = raw_line.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        list_match = re.match(r"^\s+-\s+(.+)$", line)
        if list_match and current_list_key is not None:
            existing = data.get(current_list_key)
            if isinstance(existing, list):
                existing.append(list_match.group(1).strip().strip("\"'"))
            continue
        kv_match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if kv_match:
            key, val = kv_match.group(1), kv_match.group(2).strip()
            if val == "":
                data[key] = []
                current_list_key = key
            else:
                data[key] = val.strip("\"'")
                current_list_key = None
    return data


def _validate_custom_agents(errors: list[str]) -> int:
    agents_dir = REPO_ROOT / ".agents" / "agents"
    if not agents_dir.is_dir():
        return 0
    agent_files = sorted(agents_dir.glob("*.md"))
    for af in agent_files:
        rel = af.relative_to(REPO_ROOT)
        fm = _parse_simple_frontmatter(af.read_text(encoding="utf-8"))
        if fm is None:
            errors.append(f"Custom subagent '{rel}' is missing YAML frontmatter (--- ... ---)")
            continue
        for req in ("name", "description"):
            if not fm.get(req):
                errors.append(f"Custom subagent '{rel}' is missing required frontmatter key '{req}'")
        tools = fm.get("tools", [])
        if isinstance(tools, list):
            for tool_name in tools:
                if tool_name not in VALID_AGENT_TOOLS:
                    errors.append(
                        f"Custom subagent '{rel}' lists unverified tool '{tool_name}' "
                        "(misspelled tool names can hang subagents)"
                    )
    return len(agent_files)


def _validate_hooks(errors: list[str]) -> int:
    hooks_path = REPO_ROOT / ".agents" / "hooks.json"
    if not hooks_path.is_file():
        return 0
    try:
        cfg = json.loads(hooks_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f".agents/hooks.json is invalid JSON: {exc}")
        return 0
    if not isinstance(cfg, dict):
        errors.append(".agents/hooks.json must be a JSON object mapping hook names to specs")
        return 0

    hooks_dir = hooks_path.parent
    for hook_name, spec in cfg.items():
        if not isinstance(spec, dict):
            errors.append(f"Hook '{hook_name}' in .agents/hooks.json must be an object")
            continue
        for key, val in spec.items():
            if key == "enabled":
                if not isinstance(val, bool):
                    errors.append(f"Hook '{hook_name}' field 'enabled' must be a boolean")
                continue
            if key not in VALID_HOOK_EVENTS:
                errors.append(f"Hook '{hook_name}' uses unsupported event '{key}'")
                continue
            if not isinstance(val, list):
                errors.append(f"Hook '{hook_name}' event '{key}' must be a list")
                continue
            handlers: list[dict[str, object]] = []
            for entry in val:
                if isinstance(entry, dict) and "hooks" in entry and isinstance(entry["hooks"], list):
                    handlers.extend(h for h in entry["hooks"] if isinstance(h, dict))
                elif isinstance(entry, dict):
                    handlers.append(entry)
            for handler in handlers:
                cmd = handler.get("command")
                if not isinstance(cmd, str) or not cmd.strip():
                    errors.append(f"Hook '{hook_name}' ({key}) handler missing non-empty 'command'")
                    continue
                try:
                    tokens = shlex.split(cmd)
                except ValueError:
                    tokens = cmd.split()
                for tok in tokens:
                    if tok.startswith(("./", "../")):
                        target = (hooks_dir / tok).resolve()
                        if not target.exists():
                            errors.append(
                                f"Hook '{hook_name}' ({key}) references missing script '{tok}' "
                                f"(resolved: {target})"
                            )
    return len(cfg)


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

    servers: dict[str, object] = {}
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

    agent_count = _validate_custom_agents(errors)
    hook_count = _validate_hooks(errors)

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(
        f"Antigravity config: VALID ({len(rule_files)} rule files < 24 KB, "
        f"{len(servers)} MCP servers, {agent_count} custom subagents, {hook_count} hook group(s) verified)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
