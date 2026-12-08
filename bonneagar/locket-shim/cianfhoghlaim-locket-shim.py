#!/usr/bin/env python3
"""
cianfhoghlaim-locket-shim.py — v0.2.2

Drop-in replacement & CLI-compatible companion for bpbradley/locket (v0.18.0-rc.1+)
that uses camelCase query parameters for the Infisical v0.161+ REST API.

v0.2.2 upgrades:
  1. Full CLI compatibility with upstream `bpbradley/locket`:
       - Accepts `healthcheck` positional subcommand (read-only check on
         /run/secrets/locket/secrets.env — zero mkstemp inode churn!)
       - Accepts `--provider`, `--infisical-client-id`,
         `--infisical-client-secret=file:/run/secrets/infisical_secret`,
         `--infisical-default-project-id`, `--infisical-default-environment`,
         `--infisical-url`, `--map=/templates:/run/secrets/locket`, and
         `--mode={watch,one-shot,oneshot}`.
  2. Single Universal Auth login per sync pass (caches accessToken instead
     of logging in once per secret key).
  3. Graceful local-dev offline fallback: if Infisical is temporarily
     unreachable or credentials are blank in pure offline dev, resolves from
     `--fallback-file` (or writes empty/commented placeholders) without
     crash-looping the container when `LOCKET_ALLOW_OFFLINE=true`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UNWRAPPED_RE = re.compile(
    r"infisical://(?P<workspace>[A-Za-z0-9_\-]+)/(?P<rest>[A-Za-z0-9_.\-/]+)"
)
JINJA_BASIC_RE = re.compile(
    r"\{\{\s*infisical://(?P<workspace>[A-Za-z0-9_\-]*)/(?P<rest>[A-Za-z0-9_.\-/]+)(?:\?(?P<q>[^}\s]+))?\s*\}\}"
)


def parse_refs(template: str) -> list[tuple[str, dict[str, str]]]:
    """Return [(key, {path, env, project_id, workspace, ...})] for every match."""
    out: list[tuple[str, dict[str, str]]] = []
    seen_spans: list[tuple[int, int]] = []

    for m in JINJA_BASIC_RE.finditer(template):
        seen_spans.append(m.span())
        workspace = m.group("workspace") or ""
        rest = m.group("rest").strip("/")
        q_raw = m.group("q") or ""
        q = dict(urllib.parse.parse_qsl(q_raw, keep_blank_values=True))
        if "/" in rest:
            path, key = rest.rsplit("/", 1)
            q.setdefault("path", "/" + path)
        else:
            key = rest
        q.setdefault("workspace", workspace)
        out.append((key, q))

    for m in UNWRAPPED_RE.finditer(template):
        span = m.span()
        if any(s <= span[0] and span[1] <= e for s, e in seen_spans):
            continue
        workspace = m.group("workspace")
        rest = m.group("rest").strip("/")
        if "/" in rest:
            path, key = rest.rsplit("/", 1)
            path_val = "/" + path
        else:
            path_val = ""
            key = rest
        out.append((key, {"workspace": workspace, "path": path_val, "rest": rest}))
    return out


def login_infisical(
    *, infisical_url: str, client_id: str, client_secret: str
) -> str | None:
    """Authenticate once per pass via Infisical Universal Auth."""
    if not client_id or not client_secret:
        return None
    base = infisical_url.rstrip("/")
    auth_url = f"{base}/api/v1/auth/universal-auth/login"
    auth_body = json.dumps(
        {"clientId": client_id, "clientSecret": client_secret}
    ).encode()
    auth_req = urllib.request.Request(
        auth_url,
        data=auth_body,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(auth_req, timeout=8) as resp:
            auth_data = json.load(resp)
        return auth_data.get("accessToken")
    except Exception as e:
        print(f"  [shim] warn: Universal Auth login failed ({base}): {e}", file=sys.stderr)
        return None


def fetch_secret(
    *,
    infisical_url: str,
    access_token: str,
    project_id: str,
    environment: str,
    secret_key: str,
    secret_path: str,
    secret_type: str = "shared",
) -> str | None:
    """Call Infisical /api/v4/secrets/<KEY> with camelCase field names."""
    base = infisical_url.rstrip("/")
    qs = urllib.parse.urlencode(
        {
            "projectId": project_id,
            "environment": environment,
            "secretPath": secret_path,
            "type": secret_type,
            "expandSecretReferences": "true",
            "includeImports": "true",
        }
    )
    url = f"{base}/api/v4/secrets/{urllib.parse.quote(secret_key, safe='')}?{qs}"
    sec_req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    try:
        with urllib.request.urlopen(sec_req, timeout=8) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        body = e.read().decode("utf-8", errors="replace")[:200]
        print(f"  [shim] warn: GET {secret_path}/{secret_key} -> {e.code} {body}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"  [shim] warn: GET {secret_path}/{secret_key} -> {e}", file=sys.stderr)
        return None
    return data.get("secret", {}).get("secretValue")


def render(template: str, secrets: dict[str, str], allow_empty_fallback: bool) -> str:
    """Replace every infisical://... reference with its resolved value."""

    def lookup_or_placeholder(key: str, raw: str) -> str:
        if key in secrets:
            return secrets[key]
        if allow_empty_fallback:
            return ""
        return f"# locket-shim: unresolved {raw}"

    def jinja_repl(m: re.Match[str]) -> str:
        rest = m.group("rest").strip("/")
        key = rest.rsplit("/", 1)[1] if "/" in rest else rest
        return lookup_or_placeholder(key, m.group(0))

    def unwrapped_repl(m: re.Match[str]) -> str:
        rest = m.group("rest").strip("/")
        key = rest.rsplit("/", 1)[1] if "/" in rest else rest
        return lookup_or_placeholder(key, m.group(0))

    rendered = JINJA_BASIC_RE.sub(jinja_repl, template)
    rendered = UNWRAPPED_RE.sub(unwrapped_repl, rendered)
    return rendered


def write_atomic(path: Path, content: str) -> None:
    """Write atomically inside the target directory with 0644 permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp",
        dir=str(path.parent),
    )
    os.close(fd)
    tmp = Path(tmp_name)
    tmp.write_text(content)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def read_client_secret(spec: str) -> str:
    """Resolve raw secret or `file:/path/to/secret`."""
    if not spec:
        return ""
    path_str = spec[5:] if spec.startswith("file:") else spec
    p = Path(path_str)
    if p.is_file():
        raw = p.read_text().strip()
        # Handle key=value format if /etc/komodo/secrets/infisical_secret style
        if "INFISICAL_CLIENT_SECRET=" in raw:
            for line in raw.splitlines():
                if line.startswith("INFISICAL_CLIENT_SECRET="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
        return raw
    if not spec.startswith("file:") and not spec.startswith("/"):
        return spec.strip()
    return ""


def load_fallback_map(fallback_file: str) -> dict[str, str]:
    fallback: dict[str, str] = {}
    if not fallback_file or fallback_file == "/dev/null":
        return fallback
    fp = Path(fallback_file)
    if fp.is_file():
        try:
            for line in fp.read_text().splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                val = v.strip().strip('"').strip("'")
                fallback[k.strip()] = val
                fallback[k.strip().lower()] = val
        except Exception as e:
            print(f"  [shim] warn: could not read fallback file {fp}: {e}", file=sys.stderr)
    return fallback


def process_once(args: argparse.Namespace, src_file: Path, dst_dir: Path) -> dict[str, str]:
    template = src_file.read_text()
    refs = parse_refs(template)
    out_file = dst_dir / src_file.name
    if not refs:
        write_atomic(out_file, template)
        return {}

    print(f"  [shim] {len(refs)} reference(s) in {src_file.name}", file=sys.stderr)
    client_secret = read_client_secret(args.client_secret_spec)
    fallback = load_fallback_map(args.fallback_file)

    access_token: str | None = None
    if args.client_id and client_secret and args.project_id:
        access_token = login_infisical(
            infisical_url=args.infisical_url,
            client_id=args.client_id,
            client_secret=client_secret,
        )

    secrets: dict[str, str] = {}
    for key, opts in refs:
        secret_path = opts.get("path") or args.default_path
        env = opts.get("env", args.environment)
        proj = opts.get("project_id", args.project_id)
        sec_type = opts.get("type", "shared")

        value: str | None = None
        if access_token and proj:
            value = fetch_secret(
                infisical_url=args.infisical_url,
                access_token=access_token,
                project_id=proj,
                environment=env,
                secret_key=key,
                secret_path=secret_path,
                secret_type=sec_type,
            )
            # Retry uppercase key variant if lowercase wasn't found
            if value is None and key != key.upper():
                value = fetch_secret(
                    infisical_url=args.infisical_url,
                    access_token=access_token,
                    project_id=proj,
                    environment=env,
                    secret_key=key.upper(),
                    secret_path=secret_path,
                    secret_type=sec_type,
                )

        if value is not None:
            secrets[key] = value
            print(f"  [shim]   resolved {secret_path}/{key}", file=sys.stderr)
        elif key in fallback:
            secrets[key] = fallback[key]
            print(f"  [shim]   fallback {secret_path}/{key}", file=sys.stderr)
        else:
            print(f"  [shim]   unresolved {secret_path}/{key}", file=sys.stderr)

    resolved = render(template, secrets, allow_empty_fallback=args.allow_offline)
    write_atomic(out_file, resolved)
    return secrets


def run_healthcheck(dst_dir: Path) -> int:
    """Read-only healthcheck compatible with `/locket healthcheck`."""
    target = dst_dir / "secrets.env"
    if not target.exists():
        # Check if any *.env file was rendered in dst_dir
        rendered = list(dst_dir.glob("*.env"))
        if not rendered:
            print(f"unhealthy: {target} not yet written", file=sys.stderr)
            return 1
        target = rendered[0]
    return 0


def parse_env_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Cianfhoghlaim Locket Shim v0.2.2")
    p.add_argument(
        "subcommand",
        nargs="?",
        choices=("healthcheck", "run", None),
        default=None,
        help="Optional bpbradley/locket compatible subcommand",
    )
    p.add_argument("--provider", default="infisical", help="Provider name (compat flag)")
    p.add_argument(
        "--infisical-url",
        default=os.environ.get("INFISICAL_URL", "http://host.docker.internal:8081"),
    )
    p.add_argument(
        "--client-id",
        "--infisical-client-id",
        dest="client_id",
        default=os.environ.get("INFISICAL_CLIENT_ID", ""),
    )
    p.add_argument(
        "--client-secret-file",
        "--infisical-client-secret",
        dest="client_secret_spec",
        default=os.environ.get(
            "LOCKET_CLIENT_SECRET_FILE", "file:/run/secrets/infisical_secret"
        ),
    )
    p.add_argument(
        "--project-id",
        "--infisical-default-project-id",
        dest="project_id",
        default=os.environ.get(
            "INFISICAL_DEFAULT_PROJECT_ID",
            os.environ.get("INFISICAL_PROJECT_ID", ""),
        ),
    )
    p.add_argument(
        "--environment",
        "--infisical-default-environment",
        dest="environment",
        default=os.environ.get(
            "INFISICAL_DEFAULT_ENVIRONMENT",
            os.environ.get("INFISICAL_ENV", "dev"),
        ),
    )
    p.add_argument(
        "--default-path",
        "--infisical-default-path",
        dest="default_path",
        default=os.environ.get("INFISICAL_DEFAULT_PATH", "/"),
    )
    p.add_argument(
        "--map",
        dest="map_spec",
        default="",
        help="bpbradley/locket compatible --map=/templates:/run/secrets/locket",
    )
    p.add_argument(
        "--src",
        default=os.environ.get("LOCKET_SRC", "/templates/secrets.env"),
    )
    p.add_argument(
        "--dst",
        default=os.environ.get("LOCKET_DST", "/run/secrets/locket"),
    )
    p.add_argument(
        "--mode",
        choices=("one-shot", "oneshot", "once", "watch"),
        default=os.environ.get("LOCKET_MODE", "watch"),
    )
    p.add_argument(
        "--debounce",
        type=float,
        default=float(os.environ.get("LOCKET_DEBOUNCE", "2")),
    )
    p.add_argument(
        "--fallback-file",
        default=os.environ.get(
            "LOCKET_FALLBACK_FILE", "/run/secrets/locket/env-fallback.env"
        ),
    )
    p.add_argument(
        "--allow-offline",
        action="store_true",
        default=os.environ.get("LOCKET_ALLOW_OFFLINE", "true").lower() in ("1", "true", "yes"),
    )
    args, _unknown = p.parse_known_args(argv)
    if args.map_spec and ":" in args.map_spec:
        src_part, dst_part = args.map_spec.split(":", 1)
        if src_part:
            args.src = src_part
        if dst_part:
            args.dst = dst_part
    # Guard against literal uninterpolated `${VAR}` values from legacy compose files
    if args.client_id.startswith("${"):
        args.client_id = os.environ.get("INFISICAL_CLIENT_ID", "")
    if args.project_id.startswith("${"):
        args.project_id = os.environ.get("INFISICAL_DEFAULT_PROJECT_ID", "")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_env_args(argv)
    dst = Path(args.dst)

    if args.subcommand == "healthcheck":
        return run_healthcheck(dst)

    if (not args.client_id or not args.project_id) and not args.allow_offline:
        print(
            "  [shim] error: INFISICAL_CLIENT_ID and INFISICAL_DEFAULT_PROJECT_ID must be set",
            file=sys.stderr,
        )
        return 78

    src = Path(args.src)
    files = sorted(src.glob("*.env")) if src.is_dir() else [src]

    if args.mode in ("one-shot", "oneshot", "once"):
        for f in files:
            if f.exists():
                process_once(args, f, dst)
        return 0

    last_mtime: dict[Path, float] = {}
    while True:
        current_files = sorted(src.glob("*.env")) if src.is_dir() else [src]
        for f in current_files:
            try:
                mtime = f.stat().st_mtime
            except FileNotFoundError:
                continue
            if last_mtime.get(f) != mtime:
                last_mtime[f] = mtime
                try:
                    process_once(args, f, dst)
                except Exception as e:
                    print(f"  [shim] error processing {f}: {e}", file=sys.stderr)
        time.sleep(args.debounce)


if __name__ == "__main__":
    sys.exit(main())
