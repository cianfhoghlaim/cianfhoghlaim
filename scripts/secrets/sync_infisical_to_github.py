#!/usr/bin/env python3
"""Sync an explicit, minimal allowlist of CI secrets from Infisical to GitHub Actions.

Preferred steady state (zero-script):
  Configure **Infisical Native GitHub Secret Sync** in Infisical (`dev-baile`) to
  keep GitHub Actions repository secrets synced automatically without local scripts.
  Use this script for initial bootstrap, CI parity checks, or ad-hoc `--dry-run` audits.

Security guarantees:
  - Explicit minimal allowlist (`CI_ALLOWLIST`) — unallowlisted keys are ignored/rejected.
  - Strict deny guard rejecting `*_VAULT*`, `*_STEDDING*`, and `INFISICAL_*` keys.
  - Secret values are NEVER printed to stdout/stderr or passed on argv (`gh secret set` reads stdin).
  - Safe by default: runs in dry-run mode unless `--apply` is explicitly passed.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

DEFAULT_REPO = os.environ.get("GITHUB_REPOSITORY", "cianfhoghlaim/cianfhoghlaim")
DEFAULT_INFISICAL_ENV = "dev-baile"
DEFAULT_INFISICAL_PATH = "/"

# Explicit minimal CI allowlist for `.github/workflows/verify-site-404s.yml`.
# Keep aligned with `scripts/sync-github-secrets.sh` and Infisical Native GitHub Sync.
CI_ALLOWLIST: tuple[str, ...] = (
    "PANGOLIN_ORG_ID",
    "PANGOLIN_API_KEY",
    "PANGOLIN_INTEGRATION_API_URL",
    "PANGOLIN_INTEGRATIONS_API_URL",
)

# Hard deny patterns — NEVER push vault, stedding, or Infisical admin/root keys to GitHub.
DENY_PATTERNS: tuple[str, ...] = (
    "*_VAULT*",
    "*_STEDDING*",
    "INFISICAL_*",
)


def is_denied(key: str) -> bool:
    upper = key.upper()
    return any(fnmatch.fnmatch(upper, pattern) for pattern in DENY_PATTERNS)


def filter_allowlisted(keys: list[str] | None) -> list[str]:
    if not keys:
        return list(CI_ALLOWLIST)
    selected: list[str] = []
    for raw in keys:
        key = raw.strip()
        if not key:
            continue
        if is_denied(key):
            raise SystemExit(f"error: key '{key}' is blocked by DENY_PATTERNS")
        if key not in CI_ALLOWLIST:
            raise SystemExit(
                f"error: key '{key}' is not in CI_ALLOWLIST ({', '.join(CI_ALLOWLIST)})"
            )
        if key not in selected:
            selected.append(key)
    return selected


def load_from_infisical(
    infisical_env: str,
    infisical_path: str,
    project_id: str | None,
) -> tuple[dict[str, str], str | None]:
    if shutil.which("infisical") is None:
        return {}, "infisical CLI not found on PATH (use --source env for bootstrap, or install infisical CLI)"

    cmd = [
        "infisical",
        "export",
        "--format=json",
        f"--env={infisical_env}",
        f"--path={infisical_path}",
    ]
    if project_id:
        cmd.append(f"--projectId={project_id}")

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=10)
    except subprocess.TimeoutExpired:
        return {}, "infisical export timed out after 10s (check Infisical connectivity or auth)"
    except OSError as exc:
        return {}, f"failed to invoke infisical CLI: {exc}"

    if proc.returncode != 0:
        # Do not echo stderr if it could ever contain sensitive context; report exit code only.
        return {}, f"infisical export exited {proc.returncode} (authenticate via `infisical login` or machine identity)"

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {}, "infisical export returned non-JSON output"

    result: dict[str, str] = {}
    if isinstance(payload, list):
        for item in payload:
            if not isinstance(item, dict):
                continue
            key = item.get("key")
            value = item.get("value")
            if isinstance(key, str) and isinstance(value, str):
                result[key] = value
    elif isinstance(payload, dict):
        for key, value in payload.items():
            if isinstance(key, str) and isinstance(value, str):
                result[key] = value
    return result, None


def load_from_env_file(env_file: Path) -> tuple[dict[str, str], str | None]:
    if not env_file.is_file():
        return {}, f"env file not found: {env_file}"

    result: dict[str, str] = {}
    with env_file.open("r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            if is_denied(key) or key not in CI_ALLOWLIST:
                continue
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            # Ignore unresolved Infisical URI placeholders.
            if val.startswith("infisical://"):
                continue
            result[key] = val
    return result, None


def push_github_secret(repo: str, key: str, value: str) -> None:
    if shutil.which("gh") is None:
        raise SystemExit("error: gh CLI not found on PATH")
    if is_denied(key) or key not in CI_ALLOWLIST:
        raise SystemExit(f"error: refusing to push non-allowlisted or denied key '{key}'")

    proc = subprocess.run(
        ["gh", "secret", "set", key, "-R", repo],
        input=value,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise SystemExit(f"error: gh secret set failed for '{key}' (exit {proc.returncode})")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Sync allowlisted CI secrets from Infisical (or .env bootstrap) to GitHub Actions."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Inspect allowlisted keys without pushing to GitHub (default).",
    )
    mode.add_argument(
        "--apply",
        action="store_true",
        help="Push allowlisted secret values to GitHub Actions via `gh secret set` stdin.",
    )
    parser.add_argument(
        "--source",
        choices=("infisical", "env"),
        default="infisical",
        help="Secret source: 'infisical' CLI export (default) or local '.env' bootstrap.",
    )
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"GitHub repo (default: {DEFAULT_REPO}).")
    parser.add_argument("--env", dest="infisical_env", default=DEFAULT_INFISICAL_ENV, help="Infisical environment slug.")
    parser.add_argument("--path", dest="infisical_path", default=DEFAULT_INFISICAL_PATH, help="Infisical secret path.")
    parser.add_argument("--project-id", dest="project_id", default=os.environ.get("INFISICAL_PROJECT_ID"), help="Optional Infisical project ID.")
    parser.add_argument("--env-file", type=Path, default=Path(".env"), help="Path to local .env when --source env is used.")
    parser.add_argument("--keys", nargs="*", help="Optional subset of keys (must still be in CI_ALLOWLIST).")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    dry_run = not args.apply
    target_keys = filter_allowlisted(args.keys)

    if args.source == "infisical":
        values, err = load_from_infisical(args.infisical_env, args.infisical_path, args.project_id)
        source_label = f"infisical:{args.infisical_env}{args.infisical_path}"
    else:
        values, err = load_from_env_file(args.env_file)
        source_label = f"env:{args.env_file}"

    print(f"[secrets:sync:github] repo={args.repo} source={source_label} dry_run={dry_run}")
    print(f"[secrets:sync:github] allowlist={', '.join(target_keys)}")
    print(f"[secrets:sync:github] deny_patterns={', '.join(DENY_PATTERNS)}")

    if err is not None:
        print(f"  WARN  {err}")
        if args.apply:
            return 1
        print("[secrets:sync:github] dry-run complete (0 secrets pushed).")
        return 0

    synced = 0
    missing: list[str] = []
    for key in target_keys:
        if is_denied(key):
            print(f"  DENY  {key}")
            continue
        val = values.get(key, "")
        if not val:
            missing.append(key)
            continue
        if dry_run:
            print(f"  WOULD_SET {key} ({len(val)} chars)")
        else:
            push_github_secret(args.repo, key, val)
            print(f"  SET   {key}")
        synced += 1

    print(f"[secrets:sync:github] processed={synced} missing={len(missing)} dry_run={dry_run}")
    if missing:
        print(f"  NOTE  unset in {source_label}: {', '.join(missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
