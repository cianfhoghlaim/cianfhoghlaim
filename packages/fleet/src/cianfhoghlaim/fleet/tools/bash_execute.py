"""bash_execute — Local sandbox bash execution tool.

Allows Google DeepMind ADK and Paseo agents to run shell commands in a sandboxed
/tmp/agent-sandbox/ working directory. Used for testing local software,
running pre-commit hooks, verifying JSON schemas, etc.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

SANDBOX_DIR = "/tmp/agent-sandbox"


async def bash_execute(
    command: str,
    cwd: str | None = None,
    timeout: int = 30,
) -> dict[str, Any]:
    """Execute a shell command in a sandboxed working directory."""
    if cwd is None:
        cwd = SANDBOX_DIR
    Path(cwd).mkdir(parents=True, exist_ok=True)

    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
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
            "stderr": f"Timeout after {timeout}s",
            "exit_code": 124,
        }


__all__ = ["SANDBOX_DIR", "bash_execute"]
