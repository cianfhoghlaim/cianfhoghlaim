"""Typed Python wrapper around ``google.antigravity`` integrated with ``MODEL_REGISTRY``.

Wraps ``google.antigravity`` (`Agent`, `LocalAgentConfig`, `CapabilitiesConfig`)
with:
- Automatic model resolution through :mod:`cianfhoghlaim.model_registry`
  (Gemini 4 Carbon / Neon / Flash -> Vertex AI Gemini -> local Unsloth Studio
  Gemma 4 `26B-A4B` MoE & `E4B` multimodal).
- Graceful ``ImportError`` guard with actionable installation & ACP fallback
  instructions when running inside slim data-only virtual environments where
  ``google-antigravity`` is not installed.
"""

from __future__ import annotations

import asyncio
import inspect
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    from google.antigravity import (  # type: ignore[import-not-found]
        Agent as _UpstreamAgent,
    )
    from google.antigravity import (
        CapabilitiesConfig as _UpstreamCapabilitiesConfig,
    )
    from google.antigravity import (
        LocalAgentConfig as _UpstreamLocalAgentConfig,
    )

    _HAS_GOOGLE_ANTIGRAVITY = True
except ImportError:
    _UpstreamAgent = None
    _UpstreamCapabilitiesConfig = None
    _UpstreamLocalAgentConfig = None
    _HAS_GOOGLE_ANTIGRAVITY = False

ANTIGRAVITY_INSTALL_INSTRUCTIONS = (
    "The `google-antigravity` Python SDK (`google.antigravity`) is not installed "
    "in the active Python environment.\n"
    "To enable direct SDK execution:\n"
    "  1. Install the Google Antigravity Python SDK:\n"
    "       uv pip install google-antigravity google-genai>=3.0.0 google-adk>=2.16.0\n"
    "  2. Ensure the `agy` CLI is on PATH (`/usr/local/bin/agy --version`).\n"
    "  3. Or dispatch tasks via Paseo ACP (`agents.antigravity_sdk.PaseoClient`), "
    "which drives `agy acp` over port :6767 (`https://paseo.cianfhoghlaim.ie`)."
)

_DEFAULT_FALLBACK_CHAIN: tuple[str, ...] = (
    "gemini-4-neon-aistudio",
    "gemini-4-carbon-aistudio",
    "gemini-4-hydrogen-aistudio",
    "gemini-3.5-flash",
    "gemma-4-26b-a4b",
    "gemma-4-e4b",
)


class AntigravitySDKNotInstalledError(RuntimeError):
    """Raised when `google.antigravity` is required but not installed."""

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or ANTIGRAVITY_INSTALL_INSTRUCTIONS)


def is_antigravity_sdk_available() -> bool:
    """Return True if ``google.antigravity`` is importable in this Python runtime."""
    return _HAS_GOOGLE_ANTIGRAVITY


def resolve_antigravity_model(
    role: str = "default",
    *,
    language: str | None = None,
    explicit_model: str | None = None,
) -> str:
    """Resolve a canonical model ID via ``cianfhoghlaim.model_registry``.

    Falls back cleanly to ``GEMINI_MODEL`` or ``gemini-3.5-flash-aistudio`` /
    ``gemma-4-26b-a4b`` if the model registry package is not on ``sys.path``.
    """
    if explicit_model:
        return explicit_model

    if os.environ.get("ANTIGRAVITY_MODEL"):
        return os.environ["ANTIGRAVITY_MODEL"]
    if role == "default" and os.environ.get("GEMINI_MODEL"):
        return os.environ["GEMINI_MODEL"]

    try:
        from cianfhoghlaim.model_registry import (
            FALLBACK_CHAIN_TEXT_LLM,
            MODEL_REGISTRY,
        )

        resolved_key = MODEL_REGISTRY.resolve("text_llm", role, language=language)
        entry = MODEL_REGISTRY.get(resolved_key)
        if entry is not None and entry.upstream_id:
            return entry.key
        if resolved_key:
            return resolved_key
        if FALLBACK_CHAIN_TEXT_LLM:
            return FALLBACK_CHAIN_TEXT_LLM[0]
    except Exception:
        pass

    return _DEFAULT_FALLBACK_CHAIN[0]


@dataclass(frozen=True)
class AntigravityCapabilities:
    """Typed mirror of ``google.antigravity.CapabilitiesConfig``."""

    enable_write_tools: bool = True
    enable_mcp_tools: bool = True
    enable_subagents: bool = True
    enable_browser: bool = False
    allowed_Tools: tuple[str, ...] = ()

    def to_sdk_object(self) -> Any:
        """Convert to ``google.antigravity.CapabilitiesConfig`` when SDK is installed."""
        if not _HAS_GOOGLE_ANTIGRAVITY or _UpstreamCapabilitiesConfig is None:
            raise AntigravitySDKNotInstalledError()

        sig = inspect.signature(_UpstreamCapabilitiesConfig)
        kwargs: dict[str, Any] = {}
        candidate_map = {
            "enable_write_tools": self.enable_write_tools,
            "enable_mcp_tools": self.enable_mcp_tools,
            "enable_subagents": self.enable_subagents,
            "enable_subagent_tools": self.enable_subagents,
            "enable_browser": self.enable_browser,
        }
        for param_name in sig.parameters:
            if param_name in candidate_map:
                kwargs[param_name] = candidate_map[param_name]
        return _UpstreamCapabilitiesConfig(**kwargs)


@dataclass(frozen=True)
class AntigravityLocalConfig:
    """Typed mirror of ``google.antigravity.LocalAgentConfig``."""

    workspace_root: Path = field(default_factory=lambda: Path.cwd().resolve())
    model: str | None = None
    role: str = "default"
    system_prompt: str | None = None
    mcp_config_path: Path | None = None
    capabilities: AntigravityCapabilities = field(default_factory=AntigravityCapabilities)
    extra_env: dict[str, str] = field(default_factory=dict)

    @property
    def resolved_model(self) -> str:
        return resolve_antigravity_model(self.role, explicit_model=self.model)

    def to_sdk_object(self) -> Any:
        """Convert to ``google.antigravity.LocalAgentConfig`` when SDK is installed."""
        if not _HAS_GOOGLE_ANTIGRAVITY or _UpstreamLocalAgentConfig is None:
            raise AntigravitySDKNotInstalledError()

        sdk_caps = self.capabilities.to_sdk_object()
        sig = inspect.signature(_UpstreamLocalAgentConfig)
        kwargs: dict[str, Any] = {}
        candidate_map: dict[str, Any] = {
            "workspace_root": str(self.workspace_root),
            "workspace": str(self.workspace_root),
            "cwd": str(self.workspace_root),
            "model": self.resolved_model,
            "system_prompt": self.system_prompt,
            "capabilities": sdk_caps,
        }
        if self.mcp_config_path is not None:
            candidate_map["mcp_config_path"] = str(self.mcp_config_path)

        for param_name in sig.parameters:
            if param_name in candidate_map and candidate_map[param_name] is not None:
                kwargs[param_name] = candidate_map[param_name]
        return _UpstreamLocalAgentConfig(**kwargs)


@dataclass(frozen=True)
class AntigravityAgentResult:
    """Normalized response returned by :class:`AntigravityBridge`."""

    agent_name: str
    model: str
    output: str
    backend: str  # "google.antigravity" or "agy-cli"
    raw: Any = None


def create_local_agent(
    name: str = "cianfhoghlaim-agent",
    *,
    config: AntigravityLocalConfig | None = None,
) -> Any:
    """Instantiate a native ``google.antigravity.Agent`` with actionable error guard."""
    if not _HAS_GOOGLE_ANTIGRAVITY or _UpstreamAgent is None:
        raise AntigravitySDKNotInstalledError()

    resolved_cfg = config or AntigravityLocalConfig()
    sdk_cfg = resolved_cfg.to_sdk_object()
    sig = inspect.signature(_UpstreamAgent)
    kwargs: dict[str, Any] = {}
    if "name" in sig.parameters:
        kwargs["name"] = name
    if "config" in sig.parameters:
        kwargs["config"] = sdk_cfg
    elif "local_config" in sig.parameters:
        kwargs["local_config"] = sdk_cfg
    return _UpstreamAgent(**kwargs)


class AntigravityBridge:
    """High-level Cianfhoghlaim facade over ``google.antigravity`` and ``agy`` CLI."""

    def __init__(
        self,
        name: str = "cianfhoghlaim-antigravity",
        config: AntigravityLocalConfig | None = None,
        *,
        allow_cli_fallback: bool = True,
        agy_binary: str | None = None,
    ) -> None:
        self.name = name
        self.config = config or AntigravityLocalConfig()
        self.allow_cli_fallback = allow_cli_fallback
        local_agy = Path.home() / ".local" / "bin" / "agy"
        self.agy_binary = (
            agy_binary
            or os.environ.get("AGY_BINARY")
            or shutil.which("agy")
            or (str(local_agy) if local_agy.exists() else "/usr/local/bin/agy")
        )

    @classmethod
    def from_registry(
        cls,
        role: str = "default",
        *,
        name: str = "cianfhoghlaim-antigravity",
        workspace_root: Path | str | None = None,
        capabilities: AntigravityCapabilities | None = None,
    ) -> AntigravityBridge:
        """Construct a bridge whose model resolves via ``cianfhoghlaim.model_registry``."""
        root = Path(workspace_root).resolve() if workspace_root else Path.cwd().resolve()
        model = resolve_antigravity_model(role=role)
        cfg = AntigravityLocalConfig(
            workspace_root=root,
            model=model,
            role=role,
            capabilities=capabilities or AntigravityCapabilities(),
        )
        return cls(name=name, config=cfg)

    async def run(self, prompt: str) -> AntigravityAgentResult:
        """Execute ``prompt`` via ``google.antigravity.Agent``, falling back to ``agy`` CLI if allowed."""
        if _HAS_GOOGLE_ANTIGRAVITY:
            agent = create_local_agent(self.name, config=self.config)
            run_fn = getattr(agent, "run", None) or getattr(agent, "ainvoke", None)
            if run_fn is None:
                raise RuntimeError("google.antigravity.Agent does not expose a `run` method.")
            raw_res = run_fn(prompt)
            if inspect.isawaitable(raw_res):
                raw_res = await raw_res
            text = getattr(raw_res, "text", None) or getattr(raw_res, "output", None) or str(raw_res)
            return AntigravityAgentResult(
                agent_name=self.name,
                model=self.config.resolved_model,
                output=str(text),
                backend="google.antigravity",
                raw=raw_res,
            )

        if self.allow_cli_fallback and Path(self.agy_binary).exists():
            return await asyncio.to_thread(self._run_via_cli, prompt)

        raise AntigravitySDKNotInstalledError()

    def _run_via_cli(self, prompt: str) -> AntigravityAgentResult:
        env = {**os.environ, **self.config.extra_env}
        env.setdefault("ANTIGRAVITY_MODEL", self.config.resolved_model)
        completed = subprocess.run(
            [self.agy_binary, "run", prompt],
            cwd=str(self.config.workspace_root),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise RuntimeError(
                f"`{self.agy_binary} run` exited with code {completed.returncode}: "
                f"{completed.stderr.strip()}"
            )
        return AntigravityAgentResult(
            agent_name=self.name,
            model=self.config.resolved_model,
            output=completed.stdout.strip(),
            backend="agy-cli",
            raw=completed,
        )

    def dispatch_compiled_plan_to_paseo(
        self,
        plan_path: Path | str,
        *,
        paseo_url: str | None = None,
        branch_slug: str | None = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        """Dispatch a compiled Deep Research implementation plan to Paseo (`agy acp` worktree).

        Keeps `stedding/` plans local to `bunchloch` Paseo (`:6767`) so zero private
        content ever leaves the machine.
        """
        resolved = Path(plan_path).expanduser().resolve()
        if not resolved.exists():
            raise FileNotFoundError(f"Compiled plan not found: {resolved}")

        slug = branch_slug or resolved.stem.replace("_", "-").lower()[:48]
        target_url = paseo_url or os.environ.get("PASEO_URL", "http://localhost:6767")
        prompt = (
            f"Execute the reconciled Cianfhoghlaim implementation plan at `{resolved}`. "
            "Respect GEMINI.md invariants (sruth/* isolation, MODEL_REGISTRY-only, "
            "no direct .env edits, no leabharlann/ writes) and run all verification gates."
        )
        payload = {
            "agent_name": self.name,
            "model": self.config.resolved_model,
            "workspace_root": str(self.config.workspace_root),
            "paseo_url": target_url,
            "worktree_branch": f"research/{slug}",
            "plan_path": str(resolved),
            "prompt": prompt,
            "dispatched": False,
        }
        if dry_run:
            payload["mode"] = "dry_run"
            return payload

        try:
            from .paseo_client import PaseoClient

            client = PaseoClient(base_url=target_url)
            session = client.create_session(
                title=f"Deep Research Plan: {slug}",
                prompt=prompt,
                cwd=str(self.config.workspace_root),
            )
            payload["dispatched"] = True
            payload["session"] = session
        except Exception as exc:
            payload["mode"] = "paseo_unavailable_fallback"
            payload["error"] = str(exc)
        return payload
