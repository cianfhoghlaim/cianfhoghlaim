#!/usr/bin/env python3
"""
cianfhoghlaim-locket-shim.py — v0.4.0 (Multi-Provider Zero-Plaintext Edition)

CLI-compatible companion for bpbradley/locket (v0.18.0+) supporting all 5
Locket secret providers via per-URI scheme routing and ordered failover:
  1. Infisical (`infisical://dev-baile/<folder>/<key>`) — Primary canonical
     self-hosted vault (v0.167+ `/api/v4/secrets` camelCase + `/api/v3` fallback,
     Universal Auth + automatic 401/403 secret reload).
  2. OpenBao / HashiCorp Vault (`openbao://<mount>/<path>#<field>` or
     `vault://<mount>/<path>#<field>`) — Self-hosted MPL-2.0 secondary KMS/KV
     (KV v2 + KV v1 fallback; Token, AppRole, or Pocket ID OIDC/JWT auth).
  3. Bitwarden Secrets Manager (`bws://<project_or_uuid>/<key>` or `bw://...`) —
     Machine-account secrets via `bws` CLI (env-injected token) or HTTP bridge.
  4. 1Password Connect (`op://<vault>/<item>/<field>`) — Pure-HTTP REST client
     against self-hosted `OP_CONNECT_HOST` (`/v1/vaults/.../items/...`).
  5. 1Password Service Accounts (`op://<vault>/<item>/<field>`) — Headless
     `op read` resolution via `OP_SERVICE_ACCOUNT_TOKEN_FILE` (never CLI argv).

Hardened Runtime Invariants:
  - Read-only atomic rendering (`LOCKET_FILE_MODE`, default `0400`) into RAM
    `tmpfs`, writing ONLY when the rendered SHA-256 digest changes.
  - Ordered failover (`LOCKET_FAILOVER_PROVIDERS`, e.g. `infisical,openbao`)
    translating primary `infisical://dev-baile/<folder>/<key>` lookups onto
    `openbao://secret/<folder>#<key>` before touching any disk fallback file.
  - `exec` orchestrator mode (`--mode=exec -- <cmd> [args...]`) injecting
    resolved variables directly into child process memory with zero files.
  - Zero-plaintext diagnostics (`providers`, `verify`, `healthcheck`) and
    secret-redacting error logs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SUPPORTED_SCHEMES = ("infisical", "openbao", "vault", "bws", "bw", "op")
SCHEME_ALT = "|".join(SUPPORTED_SCHEMES)

JINJA_MULTI_RE = re.compile(
    rf"\{{\{{\s*(?P<scheme>{SCHEME_ALT})://(?P<authority>[A-Za-z0-9_.\-]*)(?:/(?P<rest>[^}}?\s#]+))?(?:#(?P<frag>[^}}?\s]+))?(?:\?(?P<q>[^}}\s]+))?\s*\}}\}}"
)
UNWRAPPED_MULTI_RE = re.compile(
    rf"(?P<scheme>{SCHEME_ALT})://(?P<authority>[A-Za-z0-9_.\-]+)(?:/(?P<rest>[A-Za-z0-9_.\-/ ]+))?(?:#(?P<frag>[A-Za-z0-9_.\-]+))?"
)
UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


class AuthExpiredError(Exception):
    """Raised when a vault provider rejects a cached token with 401/403."""


@dataclass(frozen=True)
class SecretRef:
    """Normalized representation of a multi-provider secret URI."""

    scheme: str
    authority: str
    rest: str
    fragment: str
    raw: str
    span: tuple[int, int]
    options: dict[str, str] = field(default_factory=dict)

    @property
    def lookup_id(self) -> str:
        """Unique per-URI lookup key so two distinct URIs sharing a leaf name never collide."""
        return f"{self.scheme}://{self.authority}/{self.rest}#{self.fragment}?{ sorted(self.options.items()) }"

    @property
    def leaf_key(self) -> str:
        """Logical secret field/key name used for fallback maps and failover translation."""
        if self.fragment:
            return self.fragment
        cleaned = self.rest.strip("/")
        if "/" in cleaned:
            return cleaned.rsplit("/", 1)[1]
        return cleaned or self.authority

    @property
    def folder_path(self) -> str:
        """Logical folder/item path (e.g. `/pangolin` for `infisical://dev-baile/pangolin/key`)."""
        if "path" in self.options and self.options["path"]:
            p = self.options["path"]
            return p if p.startswith("/") else f"/{p}"
        cleaned = self.rest.strip("/")
        if self.fragment:
            return f"/{cleaned}" if cleaned else "/"
        if "/" in cleaned:
            return "/" + cleaned.rsplit("/", 1)[0]
        return ""


def _safe_host(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}" if parts.scheme else "<local>"


def _parse_single_match(
    m: re.Match[str],
    *,
    is_jinja: bool,
) -> SecretRef:
    scheme = m.group("scheme").lower()
    authority = (m.group("authority") or "").strip()
    rest = (m.group("rest") or "").strip().strip("/")
    frag = (m.group("frag") or "").strip()
    q_raw = (m.group("q") or "") if is_jinja else ""
    opts = dict(urllib.parse.parse_qsl(q_raw, keep_blank_values=True)) if q_raw else {}
    opts.setdefault("workspace", authority)
    if not frag and "/" in rest and scheme == "infisical":
        opts.setdefault("path", "/" + rest.rsplit("/", 1)[0])
    return SecretRef(
        scheme=scheme,
        authority=authority,
        rest=rest,
        fragment=frag,
        raw=m.group(0),
        span=m.span(),
        options=opts,
    )


def parse_multi_refs(template: str) -> list[SecretRef]:
    """Parse all bare and Jinja-wrapped multi-provider URIs in a template."""
    refs: list[SecretRef] = []
    seen_spans: list[tuple[int, int]] = []

    for line_Match in JINJA_MULTI_RE.finditer(template):
        ref = _parse_single_match(line_Match, is_jinja=True)
        seen_spans.append(ref.span)
        refs.append(ref)

    # Line-aware bare URI scan so comments (`# ...`) are skipped and spaces in
    # 1Password item/field names (`op://Vault/My Item/private key`) stay intact
    # on `KEY=op://...` lines while token boundaries stay clean elsewhere.
    offset = 0
    for raw_line in template.splitlines(keepends=True):
        stripped = raw_line.lstrip()
        if not stripped.startswith("#"):
            for m in UNWRAPPED_MULTI_RE.finditer(raw_line):
                abs_span = (offset + m.start(), offset + m.end())
                if any(s <= abs_span[0] and abs_span[1] <= e for s, e in seen_spans):
                    continue
                # Trim trailing whitespace captured by `op://` space allowance
                raw_tok = m.group(0).rstrip()
                rest_val = (m.group("rest") or "").rstrip().strip("/")
                scheme = m.group("scheme").lower()
                # Only `op://` permits spaces in vault/item/field segments
                if scheme != "op" and " " in rest_val:
                    rest_val = rest_val.split(" ", 1)[0].strip("/")
                    raw_tok = raw_tok.split(" ", 1)[0]
                authority = (m.group("authority") or "").strip()
                frag = (m.group("frag") or "").strip()
                opts: dict[str, str] = {"workspace": authority}
                if not frag and "/" in rest_val and scheme == "infisical":
                    opts["path"] = "/" + rest_val.rsplit("/", 1)[0]
                refs.append(
                    SecretRef(
                        scheme=scheme,
                        authority=authority,
                        rest=rest_val,
                        fragment=frag,
                        raw=raw_tok,
                        span=(abs_span[0], abs_span[0] + len(raw_tok)),
                        options=opts,
                    )
                )
        offset += len(raw_line)
    return refs


def parse_refs(template: str) -> list[tuple[str, dict[str, str]]]:
    """Backwards-compatible v0.3 helper returning `[(leaf_key, metadata_dict)]`."""
    out: list[tuple[str, dict[str, str]]] = []
    for ref in parse_multi_refs(template):
        meta = dict(ref.options)
        meta["scheme"] = ref.scheme
        meta["authority"] = ref.authority
        meta["rest"] = ref.rest
        meta["fragment"] = ref.fragment
        meta["path"] = ref.folder_path
        meta["lookup_id"] = ref.lookup_id
        out.append((ref.leaf_key, meta))
    return out


def read_secret_spec(spec: str, env_key_hint: str = "") -> tuple[str, float]:
    """Resolve `file:/path/to/secret`, `/path/to/secret`, or literal value -> `(secret, mtime)`."""
    if not spec:
        return "", 0.0
    path_str = spec[5:] if spec.startswith("file:") else spec
    p = Path(path_str)
    if p.is_file():
        raw = p.read_text(encoding="utf-8", errors="ignore").strip()
        mtime = p.stat().st_mtime
        if env_key_hint and f"{env_key_hint}=" in raw:
            for line in raw.splitlines():
                if line.startswith(f"{env_key_hint}="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'"), mtime
        return raw, mtime
    if not spec.startswith("file:") and not spec.startswith("/"):
        return spec.strip(), 0.0
    return "", 0.0


# Backwards-compatible alias
def read_client_secret(spec: str) -> tuple[str, float]:
    return read_secret_spec(spec, "INFISICAL_CLIENT_SECRET")


# =============================================================================
# 1. Infisical Provider (`infisical://`)
# =============================================================================


def login_infisical(
    *, infisical_url: str, client_id: str, client_secret: str
) -> str | None:
    """Authenticate via Infisical Universal Auth without leaking bodies or tokens."""
    if not client_id or not client_secret:
        return None
    base = infisical_url.rstrip("/")
    auth_url = f"{base}/api/v1/auth/universal-auth/login"
    auth_body = json.dumps(
        {"clientId": client_id, "clientSecret": client_secret}
    ).encode("utf-8")
    auth_req = urllib.request.Request(
        auth_url,
        data=auth_body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(auth_req, timeout=10) as resp:
            auth_data = json.load(resp)
        tok = auth_data.get("accessToken")
        return str(tok) if tok else None
    except urllib.error.HTTPError as exc:
        print(
            f"  [shim:infisical] warn: Universal Auth HTTP {exc.code} ({_safe_host(base)})",
            file=sys.stderr,
        )
        return None
    except Exception as exc:
        print(
            f"  [shim:infisical] warn: Universal Auth error ({_safe_host(base)}): {type(exc).__name__}",
            file=sys.stderr,
        )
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
    """Call Infisical /api/v4/secrets/<KEY> (falling back to /api/v3/secrets/raw/<KEY>)."""
    base = infisical_url.rstrip("/")
    for api_ver, id_param in (("v4/secrets", "projectId"), ("v3/secrets/raw", "workspaceId")):
        qs = urllib.parse.urlencode(
            {
                id_param: project_id,
                "environment": environment,
                "secretPath": secret_path,
                "type": secret_type,
                "expandSecretReferences": "true",
                "includeImports": "true",
            }
        )
        url = f"{base}/api/{api_ver}/{urllib.parse.quote(secret_key, safe='')}?{qs}"
        sec_req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(sec_req, timeout=10) as resp:
                data = json.load(resp)
            val = data.get("secret", {}).get("secretValue")
            if val is None and "secretValue" in data:
                val = data.get("secretValue")
            if val is not None:
                return str(val)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise AuthExpiredError(f"HTTP {exc.code}") from None
            if exc.code == 404:
                continue
            print(
                f"  [shim:infisical] warn: GET {secret_path}/{secret_key} ({api_ver}) -> HTTP {exc.code}",
                file=sys.stderr,
            )
            return None
        except Exception as exc:
            print(
                f"  [shim:infisical] warn: GET {secret_path}/{secret_key} -> {type(exc).__name__}",
                file=sys.stderr,
            )
            return None
    return None


# =============================================================================
# 2. OpenBao / HashiCorp Vault Provider (`openbao://` & `vault://`)
# =============================================================================


def login_openbao(
    *,
    openbao_url: str,
    role_id: str = "",
    secret_id: str = "",
    jwt_role: str = "",
    jwt_token: str = "",
    jwt_mount: str = "jwt",
    namespace: str = "",
) -> str | None:
    """Authenticate to OpenBao / Vault via AppRole or Pocket ID OIDC/JWT auth."""
    base = openbao_url.rstrip("/")
    headers: dict[str, str] = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if namespace:
        headers["X-Vault-Namespace"] = namespace

    if role_id and secret_id:
        login_url = f"{base}/v1/auth/approle/login"
        body = json.dumps({"role_id": role_id, "secret_id": secret_id}).encode("utf-8")
    elif jwt_role and jwt_token:
        mount = jwt_mount.strip("/") or "jwt"
        login_url = f"{base}/v1/auth/{mount}/login"
        body = json.dumps({"role": jwt_role, "jwt": jwt_token}).encode("utf-8")
    else:
        return None

    req = urllib.request.Request(login_url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.load(resp)
        tok = payload.get("auth", {}).get("client_token")
        return str(tok) if tok else None
    except urllib.error.HTTPError as exc:
        print(
            f"  [shim:openbao] warn: auth login HTTP {exc.code} ({_safe_host(base)})",
            file=sys.stderr,
        )
        return None
    except Exception as exc:
        print(
            f"  [shim:openbao] warn: auth login error ({_safe_host(base)}): {type(exc).__name__}",
            file=sys.stderr,
        )
        return None


def fetch_openbao_secret(
    *,
    openbao_url: str,
    token: str,
    mount: str,
    secret_path: str,
    field_name: str,
    namespace: str = "",
) -> str | None:
    """Fetch a KV v2 (`/v1/<mount>/data/<path>`) or KV v1 (`/v1/<mount>/<path>`) field."""
    if not openbao_url or not token:
        return None
    base = openbao_url.rstrip("/")
    clean_mount = urllib.parse.quote(mount.strip("/") or "secret", safe="")
    clean_path = "/".join(
        urllib.parse.quote(seg, safe="")
        for seg in secret_path.strip("/").split("/")
        if seg
    )
    # Handle explicit `/data/` already present in `vault://secret/data/foo#bar`
    if clean_path.startswith("data/"):
        candidates = [
            (f"{base}/v1/{clean_mount}/{clean_path}", True),
            (f"{base}/v1/{clean_mount}/{clean_path[5:]}", False),
        ]
    else:
        candidates = [
            (f"{base}/v1/{clean_mount}/data/{clean_path}", True),
            (f"{base}/v1/{clean_mount}/{clean_path}", False),
        ]

    headers: dict[str, str] = {
        "X-Vault-Token": token,
        "Accept": "application/json",
    }
    if namespace:
        headers["X-Vault-Namespace"] = namespace

    for url, is_kv2 in candidates:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                payload = json.load(resp)
            raw_data = payload.get("data", {})
            kv_map = raw_data.get("data", raw_data) if is_kv2 and isinstance(raw_data, dict) else raw_data
            if isinstance(kv_map, dict):
                if field_name in kv_map and kv_map[field_name] is not None:
                    return str(kv_map[field_name])
                # Case-insensitive key lookup parity with Infisical
                for k, v in kv_map.items():
                    if k.lower() == field_name.lower() and v is not None:
                        return str(v)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise AuthExpiredError(f"OpenBao HTTP {exc.code}") from None
            if exc.code == 404:
                continue
            print(
                f"  [shim:openbao] warn: GET {mount}/{secret_path}#{field_name} -> HTTP {exc.code}",
                file=sys.stderr,
            )
            return None
        except Exception as exc:
            print(
                f"  [shim:openbao] warn: GET {mount}/{secret_path} -> {type(exc).__name__}",
                file=sys.stderr,
            )
            return None
    return None


# =============================================================================
# 3. Bitwarden Secrets Manager Provider (`bws://` & `bw://`)
# =============================================================================


def fetch_bitwarden_secret(
    *,
    access_token: str,
    authority: str,
    rest: str,
    bws_api_url: str = "",
    bws_cache: dict[str, dict[str, str]] | None = None,
) -> str | None:
    """Resolve `bws://<secret-uuid>` or `bws://<project-id>/<secret-key>` via HTTP bridge or `bws` CLI."""
    if not access_token:
        return None

    target_key = rest.strip("/") if rest else ""
    # Mode A: Optional self-hosted Bitwarden SM HTTP bridge (zero external binary)
    if bws_api_url:
        base = bws_api_url.rstrip("/")
        path = (
            f"{base}/v1/secrets/{urllib.parse.quote(authority, safe='')}"
            if (UUID_RE.match(authority) and not target_key)
            else f"{base}/v1/projects/{urllib.parse.quote(authority, safe='')}/secrets/{urllib.parse.quote(target_key or authority, safe='')}"
        )
        req = urllib.request.Request(
            path,
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.load(resp)
            val = data.get("value")
            return str(val) if val is not None else None
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                print(f"  [shim:bws] warn: bridge HTTP {exc.code}", file=sys.stderr)
            return None
        except Exception as exc:
            print(f"  [shim:bws] warn: bridge error {type(exc).__name__}", file=sys.stderr)
            return None

    # Mode B: Official `bws` Rust CLI with BWS_ACCESS_TOKEN passed via env (never argv)
    bws_bin = shutil.which("bws")
    if not bws_bin:
        print("  [shim:bws] warn: `bws` CLI not installed and BWS_API_URL unset", file=sys.stderr)
        return None

    env = dict(os.environ)
    env["BWS_ACCESS_TOKEN"] = access_token

    # Direct UUID fetch (`bws://<uuid>` or `bws://<uuid>/<ignored>`)
    if UUID_RE.match(authority) and not target_key:
        proc = subprocess.run(
            [bws_bin, "secret", "get", authority, "--output", "json"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode != 0:
            return None
        try:
            return str(json.loads(proc.stdout)["value"])
        except Exception:
            return None

    # Project-scoped lookup (`bws://<project-uuid-or-all>/<KEY>`) cached per cycle
    cache_bucket = authority or "__all__"
    if bws_cache is not None and cache_bucket in bws_cache:
        proj_map = bws_cache[cache_bucket]
    else:
        cmd = [bws_bin, "secret", "list", "--output", "json"]
        if UUID_RE.match(authority):
            cmd.insert(3, authority)
        proc = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode != 0:
            return None
        try:
            items = json.loads(proc.stdout)
        except Exception:
            return None
        proj_map = {}
        for item in items if isinstance(items, list) else []:
            if isinstance(item, dict) and "key" in item and "value" in item:
                k = str(item["key"])
                v = str(item["value"])
                proj_map[k] = v
                proj_map[k.lower()] = v
        if bws_cache is not None:
            bws_cache[cache_bucket] = proj_map

    lookup = target_key or authority
    return proj_map.get(lookup) or proj_map.get(lookup.lower())


# =============================================================================
# 4 & 5. 1Password Connect + 1Password Service Accounts (`op://`)
# =============================================================================


def fetch_onepassword_connect(
    *,
    connect_host: str,
    connect_token: str,
    vault_ref: str,
    item_ref: str,
    field_ref: str,
    section_ref: str = "",
    vault_cache: dict[str, str] | None = None,
) -> str | None:
    """Resolve `op://<vault>/<item>/[<section>/]<field>` via 1Password Connect REST API."""
    if not connect_host or not connect_token:
        return None
    base = connect_host.rstrip("/")
    headers = {
        "Authorization": f"Bearer {connect_token}",
        "Accept": "application/json",
    }

    def _get_json(url: str) -> Any:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.load(resp)

    try:
        # 1. Resolve Vault UUID (by ID or name)
        vault_id = ""
        if vault_cache is not None and vault_ref in vault_cache:
            vault_id = vault_cache[vault_ref]
        else:
            vaults = _get_json(f"{base}/v1/vaults")
            for v in vaults if isinstance(vaults, list) else []:
                if not isinstance(v, dict):
                    continue
                vid = str(v.get("id", ""))
                vname = str(v.get("name", ""))
                if vault_ref in (vid, vname) or vault_ref.lower() == vname.lower():
                    vault_id = vid
                    break
            if vault_id and vault_cache is not None:
                vault_cache[vault_ref] = vault_id
        if not vault_id:
            return None

        # 2. Resolve Item UUID (direct ID or title filter)
        item_id = ""
        if re.fullmatch(r"[a-z0-9]{26}", item_ref):
            item_id = item_ref
        else:
            flt = urllib.parse.quote(f'title eq "{item_ref}"')
            items = _get_json(f"{base}/v1/vaults/{vault_id}/items?filter={flt}")
            if isinstance(items, list) and items:
                item_id = str(items[0].get("id", ""))
        if not item_id:
            return None

        # 3. Fetch full item and match field (and optional section)
        item_doc = _get_json(f"{base}/v1/vaults/{vault_id}/items/{item_id}")
        sections_by_id: dict[str, str] = {}
        for sec in item_doc.get("sections", []) or []:
            if isinstance(sec, dict) and sec.get("id"):
                sections_by_id[str(sec["id"])] = str(sec.get("label", ""))

        for fld in item_doc.get("fields", []) or []:
            if not isinstance(fld, dict):
                continue
            fid = str(fld.get("id", ""))
            flabel = str(fld.get("label", ""))
            if section_ref:
                sec_id = str((fld.get("section") or {}).get("id", ""))
                sec_label = sections_by_id.get(sec_id, "")
                if section_ref not in (sec_id, sec_label) and section_ref.lower() != sec_label.lower():
                    continue
            if field_ref in (fid, flabel) or field_ref.lower() in (fid.lower(), flabel.lower()):
                val = fld.get("value")
                return str(val) if val is not None else None
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            print(f"  [shim:1password-connect] warn: HTTP {exc.code} ({_safe_host(base)})", file=sys.stderr)
        return None
    except Exception as exc:
        print(f"  [shim:1password-connect] warn: {type(exc).__name__}", file=sys.stderr)
        return None
    return None


def fetch_onepassword_service_account(
    *,
    service_account_token: str,
    vault_ref: str,
    item_ref: str,
    field_ref: str,
    section_ref: str = "",
) -> str | None:
    """Resolve `op://...` via 1Password Service Account (`op read`, token in env only)."""
    if not service_account_token:
        return None
    op_bin = shutil.which("op")
    if not op_bin:
        print("  [shim:1password-sa] warn: `op` CLI not installed", file=sys.stderr)
        return None
    uri = (
        f"op://{vault_ref}/{item_ref}/{section_ref}/{field_ref}"
        if section_ref
        else f"op://{vault_ref}/{item_ref}/{field_ref}"
    )
    env = dict(os.environ)
    env["OP_SERVICE_ACCOUNT_TOKEN"] = service_account_token
    proc = subprocess.run(
        [op_bin, "read", "--no-newline", uri],
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout


# =============================================================================
# Unified Multi-Provider Session & Ordered Failover Engine
# =============================================================================


@dataclass
class ProviderSession:
    """Caches ephemeral tokens and per-cycle lookups across all 5 providers."""

    infisical_token: str | None = None
    openbao_token: str | None = None
    bws_cache: dict[str, dict[str, str]] = field(default_factory=dict)
    op_vault_cache: dict[str, str] = field(default_factory=dict)


def load_fallback_map(fallback_file: str) -> dict[str, str]:
    fallback: dict[str, str] = {}
    if not fallback_file or fallback_file == "/dev/null":
        return fallback
    fp = Path(fallback_file)
    if fp.is_file():
        try:
            for line in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                val = v.strip().strip('"').strip("'")
                fallback[k.strip()] = val
                fallback[k.strip().lower()] = val
        except Exception as exc:
            print(f"  [shim] warn: could not read fallback file: {type(exc).__name__}", file=sys.stderr)
    return fallback


def describe_configured_providers(args: argparse.Namespace) -> list[dict[str, Any]]:
    """Return zero-plaintext provider configuration summary."""
    inf_sec, _ = read_client_secret(args.client_secret_spec)
    bao_tok, _ = read_secret_spec(args.openbao_token_spec, "OPENBAO_TOKEN")
    bao_sec_id, _ = read_secret_spec(args.openbao_secret_id_spec, "OPENBAO_SECRET_ID")
    bao_jwt, _ = read_secret_spec(args.openbao_jwt_spec, "OPENBAO_JWT")
    bws_tok, _ = read_secret_spec(args.bws_token_spec, "BWS_ACCESS_TOKEN")
    opc_tok, _ = read_secret_spec(args.op_connect_token_spec, "OP_CONNECT_TOKEN")
    opsa_tok, _ = read_secret_spec(args.op_sa_token_spec, "OP_SERVICE_ACCOUNT_TOKEN")

    return [
        {
            "provider": "infisical",
            "schemes": ["infisical://"],
            "role": "primary",
            "configured": bool(args.client_id and inf_sec and args.project_id),
            "endpoint": _safe_host(args.infisical_url),
        },
        {
            "provider": "openbao",
            "schemes": ["openbao://", "vault://"],
            "role": "secondary-kms-failover",
            "configured": bool(
                args.openbao_url
                and (
                    bao_tok
                    or (args.openbao_role_id and bao_sec_id)
                    or (args.openbao_jwt_role and bao_jwt)
                )
            ),
            "endpoint": _safe_host(args.openbao_url) if args.openbao_url else "",
        },
        {
            "provider": "bitwarden-sm",
            "schemes": ["bws://", "bw://"],
            "role": "machine-secrets-federation",
            "configured": bool(bws_tok and (args.bws_api_url or shutil.which("bws"))),
            "endpoint": _safe_host(args.bws_api_url) if args.bws_api_url else "cli:bws",
        },
        {
            "provider": "1password-connect",
            "schemes": ["op://"],
            "role": "selfhosted-connect-vault",
            "configured": bool(args.op_connect_host and opc_tok),
            "endpoint": _safe_host(args.op_connect_host) if args.op_connect_host else "",
        },
        {
            "provider": "1password-service-account",
            "schemes": ["op://"],
            "role": "headless-service-account",
            "configured": bool(opsa_tok and shutil.which("op")),
            "endpoint": "cli:op",
        },
    ]


def _resolve_single_ref(
    args: argparse.Namespace,
    ref: SecretRef,
    session: ProviderSession,
) -> str | None:
    """Resolve one `SecretRef` against its primary scheme (plus ordered failover if configured)."""
    scheme = ref.scheme

    if scheme == "infisical":
        client_secret, _ = read_client_secret(args.client_secret_spec)
        if not session.infisical_token and args.client_id and client_secret and args.project_id:
            session.infisical_token = login_infisical(
                infisical_url=args.infisical_url,
                client_id=args.client_id,
                client_secret=client_secret,
            )
        secret_path = ref.folder_path or args.default_path
        env = ref.options.get("env", args.environment)
        proj = ref.options.get("project_id", args.project_id)
        sec_type = ref.options.get("type", "shared")
        key = ref.leaf_key

        if session.infisical_token and proj:
            for attempt in range(2):
                try:
                    val = fetch_secret(
                        infisical_url=args.infisical_url,
                        access_token=session.infisical_token,
                        project_id=proj,
                        environment=env,
                        secret_key=key,
                        secret_path=secret_path,
                        secret_type=sec_type,
                    )
                    if val is None and key != key.upper():
                        val = fetch_secret(
                            infisical_url=args.infisical_url,
                            access_token=session.infisical_token,
                            project_id=proj,
                            environment=env,
                            secret_key=key.upper(),
                            secret_path=secret_path,
                            secret_type=sec_type,
                        )
                    if val is not None:
                        return val
                    break
                except AuthExpiredError:
                    if attempt == 0:
                        client_secret, _ = read_client_secret(args.client_secret_spec)
                        session.infisical_token = login_infisical(
                            infisical_url=args.infisical_url,
                            client_id=args.client_id,
                            client_secret=client_secret,
                        )
                        if not session.infisical_token:
                            break
                    else:
                        session.infisical_token = None

        # Ordered failover: e.g. `LOCKET_FAILOVER_PROVIDERS=infisical,openbao`
        failovers = [
            p.strip().lower()
            for p in (args.failover_providers or "").split(",")
            if p.strip()
        ]
        if ("openbao" in failovers or "vault" in failovers) and args.openbao_url:
            translated = SecretRef(
                scheme="openbao",
                authority=args.openbao_mount,
                rest=secret_path.strip("/") or "default",
                fragment=key,
                raw=ref.raw,
                span=ref.span,
            )
            val = _resolve_single_ref(args, translated, session)
            if val is not None:
                return val
        return None

    if scheme in ("openbao", "vault"):
        if not args.openbao_url:
            return None
        if not session.openbao_token:
            static_tok, _ = read_secret_spec(args.openbao_token_spec, "OPENBAO_TOKEN")
            if static_tok:
                session.openbao_token = static_tok
            else:
                sec_id, _ = read_secret_spec(args.openbao_secret_id_spec, "OPENBAO_SECRET_ID")
                jwt_tok, _ = read_secret_spec(args.openbao_jwt_spec, "OPENBAO_JWT")
                session.openbao_token = login_openbao(
                    openbao_url=args.openbao_url,
                    role_id=args.openbao_role_id,
                    secret_id=sec_id,
                    jwt_role=args.openbao_jwt_role,
                    jwt_token=jwt_tok,
                    jwt_mount=args.openbao_jwt_mount,
                    namespace=args.openbao_namespace,
                )

        mount = ref.authority or args.openbao_mount
        if ref.fragment:
            sec_path = ref.rest
            fld = ref.fragment
        elif "/" in ref.rest:
            sec_path, fld = ref.rest.rsplit("/", 1)
        else:
            sec_path = ref.rest or "default"
            fld = "value"

        if session.openbao_token:
            for attempt in range(2):
                try:
                    return fetch_openbao_secret(
                        openbao_url=args.openbao_url,
                        token=session.openbao_token,
                        mount=mount,
                        secret_path=sec_path,
                        field_name=fld,
                        namespace=args.openbao_namespace,
                    )
                except AuthExpiredError:
                    if attempt == 0:
                        sec_id, _ = read_secret_spec(args.openbao_secret_id_spec, "OPENBAO_SECRET_ID")
                        jwt_tok, _ = read_secret_spec(args.openbao_jwt_spec, "OPENBAO_JWT")
                        session.openbao_token = login_openbao(
                            openbao_url=args.openbao_url,
                            role_id=args.openbao_role_id,
                            secret_id=sec_id,
                            jwt_role=args.openbao_jwt_role,
                            jwt_token=jwt_tok,
                            jwt_mount=args.openbao_jwt_mount,
                            namespace=args.openbao_namespace,
                        )
                        if not session.openbao_token:
                            break
                    else:
                        session.openbao_token = None
        return None

    if scheme in ("bws", "bw"):
        bws_tok, _ = read_secret_spec(args.bws_token_spec, "BWS_ACCESS_TOKEN")
        return fetch_bitwarden_secret(
            access_token=bws_tok,
            authority=ref.authority,
            rest=ref.fragment or ref.rest,
            bws_api_url=args.bws_api_url,
            bws_cache=session.bws_cache,
        )

    if scheme == "op":
        parts = [p for p in ref.rest.split("/") if p]
        if ref.fragment:
            parts.append(ref.fragment)
        if len(parts) < 2:
            return None
        item_ref = parts[0]
        section_ref = parts[1] if len(parts) >= 3 else ""
        field_ref = parts[-1]

        opc_tok, _ = read_secret_spec(args.op_connect_token_spec, "OP_CONNECT_TOKEN")
        if args.op_connect_host and opc_tok:
            val = fetch_onepassword_connect(
                connect_host=args.op_connect_host,
                connect_token=opc_tok,
                vault_ref=ref.authority,
                item_ref=item_ref,
                field_ref=field_ref,
                section_ref=section_ref,
                vault_cache=session.op_vault_cache,
            )
            if val is not None:
                return val

        opsa_tok, _ = read_secret_spec(args.op_sa_token_spec, "OP_SERVICE_ACCOUNT_TOKEN")
        if opsa_tok:
            return fetch_onepassword_service_account(
                service_account_token=opsa_tok,
                vault_ref=ref.authority,
                item_ref=item_ref,
                field_ref=field_ref,
                section_ref=section_ref,
            )
        return None

    return None


def render_multi(
    template: str,
    refs: list[SecretRef],
    resolved_by_lookup: dict[str, str],
    allow_empty_fallback: bool,
) -> str:
    """Replace every parsed `SecretRef` span from right to left so offsets stay exact."""
    if not refs:
        return template
    chars = template
    for ref in sorted(refs, key=lambda r: r.span[0], reverse=True):
        s, e = ref.span
        if ref.lookup_id in resolved_by_lookup:
            repl = resolved_by_lookup[ref.lookup_id]
        elif allow_empty_fallback:
            repl = ""
        else:
            repl = f"# locket-shim: unresolved {ref.raw}"
        chars = chars[:s] + repl + chars[e:]
    return chars


def render(template: str, secrets_map: dict[str, str], allow_empty_fallback: bool) -> str:
    """Backwards-compatible v0.3 renderer accepting `{leaf_key_or_lookup_id: value}`."""
    refs = parse_multi_refs(template)
    by_lookup: dict[str, str] = {}
    for ref in refs:
        if ref.lookup_id in secrets_map:
            by_lookup[ref.lookup_id] = secrets_map[ref.lookup_id]
        elif ref.leaf_key in secrets_map:
            by_lookup[ref.lookup_id] = secrets_map[ref.leaf_key]
    return render_multi(template, refs, by_lookup, allow_empty_fallback)


def write_atomic_if_changed(path: Path, content: str, file_mode: int) -> bool:
    """Write atomically inside target dir ONLY if SHA-256 changed."""
    new_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    if path.is_file():
        try:
            old_hash = hashlib.sha256(path.read_bytes()).hexdigest()
            cur_mode = path.stat().st_mode & 0o777
            if old_hash == new_hash and cur_mode == file_mode:
                return False
        except OSError:
            pass

    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp",
        dir=str(path.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.chmod(tmp_name, file_mode)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return True


def resolve_file_secrets(
    args: argparse.Namespace,
    src_file: Path,
    cached_session: ProviderSession | str | None = None,
) -> tuple[str, dict[str, str], int, ProviderSession]:
    """Return `(template, resolved_map, unresolved_count, active_session)`."""
    session = (
        cached_session
        if isinstance(cached_session, ProviderSession)
        else ProviderSession(infisical_token=cached_session)
    )
    # Clear short-lived per-cycle Bitwarden list cache while retaining auth tokens
    session.bws_cache.clear()

    template = src_file.read_text(encoding="utf-8")
    refs = parse_multi_refs(template)
    if not refs:
        return template, {}, 0, session

    fallback = load_fallback_map(args.fallback_file)
    secrets_map: dict[str, str] = {}
    unresolved = 0

    # Also detect `ENV_VAR=provider://...` assignment name for exact fallback matching
    line_var_by_offset: dict[int, str] = {}
    off = 0
    for raw_line in template.splitlines(keepends=True):
        s_line = raw_line.strip()
        if s_line and not s_line.startswith("#") and "=" in raw_line:
            lhs, _, _ = raw_line.partition("=")
            rhs_start = off + len(lhs) + 1
            line_var_by_offset[rhs_start] = lhs.strip()
        off += len(raw_line)

    for ref in refs:
        val = _resolve_single_ref(args, ref, session)
        env_var_name = ""
        for rhs_off, lhs_name in line_var_by_offset.items():
            if rhs_off <= ref.span[0] <= rhs_off + 256:
                env_var_name = lhs_name

        if val is not None:
            secrets_map[ref.lookup_id] = val
            secrets_map.setdefault(ref.leaf_key, val)
        elif env_var_name and env_var_name in fallback:
            fb_val = fallback[env_var_name]
            secrets_map[ref.lookup_id] = fb_val
            secrets_map.setdefault(ref.leaf_key, fb_val)
        elif ref.leaf_key in fallback:
            fb_val = fallback[ref.leaf_key]
            secrets_map[ref.lookup_id] = fb_val
            secrets_map.setdefault(ref.leaf_key, fb_val)
        else:
            unresolved += 1
            print(
                f"  [shim:{ref.scheme}] unresolved {ref.folder_path or ref.authority}/{ref.leaf_key}",
                file=sys.stderr,
            )

    return template, secrets_map, unresolved, session


def process_once(
    args: argparse.Namespace,
    src_file: Path,
    dst_dir: Path,
    cached_session: ProviderSession | str | None = None,
) -> tuple[int, ProviderSession]:
    """Process one template file. Returns `(unresolved_count, active_session)`."""
    template, secrets_map, unresolved, active_session = resolve_file_secrets(
        args, src_file, cached_session
    )
    refs = parse_multi_refs(template)
    if args.verify_keys:
        total = len(refs)
        schemes_used = sorted({r.scheme for r in refs})
        print(
            f"  [shim] verify {src_file.name}: {total - unresolved}/{total} resolved (schemes={','.join(schemes_used) or 'none'})",
            file=sys.stderr,
        )
        return unresolved, active_session

    if unresolved > 0 and not args.allow_offline:
        raise RuntimeError(
            f"{unresolved} unresolved secret(s) in {src_file.name} with LOCKET_ALLOW_OFFLINE=false"
        )

    out_file = dst_dir / src_file.name
    resolved_text = render_multi(
        template, refs, secrets_map, allow_empty_fallback=args.allow_offline
    )
    wrote = write_atomic_if_changed(out_file, resolved_text, args.file_mode)
    if wrote:
        print(
            f"  [shim] wrote {out_file} ({len(refs) - unresolved} ref(s), mode={oct(args.file_mode)})",
            file=sys.stderr,
        )
    return unresolved, active_session


def run_exec_mode(args: argparse.Namespace, files: list[Path], exec_cmd: list[str]) -> int:
    """Resolve templates in memory and `os.execvpe` child command without touching disk."""
    if not exec_cmd:
        print("  [shim] error: --mode=exec requires `-- <command> [args...]`", file=sys.stderr)
        return 64
    session = ProviderSession()
    child_env = dict(os.environ)
    for f in files:
        if not f.exists():
            continue
        template, secrets_map, unresolved, session = resolve_file_secrets(args, f, session)
        if unresolved > 0 and not args.allow_offline:
            print(
                f"  [shim] error: {unresolved} unresolved secret(s) in {f.name} before exec",
                file=sys.stderr,
            )
            return 1
        rendered = render_multi(
            template, parse_multi_refs(template), secrets_map, allow_empty_fallback=args.allow_offline
        )
        for raw_line in rendered.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            child_env[k.strip()] = v.strip()
    os.execvpe(exec_cmd[0], exec_cmd, child_env)
    return 0


def run_healthcheck(dst_dir: Path) -> int:
    """Read-only healthcheck compatible with `/locket healthcheck`."""
    target = dst_dir / "secrets.env"
    if not target.exists():
        rendered = list(dst_dir.glob("*.env"))
        if not rendered:
            print(f"unhealthy: {target} not yet written", file=sys.stderr)
            return 1
        target = rendered[0]
    if target.stat().st_size == 0:
        print(f"unhealthy: {target} is empty", file=sys.stderr)
        return 1
    return 0


def _parse_octal_mode(raw: str) -> int:
    s = raw.strip().lower()
    if s.startswith("0o"):
        s = s[2:]
    return int(s, 8)


def _secret_mtimes(args: argparse.Namespace) -> tuple[float, ...]:
    specs = (
        args.client_secret_spec,
        args.openbao_token_spec,
        args.openbao_secret_id_spec,
        args.openbao_jwt_spec,
        args.bws_token_spec,
        args.op_connect_token_spec,
        args.op_sa_token_spec,
    )
    return tuple(read_secret_spec(s)[1] for s in specs)


def parse_env_args(argv: list[str] | None = None) -> argparse.Namespace:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    exec_cmd: list[str] = []
    if "--" in raw_argv:
        sep = raw_argv.index("--")
        exec_cmd = raw_argv[sep + 1 :]
        raw_argv = raw_argv[:sep]

    p = argparse.ArgumentParser(description="Cianfhoghlaim Multi-Provider Locket Shim v0.4.0")
    p.add_argument(
        "subcommand",
        nargs="?",
        choices=("healthcheck", "run", "verify", "providers", "exec", None),
        default=None,
        help="Optional bpbradley/locket compatible subcommand",
    )
    p.add_argument(
        "--provider",
        default=os.environ.get("LOCKET_PROVIDER", "auto"),
        choices=(
            "auto",
            "infisical",
            "openbao",
            "vault",
            "bitwarden",
            "bws",
            "1password",
            "1password-connect",
            "1password-sa",
        ),
        help="Primary provider hint (`auto` routes every URI by scheme)",
    )
    p.add_argument(
        "--failover-providers",
        default=os.environ.get("LOCKET_FAILOVER_PROVIDERS", ""),
        help="Comma-separated ordered failover chain, e.g. `infisical,openbao`",
    )
    p.add_argument(
        "--list-providers",
        action="store_true",
        default=False,
        help="Print JSON status of all 5 Locket providers (zero secret values) and exit",
    )

    # --- 1. Infisical options ---
    p.add_argument(
        "--infisical-url",
        default=os.environ.get("INFISICAL_URL", "http://infisical-backend:8080"),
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
            os.environ.get("INFISICAL_ENV", "dev-baile"),
        ),
    )
    p.add_argument(
        "--default-path",
        "--infisical-default-path",
        dest="default_path",
        default=os.environ.get("INFISICAL_DEFAULT_PATH", "/"),
    )

    # --- 2. OpenBao / HashiCorp Vault options ---
    p.add_argument(
        "--openbao-url",
        "--vault-addr",
        dest="openbao_url",
        default=os.environ.get("OPENBAO_ADDR", os.environ.get("VAULT_ADDR", "")),
    )
    p.add_argument(
        "--openbao-mount",
        "--vault-mount",
        dest="openbao_mount",
        default=os.environ.get("OPENBAO_MOUNT", os.environ.get("VAULT_MOUNT", "secret")),
    )
    p.add_argument(
        "--openbao-namespace",
        "--vault-namespace",
        dest="openbao_namespace",
        default=os.environ.get("OPENBAO_NAMESPACE", os.environ.get("VAULT_NAMESPACE", "")),
    )
    p.add_argument(
        "--openbao-token-file",
        "--vault-token-file",
        dest="openbao_token_spec",
        default=os.environ.get(
            "OPENBAO_TOKEN_FILE",
            os.environ.get("VAULT_TOKEN_FILE", "file:/run/secrets/openbao_token"),
        ),
    )
    p.add_argument(
        "--openbao-role-id",
        "--vault-role-id",
        dest="openbao_role_id",
        default=os.environ.get("OPENBAO_ROLE_ID", os.environ.get("VAULT_ROLE_ID", "")),
    )
    p.add_argument(
        "--openbao-secret-id-file",
        "--vault-secret-id-file",
        dest="openbao_secret_id_spec",
        default=os.environ.get(
            "OPENBAO_SECRET_ID_FILE",
            os.environ.get("VAULT_SECRET_ID_FILE", "file:/run/secrets/openbao_secret_id"),
        ),
    )
    p.add_argument(
        "--openbao-jwt-role",
        dest="openbao_jwt_role",
        default=os.environ.get("OPENBAO_JWT_ROLE", ""),
    )
    p.add_argument(
        "--openbao-jwt-mount",
        dest="openbao_jwt_mount",
        default=os.environ.get("OPENBAO_JWT_MOUNT", "jwt"),
    )
    p.add_argument(
        "--openbao-jwt-file",
        dest="openbao_jwt_spec",
        default=os.environ.get("OPENBAO_JWT_FILE", "file:/run/secrets/openbao_jwt"),
    )

    # --- 3. Bitwarden Secrets Manager options ---
    p.add_argument(
        "--bws-token-file",
        "--bitwarden-access-token-file",
        dest="bws_token_spec",
        default=os.environ.get(
            "BWS_ACCESS_TOKEN_FILE",
            os.environ.get("BWS_ACCESS_TOKEN", "file:/run/secrets/bws_access_token"),
        ),
    )
    p.add_argument(
        "--bws-api-url",
        dest="bws_api_url",
        default=os.environ.get("BWS_API_URL", ""),
    )

    # --- 4 & 5. 1Password Connect & 1Password Service Account options ---
    p.add_argument(
        "--op-connect-host",
        dest="op_connect_host",
        default=os.environ.get("OP_CONNECT_HOST", ""),
    )
    p.add_argument(
        "--op-connect-token-file",
        dest="op_connect_token_spec",
        default=os.environ.get(
            "OP_CONNECT_TOKEN_FILE",
            os.environ.get("OP_CONNECT_TOKEN", "file:/run/secrets/op_connect_token"),
        ),
    )
    p.add_argument(
        "--op-service-account-token-file",
        dest="op_sa_token_spec",
        default=os.environ.get(
            "OP_SERVICE_ACCOUNT_TOKEN_FILE",
            os.environ.get(
                "OP_SERVICE_ACCOUNT_TOKEN",
                "file:/run/secrets/op_service_account_token",
            ),
        ),
    )

    # --- Runtime / Volume / Watch options ---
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
        choices=("one-shot", "oneshot", "once", "watch", "exec"),
        default=os.environ.get("LOCKET_MODE", "watch"),
    )
    p.add_argument(
        "--debounce",
        type=float,
        default=float(os.environ.get("LOCKET_DEBOUNCE", "2")),
    )
    p.add_argument(
        "--refresh-interval",
        type=float,
        default=float(os.environ.get("LOCKET_REFRESH_INTERVAL", "300")),
    )
    p.add_argument(
        "--file-mode",
        type=_parse_octal_mode,
        default=_parse_octal_mode(os.environ.get("LOCKET_FILE_MODE", "0400")),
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
        default=os.environ.get("LOCKET_ALLOW_OFFLINE", "false").lower()
        in ("1", "true", "yes"),
    )
    p.add_argument(
        "--verify-keys",
        action="store_true",
        default=False,
        help="Validate all secret references resolve without writing files",
    )
    args, _unknown = p.parse_known_args(raw_argv)
    args.exec_cmd = exec_cmd
    if args.subcommand == "verify":
        args.verify_keys = True
    elif args.subcommand == "providers":
        args.list_providers = True
    elif args.subcommand == "exec":
        args.mode = "exec"
    if args.map_spec and ":" in args.map_spec:
        src_part, dst_part = args.map_spec.split(":", 1)
        if src_part:
            args.src = src_part
        if dst_part:
            args.dst = dst_part
    if args.client_id.startswith("${"):
        args.client_id = os.environ.get("INFISICAL_CLIENT_ID", "")
    if args.project_id.startswith("${"):
        args.project_id = os.environ.get("INFISICAL_DEFAULT_PROJECT_ID", "")
    return args


def _has_any_provider_credentials(args: argparse.Namespace) -> bool:
    return any(item["configured"] for item in describe_configured_providers(args))


def main(argv: list[str] | None = None) -> int:
    args = parse_env_args(argv)
    dst = Path(args.dst)

    if args.subcommand == "healthcheck":
        return run_healthcheck(dst)

    if args.list_providers:
        print(json.dumps({"version": "0.4.0", "providers": describe_configured_providers(args)}, indent=2))
        return 0

    src = Path(args.src)
    files = sorted(src.glob("*.env")) if src.is_dir() else [src]

    # Inspect templates to see if only non-Infisical schemes are used
    schemes_needed: set[str] = set()
    for f in files:
        if f.exists():
            for ref in parse_multi_refs(f.read_text(encoding="utf-8", errors="ignore")):
                schemes_needed.add(ref.scheme)

    if not args.allow_offline:
        if "infisical" in schemes_needed and (not args.client_id or not args.project_id) and not args.failover_providers:
            print(
                "  [shim] error: INFISICAL_CLIENT_ID and INFISICAL_DEFAULT_PROJECT_ID must be set for infisical:// refs",
                file=sys.stderr,
            )
            return 78
        if not schemes_needed and not _has_any_provider_credentials(args):
            print(
                "  [shim] error: no Locket provider credentials configured (Infisical / OpenBao / Bitwarden SM / 1Password)",
                file=sys.stderr,
            )
            return 78

    if args.mode == "exec":
        return run_exec_mode(args, files, args.exec_cmd)

    if args.verify_keys or args.mode in ("one-shot", "oneshot", "once"):
        total_unresolved = 0
        sess = ProviderSession()
        for f in files:
            if f.exists():
                unres, sess = process_once(args, f, dst, sess)
                total_unresolved += unres
        return 1 if (args.verify_keys and total_unresolved > 0) else 0

    last_mtime: dict[Path, float] = {}
    last_secret_mtimes = _secret_mtimes(args)
    last_remote_poll = 0.0
    session = ProviderSession()

    while True:
        now = time.monotonic()
        cur_secret_mtimes = _secret_mtimes(args)
        secret_rotated = cur_secret_mtimes != last_secret_mtimes
        if secret_rotated:
            last_secret_mtimes = cur_secret_mtimes
            session = ProviderSession()

        due_remote = (now - last_remote_poll) >= args.refresh_interval
        current_files = sorted(src.glob("*.env")) if src.is_dir() else [src]

        for f in current_files:
            try:
                mtime = f.stat().st_mtime
            except FileNotFoundError:
                continue
            if last_mtime.get(f) != mtime or secret_rotated or due_remote:
                last_mtime[f] = mtime
                try:
                    _, session = process_once(args, f, dst, session)
                except Exception as exc:
                    session = ProviderSession()
                    print(f"  [shim] error processing {f.name}: {exc}", file=sys.stderr)

        if due_remote or secret_rotated:
            last_remote_poll = now + random.uniform(0.0, 10.0)
        time.sleep(args.debounce)


if __name__ == "__main__":
    sys.exit(main())
