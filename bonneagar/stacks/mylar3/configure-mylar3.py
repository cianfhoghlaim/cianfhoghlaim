#!/usr/bin/env python3
"""
bonneagar/stacks/mylar3/configure-mylar3.py

Idempotent post-start configurator for Issuarr / Mylar3 (`mylar3` container).
Ensures `/config/mylar/config.ini` (or `/config/config.ini`) has:
  - `comic_dir = /comics`
  - `cbz_only = True` (auto-convert RAR/CBR downloads to CBZ)
  - `write_tags = True` (embed ComicInfo.xml metadata during post-processing)
  - `api_enabled = True` + deterministic `api_key` (from MYLAR_API_KEY or generated)
  - `comicvine_api` hydrated if `COMICVINE_API_KEY` is available
  - `qbittorrent` host wired to `qbittorrent-gluetun:8080`
Restarts `mylar3` only if `config.ini` was mutated.
"""
from __future__ import annotations

import configparser
import os
import secrets
import subprocess
import sys


def run_docker(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["docker", *args], capture_output=True, text=True, check=False)


def locate_config_ini(container: str = "mylar3") -> str | None:
    for candidate in ("/config/mylar/config.ini", "/config/config.ini"):
        res = run_docker(["exec", container, "test", "-f", candidate])
        if res.returncode == 0:
            return candidate
    return None


def main() -> int:
    inspect = run_docker(["inspect", "-f", "{{.State.Running}}", "mylar3"])
    if inspect.returncode != 0 or inspect.stdout.strip() != "true":
        print("  [configure-mylar3] mylar3 container is not running; skipping.")
        return 0

    cfg_path = locate_config_ini("mylar3")
    if not cfg_path:
        print("  [configure-mylar3] config.ini not initialized yet inside mylar3; skipping.")
        return 0

    cat_res = run_docker(["exec", "mylar3", "cat", cfg_path])
    if cat_res.returncode != 0:
        print(f"  [configure-mylar3] failed to read {cfg_path}: {cat_res.stderr}", file=sys.stderr)
        return 1

    cp = configparser.RawConfigParser()
    cp.optionxform = str  # type: ignore[assignment]
    cp.read_string(cat_res.stdout)

    # Read hydrated locket secrets from inside container if present
    locket_env: dict[str, str] = {}
    sec_res = run_docker(["exec", "mylar3", "sh", "-c", "cat /run/secrets/locket/secrets.env 2>/dev/null || true"])
    for line in sec_res.stdout.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            if v.strip() and not v.strip().startswith("#"):
                locket_env[k.strip()] = v.strip()

    changed = False

    def ensure_opt(section: str, key: str, val: str, only_if_empty: bool = False) -> None:
        nonlocal changed
        if not cp.has_section(section):
            cp.add_section(section)
            changed = True
        cur = cp.get(section, key, fallback="")
        if only_if_empty and cur and cur not in ("None", "none", ""):
            return
        if cur != val:
            cp.set(section, key, val)
            changed = True

    ensure_opt("Interface", "http_host", "0.0.0.0")
    ensure_opt("General", "comic_dir", "/comics")
    ensure_opt("PostProcess", "cbz_only", "True")
    ensure_opt("PostProcess", "enable_meta", "True")
    ensure_opt("API", "api_enabled", "True")

    desired_api_key = (
        os.environ.get("MYLAR_API_KEY")
        or locket_env.get("MYLAR_API_KEY")
        or secrets.token_hex(16)
    )
    ensure_opt("API", "api_key", desired_api_key, only_if_empty=True)

    cv_key = os.environ.get("COMICVINE_API_KEY") or locket_env.get("COMICVINE_API_KEY") or ""
    if cv_key:
        ensure_opt("General", "comicvine_api", cv_key)

    ensure_opt("qBittorrent", "qbittorrent_host", "http://qbittorrent-gluetun:8080", only_if_empty=True)

    if not changed:
        print(f"  [configure-mylar3] {cfg_path} already matches target CBZ/ComicInfo/API settings.")
        return 0

    from io import StringIO
    buf = StringIO()
    cp.write(buf)
    write_proc = subprocess.run(
        ["docker", "exec", "-i", "mylar3", "sh", "-c", f"cat > {cfg_path}"],
        input=buf.getvalue(),
        text=True,
        capture_output=True,
        check=False,
    )
    if write_proc.returncode != 0:
        print(f"  [configure-mylar3] write failed: {write_proc.stderr}", file=sys.stderr)
        return 1

    run_docker(["restart", "mylar3"])
    print(f"  [configure-mylar3] updated {cfg_path} (cbz_only=True, enable_meta=True, api_enabled=True) & restarted mylar3.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
