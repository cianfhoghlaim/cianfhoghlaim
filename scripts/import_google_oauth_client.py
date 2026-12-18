#!/usr/bin/env python3
"""Zero-egress local Google Cloud Desktop OAuth Client importer & vault synchronizer.

Safely imports a Google Cloud Desktop OAuth 2.0 JSON file (e.g. downloaded from
Google Cloud Console to ``~/Downloads/client_secret_*.json``) into:
  1. ``stedding/credentials/gdrive_oauth_client.json`` (``0o600``, gitignored)
  2. Local Infisical vault (``/google-workspace/oauth_client_{json,id,secret}``
     in ``dev-baile`` + ``dev`` mirror via Universal Auth)
  3. Optionally an existing ``rclone`` ``gdrive`` remote via ``rclone config update``

Security contract:
  - ``import`` and ``status`` NEVER print ``client_secret`` or raw JSON to stdout/stderr.
  - ``show-local`` refuses to run unless ``sys.stdout.isatty()`` is True, preventing
    automated agents or cloud LLMs from capturing raw secret values.
"""
from __future__ import annotations

import argparse
import configparser
import json
import os
import shutil
import stat
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV_PATH = REPO_ROOT / ".env"
DEFAULT_CREDENTIALS_PATH = REPO_ROOT / "stedding" / "credentials" / "gdrive_oauth_client.json"
DEFAULT_DOWNLOADS_DIR = Path.home() / "Downloads"
DEFAULT_RCLONE_CONF_PATH = Path.home() / ".config" / "rclone" / "rclone.conf"
INFISICAL_SECRET_PATH = "/google-workspace"
INFISICAL_ENVIRONMENTS: tuple[str, ...] = ("dev-baile", "dev")


@dataclass(frozen=True)
class ParsedGoogleOAuthClient:
    """Validated fields extracted from a Google Cloud OAuth 2.0 client JSON file."""

    client_type: str  # "installed" | "web"
    client_id: str
    client_secret: str
    project_id: str
    raw_json: str


def parse_google_oauth_json(raw_text: str) -> ParsedGoogleOAuthClient:
    """Parse and validate a Google Cloud Console OAuth 2.0 client JSON payload."""
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON payload: {exc}") from exc

    if not isinstance(payload, dict):
        raise ValueError("Expected top-level JSON object with 'installed' or 'web' key.")

    client_type: str | None = None
    section: dict[str, Any] | None = None
    for candidate in ("installed", "web"):
        val = payload.get(candidate)
        if isinstance(val, dict):
            client_type = candidate
            section = val
            break

    if client_type is None or section is None:
        raise ValueError("OAuth JSON must contain an 'installed' (Desktop app) or 'web' object.")

    client_id = str(section.get("client_id") or "").strip()
    client_secret = str(section.get("client_secret") or "").strip()
    project_id = str(section.get("project_id") or "").strip()

    if not client_id or not client_id.endswith(".apps.googleusercontent.com"):
        raise ValueError("Missing or invalid 'client_id' (expected '*.apps.googleusercontent.com').")
    if not client_secret:
        raise ValueError("Missing 'client_secret' in OAuth JSON.")

    normalized_json = json.dumps(payload, separators=(",", ":"))
    return ParsedGoogleOAuthClient(
        client_type=client_type,
        client_id=client_id,
        client_secret=client_secret,
        project_id=project_id,
        raw_json=normalized_json,
    )


def discover_latest_downloaded_oauth_json(downloads_dir: Path = DEFAULT_DOWNLOADS_DIR) -> Path | None:
    """Return the most recently modified ``client_secret_*.json`` in ``downloads_dir``."""
    if not downloads_dir.is_dir():
        return None
    candidates = [
        p
        for p in downloads_dir.glob("client_secret_*.json")
        if p.is_file()
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0]


def write_secure_oauth_file(raw_json: str, dest_path: Path = DEFAULT_CREDENTIALS_PATH) -> Path:
    """Atomically write OAuth client JSON to ``dest_path`` with strict ``0o600`` permissions."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(".json.tmp")
    fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(raw_json)
            if not raw_json.endswith("\n"):
                handle.write("\n")
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    os.chmod(tmp_path, 0o600)
    os.replace(tmp_path, dest_path)
    os.chmod(dest_path, 0o600)
    return dest_path


def load_dotenv_file(env_path: Path = DEFAULT_ENV_PATH) -> dict[str, str]:
    """Parse simple KEY=VALUE lines from a ``.env`` file without mutating ``os.environ``."""
    out: dict[str, str] = {}
    if not env_path.is_file():
        return out
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        val = v.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        out[k.strip()] = val
    return out


def _resolve_infisical_config(env_path: Path = DEFAULT_ENV_PATH) -> tuple[str, str, str, str]:
    local_env = load_dotenv_file(env_path)
    client_id = (
        local_env.get("INFISICAL_CLIENT_ID")
        or local_env.get("INFISICAL_UNIVERSAL_AUTH_CLIENT_ID")
        or os.environ.get("INFISICAL_CLIENT_ID")
        or os.environ.get("INFISICAL_UNIVERSAL_AUTH_CLIENT_ID")
        or ""
    )
    client_secret = (
        local_env.get("INFISICAL_CLIENT_SECRET")
        or local_env.get("INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET")
        or os.environ.get("INFISICAL_CLIENT_SECRET")
        or os.environ.get("INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET")
        or ""
    )
    project_id = (
        local_env.get("INFISICAL_PROJECT_ID")
        or os.environ.get("INFISICAL_PROJECT_ID")
        or ""
    )
    raw_url = (
        local_env.get("INFISICAL_URL")
        or os.environ.get("INFISICAL_URL")
        or "http://localhost:8081"
    )
    base_url = raw_url.replace("host.docker.internal", "localhost").rstrip("/")
    return base_url, project_id, client_id, client_secret


def _infisical_login(base_url: str, client_id: str, client_secret: str) -> str:
    req = urllib.request.Request(
        f"{base_url}/api/v1/auth/universal-auth/login",
        data=urllib.parse.urlencode({"clientId": client_id, "clientSecret": client_secret}).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310
        data = json.loads(resp.read().decode("utf-8"))
    token = str(data.get("accessToken") or "")
    if not token:
        raise RuntimeError("Infisical Universal Auth login returned no accessToken.")
    return token


def _ensure_infisical_folder(
    base_url: str,
    token: str,
    project_id: str,
    environment: str,
    folder_name: str,
    parent_path: str = "/",
) -> None:
    req = urllib.request.Request(
        f"{base_url}/api/v1/folders",
        data=json.dumps(
            {
                "workspaceId": project_id,
                "environment": environment,
                "name": folder_name,
                "path": parent_path,
            }
        ).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5):  # noqa: S310
            return
    except urllib.error.HTTPError as exc:
        if exc.code in {400, 409}:
            return
        raise


def _upsert_infisical_secret(
    base_url: str,
    token: str,
    project_id: str,
    environment: str,
    secret_path: str,
    secret_name: str,
    secret_value: str,
) -> str:
    encoded_name = urllib.parse.quote(secret_name, safe="")
    payload = json.dumps(
        {
            "projectId": project_id,
            "environment": environment,
            "secretPath": secret_path,
            "secretValue": secret_value,
            "type": "shared",
        }
    ).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }
    create_req = urllib.request.Request(
        f"{base_url}/api/v4/secrets/{encoded_name}",
        data=payload,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(create_req, timeout=5):  # noqa: S310
            return "created"
    except urllib.error.HTTPError as exc:
        if exc.code not in {400, 409}:
            raise

    patch_req = urllib.request.Request(
        f"{base_url}/api/v4/secrets/{encoded_name}",
        data=payload,
        headers=headers,
        method="PATCH",
    )
    with urllib.request.urlopen(patch_req, timeout=5):  # noqa: S310
        return "updated"


def sync_to_infisical(
    parsed: ParsedGoogleOAuthClient,
    *,
    env_path: Path = DEFAULT_ENV_PATH,
    environments: tuple[str, ...] = INFISICAL_ENVIRONMENTS,
) -> dict[str, Any]:
    """Upsert Google OAuth client secrets into Infisical without logging values."""
    base_url, project_id, client_id, client_secret = _resolve_infisical_config(env_path)
    if not (project_id and client_id and client_secret):
        return {
            "synced": False,
            "reason": "Missing INFISICAL_PROJECT_ID / INFISICAL_CLIENT_ID / INFISICAL_CLIENT_SECRET in .env",
        }
    token = _infisical_login(base_url, client_id, client_secret)
    secrets_map = {
        "oauth_client_json": parsed.raw_json,
        "oauth_client_id": parsed.client_id,
        "oauth_client_secret": parsed.client_secret,
    }
    results: dict[str, dict[str, str]] = {}
    folder_name = INFISICAL_SECRET_PATH.strip("/")
    for env_slug in environments:
        _ensure_infisical_folder(base_url, token, project_id, env_slug, folder_name, "/")
        env_res: dict[str, str] = {}
        for key_name, val in secrets_map.items():
            env_res[key_name] = _upsert_infisical_secret(
                base_url, token, project_id, env_slug, INFISICAL_SECRET_PATH, key_name, val
            )
        results[env_slug] = env_res
    return {
        "synced": True,
        "url": base_url,
        "secret_path": INFISICAL_SECRET_PATH,
        "results": results,
    }


def probe_rclone_gdrive_remote(
    rclone_conf_path: Path = DEFAULT_RCLONE_CONF_PATH,
    remote_name: str = "gdrive",
) -> dict[str, Any]:
    """Inspect ``rclone.conf`` for ``[gdrive]`` presence and custom ``client_id`` (boolean only)."""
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
    cid = parser.get(remote_name, "client_id", fallback="").strip()
    csec = parser.get(remote_name, "client_secret", fallback="").strip()
    return {
        "config_exists": True,
        "path": str(rclone_conf_path),
        "remote_configured": True,
        "remote_type": parser.get(remote_name, "type", fallback="").strip(),
        "has_custom_client_id": bool(cid),
        "has_custom_client_secret": bool(csec),
    }


def pull_oauth_json_from_infisical(
    *,
    env_path: Path = DEFAULT_ENV_PATH,
    environments: tuple[str, ...] = INFISICAL_ENVIRONMENTS,
) -> ParsedGoogleOAuthClient | None:
    """Fetch ``/google-workspace/oauth_client_json`` from Infisical (fallback for fresh machines)."""
    base_url, project_id, cid, csec = _resolve_infisical_config(env_path)
    if not (project_id and cid and csec):
        return None
    token = _infisical_login(base_url, cid, csec)
    for env_slug in environments:
        qs = urllib.parse.urlencode(
            {
                "projectId": project_id,
                "environment": env_slug,
                "secretPath": INFISICAL_SECRET_PATH,
                "type": "shared",
            }
        )
        req = urllib.request.Request(
            f"{base_url}/api/v4/secrets/oauth_client_json?{qs}",
            headers={"Authorization": f"Bearer {token}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310
                data = json.loads(resp.read().decode("utf-8"))
            raw_val = str((data.get("secret") or {}).get("secretValue") or "")
            if raw_val:
                return parse_google_oauth_json(raw_val)
        except (urllib.error.HTTPError, ValueError):
            continue
    return None


def load_or_hydrate_oauth_client(
    *,
    credentials_path: Path = DEFAULT_CREDENTIALS_PATH,
    env_path: Path = DEFAULT_ENV_PATH,
) -> ParsedGoogleOAuthClient:
    """Load OAuth client from ``stedding/credentials/`` or hydrate it from Infisical."""
    if credentials_path.is_file():
        return parse_google_oauth_json(credentials_path.read_text(encoding="utf-8"))
    pulled = pull_oauth_json_from_infisical(env_path=env_path)
    if pulled is not None:
        write_secure_oauth_file(pulled.raw_json, credentials_path)
        return pulled
    raise FileNotFoundError(
        f"Missing {credentials_path} and could not pull /google-workspace/oauth_client_json from Infisical."
    )


def configure_rclone_remote(
    parsed: ParsedGoogleOAuthClient,
    *,
    remote_name: str = "gdrive",
    scope: str = "drive",
    rclone_conf_path: Path = DEFAULT_RCLONE_CONF_PATH,
    timeout_seconds: int = 180,
) -> dict[str, Any]:
    """Idempotently create or update an ``rclone`` Google Drive remote without leaking secrets.

    Never echoes ``client_secret`` or OAuth token JSON from ``rclone`` stdout/stderr.
    """
    rclone_bin = shutil.which("rclone")
    if not rclone_bin:
        return {"ok": False, "reason": "rclone binary not found on PATH (install via `brew install rclone`)."}

    rclone_conf_path.parent.mkdir(parents=True, exist_ok=True)
    probe = probe_rclone_gdrive_remote(rclone_conf_path, remote_name=remote_name)
    action = "update" if probe.get("remote_configured") else "create"

    if action == "create":
        cmd = [
            rclone_bin,
            "config",
            "create",
            remote_name,
            "drive",
            f"client_id={parsed.client_id}",
            f"client_secret={parsed.client_secret}",
            f"scope={scope}",
            "config_is_local=true",
            "--config",
            str(rclone_conf_path),
        ]
    else:
        cmd = [
            rclone_bin,
            "config",
            "update",
            remote_name,
            f"client_id={parsed.client_id}",
            f"client_secret={parsed.client_secret}",
            f"scope={scope}",
            "--config",
            str(rclone_conf_path),
        ]

    # Run with stdout/stderr captured and never printed raw (rclone prints the
    # resulting config block including client_secret and token to stdout!).
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "action": action,
            "remote": remote_name,
            "reason": f"Timed out after {timeout_seconds}s waiting for browser OAuth consent.",
        }

    if rclone_conf_path.is_file():
        os.chmod(rclone_conf_path, 0o600)

    post_probe = probe_rclone_gdrive_remote(rclone_conf_path, remote_name=remote_name)
    if proc.returncode != 0:
        return {
            "ok": False,
            "action": action,
            "remote": remote_name,
            "returncode": proc.returncode,
            "rclone": post_probe,
        }

    # Verify non-secret quota metadata via `rclone about <remote>:`
    about_proc = subprocess.run(
        [rclone_bin, "about", f"{remote_name}:", "--json", "--config", str(rclone_conf_path)],
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )
    quota: dict[str, Any] = {}
    if about_proc.returncode == 0:
        try:
            raw_about = json.loads(about_proc.stdout)
            quota = {
                k: raw_about[k]
                for k in ("total", "used", "trashed", "other", "free")
                if k in raw_about
            }
        except json.JSONDecodeError:
            quota = {}

    return {
        "ok": True,
        "action": action,
        "remote": remote_name,
        "scope": scope,
        "config_mode_octal": oct(stat.S_IMODE(rclone_conf_path.stat().st_mode))
        if rclone_conf_path.is_file()
        else None,
        "rclone": post_probe,
        "quota_bytes": quota,
    }


def apply_to_rclone_remote(
    parsed: ParsedGoogleOAuthClient,
    *,
    remote_name: str = "gdrive",
    rclone_conf_path: Path = DEFAULT_RCLONE_CONF_PATH,
) -> dict[str, Any]:
    """Update an existing ``rclone`` ``gdrive`` remote with ``client_id`` / ``client_secret``."""
    probe = probe_rclone_gdrive_remote(rclone_conf_path, remote_name=remote_name)
    if not probe.get("remote_configured"):
        return {
            "updated": False,
            "reason": f"rclone remote '{remote_name}' does not exist yet in {rclone_conf_path}.",
        }
    rclone_bin = shutil.which("rclone")
    if not rclone_bin:
        return {"updated": False, "reason": "rclone binary not found on PATH."}
    proc = subprocess.run(
        [
            rclone_bin,
            "config",
            "update",
            remote_name,
            f"client_id={parsed.client_id}",
            f"client_secret={parsed.client_secret}",
            "--non-interactive",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    if proc.returncode != 0:
        return {
            "updated": False,
            "reason": f"rclone config update exited {proc.returncode}",
        }
    return {"updated": True, "remote": remote_name}


def check_status(
    *,
    credentials_path: Path = DEFAULT_CREDENTIALS_PATH,
    env_path: Path = DEFAULT_ENV_PATH,
    rclone_conf_path: Path = DEFAULT_RCLONE_CONF_PATH,
) -> dict[str, Any]:
    """Return zero-secret readiness metadata across local file, Infisical, and rclone."""
    file_info: dict[str, Any] = {"exists": credentials_path.is_file(), "path": str(credentials_path)}
    if credentials_path.is_file():
        mode = stat.S_IMODE(credentials_path.stat().st_mode)
        file_info["mode_octal"] = oct(mode)
        file_info["secure_0600"] = (mode & 0o077) == 0
        try:
            parsed = parse_google_oauth_json(credentials_path.read_text(encoding="utf-8"))
            file_info["client_type"] = parsed.client_type
            file_info["project_id"] = parsed.project_id
            file_info["client_id_suffix"] = parsed.client_id[-28:]
            file_info["client_secret_len"] = len(parsed.client_secret)
        except (OSError, ValueError) as exc:
            file_info["parse_error"] = str(exc)

    infisical_info: dict[str, Any] = {"reachable": False, "keys": {}}
    base_url, project_id, cid, csec = _resolve_infisical_config(env_path)
    if project_id and cid and csec:
        try:
            tok = _infisical_login(base_url, cid, csec)
            infisical_info["reachable"] = True
            infisical_info["url"] = base_url
            for env_slug in INFISICAL_ENVIRONMENTS:
                qs = urllib.parse.urlencode(
                    {
                        "projectId": project_id,
                        "environment": env_slug,
                        "secretPath": INFISICAL_SECRET_PATH,
                    }
                )
                req = urllib.request.Request(
                    f"{base_url}/api/v4/secrets?{qs}",
                    headers={"Authorization": f"Bearer {tok}"},
                )
                try:
                    with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310
                        data = json.loads(resp.read().decode("utf-8"))
                    infisical_info["keys"][env_slug] = {
                        str(s.get("secretKey")): len(str(s.get("secretValue") or ""))
                        for s in data.get("secrets", [])
                    }
                except urllib.error.HTTPError:
                    infisical_info["keys"][env_slug] = {}
        except Exception as exc:
            infisical_info["error"] = str(exc)[:160]

    return {
        "local_credentials_file": file_info,
        "infisical": infisical_info,
        "rclone": probe_rclone_gdrive_remote(rclone_conf_path),
    }


def _cmd_import(args: argparse.Namespace) -> int:
    source_path = Path(args.json_path).expanduser() if args.json_path else discover_latest_downloaded_oauth_json()
    if source_path is None or not source_path.is_file():
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "No Google Cloud OAuth client JSON found. Pass --json-path <file> or download client_secret_*.json to ~/Downloads/.",
                },
                indent=2,
            )
        )
        return 1

    parsed = parse_google_oauth_json(source_path.read_text(encoding="utf-8"))
    dest = write_secure_oauth_file(parsed.raw_json, Path(args.dest))
    infisical_res = (
        {"synced": False, "skipped": True}
        if args.skip_infisical
        else sync_to_infisical(parsed)
    )
    rclone_res = (
        apply_to_rclone_remote(parsed, remote_name=args.rclone_remote)
        if args.apply_rclone
        else {"updated": False, "skipped": True}
    )

    summary = {
        "ok": True,
        "source_filename": source_path.name,
        "client_type": parsed.client_type,
        "project_id": parsed.project_id,
        "client_id_len": len(parsed.client_id),
        "client_secret_len": len(parsed.client_secret),
        "saved_to": str(dest),
        "mode_octal": oct(stat.S_IMODE(dest.stat().st_mode)),
        "infisical": infisical_res,
        "rclone": rclone_res,
    }
    print(json.dumps(summary, indent=2))
    return 0


def _cmd_status(_args: argparse.Namespace) -> int:
    print(json.dumps(check_status(), indent=2))
    return 0


def _cmd_configure_rclone(args: argparse.Namespace) -> int:
    parsed = load_or_hydrate_oauth_client(credentials_path=Path(args.dest))
    result = configure_rclone_remote(
        parsed,
        remote_name=args.rclone_remote,
        scope=args.scope,
        rclone_conf_path=Path(args.rclone_config),
        timeout_seconds=args.timeout,
    )
    print(json.dumps(result, indent=2))
    return 0 if result.get("ok") else 1


def _cmd_show_local(args: argparse.Namespace) -> int:
    if not sys.stdout.isatty():
        print(
            "Refusing to print raw OAuth secrets to a non-interactive stream. "
            "Run `mise run secrets:google-oauth -- show-local` directly in your own terminal.",
            file=sys.stderr,
        )
        return 2
    creds_path = Path(args.dest)
    if not creds_path.is_file():
        print(f"Missing {creds_path}. Run `mise run secrets:google-oauth` first.", file=sys.stderr)
        return 1
    parsed = parse_google_oauth_json(creds_path.read_text(encoding="utf-8"))
    print(f"client_id:     {parsed.client_id}")
    print(f"client_secret: {parsed.client_secret}")
    if args.copy_id and shutil.which("pbcopy"):
        subprocess.run(["pbcopy"], input=parsed.client_id, text=True, check=False)
        print("(Copied client_id to macOS clipboard)")
    elif args.copy_secret and shutil.which("pbcopy"):
        subprocess.run(["pbcopy"], input=parsed.client_secret, text=True, check=False)
        print("(Copied client_secret to macOS clipboard)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Zero-egress Google Cloud Desktop OAuth client importer & local lookup CLI.",
    )
    sub = parser.add_subparsers(dest="command")

    p_import = sub.add_parser("import", help="Import client_secret_*.json into stedding/credentials/ & Infisical")
    p_import.add_argument("--json-path", default=None, help="Path to downloaded Google OAuth client JSON")
    p_import.add_argument("--dest", default=str(DEFAULT_CREDENTIALS_PATH), help="Target credential file path")
    p_import.add_argument("--skip-infisical", action="store_true", help="Skip syncing to local Infisical")
    p_import.add_argument("--apply-rclone", action="store_true", help="Also update existing rclone remote")
    p_import.add_argument("--rclone-remote", default="gdrive", help="rclone remote name (default: gdrive)")
    p_import.set_defaults(func=_cmd_import)

    p_status = sub.add_parser("status", help="Show zero-secret readiness across local file, Infisical, and rclone")
    p_status.set_defaults(func=_cmd_status)

    p_rclone = sub.add_parser(
        "configure-rclone",
        help="Reproducibly create/update rclone Google Drive remote from local/Infisical OAuth client (zero secret stdout)",
    )
    p_rclone.add_argument("--dest", default=str(DEFAULT_CREDENTIALS_PATH), help="Local OAuth client JSON path")
    p_rclone.add_argument("--rclone-remote", default="gdrive", help="rclone remote name (default: gdrive)")
    p_rclone.add_argument("--scope", default="drive", help="Google Drive OAuth scope (default: drive)")
    p_rclone.add_argument("--rclone-config", default=str(DEFAULT_RCLONE_CONF_PATH), help="Path to rclone.conf")
    p_rclone.add_argument("--timeout", type=int, default=180, help="Browser OAuth consent timeout in seconds")
    p_rclone.set_defaults(func=_cmd_configure_rclone)

    p_show = sub.add_parser("show-local", help="Print client_id & client_secret to an interactive local TTY only")
    p_show.add_argument("--dest", default=str(DEFAULT_CREDENTIALS_PATH), help="Credential file path")
    p_show.add_argument("--copy-id", action="store_true", help="Copy client_id to macOS clipboard via pbcopy")
    p_show.add_argument("--copy-secret", action="store_true", help="Copy client_secret to macOS clipboard via pbcopy")
    p_show.set_defaults(func=_cmd_show_local)

    return parser


def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    if not args_list or args_list[0].startswith("-"):
        args_list = ["import", *args_list]
    parser = build_parser()
    args = parser.parse_args(args_list)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
