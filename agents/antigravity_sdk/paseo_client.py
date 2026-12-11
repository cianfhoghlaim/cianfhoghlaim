"""Typed Python client for self-hosted Paseo (`https://paseo.sh/`, `:6767`).

Supports both:
- CLI dispatch against `@getpaseo/cli@0.20.1` (`paseo daemon status`, `paseo run`,
  `paseo ls`, Git worktree inspection)
- HTTP REST/health probes against the local or Pangolin-routed Paseo daemon
  (`http://127.0.0.1:6767` / `https://paseo.cianfhoghlaim.ie`)

Integrates with :mod:`cianfhoghlaim.model_registry` so spawned ``agy acp``
(Agent Client Protocol) sessions inherit the canonical Gemini 4 / Vertex AI /
Unsloth Studio Gemma 4 model selection.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agents.antigravity_sdk.sdk_bridge import resolve_antigravity_model


class PaseoClientError(RuntimeError):
    """Raised when a Paseo CLI or HTTP operation fails."""


@dataclass(frozen=True)
class PaseoDaemonStatus:
    """Health snapshot of the Paseo daemon on `:6767`."""

    healthy: bool
    base_url: str
    transport: str  # "http" | "cli" | "unreachable"
    version: str | None = None
    acp_command: str = "/usr/local/bin/agy acp"
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PaseoSession:
    """Metadata for a Paseo `agy acp` agent session."""

    session_id: str
    agent: str
    status: str
    worktree: str | None = None
    cwd: str | None = None
    model: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorktreeStatus:
    """Git worktree status entry used for parallel Paseo ACP isolation."""

    path: Path
    branch: str | None
    head_sha: str
    is_bare: bool = False
    is_detached: bool = False


class PaseoClient:
    """Client for Paseo (`:6767`) CLI & HTTP `agy acp` session orchestration."""

    def __init__(
        self,
        base_url: str | None = None,
        *,
        password: str | None = None,
        paseo_binary: str | None = None,
        agy_binary: str | None = None,
        workspace_root: Path | str | None = None,
        timeout_s: float = 15.0,
    ) -> None:
        self.base_url = (
            base_url
            or os.environ.get("PASEO_URL")
            or "http://127.0.0.1:6767"
        ).rstrip("/")
        self.password = password or os.environ.get("PASEO_PASSWORD")
        self.paseo_binary = (
            paseo_binary
            or os.environ.get("PASEO_BINARY")
            or shutil.which("paseo")
            or "paseo"
        )
        local_agy = Path.home() / ".local" / "bin" / "agy"
        self.agy_binary = (
            agy_binary
            or os.environ.get("AGY_BINARY")
            or shutil.which("agy")
            or (str(local_agy) if local_agy.exists() else "/usr/local/bin/agy")
        )
        self.workspace_root = (
            Path(workspace_root).resolve() if workspace_root else Path.cwd().resolve()
        )
        self.timeout_s = timeout_s

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if self.password:
            headers["Authorization"] = f"Bearer {self.password}"
        return headers

    def _http_request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=body, headers=self._headers(), method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                raw = resp.read().decode("utf-8", errors="replace").strip()
                if not raw:
                    return {"ok": True, "status": resp.status}
                try:
                    return json.loads(raw)
                except json.JSONDecodeError:
                    return {"ok": resp.status < 400, "status": resp.status, "text": raw}
        except urllib.error.HTTPError as exc:
            raise PaseoClientError(
                f"Paseo HTTP {exc.code} on {method} {url}: {exc.reason}"
            ) from exc
        except urllib.error.URLError as exc:
            raise PaseoClientError(f"Paseo daemon unreachable at {url}: {exc.reason}") from exc

    def daemon_status(self) -> PaseoDaemonStatus:
        """Probe Paseo daemon health over HTTP (`:6767`) with CLI fallback."""
        for health_path in ("/api/health", "/health", "/"):
            try:
                data = self._http_request("GET", health_path)
                details = data if isinstance(data, dict) else {"response": data}
                return PaseoDaemonStatus(
                    healthy=True,
                    base_url=self.base_url,
                    transport="http",
                    version=details.get("version") if isinstance(details, dict) else None,
                    acp_command=f"{self.agy_binary} acp",
                    details=details,
                )
            except PaseoClientError:
                continue

        if shutil.which(self.paseo_binary):
            proc = subprocess.run(
                [self.paseo_binary, "daemon", "status"],
                cwd=str(self.workspace_root),
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                return PaseoDaemonStatus(
                    healthy=True,
                    base_url=self.base_url,
                    transport="cli",
                    acp_command=f"{self.agy_binary} acp",
                    details={"stdout": proc.stdout.strip()},
                )

        return PaseoDaemonStatus(
            healthy=False,
            base_url=self.base_url,
            transport="unreachable",
            acp_command=f"{self.agy_binary} acp",
        )

    def build_acp_provider_config(self, *, role: str = "default") -> dict[str, Any]:
        """Build the Paseo Agent Client Protocol config block driving `agy acp`."""
        model = resolve_antigravity_model(role=role)
        return {
            "agents": {
                "antigravity": {
                    "command": self.agy_binary,
                    "args": ["acp"],
                    "env": {
                        "ANTIGRAVITY_MODEL": model,
                        "MODEL_PROFILE": os.environ.get("MODEL_PROFILE", "ultra"),
                    },
                }
            },
            "server": {"host": "127.0.0.1", "port": 6767},
            "worktrees": {"enabled": True, "baseDir": ".paseo/worktrees"},
        }

    def run_task(
        self,
        prompt: str,
        *,
        worktree: str | None = None,
        agent: str = "agy",
        role: str = "default",
        cwd: Path | str | None = None,
        detach: bool = True,
    ) -> PaseoSession:
        """Dispatch an `agy acp` agent task via Paseo CLI (or HTTP API fallback)."""
        target_cwd = str(Path(cwd).resolve()) if cwd else str(self.workspace_root)
        model = resolve_antigravity_model(role=role)

        if shutil.which(self.paseo_binary):
            cmd = [self.paseo_binary, "run", "--agent", agent, "--cwd", target_cwd]
            if worktree:
                cmd.extend(["--worktree", worktree])
            if detach:
                cmd.append("--detach")
            cmd.append(prompt)

            env = {**os.environ, "ANTIGRAVITY_MODEL": model}
            if self.password:
                env["PASEO_PASSWORD"] = self.password

            proc = subprocess.run(
                cmd,
                cwd=target_cwd,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                raise PaseoClientError(
                    f"`{' '.join(cmd)}` failed (exit {proc.returncode}): {proc.stderr.strip()}"
                )
            out = proc.stdout.strip()
            try:
                parsed = json.loads(out)
                session_id = str(parsed.get("id") or parsed.get("sessionId") or "cli-session")
            except json.JSONDecodeError:
                parsed = {"stdout": out}
                session_id = out.splitlines()[-1].strip() if out else "cli-session"
            return PaseoSession(
                session_id=session_id,
                agent=agent,
                status="running" if detach else "completed",
                worktree=worktree,
                cwd=target_cwd,
                model=model,
                raw=parsed,
            )

        payload: dict[str, Any] = {
            "prompt": prompt,
            "agent": agent,
            "cwd": target_cwd,
            "model": model,
        }
        if worktree:
            payload["worktree"] = worktree
        data = self._http_request("POST", "/api/sessions", payload=payload)
        raw_dict = data if isinstance(data, dict) else {"response": data}
        return PaseoSession(
            session_id=str(raw_dict.get("id") or raw_dict.get("sessionId") or "http-session"),
            agent=agent,
            status=str(raw_dict.get("status") or "running"),
            worktree=worktree,
            cwd=target_cwd,
            model=model,
            raw=raw_dict,
        )

    def list_sessions(self) -> list[PaseoSession]:
        """List active and recent Paseo agent sessions (`paseo ls` / `GET /api/sessions`)."""
        if shutil.which(self.paseo_binary):
            proc = subprocess.run(
                [self.paseo_binary, "ls", "--json"],
                cwd=str(self.workspace_root),
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                try:
                    items = json.loads(proc.stdout)
                    if isinstance(items, list):
                        return [
                            PaseoSession(
                                session_id=str(item.get("id", "")),
                                agent=str(item.get("agent", "agy")),
                                status=str(item.get("status", "unknown")),
                                worktree=item.get("worktree"),
                                cwd=item.get("cwd"),
                                model=item.get("model"),
                                raw=item,
                            )
                            for item in items
                            if isinstance(item, dict)
                        ]
                except json.JSONDecodeError:
                    pass

        data = self._http_request("GET", "/api/sessions")
        items = data.get("sessions", []) if isinstance(data, dict) else data
        if not isinstance(items, list):
            return []
        return [
            PaseoSession(
                session_id=str(item.get("id", "")),
                agent=str(item.get("agent", "agy")),
                status=str(item.get("status", "unknown")),
                worktree=item.get("worktree"),
                cwd=item.get("cwd"),
                model=item.get("model"),
                raw=item,
            )
            for item in items
            if isinstance(item, dict)
        ]

    def list_worktrees(self, repo_path: Path | str | None = None) -> list[WorktreeStatus]:
        """Inspect Git worktrees in ``repo_path`` used by parallel Paseo ACP workers."""
        target = Path(repo_path).resolve() if repo_path else self.workspace_root
        proc = subprocess.run(
            ["git", "worktree", "list", "--porcelain"],
            cwd=str(target),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise PaseoClientError(
                f"`git worktree list --porcelain` failed in {target}: {proc.stderr.strip()}"
            )

        worktrees: list[WorktreeStatus] = []
        current: dict[str, Any] = {}
        for line in [*proc.stdout.splitlines(), ""]:
            if not line.strip():
                if "worktree" in current:
                    worktrees.append(
                        WorktreeStatus(
                            path=Path(current["worktree"]),
                            branch=current.get("branch"),
                            head_sha=current.get("HEAD", ""),
                            is_bare=bool(current.get("bare", False)),
                            is_detached=bool(current.get("detached", False)),
                        )
                    )
                current = {}
                continue
            parts = line.split(" ", 1)
            key = parts[0]
            val = parts[1] if len(parts) > 1 else True
            if key == "branch" and isinstance(val, str) and val.startswith("refs/heads/"):
                val = val[len("refs/heads/") :]
            current[key] = val
        return worktrees
