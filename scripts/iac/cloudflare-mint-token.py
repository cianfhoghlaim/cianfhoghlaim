#!/usr/bin/env python3
"""Mint a least-privilege, zone/account-scoped Cloudflare API token for Pulumi IaC.

Security guarantees:
  - Reads Global API Key auth strictly from env (`CLOUDFLARE_API_KEY`, `CLOUDFLARE_EMAIL`,
    `CLOUDFLARE_ACCOUNT_ID`, optional `CLOUDFLARE_ZONE_ID`).
  - Safe by default: `--dry-run` only inspects zones and resolves live permission-group IDs.
  - Pass `--apply` to create the token via `POST /client/v4/user/tokens`.
  - Never prints `CLOUDFLARE_API_KEY`, `CLOUDFLARE_EMAIL`, or the minted token value
    (use `--write-env <path>` to save safely, or `--show-token` to opt into stdout).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

CF_API_BASE = "https://api.cloudflare.com/client/v4"
DEFAULT_TOKEN_NAME = "cianfhoghlaim-iac-pulumi"
DEFAULT_DOMAIN = "cianfhoghlaim.ie"

# Scoped permissions required by `bonneagar/iac/pulumi/cloudflare/` + Wrangler deploy.
ZONE_PERMISSION_NAMES: tuple[str, ...] = (
    "Zone Read",
    "DNS Write",
    "Zone Settings Write",
    "Zone WAF Write",
    "Zone Transform Rules Write",
    "Cache Settings Write",
    "Config Settings Write",
    "Bot Management Write",
    "SSL and Certificates Write",
    "Workers Routes Write",
    "Analytics Read",
)

ACCOUNT_PERMISSION_NAMES: tuple[str, ...] = (
    "Cloudflare Tunnel Write",
    "Workers Scripts Write",
    "Pages Write",
    "Access: Organizations, Identity Providers, and Groups Write",
    "Access: Apps and Policies Write",
    "Access: Service Tokens Write",
    "Account Analytics Read",
)


def cf_request(
    method: str,
    path: str,
    api_key: str,
    email: str,
    body: dict[str, object] | None = None,
    timeout: int = 15,
) -> dict[str, object]:
    url = f"{CF_API_BASE}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "X-Auth-Key": api_key,
        "X-Auth-Email": email,
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            err_json = json.loads(raw)
            msgs = [str(e.get("message", e)) for e in err_json.get("errors", [])]
            detail = "; ".join(msgs) if msgs else f"HTTP {exc.code}"
        except json.JSONDecodeError:
            detail = f"HTTP {exc.code}"
        raise RuntimeError(f"Cloudflare API {method} {path} failed: {detail}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Cloudflare API {method} {path} network error: {exc.reason}") from None


def resolve_all_zones(api_key: str, email: str, account_id: str) -> list[tuple[str, str]]:
    q = urllib.parse.urlencode({"per_page": 50, **({"account.id": account_id} if account_id else {})})
    resp = cf_request("GET", f"/zones?{q}", api_key, email)
    results = resp.get("result")
    if not resp.get("success") or not isinstance(results, list) or not results:
        raise RuntimeError("Could not resolve active Cloudflare zones for account")
    out: list[tuple[str, str]] = []
    for item in results:
        if isinstance(item, dict) and isinstance(item.get("id"), str) and isinstance(item.get("name"), str):
            out.append((str(item["name"]), str(item["id"])))
    return out


def resolve_zone_id(api_key: str, email: str, domain: str, explicit_zone_id: str) -> str:
    if explicit_zone_id:
        return explicit_zone_id
    q = urllib.parse.urlencode({"name": domain})
    resp = cf_request("GET", f"/zones?{q}", api_key, email)
    results = resp.get("result")
    if not resp.get("success") or not isinstance(results, list) or not results:
        raise RuntimeError(f"Could not resolve Cloudflare zone ID for domain '{domain}'")
    zone_id = results[0].get("id")
    if not isinstance(zone_id, str) or not zone_id:
        raise RuntimeError(f"Zone response for '{domain}' missing id")
    return zone_id


def fetch_permission_groups(api_key: str, email: str) -> list[dict[str, object]]:
    resp = cf_request("GET", "/user/tokens/permission_groups", api_key, email)
    results = resp.get("result")
    if not resp.get("success") or not isinstance(results, list):
        raise RuntimeError("Failed to fetch /user/tokens/permission_groups")
    return [g for g in results if isinstance(g, dict)]


def match_groups(
    all_groups: list[dict[str, object]],
    requested_names: tuple[str, ...],
    scope_prefix: str,
) -> tuple[list[dict[str, str]], list[str]]:
    # Index by lowercased name, preferring entries whose scopes include scope_prefix.
    by_name: dict[str, list[dict[str, object]]] = {}
    for g in all_groups:
        name = g.get("name")
        if isinstance(name, str):
            by_name.setdefault(name.strip().lower(), []).append(g)

    matched: list[dict[str, str]] = []
    missing: list[str] = []
    for req_name in requested_names:
        candidates = by_name.get(req_name.lower(), [])
        chosen: dict[str, object] | None = None
        for c in candidates:
            scopes = c.get("scopes") or []
            if isinstance(scopes, list) and any(str(s).startswith(scope_prefix) for s in scopes):
                chosen = c
                break
        if chosen is None and candidates:
            chosen = candidates[0]
        if chosen is None or not isinstance(chosen.get("id"), str):
            missing.append(req_name)
        else:
            matched.append({"id": str(chosen["id"]), "name": str(chosen.get("name", req_name))})
    return matched, missing


def upsert_env_var(env_path: Path, key: str, value: str) -> None:
    pattern = re.compile(rf"^\s*{re.escape(key)}=")
    lines: list[str] = []
    replaced = False
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if pattern.match(line):
                lines.append(f"{key}={value}")
                replaced = True
            else:
                lines.append(line)
    if not replaced:
        lines.append(f"{key}={value}")
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Mint a zone/account-scoped Cloudflare API token for Pulumi IaC."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Inspect and resolve permissions only (default).")
    mode.add_argument("--apply", action="store_true", help="Create the token via POST /user/tokens.")
    parser.add_argument("--name", default=DEFAULT_TOKEN_NAME, help=f"Token name (default: {DEFAULT_TOKEN_NAME}).")
    parser.add_argument("--domain", default=DEFAULT_DOMAIN, help=f"Zone domain (default: {DEFAULT_DOMAIN}).")
    parser.add_argument("--all-zones", action="store_true", help="Scope token across all active zones in CLOUDFLARE_ACCOUNT_ID.")
    parser.add_argument("--write-env", type=Path, help="Update/append CLOUDFLARE_API_TOKEN=<value> in this .env file.")
    parser.add_argument("--show-token", action="store_true", help="Opt-in: print minted token value to stdout.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    dry_run = not args.apply

    api_key = os.environ.get("CLOUDFLARE_API_KEY", "").strip()
    email = os.environ.get("CLOUDFLARE_EMAIL", "").strip()
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    explicit_zone_id = os.environ.get("CLOUDFLARE_ZONE_ID", "").strip()

    missing_env = [
        name
        for name, val in (
            ("CLOUDFLARE_API_KEY", api_key),
            ("CLOUDFLARE_EMAIL", email),
            ("CLOUDFLARE_ACCOUNT_ID", account_id),
        )
        if not val
    ]
    if missing_env:
        print(f"error: missing required env var(s): {', '.join(missing_env)}", file=sys.stderr)
        return 1

    print(f"[cloudflare:token:mint] name={args.name} domain={args.domain} dry_run={dry_run}")
    print("  auth               : CLOUDFLARE_API_KEY (SET), CLOUDFLARE_EMAIL (SET), CLOUDFLARE_ACCOUNT_ID (SET)")

    if args.all_zones:
        zones = resolve_all_zones(api_key, email, account_id)
        zone_resources = {f"com.cloudflare.api.account.zone.{zid}": "*" for _, zid in zones}
        print(f"  zones ({len(zones)})          : " + ", ".join(f"{zname} ({zid})" for zname, zid in zones))
    else:
        zone_id = resolve_zone_id(api_key, email, args.domain, explicit_zone_id)
        zone_resources = {f"com.cloudflare.api.account.zone.{zone_id}": "*"}
        print(f"  zone               : {args.domain} (id={zone_id})")

    all_groups = fetch_permission_groups(api_key, email)
    print(f"  permission groups  : fetched {len(all_groups)} live groups")

    zone_matched, zone_missing = match_groups(all_groups, ZONE_PERMISSION_NAMES, "com.cloudflare.api.account.zone")
    acct_matched, acct_missing = match_groups(all_groups, ACCOUNT_PERMISSION_NAMES, "com.cloudflare.api.account")

    print(f"  zone perms matched : {len(zone_matched)}/{len(ZONE_PERMISSION_NAMES)}")
    for g in zone_matched:
        print(f"    OK   [zone]    {g['name']} ({g['id']})")
    for name in zone_missing:
        print(f"    WARN [zone]    MISSING: {name}")

    print(f"  acct perms matched : {len(acct_matched)}/{len(ACCOUNT_PERMISSION_NAMES)}")
    for g in acct_matched:
        print(f"    OK   [account] {g['name']} ({g['id']})")
    for name in acct_missing:
        print(f"    WARN [account] MISSING: {name}")

    if dry_run:
        print("[cloudflare:token:mint] dry-run complete (no token created).")
        return 0 if not (zone_missing or acct_missing) else 2

    if zone_missing or acct_missing:
        print("error: refusing to mint token while requested permission groups are missing.", file=sys.stderr)
        return 2

    payload: dict[str, object] = {
        "name": args.name,
        "policies": [
            {
                "effect": "allow",
                "resources": zone_resources,
                "permission_groups": [{"id": g["id"], "name": g["name"]} for g in zone_matched],
            },
            {
                "effect": "allow",
                "resources": {f"com.cloudflare.api.account.{account_id}": "*"},
                "permission_groups": [{"id": g["id"], "name": g["name"]} for g in acct_matched],
            },
        ],
    }

    resp = cf_request("POST", "/user/tokens", api_key, email, body=payload)
    result = resp.get("result")
    if not resp.get("success") or not isinstance(result, dict):
        raise RuntimeError("Cloudflare token creation returned unsuccessful response")

    token_id = str(result.get("id", ""))
    token_value = str(result.get("value", ""))
    if not token_value:
        raise RuntimeError("Cloudflare token creation response missing token value")

    print(f"  MINTED token_id={token_id} name={args.name} (value redacted, {len(token_value)} chars)")
    if args.write_env:
        upsert_env_var(args.write_env, "CLOUDFLARE_API_TOKEN", token_value)
        print(f"  SAVED  CLOUDFLARE_API_TOKEN updated in {args.write_env}")
    if args.show_token:
        print(token_value)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
