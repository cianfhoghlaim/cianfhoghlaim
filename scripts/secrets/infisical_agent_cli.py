#!/usr/bin/env python3
"""Zero-plaintext Infisical helper CLI for Antigravity agents and CI gates.

Provides metadata-only key checks, server-side cryptographic secret minting,
and repo-wide `infisical://` URI reference auditing WITHOUT ever printing a
single secret value to stdout, stderr, or LLM conversation transcripts.

Subcommands:
  check      Verify whether specific secret keys exist at a folder path.
  mint       Generate high-entropy random secret bytes in memory and upsert
             directly into Infisical (never prints the generated secret).
  audit-refs Parse `.infisical.env` and `bonneagar/stacks/*/secrets.env` and
             verify every referenced key exists in Infisical.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import base64
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

_RESOLVED_SELF = Path(__file__).resolve()
REPO_ROOT = _RESOLVED_SELF.parents[2] if len(_RESOLVED_SELF.parents) > 2 else Path.cwd()
REF_RE = re.compile(
    r"infisical://(?P<env>[A-Za-z0-9_\-]+)/(?P<rest>[A-Za-z0-9_.\-/]+)"
)
MULTI_SCHEME_RE = re.compile(
    r"(?P<scheme>infisical|openbao|vault|bws|bw|op)://(?P<target>[^\s}\"']+)"
)


def _load_dotenv_map(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def _resolve_config() -> tuple[str, str, str, str, str]:
    dotenv = _load_dotenv_map(REPO_ROOT / ".env")

    def get(name: str, *fallbacks: str, default: str = "") -> str:
        for candidate in (name, *fallbacks):
            val = os.environ.get(candidate) or dotenv.get(candidate)
            if val:
                return val
        return default

    host = (
        os.environ.get("INFISICAL_HOST_URL")
        or os.environ.get("INFISICAL_URL")
        or "https://infisical.cianfhoghlaim.ie"
    ).rstrip("/")
    client_id = get("INFISICAL_CLIENT_ID", "INFISICAL_UNIVERSAL_AUTH_CLIENT_ID")
    client_secret = get("INFISICAL_CLIENT_SECRET", "INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET")
    secret_file = get("INFISICAL_SECRET_FILE", "LOCKET_CLIENT_SECRET_FILE")
    if not client_secret and secret_file:
        sf = Path(secret_file).expanduser()
        if sf.is_file():
            client_secret = sf.read_text(encoding="utf-8").strip()
    project_id = get("INFISICAL_PROJECT_ID", "INFISICAL_DEFAULT_PROJECT_ID")
    env_slug = get("INFISICAL_ENV", "INFISICAL_ENVIRONMENT", default="dev-baile")
    return host, client_id, client_secret, project_id, env_slug


def _api_request(
    method: str,
    url: str,
    *,
    token: str | None = None,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    headers = {"Accept": "application/json", "User-Agent": "cianfhoghlaim-infisical-agent-cli/1.0"}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        # Scrub query params & never echo payload/secrets
        safe_path = urllib.parse.urlsplit(url).path
        raise RuntimeError(f"Infisical HTTP {exc.code} on {method} {safe_path}") from None
    except urllib.error.URLError as exc:
        safe_host = urllib.parse.urlsplit(url).netloc
        raise RuntimeError(f"Infisical unreachable ({safe_host}): {exc.reason}") from None


def _login(host: str, client_id: str, client_secret: str) -> str:
    if not client_id or not client_secret:
        raise RuntimeError(
            "Missing INFISICAL_CLIENT_ID / INFISICAL_CLIENT_SECRET (or INFISICAL_SECRET_FILE)."
        )
    res = _api_request(
        "POST",
        f"{host}/api/v1/auth/universal-auth/login",
        payload={"clientId": client_id, "clientSecret": client_secret},
    )
    tok = str(res.get("accessToken") or "")
    if not tok:
        raise RuntimeError("Infisical Universal Auth login returned no accessToken")
    return tok


def _list_folder_keys(
    host: str, token: str, project_id: str, env_slug: str, secret_path: str
) -> dict[str, dict[str, Any]]:
    qs = urllib.parse.urlencode(
        {
            "workspaceId": project_id,
            "environment": env_slug,
            "secretPath": secret_path,
        }
    )
    res = _api_request("GET", f"{host}/api/v3/secrets/raw?{qs}", token=token)
    items = res.get("secrets") or []
    out: dict[str, dict[str, Any]] = {}
    for item in items:
        key = str(item.get("secretKey") or "")
        if key:
            out[key] = {
                "version": item.get("version"),
                "updatedAt": item.get("updatedAt"),
                "hasValue": bool(item.get("secretValue")),
            }
    return out


def cmd_check(args: argparse.Namespace) -> int:
    host, cid, csec, pid, env_slug = _resolve_config()
    env_use = args.env or env_slug
    pid_use = args.project_id or pid
    if not pid_use:
        print("ERROR: INFISICAL_PROJECT_ID not configured.", file=sys.stderr)
        return 2
    token = _login(host, cid, csec)
    keys_meta = _list_folder_keys(host, token, pid_use, env_use, args.path)
    missing = 0
    if not args.keys:
        print(f"Path {args.path} ({env_use}): {len(keys_meta)} key(s) present")
        for k in sorted(keys_meta):
            m = keys_meta[k]
            print(f"  ✓ {k} (v{m['version']}, nonEmpty={m['hasValue']})")
        return 0

    for k in args.keys:
        if k in keys_meta:
            m = keys_meta[k]
            print(f"  ✓ {args.path.rstrip('/')}/{k}: PRESENT (v{m['version']}, nonEmpty={m['hasValue']})")
        else:
            print(f"  ✗ {args.path.rstrip('/')}/{k}: MISSING")
            missing += 1
    return 1 if missing else 0


def cmd_mint(args: argparse.Namespace) -> int:
    host, cid, csec, pid, env_slug = _resolve_config()
    env_use = args.env or env_slug
    pid_use = args.project_id or pid
    if not pid_use:
        print("ERROR: INFISICAL_PROJECT_ID not configured.", file=sys.stderr)
        return 2
    token = _login(host, cid, csec)
    existing = _list_folder_keys(host, token, pid_use, env_use, args.path)
    if args.key in existing and not args.rotate:
        print(
            f"SKIP: {args.path.rstrip('/')}/{args.key} already exists "
            f"(v{existing[args.key]['version']}). Pass --rotate to overwrite."
        )
        return 0

    raw = secrets.token_bytes(args.bytes)
    if args.format == "hex":
        generated = raw.hex()
    elif args.format == "base64":
        generated = base64.b64encode(raw).decode("ascii")
    else:
        generated = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    method = "PATCH" if args.key in existing else "POST"
    encoded_key = urllib.parse.quote(args.key, safe="")
    payload: dict[str, Any] = {
        "workspaceId": pid_use,
        "environment": env_use,
        "secretPath": args.path,
        "secretValue": generated,
        "type": "shared",
    }
    if args.comment:
        payload["secretComment"] = args.comment
    _api_request(method, f"{host}/api/v3/secrets/raw/{encoded_key}", token=token, payload=payload)
    action = "ROTATED" if method == "PATCH" else "MINTED"
    print(
        f"✓ {action} {args.path.rstrip('/')}/{args.key} in env '{env_use}' "
        f"(format={args.format}, entropy_bytes={args.bytes}, value=<REDACTED>)"
    )
    return 0


def _collect_repo_refs() -> list[tuple[Path, str, str, str]]:
    """Return [(source_file, env_slug, secret_path, key_name)] across repo templates."""
    candidates = [REPO_ROOT / ".infisical.env", *sorted((REPO_ROOT / "bonneagar" / "stacks").glob("*/secrets.env"))]
    refs: list[tuple[Path, str, str, str]] = []
    for fpath in candidates:
        if not fpath.is_file():
            continue
        for line in fpath.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            for m in REF_RE.finditer(s):
                env_s = m.group("env")
                rest = m.group("rest").strip("/")
                if "/" in rest:
                    folder, key = rest.rsplit("/", 1)
                    spath = "/" + folder
                else:
                    spath = "/"
                    key = rest
                refs.append((fpath, env_s, spath, key))
    return refs


def _collect_multi_provider_counts() -> dict[str, int]:
    """Count all Locket URI schemes (`infisical`, `openbao`, `vault`, `bws`, `bw`, `op`) across repo templates."""
    candidates = [REPO_ROOT / ".infisical.env", *sorted((REPO_ROOT / "bonneagar" / "stacks").glob("*/secrets.env"))]
    counts: dict[str, int] = {k: 0 for k in ("infisical", "openbao", "vault", "bws", "op")}
    for fpath in candidates:
        if not fpath.is_file():
            continue
        for line in fpath.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            for m in MULTI_SCHEME_RE.finditer(s):
                sch = m.group("scheme").lower()
                if sch == "bw":
                    sch = "bws"
                counts[sch] = counts.get(sch, 0) + 1
    return counts


def cmd_providers(_args: argparse.Namespace) -> int:
    dotenv = _load_dotenv_map(REPO_ROOT / ".env")
    host, cid, csec, pid, env_slug = _resolve_config()
    bao_url = os.environ.get("OPENBAO_ADDR") or dotenv.get("OPENBAO_ADDR") or os.environ.get("VAULT_ADDR") or ""
    bws_tok = bool(os.environ.get("BWS_ACCESS_TOKEN") or dotenv.get("BWS_ACCESS_TOKEN") or os.environ.get("BWS_ACCESS_TOKEN_FILE"))
    op_conn = os.environ.get("OP_CONNECT_HOST") or dotenv.get("OP_CONNECT_HOST") or ""
    op_sa = bool(os.environ.get("OP_SERVICE_ACCOUNT_TOKEN") or dotenv.get("OP_SERVICE_ACCOUNT_TOKEN") or os.environ.get("OP_SERVICE_ACCOUNT_TOKEN_FILE"))
    counts = _collect_multi_provider_counts()
    report = {
        "locket_contract": "v0.4.0-multi-provider",
        "template_uri_counts": counts,
        "providers": [
            {
                "name": "infisical",
                "role": "primary",
                "schemes": ["infisical://"],
                "configured": bool(cid and csec and pid),
                "endpoint": host,
                "environment": env_slug,
            },
            {
                "name": "openbao",
                "role": "secondary-kms-failover",
                "schemes": ["openbao://", "vault://"],
                "configured": bool(bao_url),
                "endpoint": bao_url or "http://127.0.0.1:8200 (bonneagar/stacks/openbao)",
            },
            {
                "name": "bitwarden-sm",
                "role": "machine-secrets-federation",
                "schemes": ["bws://", "bw://"],
                "configured": bws_tok,
            },
            {
                "name": "1password-connect",
                "role": "selfhosted-connect-vault",
                "schemes": ["op://"],
                "configured": bool(op_conn),
                "endpoint": op_conn,
            },
            {
                "name": "1password-service-account",
                "role": "headless-service-account",
                "schemes": ["op://"],
                "configured": op_sa,
            },
        ],
    }
    print(json.dumps(report, indent=2))
    return 0


def cmd_audit_refs(args: argparse.Namespace) -> int:
    refs = _collect_repo_refs()
    scheme_counts = _collect_multi_provider_counts()
    unique_targets = sorted({(env_s, spath, key) for _, env_s, spath, key in refs})
    non_inf = {k: v for k, v in scheme_counts.items() if k != "infisical" and v > 0}
    extra_msg = f" + multi-provider refs {non_inf}" if non_inf else ""
    print(f"Scanned {len(refs)} infisical:// reference(s) ({len(unique_targets)} unique keys){extra_msg}.")
    if args.offline_only:
        by_env: dict[str, int] = {}
        for env_s, _, _ in unique_targets:
            by_env[env_s] = by_env.get(env_s, 0) + 1
        for env_s, count in sorted(by_env.items()):
            print(f"  env={env_s}: {count} unique key reference(s)")
        return 0

    host, cid, csec, pid, default_env = _resolve_config()
    pid_use = args.project_id or pid
    if not pid_use:
        print("ERROR: INFISICAL_PROJECT_ID not configured (pass --offline-only for syntax scan).", file=sys.stderr)
        return 2
    token = _login(host, cid, csec)

    folder_cache: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    missing: list[tuple[str, str, str]] = []
    for env_s, spath, key in unique_targets:
        env_query = default_env if env_s in {"dev", "dev-baile"} and args.normalize_dev_env else env_s
        cache_key = (env_query, spath)
        if cache_key not in folder_cache:
            try:
                folder_cache[cache_key] = _list_folder_keys(host, token, pid_use, env_query, spath)
            except RuntimeError:
                folder_cache[cache_key] = {}
        if key not in folder_cache[cache_key]:
            missing.append((env_query, spath, key))

    present_count = len(unique_targets) - len(missing)
    print(f"Live vault check: {present_count}/{len(unique_targets)} unique key(s) present.")
    if missing:
        print(f"Missing keys ({len(missing)}):")
        for env_q, spath, key in missing[:50]:
            print(f"  ✗ infisical://{env_q}{spath.rstrip('/')}/{key}")
        if len(missing) > 50:
            print(f"  ... and {len(missing) - 50} more")
        return 1 if args.strict else 0
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Zero-plaintext Infisical CLI for Cianfhoghlaim agents")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_chk = sub.add_parser("check", help="Check key existence at a folder path (zero values printed)")
    p_chk.add_argument("--path", default="/", help="Infisical folder path (e.g. /pangolin)")
    p_chk.add_argument("--env", default="", help="Override Infisical environment slug")
    p_chk.add_argument("--project-id", default="", help="Override Infisical project ID")
    p_chk.add_argument("keys", nargs="*", help="Optional specific secret keys to verify")
    p_chk.set_defaults(func=cmd_check)

    p_mint = sub.add_parser("mint", help="Mint/rotate random secret directly in Infisical")
    p_mint.add_argument("--path", required=True, help="Infisical folder path (e.g. /forgejo)")
    p_mint.add_argument("--key", required=True, help="Secret key name")
    p_mint.add_argument("--bytes", type=int, default=32, help="Random entropy bytes (default: 32)")
    p_mint.add_argument("--format", choices=("hex", "base64", "urlsafe"), default="hex")
    p_mint.add_argument("--comment", default="Minted via infisical_agent_cli.py (zero-plaintext)")
    p_mint.add_argument("--rotate", action="store_true", help="Overwrite if key already exists")
    p_mint.add_argument("--env", default="", help="Override Infisical environment slug")
    p_mint.add_argument("--project-id", default="", help="Override Infisical project ID")
    p_mint.set_defaults(func=cmd_mint)

    p_aud = sub.add_parser("audit-refs", help="Audit all repo Locket secret references against vault")
    p_aud.add_argument("--offline-only", action="store_true", help="Parse and count refs without API calls")
    p_aud.add_argument("--normalize-dev-env", action="store_true", default=True)
    p_aud.add_argument("--strict", action="store_true", help="Exit 1 if any referenced key is missing")
    p_aud.add_argument("--project-id", default="", help="Override Infisical project ID")
    p_aud.set_defaults(func=cmd_audit_refs)

    p_prv = sub.add_parser("providers", help="Inspect zero-plaintext status of all 5 Locket providers")
    p_prv.set_defaults(func=cmd_providers)
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return int(args.func(args))
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
