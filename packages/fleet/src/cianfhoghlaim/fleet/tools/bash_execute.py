"""bash_execute — Local sandbox bash execution tool.

Allows Google DeepMind ADK and Paseo agents to run shell commands in a confined
/tmp/agent-sandbox/ working directory with a scrubbed environment (zero leaked
API keys or tokens from parent process env).
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

SANDBOX_DIR = "/tmp/agent-sandbox"
_MAX_TIMEOUT_SECONDS = 120
_ALLOWED_ENV_KEYS = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "TERM", "USER")


def _scrubbed_env() -> dict[str, str]:
    env = {k: os.environ[k] for k in _ALLOWED_ENV_KEYS if k in os.environ}
    env.setdefault("PATH", "/usr/local/bin:/usr/bin:/bin")
    env["NO_COLOR"] = "1"
    return env


def _resolve_sandbox_cwd(cwd: str | None) -> Path:
    sandbox_root = Path(SANDBOX_DIR).resolve()
    sandbox_root.mkdir(parents=True, exist_ok=True)
    if cwd is None:
        return sandbox_root
    target = Path(cwd).expanduser().resolve()
    if not target.is_relative_to(sandbox_root):
        raise PermissionError(f"bash_execute cwd must remain inside {sandbox_root}, got {target}")
    target.mkdir(parents=True, exist_ok=True)
    return target


async def bash_execute(
    command: str,
    cwd: str | None = None,
    timeout: int = 30,
) -> dict[str, Any]:
    """Execute a shell command in a confined sandbox working directory with scrubbed env."""
    try:
        resolved_cwd = _resolve_sandbox_cwd(cwd)
    except PermissionError as exc:
        return {"stdout": "", "stderr": str(exc), "exit_code": 126}

    bounded_timeout = max(1, min(int(timeout), _MAX_TIMEOUT_SECONDS))
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=str(resolved_cwd),
            env=_scrubbed_env(),
            capture_output=True,
            text=True,
            timeout=bounded_timeout,
        )
        return {
            "stdout": result.stdout[-2000:],
            "stderr": result.stderr[-500:],
            "exit_code": result.returncode,
        }
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode()[-2000:] if isinstance(e.stdout, bytes) else (e.stdout or "")[-2000:]
        return {
            "stdout": out,
            "stderr": f"Timeout after {bounded_timeout}s",
            "exit_code": 124,
        }


__all__ = ["SANDBOX_DIR", "bash_execute"]
