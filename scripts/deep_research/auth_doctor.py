#!/usr/bin/env python3
"""3-Tier Google-First Credential Diagnostics (`research:auth-doctor`).

Systematically verifies every credential tier required to link Google Docs
Deep Research exports into the Cianfhoghlaim lakehouse, Google ADK 2.16+,
and the Google Antigravity SDK — WITHOUT ever printing raw secret values or
requiring plaintext Gmail passwords.

Tiers checked:
  1. Tier 1 — Interactive Antigravity Plugins (`gdrive` & optional `gdocs` CLIs)
  2. Tier 2 — Headless OAuth2 / GCP ADC & Local Dev Infisical (`:8081` + CLI)
  3. Tier 3 — Google DeepMind `google-genai` 3.x / `google-adk` 2.16+ / `google.antigravity`
"""
from __future__ import annotations

import configparser
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from scripts.deep_research.gdrive_sync import (
    DEFAULT_OAUTH_CLIENT_PATH,
    DEFAULT_TOKEN_PATH,
)

DEFAULT_INFISICAL_URL = os.environ.get("INFISICAL_API_URL", "http://localhost:8081")
DEFAULT_ADC_PATH = Path.home() / ".config" / "gcloud" / "application_default_credentials.json"
DEFAULT_RCLONE_CONF_PATH = Path.home() / ".config" / "rclone" / "rclone.conf"


@dataclass(frozen=True)
class TierCheckResult:
    tier: str
    status: str  # "ready" | "degraded" | "action_required"
    details: dict[str, Any] = field(default_factory=dict)
    next_steps: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class AuthDoctorReport:
    overall_status: str  # "ready" | "degraded" | "action_required"
    active_drive_transport: str
    tiers: list[TierCheckResult]

    def to_dict(self) -> dict[str, Any]:
        return {
            "overall_status": self.overall_status,
            "active_drive_transport": self.active_drive_transport,
            "tiers": [asdict(t) for t in self.tiers],
        }


def _check_module(module_name: str) -> bool:
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, ValueError):
        return False


def _probe_gdrive_cli() -> dict[str, Any]:
    binary = shutil.which("gdrive")
    if not binary:
        return {"installed": False, "authenticated": False}
    proc = subprocess.run(
        [binary, "auth", "status"],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    out = (proc.stdout or proc.stderr or "").strip()
    if proc.returncode == 0 and "not authenticated" not in out.lower():
        return {
            "installed": True,
            "authenticated": True,
            "binary": binary,
            "status_summary": out.splitlines()[0][:160] if out else "authenticated",
        }
    err = out.splitlines()
    return {
        "installed": True,
        "authenticated": False,
        "binary": binary,
        "error": err[0][:160] if err else f"rc={proc.returncode}",
    }


def _probe_gdocs_cli() -> dict[str, Any]:
    binary = shutil.which("gdocs")
    return {"installed": binary is not None, "binary": binary}


def _probe_infisical_health(base_url: str = DEFAULT_INFISICAL_URL) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/api/status"
    try:
        with urllib.request.urlopen(url, timeout=2.5) as resp:  # noqa: S310
            body = resp.read().decode("utf-8", errors="replace")
            return {"reachable": resp.status == 200, "url": base_url, "status_code": resp.status, "body": body[:120]}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {"reachable": False, "url": base_url, "error": str(exc)[:160]}


def _probe_rclone_gdrive_remote(
    rclone_conf_path: Path = DEFAULT_RCLONE_CONF_PATH,
    remote_name: str = "gdrive",
) -> dict[str, Any]:
    """Read-only boolean check for `[gdrive]` and custom `client_id` in rclone.conf."""
    if not rclone_conf_path.is_file():
        return {
            "config_exists": False,
            "path": str(rclone_conf_path),
            "remote_configured": False,
            "has_custom_client_id": False,
            "has_custom_client_secret": False,
        }
    parser = configparser.RawConfigParser()
    try:
        parser.read(rclone_conf_path, encoding="utf-8")
    except (configparser.Error, OSError) as exc:
        return {
            "config_exists": True,
            "path": str(rclone_conf_path),
            "remote_configured": False,
            "has_custom_client_id": False,
            "has_custom_client_secret": False,
            "error": str(exc)[:160],
        }
    if not parser.has_section(remote_name):
        return {
            "config_exists": True,
            "path": str(rclone_conf_path),
            "remote_configured": False,
            "has_custom_client_id": False,
            "has_custom_client_secret": False,
        }
    return {
        "config_exists": True,
        "path": str(rclone_conf_path),
        "remote_configured": True,
        "remote_type": parser.get(remote_name, "type", fallback="").strip(),
        "has_custom_client_id": bool(parser.get(remote_name, "client_id", fallback="").strip()),
        "has_custom_client_secret": bool(parser.get(remote_name, "client_secret", fallback="").strip()),
    }


def _file_perm_summary(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"exists": False, "path": str(path)}
    mode = stat.S_IMODE(path.stat().st_mode)
    return {
        "exists": True,
        "path": str(path),
        "mode_octal": oct(mode),
        "secure_0600": (mode & 0o077) == 0,
    }


def run_auth_doctor(
    *,
    oauth_client_path: Path = DEFAULT_OAUTH_CLIENT_PATH,
    token_path: Path = DEFAULT_TOKEN_PATH,
    adc_path: Path = DEFAULT_ADC_PATH,
    infisical_url: str = DEFAULT_INFISICAL_URL,
    rclone_conf_path: Path = DEFAULT_RCLONE_CONF_PATH,
) -> AuthDoctorReport:
    """Run read-only diagnostics across all 3 Google-first credential tiers."""
    # Tier 1: Antigravity gdrive / gdocs plugins
    gdrive_info = _probe_gdrive_cli()
    gdocs_info = _probe_gdocs_cli()
    t1_steps: list[str] = []
    if gdrive_info.get("authenticated"):
        t1_status = "ready"
    elif gdrive_info.get("installed"):
        t1_status = "action_required"
        t1_steps.append("Reconnect the Antigravity `gdrive` plugin in Plugins Manager (or run `gdrive auth login`).")
    else:
        t1_status = "action_required"
        t1_steps.append("Install/enable the official Antigravity `gdrive` plugin from the Marketplace.")
    if not gdocs_info.get("installed"):
        t1_steps.append(
            "Optional: Install the official Antigravity `gdocs` plugin for native structured Google Docs tabs/comments."
        )

    tier1 = TierCheckResult(
        tier="tier1_antigravity_google_plugins",
        status=t1_status,
        details={"gdrive": gdrive_info, "gdocs": gdocs_info},
        next_steps=t1_steps,
    )

    # Tier 2: Headless OAuth2 / ADC / Local Dev Infisical
    client_info = _file_perm_summary(oauth_client_path)
    token_info = _file_perm_summary(token_path)
    adc_info = _file_perm_summary(adc_path)
    rclone_info = _probe_rclone_gdrive_remote(rclone_conf_path)
    infisical_cli = shutil.which("infisical")
    infisical_health = _probe_infisical_health(infisical_url)
    drive_api_installed = _check_module("googleapiclient") and _check_module("google_auth_oauthlib")

    t2_steps: list[str] = []
    if not infisical_health.get("reachable"):
        t2_steps.append(
            "Start local dev Infisical: `cd bonneagar/stacks/infisical && docker compose up -d` (UI: http://localhost:8081)."
        )
    if not token_info["exists"] and not adc_info["exists"]:
        t2_steps.append(
            "For headless Dagster/CI Drive access: run `gcloud auth application-default login "
            "--scopes=https://www.googleapis.com/auth/drive.readonly,https://www.googleapis.com/auth/documents.readonly` "
            f"or place Desktop OAuth JSON at `{oauth_client_path}` (gitignored)."
        )
    if token_info["exists"] and not token_info.get("secure_0600", False):
        t2_steps.append(f"Tighten token permissions: `chmod 600 {token_path}`.")

    if infisical_health.get("reachable") and (token_info["exists"] or adc_info["exists"]):
        t2_status = "ready"
    elif infisical_health.get("reachable") or token_info["exists"] or adc_info["exists"]:
        t2_status = "degraded"
    else:
        t2_status = "action_required"

    tier2 = TierCheckResult(
        tier="tier2_headless_oauth_adc_and_infisical",
        status=t2_status,
        details={
            "drive_api_python_installed": drive_api_installed,
            "oauth_client_json": client_info,
            "oauth_token_json": token_info,
            "gcloud_adc": adc_info,
            "rclone_gdrive": rclone_info,
            "infisical_cli_installed": infisical_cli is not None,
            "infisical_server": infisical_health,
            "infisical_secret_prefix": "infisical://dev-baile/cianfhoghlaim/google-workspace/",
        },
        next_steps=t2_steps,
    )

    # Tier 3: Gemini API / Vertex AI / ADK / Antigravity SDK
    has_gemini_key = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    use_vertex = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "").lower() in {"1", "true", "yes"}
    has_genai = _check_module("google.genai")
    has_adk = _check_module("google.adk")
    has_agy_sdk = _check_module("google.antigravity")
    agy_cli = shutil.which("agy")

    t3_steps: list[str] = []
    if not has_gemini_key and not use_vertex:
        t3_steps.append(
            "Hydrate `GEMINI_API_KEY` from Infisical (`mise run secrets:init`) or set `GOOGLE_GENAI_USE_VERTEXAI=true` with GCP ADC."
        )
    if not has_adk:
        t3_steps.append("Install Google ADK runtime if needed: `uv pip install 'google-adk>=2.16.0' 'google-genai>=3.0.0'`.")
    if not has_agy_sdk and not agy_cli:
        t3_steps.append("Install Antigravity CLI (`agy`) or `google-antigravity` SDK for programmatic local agent runs.")

    if (has_gemini_key or use_vertex) and has_genai and (has_adk or has_agy_sdk or agy_cli):
        t3_status = "ready"
    elif has_gemini_key or use_vertex or has_genai or agy_cli:
        t3_status = "degraded"
    else:
        t3_status = "action_required"

    tier3 = TierCheckResult(
        tier="tier3_gemini_adk_and_antigravity_sdk",
        status=t3_status,
        details={
            "gemini_api_key_set": has_gemini_key,
            "vertex_ai_enabled": use_vertex,
            "google_genai_installed": has_genai,
            "google_adk_installed": has_adk,
            "google_antigravity_sdk_installed": has_agy_sdk,
            "agy_cli_installed": agy_cli is not None,
        },
        next_steps=t3_steps,
    )

    active_transport = (
        "gdrive-cli"
        if gdrive_info.get("authenticated")
        else ("drive-api" if token_info["exists"] and drive_api_installed else "none")
    )

    if t1_status == "ready" and t2_status == "ready" and t3_status == "ready":
        overall = "ready"
    elif active_transport != "none":
        overall = "degraded"
    else:
        overall = "action_required"

    return AuthDoctorReport(
        overall_status=overall,
        active_drive_transport=active_transport,
        tiers=[tier1, tier2, tier3],
    )


def main() -> int:
    print(json.dumps(run_auth_doctor().to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
