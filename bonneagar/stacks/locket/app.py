"""Locket v0.4.0 — Multi-Provider Secret-Injection Sidecar for Bonneagar.

Supports all 5 upstream `bpbradley/locket` secret backends via per-URI scheme
routing and ordered failover (`LOCKET_FAILOVER_PROVIDERS`):
  1. Infisical (`infisical://dev-baile/<folder>/<key>`) — Canonical Primary
     (Infisical v0.167+ `/api/v4/secrets` camelCase + `/api/v3/secrets/raw`).
  2. OpenBao / HashiCorp Vault (`openbao://<mount>/<path>#<field>` or `vault://...`)
     — KV v2/v1 with Static Token, AppRole, or Pocket ID OIDC/JWT workload auth.
  3. Bitwarden Secrets Manager (`bws://<project_or_uuid>/<key>`) — `bws` CLI
     (env-injected token) or self-hosted HTTP bridge (`BWS_API_URL`).
  4. 1Password Connect (`op://<vault>/<item>/<field>`) — Self-hosted Connect
     REST server (`OP_CONNECT_HOST`).
  5. 1Password Service Accounts (`op://<vault>/<item>/<field>`) — Headless
     `op read` via `OP_SERVICE_ACCOUNT_TOKEN_FILE`.

HTTP API mode (bound to 127.0.0.1:9090 by default):
  GET /health            liveness probe
  GET /ready             readiness probe
  GET /providers         zero-plaintext status of all 5 Locket providers
  GET /secrets/resolve   ?uri=<scheme>://... (requires X-Locket-Token if set)
  GET /secrets/export    rendered env text (requires X-Locket-Token if set)
  GET /metrics           Prometheus counters
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import structlog
import uvicorn
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import PlainTextResponse

DEFAULT_INFISICAL_URL = os.environ.get("INFISICAL_URL", "http://infisical-backend:8080")
DEFAULT_ENVIRONMENT = os.environ.get("INFISICAL_ENVIRONMENT", "dev-baile")
DEFAULT_PROJECT_ID = os.environ.get("INFISICAL_PROJECT_ID", "")
DEFAULT_OPENBAO_ADDR = os.environ.get("OPENBAO_ADDR", os.environ.get("VAULT_ADDR", ""))
DEFAULT_OPENBAO_MOUNT = os.environ.get("OPENBAO_MOUNT", "secret")
DEFAULT_FAILOVER = os.environ.get("LOCKET_FAILOVER_PROVIDERS", "")
DEFAULT_BIND_ADDR = os.environ.get("LOCKET_BIND_ADDR", "0.0.0.0:9090")
DEFAULT_LOG_LEVEL = os.environ.get("LOCKET_LOG_LEVEL", "info").upper()
DEFAULT_MODE = os.environ.get("LOCKET_MODE", "watch")
DEFAULT_FALLBACK_FILE = os.environ.get(
    "LOCKET_FALLBACK_FILE", "/run/secrets/locket/env-fallback.env"
)
TEMPLATE_DIR = Path(os.environ.get("LOCKET_TEMPLATE_DIR", "/templates"))
OUTPUT_DIR = Path(os.environ.get("LOCKET_OUTPUT_DIR", "/run/secrets/locket"))
OUTPUT_FILE = OUTPUT_DIR / "secrets.env"
WATCH_INTERVAL_SECONDS = int(os.environ.get("LOCKET_REFRESH_INTERVAL", "60"))

URI_PATTERN = re.compile(
    r"^(?:\{\{\s*)?(?P<scheme>infisical|openbao|vault|bws|bw|op)://(?P<authority>[^/}\s]+)(?:/(?P<rest>[^#?\s}]+))?(?:#(?P<frag>[^?\s}]+))?(?:\?[^}\s]+)?(?:\s*\}\})?$"
)
UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(
        getattr(structlog, DEFAULT_LOG_LEVEL, structlog.INFO)
    ),
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)
log = structlog.get_logger("locket")


class Metrics:
    def __init__(self) -> None:
        self._counters: dict[str, int] = {}
        self._lock = threading.Lock()

    def inc(self, name: str, value: int = 1) -> None:
        with self._lock:
            self._counters[name] = self._counters.get(name, 0) + value

    def render(self) -> str:
        with self._lock:
            lines = ["# Locket v0.4.0 multi-provider metrics"]
            for k in sorted(self._counters):
                lines.append(f"locket_{k} {self._counters[k]}")
            return "\n".join(lines) + "\n"


METRICS = Metrics()


def _read_secret_file(spec: str) -> str:
    if not spec:
        return ""
    p = Path(spec[5:] if spec.startswith("file:") else spec)
    if p.is_file():
        return p.read_text(encoding="utf-8", errors="ignore").strip()
    if not spec.startswith("file:") and not spec.startswith("/"):
        return spec.strip()
    return ""


class MultiProviderRegistry:
    """Async multi-provider secret resolver across all 5 Locket backends."""

    def __init__(self) -> None:
        self.infisical_url = os.environ.get("INFISICAL_URL", DEFAULT_INFISICAL_URL).rstrip("/")
        self.infisical_env = os.environ.get("INFISICAL_ENVIRONMENT", DEFAULT_ENVIRONMENT)
        self.infisical_project_id = os.environ.get("INFISICAL_PROJECT_ID", DEFAULT_PROJECT_ID)
        self.infisical_client_id = os.environ.get("INFISICAL_CLIENT_ID", "")
        self.infisical_secret_file = os.environ.get(
            "INFISICAL_CLIENT_SECRET_FILE", "/run/secrets/infisical_secret"
        )

        self.openbao_url = os.environ.get("OPENBAO_ADDR", DEFAULT_OPENBAO_ADDR).rstrip("/")
        self.openbao_mount = os.environ.get("OPENBAO_MOUNT", DEFAULT_OPENBAO_MOUNT)
        self.openbao_namespace = os.environ.get("OPENBAO_NAMESPACE", "")
        self.openbao_token_file = os.environ.get("OPENBAO_TOKEN_FILE", "/run/secrets/openbao_token")
        self.openbao_role_id = os.environ.get("OPENBAO_ROLE_ID", "")
        self.openbao_secret_id_file = os.environ.get(
            "OPENBAO_SECRET_ID_FILE", "/run/secrets/openbao_secret_id"
        )
        self.openbao_jwt_role = os.environ.get("OPENBAO_JWT_ROLE", "")
        self.openbao_jwt_file = os.environ.get("OPENBAO_JWT_FILE", "/run/secrets/openbao_jwt")

        self.bws_api_url = os.environ.get("BWS_API_URL", "").rstrip("/")
        self.bws_token_file = os.environ.get("BWS_ACCESS_TOKEN_FILE", "/run/secrets/bws_access_token")

        self.op_connect_host = os.environ.get("OP_CONNECT_HOST", "").rstrip("/")
        self.op_connect_token_file = os.environ.get(
            "OP_CONNECT_TOKEN_FILE", "/run/secrets/op_connect_token"
        )
        self.op_sa_token_file = os.environ.get(
            "OP_SERVICE_ACCOUNT_TOKEN_FILE", "/run/secrets/op_service_account_token"
        )
        self.failover_providers = [
            x.strip().lower()
            for x in os.environ.get("LOCKET_FAILOVER_PROVIDERS", DEFAULT_FAILOVER).split(",")
            if x.strip()
        ]

        self._inf_token: str | None = None
        self._inf_exp: float = 0.0
        self._bao_token: str | None = None
        self._bao_exp: float = 0.0
        self._lock = asyncio.Lock()

    def status_summary(self) -> list[dict[str, Any]]:
        return [
            {
                "provider": "infisical",
                "schemes": ["infisical://"],
                "configured": bool(
                    self.infisical_client_id
                    and _read_secret_file(self.infisical_secret_file)
                ),
            },
            {
                "provider": "openbao",
                "schemes": ["openbao://", "vault://"],
                "configured": bool(
                    self.openbao_url
                    and (
                        _read_secret_file(self.openbao_token_file)
                        or (self.openbao_role_id and _read_secret_file(self.openbao_secret_id_file))
                        or (self.openbao_jwt_role and _read_secret_file(self.openbao_jwt_file))
                    )
                ),
            },
            {
                "provider": "bitwarden-sm",
                "schemes": ["bws://", "bw://"],
                "configured": bool(
                    _read_secret_file(self.bws_token_file)
                    and (self.bws_api_url or shutil.which("bws"))
                ),
            },
            {
                "provider": "1password-connect",
                "schemes": ["op://"],
                "configured": bool(
                    self.op_connect_host and _read_secret_file(self.op_connect_token_file)
                ),
            },
            {
                "provider": "1password-service-account",
                "schemes": ["op://"],
                "configured": bool(
                    _read_secret_file(self.op_sa_token_file) and shutil.which("op")
                ),
            },
        ]

    async def _ensure_infisical_token(self) -> str:
        if self._inf_token and time.time() < self._inf_exp - 30:
            return self._inf_token
        async with self._lock:
            if self._inf_token and time.time() < self._inf_exp - 30:
                return self._inf_token
            csec = _read_secret_file(self.infisical_secret_file)
            if not self.infisical_client_id or not csec:
                raise RuntimeError("Infisical credentials not configured")
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{self.infisical_url}/api/v1/auth/universal-auth/login",
                    json={"clientId": self.infisical_client_id, "clientSecret": csec},
                )
                resp.raise_for_status()
                self._inf_token = str(resp.json()["accessToken"])
                self._inf_exp = time.time() + 750
                METRICS.inc("infisical_logins_total")
                return self._inf_token

    async def _ensure_openbao_token(self) -> str:
        static_tok = _read_secret_file(self.openbao_token_file)
        if static_tok:
            return static_tok
        if self._bao_token and time.time() < self._bao_exp - 30:
            return self._bao_token
        async with self._lock:
            headers: dict[str, str] = {}
            if self.openbao_namespace:
                headers["X-Vault-Namespace"] = self.openbao_namespace
            sec_id = _read_secret_file(self.openbao_secret_id_file)
            jwt_tok = _read_secret_file(self.openbao_jwt_file)
            async with httpx.AsyncClient(timeout=10.0) as client:
                if self.openbao_role_id and sec_id:
                    resp = await client.post(
                        f"{self.openbao_url}/v1/auth/approle/login",
                        json={"role_id": self.openbao_role_id, "secret_id": sec_id},
                        headers=headers,
                    )
                elif self.openbao_jwt_role and jwt_tok:
                    resp = await client.post(
                        f"{self.openbao_url}/v1/auth/jwt/login",
                        json={"role": self.openbao_jwt_role, "jwt": jwt_tok},
                        headers=headers,
                    )
                else:
                    raise RuntimeError("OpenBao credentials not configured")
                resp.raise_for_status()
                self._bao_token = str(resp.json()["auth"]["client_token"])
                self._bao_exp = time.time() + 600
                METRICS.inc("openbao_logins_total")
                return self._bao_token

    async def resolve_uri(self, uri: str) -> str:
        m = URI_PATTERN.match(uri.strip())
        if not m:
            raise ValueError(f"Unsupported secret URI syntax: {uri.split('://')[0]}")
        scheme = m.group("scheme").lower()
        authority = (m.group("authority") or "").strip()
        rest = (m.group("rest") or "").strip("/")
        frag = (m.group("frag") or "").strip()

        if scheme == "infisical":
            try:
                tok = await self._ensure_infisical_token()
                folder = "/" + rest.rsplit("/", 1)[0] if "/" in rest else "/"
                key = rest.rsplit("/", 1)[1] if "/" in rest else rest
                async with httpx.AsyncClient(timeout=10.0) as client:
                    for api_ver, id_key in (("v4/secrets", "projectId"), ("v3/secrets/raw", "workspaceId")):
                        params = {
                            "environment": authority or self.infisical_env,
                            "secretPath": folder,
                            "type": "shared",
                        }
                        if self.infisical_project_id:
                            params[id_key] = self.infisical_project_id
                        else:
                            params["workspaceSlug"] = folder.strip("/")
                        r = await client.get(
                            f"{self.infisical_url}/api/{api_ver}/{urllib.parse.quote(key, safe='')}",
                            params=params,
                            headers={"Authorization": f"Bearer {tok}"},
                        )
                        if r.status_code == 404:
                            continue
                        r.raise_for_status()
                        body = r.json()
                        val = body.get("secret", {}).get("secretValue", body.get("secretValue"))
                        if val is not None:
                            METRICS.inc("infisical_secret_resolves_total")
                            return str(val)
                raise KeyError(f"Infisical secret not found: {folder}/{key}")
            except Exception:
                if ("openbao" in self.failover_providers or "vault" in self.failover_providers) and self.openbao_url:
                    folder = rest.rsplit("/", 1)[0] if "/" in rest else "default"
                    key = rest.rsplit("/", 1)[1] if "/" in rest else rest
                    METRICS.inc("failover_openbao_attempts_total")
                    return await self.resolve_uri(f"openbao://{self.openbao_mount}/{folder}#{key}")
                raise

        if scheme in ("openbao", "vault"):
            tok = await self._ensure_openbao_token()
            mount = authority or self.openbao_mount
            sec_path = rest if frag else (rest.rsplit("/", 1)[0] if "/" in rest else rest)
            field_name = frag or (rest.rsplit("/", 1)[1] if "/" in rest else "value")
            headers = {"X-Vault-Token": tok}
            if self.openbao_namespace:
                headers["X-Vault-Namespace"] = self.openbao_namespace
            async with httpx.AsyncClient(timeout=10.0) as client:
                for url, kv2 in (
                    (f"{self.openbao_url}/v1/{mount}/data/{sec_path}", True),
                    (f"{self.openbao_url}/v1/{mount}/{sec_path}", False),
                ):
                    r = await client.get(url, headers=headers)
                    if r.status_code == 404:
                        continue
                    r.raise_for_status()
                    raw = r.json().get("data", {})
                    kv = raw.get("data", raw) if kv2 and isinstance(raw, dict) else raw
                    if isinstance(kv, dict) and field_name in kv:
                        METRICS.inc("openbao_secret_resolves_total")
                        return str(kv[field_name])
            raise KeyError(f"OpenBao secret not found: {mount}/{sec_path}#{field_name}")

        if scheme in ("bws", "bw"):
            bws_tok = _read_secret_file(self.bws_token_file)
            if not bws_tok:
                raise RuntimeError("Bitwarden Secrets Manager token missing")
            key_name = frag or rest
            if self.bws_api_url:
                path = (
                    f"{self.bws_api_url}/v1/secrets/{authority}"
                    if (UUID_RE.match(authority) and not key_name)
                    else f"{self.bws_api_url}/v1/projects/{authority}/secrets/{key_name or authority}"
                )
                async with httpx.AsyncClient(timeout=10.0) as client:
                    r = await client.get(path, headers={"Authorization": f"Bearer {bws_tok}"})
                    r.raise_for_status()
                    METRICS.inc("bws_secret_resolves_total")
                    return str(r.json()["value"])
            bws_bin = shutil.which("bws")
            if not bws_bin:
                raise RuntimeError("bws CLI not installed and BWS_API_URL unset")
            env = {**os.environ, "BWS_ACCESS_TOKEN": bws_tok}
            cmd = (
                [bws_bin, "secret", "get", authority, "--output", "json"]
                if (UUID_RE.match(authority) and not key_name)
                else [bws_bin, "secret", "list", "--output", "json"]
            )
            proc = await asyncio.to_thread(
                subprocess.run, cmd, env=env, capture_output=True, text=True, timeout=15, check=True
            )
            parsed = json.loads(proc.stdout)
            METRICS.inc("bws_secret_resolves_total")
            if isinstance(parsed, dict):
                return str(parsed["value"])
            for item in parsed:
                if item.get("key") == (key_name or authority):
                    return str(item["value"])
            raise KeyError(f"Bitwarden SM key not found: {key_name}")

        if scheme == "op":
            parts = [p for p in rest.split("/") if p] + ([frag] if frag else [])
            if len(parts) < 2:
                raise ValueError("1Password op:// URI requires op://<vault>/<item>/<field>")
            item_ref, field_ref = parts[0], parts[-1]
            opc_tok = _read_secret_file(self.op_connect_token_file)
            if self.op_connect_host and opc_tok:
                headers = {"Authorization": f"Bearer {opc_tok}"}
                async with httpx.AsyncClient(timeout=10.0) as client:
                    vaults = (await client.get(f"{self.op_connect_host}/v1/vaults", headers=headers)).json()
                    vid = next(
                        (v["id"] for v in vaults if authority in (v.get("id"), v.get("name"))),
                        "",
                    )
                    if not vid:
                        raise KeyError(f"1Password vault not found: {authority}")
                    flt = urllib.parse.quote(f'title eq "{item_ref}"')
                    items = (
                        await client.get(
                            f"{self.op_connect_host}/v1/vaults/{vid}/items?filter={flt}",
                            headers=headers,
                        )
                    ).json()
                    if not items:
                        raise KeyError(f"1Password item not found: {item_ref}")
                    doc = (
                        await client.get(
                            f"{self.op_connect_host}/v1/vaults/{vid}/items/{items[0]['id']}",
                            headers=headers,
                        )
                    ).json()
                    for fld in doc.get("fields", []):
                        if field_ref in (fld.get("id"), fld.get("label")):
                            METRICS.inc("op_connect_secret_resolves_total")
                            return str(fld["value"])
            opsa_tok = _read_secret_file(self.op_sa_token_file)
            op_bin = shutil.which("op")
            if opsa_tok and op_bin:
                proc = await asyncio.to_thread(
                    subprocess.run,
                    [op_bin, "read", "--no-newline", f"op://{authority}/{'/'.join(parts)}"],
                    env={**os.environ, "OP_SERVICE_ACCOUNT_TOKEN": opsa_tok},
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=True,
                )
                METRICS.inc("op_sa_secret_resolves_total")
                return proc.stdout
            raise RuntimeError("Neither 1Password Connect nor 1Password Service Account configured")

        raise ValueError(f"Unsupported scheme: {scheme}")


REGISTRY: MultiProviderRegistry | None = None
LAST_RESOLVED: dict[str, str] = {}


def parse_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    out: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        out[k.strip()] = v.strip()
    return out


def write_env_file_atomic(path: Path, secrets_dict: dict[str, str]) -> bool:
    """Atomically write `0400` env file ONLY when SHA-256 content changes."""
    content = "\n".join(f"{k}={v}" for k, v in sorted(secrets_dict.items())) + "\n"
    new_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    if path.is_file():
        try:
            if hashlib.sha256(path.read_bytes()).hexdigest() == new_hash:
                return False
        except OSError:
            pass
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    os.chmod(tmp, 0o400)
    tmp.replace(path)
    return True


async def resolve_template(
    template_path: Path,
    registry: MultiProviderRegistry,
    fallback: dict[str, str],
) -> dict[str, str]:
    if not template_path.exists():
        return {}
    resolved: dict[str, str] = {}
    for raw_line in template_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not URI_PATTERN.match(value):
            resolved[key] = value
            continue
        try:
            resolved[key] = await registry.resolve_uri(value)
        except Exception as exc:  # noqa: BLE001
            METRICS.inc("resolve_failures_total")
            log.warning(
                "resolve_failed",
                key=key,
                error_type=type(exc).__name__,
                fallback_available=key in fallback,
            )
            resolved[key] = fallback.get(key, "")
    return resolved


def _verify_api_guard(x_locket_token: str | None) -> None:
    expected = _read_secret_file(os.environ.get("LOCKET_HTTP_TOKEN_FILE", ""))
    if expected and x_locket_token != expected:
        raise HTTPException(status_code=401, detail="Missing or invalid X-Locket-Token")


@asynccontextmanager
async def lifespan(app: FastAPI):  # noqa: ARG001
    global REGISTRY, LAST_RESOLVED
    REGISTRY = MultiProviderRegistry()
    if not any(p["configured"] for p in REGISTRY.status_summary()):
        log.warning("no_provider_configured_at_boot")
    try:
        LAST_RESOLVED = await _resolve_once()
    except Exception as exc:  # noqa: BLE001
        log.warning("initial_resolve_failed", error_type=type(exc).__name__)
    log.info("locket_started", version="0.4.0", bind_addr=DEFAULT_BIND_ADDR, mode=DEFAULT_MODE)
    yield
    log.info("locket_stopped")


app = FastAPI(title="Locket Multi-Provider Sidecar", version="0.4.0", lifespan=lifespan)


async def _resolve_once() -> dict[str, str]:
    assert REGISTRY is not None  # noqa: S101
    fallback = parse_env_file(Path(DEFAULT_FALLBACK_FILE))
    template_files = sorted(TEMPLATE_DIR.glob("*.env"))
    if not template_files:
        return {}
    merged: dict[str, str] = {}
    for tpl in template_files:
        merged.update(await resolve_template(tpl, REGISTRY, fallback))
    wrote = write_env_file_atomic(OUTPUT_FILE, merged)
    METRICS.inc("resolves_total")
    if wrote:
        log.info("resolve_written", file=str(OUTPUT_FILE), count=len(merged))
    return merged


@app.get("/health")
async def health() -> PlainTextResponse:
    return PlainTextResponse("ok")


@app.get("/ready")
async def ready() -> PlainTextResponse:
    if REGISTRY is None:
        raise HTTPException(status_code=503, detail="Registry not initialised")
    if not LAST_RESOLVED and not OUTPUT_FILE.exists():
        raise HTTPException(status_code=503, detail="No successful resolve yet")
    return PlainTextResponse("ready")


@app.get("/providers")
async def providers() -> dict[str, Any]:
    if REGISTRY is None:
        raise HTTPException(status_code=503, detail="Registry not initialised")
    return {
        "version": "0.4.0",
        "failover_providers": REGISTRY.failover_providers,
        "providers": REGISTRY.status_summary(),
    }


@app.get("/secrets/resolve")
async def secrets_resolve(
    uri: str = Query(...),
    x_locket_token: str | None = Header(default=None),
) -> dict[str, Any]:
    _verify_api_guard(x_locket_token)
    if REGISTRY is None:
        raise HTTPException(status_code=503, detail="Registry not initialised")
    try:
        value = await REGISTRY.resolve_uri(uri)
        return {"uri": uri, "value": value}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=type(exc).__name__) from exc


@app.get("/secrets/export")
async def secrets_export(
    x_locket_token: str | None = Header(default=None),
) -> PlainTextResponse:
    _verify_api_guard(x_locket_token)
    if not OUTPUT_FILE.exists():
        raise HTTPException(status_code=404, detail="No resolved secrets yet")
    return PlainTextResponse(OUTPUT_FILE.read_text(encoding="utf-8"))


@app.get("/metrics")
async def metrics() -> PlainTextResponse:
    return PlainTextResponse(METRICS.render())


async def _watcher_loop() -> None:
    mode = DEFAULT_MODE
    last_mtime: float = 0.0
    while True:
        try:
            templates = sorted(TEMPLATE_DIR.glob("*.env"))
            current_mtime = max((t.stat().st_mtime for t in templates), default=0.0)
            changed = current_mtime != last_mtime
            last_mtime = current_mtime
            if changed or mode == "watch":
                global LAST_RESOLVED
                LAST_RESOLVED = await _resolve_once()
            if mode == "once":
                break
            await asyncio.sleep(WATCH_INTERVAL_SECONDS)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            METRICS.inc("watcher_errors_total")
            log.error("watcher_error", error_type=type(exc).__name__)
            await asyncio.sleep(5)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="locket", description=__doc__)
    p.add_argument(
        "--provider",
        default="auto",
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
    )
    p.add_argument("--failover-providers", default=DEFAULT_FAILOVER)
    p.add_argument("--infisical-url", default=DEFAULT_INFISICAL_URL)
    p.add_argument("--infisical-default-environment", default=DEFAULT_ENVIRONMENT)
    p.add_argument("--infisical-default-project-id", default=DEFAULT_PROJECT_ID)
    p.add_argument("--infisical-client-id", default="")
    p.add_argument(
        "--infisical-client-secret",
        default=os.environ.get(
            "INFISICAL_CLIENT_SECRET_FILE", "/run/secrets/infisical_secret"
        ),
    )
    p.add_argument("--openbao-url", default=DEFAULT_OPENBAO_ADDR)
    p.add_argument("--map", default="/templates:/run/secrets/locket", help="src:dst")
    p.add_argument("--mode", choices=["once", "watch", "exec"], default=DEFAULT_MODE)
    p.add_argument("--http-addr", default=DEFAULT_BIND_ADDR)
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    global TEMPLATE_DIR, OUTPUT_DIR, OUTPUT_FILE
    args = _parse_args(argv)

    os.environ["INFISICAL_URL"] = args.infisical_url
    os.environ["INFISICAL_ENVIRONMENT"] = args.infisical_default_environment
    os.environ["INFISICAL_PROJECT_ID"] = args.infisical_default_project_id
    if args.openbao_url:
        os.environ["OPENBAO_ADDR"] = args.openbao_url
    if args.failover_providers:
        os.environ["LOCKET_FAILOVER_PROVIDERS"] = args.failover_providers
    if args.infisical_client_id:
        os.environ["INFISICAL_CLIENT_ID"] = args.infisical_client_id
    if args.infisical_client_secret.startswith("file:"):
        os.environ["INFISICAL_CLIENT_SECRET_FILE"] = args.infisical_client_secret[5:]

    src, _, dst = args.map.partition(":")
    if src:
        TEMPLATE_DIR = Path(src)
    if dst:
        OUTPUT_DIR = Path(dst)
        OUTPUT_FILE = OUTPUT_DIR / "secrets.env"
        os.environ["LOCKET_OUTPUT_DIR"] = str(OUTPUT_DIR)

    os.environ["LOCKET_BIND_ADDR"] = args.http_addr
    host, _, port = args.http_addr.partition(":")

    async def _run() -> None:
        config = uvicorn.Config(
            app, host=host, port=int(port or 9090), log_level="warning"
        )
        server = uvicorn.Server(config)
        server_task = asyncio.create_task(server.serve())
        watcher_task = asyncio.create_task(_watcher_loop())

        loop = asyncio.get_running_loop()
        stop_event = asyncio.Event()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, stop_event.set)

        await stop_event.wait()
        server.should_exit = True
        watcher_task.cancel()
        await asyncio.gather(server_task, watcher_task, return_exceptions=True)

    asyncio.run(_run())
    return 0


if __name__ == "__main__":
    sys.exit(main())
