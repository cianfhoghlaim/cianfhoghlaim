#!/usr/bin/env python3
"""
bonneagar/scripts/remediate-sidecars.py

Audits and remediates `bonneagar/stacks/**/sidecar.yaml` files:
  1. Replaces leftover `main-service:` placeholder keys with the primary
     application service name parsed from the sibling `compose.yaml`.
  2. Fixes `$${INFISICAL_CLIENT_ID}` and `$${INFISICAL_SECRET_FILE}` literal
     double-dollar escapes -> single-dollar Compose interpolation with safe
     local-dev defaults (`~/.locket/infisical_secret`, `host.docker.internal:8081`).
  3. Injects canonical `INFISICAL_URL`, `INFISICAL_DEFAULT_PROJECT_ID`,
     `INFISICAL_DEFAULT_ENVIRONMENT`, and `INFISICAL_DEFAULT_PATH` env vars
     into `locket:` services so both `bpbradley/locket:v0.18.0-rc.1-infisical`
     and `ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2` resolve cleanly.
  4. Fixes unguarded `${INFISICAL_FALLBACK_FILE}:...` volume mounts to
     `${INFISICAL_FALLBACK_FILE:-/dev/null}:...`.
  5. Upgrades healthchecks to the zero-churn read-only probe
     `["CMD-SHELL", "test -s /run/secrets/locket/secrets.env"]` and updates
     `stack-secrets` tmpfs permissions from `mode=700` to `mode=755` so
     non-65532 containers (e.g. PUID=1000) can read `/run/secrets/locket/secrets.env`.

Usage:
  python3 bonneagar/scripts/remediate-sidecars.py --check   # exit 1 if drift
  python3 bonneagar/scripts/remediate-sidecars.py           # apply fixes
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
BONNEAGAR_DIR = SCRIPT_DIR.parent
STACKS_DIR = BONNEAGAR_DIR / "stacks"

DEFAULT_SECRET_PATH = "${LOCKET_SECRET_FILE:-~/.locket/infisical_secret}"
DEFAULT_PROJECT_ID = "${INFISICAL_PROJECT_ID:-0475b198-2eca-4a20-8b89-e5550db8ac1b}"
TARGET_LOCKET_IMAGE = "${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.4.0}"
ALLOWED_LOCKET_IMAGES = {
    "${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2}",
    "${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.3.0}",
    "${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.4.0}",
}

INFRA_AUX_SERVICES = {
    "locket",
    "postgres",
    "db",
    "redis",
    "dragonfly",
    "valkey",
    "ferretdb",
    "gluetun",
}


def primary_service_from_compose(compose_path: Path, stack_name: str) -> str | None:
    if not compose_path.is_file():
        return None
    try:
        doc = yaml.safe_load(compose_path.read_text()) or {}
    except Exception:
        return None
    services = doc.get("services")
    if not isinstance(services, dict) or not services:
        return None
    keys = [str(k) for k in services]
    for candidate in (stack_name, stack_name.lower(), "app", "web", "server", "backend", "core"):
        if candidate in services:
            return candidate
    non_aux = [k for k in keys if k.lower() not in INFRA_AUX_SERVICES and not k.endswith("-init")]
    return non_aux[0] if non_aux else keys[0]


def normalize_env_dict(env_val: Any) -> dict[str, Any]:
    if isinstance(env_val, dict):
        return dict(env_val)
    if isinstance(env_val, list):
        out: dict[str, Any] = {}
        for item in env_val:
            s = str(item)
            if "=" in s:
                k, _, v = s.partition("=")
                out[k.strip()] = v.strip()
        return out
    return {}


def remediate_sidecar_file(sidecar_path: Path) -> tuple[bool, list[str], str]:
    """Return (changed, reasons, new_text)."""
    raw = sidecar_path.read_text()
    try:
        doc = yaml.safe_load(raw)
    except Exception as e:
        return False, [f"yaml-parse-error: {e}"], raw

    if not isinstance(doc, dict) or not isinstance(doc.get("services"), dict):
        return False, [], raw

    stack_dir = sidecar_path.parent
    stack_name = stack_dir.name
    compose_path = stack_dir / "compose.yaml"
    reasons: list[str] = []
    services: dict[str, Any] = doc["services"]

    # 1. Replace placeholder `main-service`
    if "main-service" in services:
        primary = primary_service_from_compose(compose_path, stack_name)
        if primary and primary != "main-service":
            main_cfg = services.pop("main-service")
            if primary in services and isinstance(services[primary], dict) and isinstance(main_cfg, dict):
                merged = dict(main_cfg)
                merged.update(services[primary])
                services[primary] = merged
            else:
                services[primary] = main_cfg
            reasons.append(f"main-service->{primary}")

    # 2. Remediate `locket` service block
    locket = services.get("locket")
    if isinstance(locket, dict):
        img = str(locket.get("image", ""))
        if ("locket-shim" in img or "bpbradley/locket" in img) and img not in ALLOWED_LOCKET_IMAGES:
            locket["image"] = TARGET_LOCKET_IMAGE
            reasons.append("image->LOCKET_IMAGE(v0.4.0)")

        env_map = normalize_env_dict(locket.get("environment"))
        is_v04 = "0.4.0" in str(locket.get("image", ""))
        desired_defaults = {
            "LOCKET_FALLBACK_FILE": "/run/secrets/locket/env-fallback.env",
            "INFISICAL_URL": "${INFISICAL_URL:-http://host.docker.internal:8081}",
            "INFISICAL_CLIENT_ID": "${INFISICAL_CLIENT_ID:-}",
            "INFISICAL_DEFAULT_PROJECT_ID": DEFAULT_PROJECT_ID,
            "INFISICAL_DEFAULT_ENVIRONMENT": "${INFISICAL_ENV:-dev}",
            "INFISICAL_DEFAULT_PATH": f"/{stack_name.lower()}",
            "LOCKET_MODE": "${LOCKET_MODE:-watch}",
            "LOCKET_ALLOW_OFFLINE": "${LOCKET_ALLOW_OFFLINE:-true}",
        }
        if is_v04:
            desired_defaults["LOCKET_FAILOVER_PROVIDERS"] = "${LOCKET_FAILOVER_PROVIDERS:-infisical}"
        for k, v in desired_defaults.items():
            cur = str(env_map.get(k, ""))
            if k not in env_map or "$$" in cur:
                env_map[k] = v
                reasons.append(f"env:{k}")
        locket["environment"] = env_map

        # Clean command block
        cmd = locket.get("command")
        desired_cmd = ["--mode=${LOCKET_MODE:-watch}"]
        if cmd != desired_cmd:
            if isinstance(cmd, list) and any(
                "--provider=infisical" in str(x) or "$$" in str(x) or "one-shot" in str(x)
                for x in cmd
            ):
                locket["command"] = desired_cmd
                reasons.append("command->--mode=${LOCKET_MODE:-watch}")
            elif cmd is None:
                locket["command"] = desired_cmd
                reasons.append("command->default")

        # Fix volumes (`${INFISICAL_FALLBACK_FILE}:...` -> `${INFISICAL_FALLBACK_FILE:-/dev/null}:...`)
        vols = locket.get("volumes")
        if isinstance(vols, list):
            new_vols: list[Any] = []
            vol_changed = False
            for v in vols:
                if isinstance(v, str) and v.startswith("${INFISICAL_FALLBACK_FILE}:"):
                    new_vols.append(
                        v.replace(
                            "${INFISICAL_FALLBACK_FILE}:",
                            "${INFISICAL_FALLBACK_FILE:-/dev/null}:",
                            1,
                        )
                    )
                    vol_changed = True
                else:
                    new_vols.append(v)
            if vol_changed:
                locket["volumes"] = new_vols
                reasons.append("fallback-volume-default")

        # Ensure extra_hosts allows host.docker.internal on Linux as well as OrbStack
        extra_hosts = locket.get("extra_hosts")
        if not extra_hosts:
            locket["extra_hosts"] = ["host.docker.internal:host-gateway"]
            reasons.append("extra_hosts")

        # Standardize zero-churn read-only healthcheck
        hc = locket.get("healthcheck")
        desired_test = ["CMD-SHELL", "test -s /run/secrets/locket/secrets.env"]
        if not isinstance(hc, dict) or hc.get("test") != desired_test:
            locket["healthcheck"] = {
                "test": desired_test,
                "interval": "10s",
                "timeout": "5s",
                "retries": 5,
                "start_period": "5s",
            }
            reasons.append("healthcheck->read-only")

        # Ensure network overlap with compose.yaml so container DNS works cleanly
        if compose_path.is_file():
            try:
                cdoc = yaml.safe_load(compose_path.read_text()) or {}
                cnets = cdoc.get("networks")
                if isinstance(cnets, dict) and "cianfhoghlaim" in cnets:
                    lnets = locket.get("networks")
                    if isinstance(lnets, list) and lnets == ["stack"]:
                        locket["networks"] = ["cianfhoghlaim"]
                        doc_nets = doc.get("networks")
                        if isinstance(doc_nets, dict) and list(doc_nets.keys()) == ["stack"]:
                            doc["networks"] = {
                                "cianfhoghlaim": {"external": True, "name": "cianfhoghlaim"}
                            }
                        reasons.append("network->cianfhoghlaim")
            except Exception:
                pass

    # 2b. Remove broken host-parsed `env_file: [/run/secrets/locket/secrets.env]`
    #     from consumer service overrides (`docker compose up` evaluates `env_file:`
    #     on the macOS/Linux HOST before containers start, failing with
    #     `stat /run/secrets/locket/secrets.env: no such file or directory`;
    #     secrets live inside the container tmpfs mount `stack-secrets:/run/secrets/locket:ro`).
    for svc_name, svc_cfg in services.items():
        if svc_name == "locket" or not isinstance(svc_cfg, dict):
            continue
        ef = svc_cfg.get("env_file")
        if isinstance(ef, list) and "/run/secrets/locket/secrets.env" in ef:
            remaining = [x for x in ef if x != "/run/secrets/locket/secrets.env"]
            if remaining:
                svc_cfg["env_file"] = remaining
            else:
                svc_cfg.pop("env_file", None)
            reasons.append(f"{svc_name}:strip-host-locket-env_file")
        elif ef == "/run/secrets/locket/secrets.env":
            svc_cfg.pop("env_file", None)
            reasons.append(f"{svc_name}:strip-host-locket-env_file")

    # 3. Fix top-level secrets (`$${INFISICAL_SECRET_FILE...}` -> `${INFISICAL_SECRET_FILE:-...}`)
    secrets_block = doc.get("secrets")
    if isinstance(secrets_block, dict) and isinstance(secrets_block.get("infisical_secret"), dict):
        sec_file = str(secrets_block["infisical_secret"].get("file", ""))
        desired_sec_file = f"${{INFISICAL_SECRET_FILE:-{DEFAULT_SECRET_PATH}}}"
        if "$$" in sec_file or "../../infisical_secret" in sec_file or "../../../../infisical_secret" in sec_file or "/Users/cianmacandeisigh" in sec_file:
            secrets_block["infisical_secret"]["file"] = desired_sec_file
            reasons.append("secret-file->single-dollar-default")

    # 4. Fix `stack-secrets` tmpfs mode (`mode=700` -> `mode=755`)
    vols_block = doc.get("volumes")
    if isinstance(vols_block, dict) and isinstance(vols_block.get("stack-secrets"), dict):
        dopts = vols_block["stack-secrets"].get("driver_opts")
        if isinstance(dopts, dict) and "mode=700" in str(dopts.get("o", "")):
            dopts["o"] = str(dopts["o"]).replace("mode=700", "mode=755")
            reasons.append("tmpfs->mode=755")

    if not reasons:
        return False, [], raw

    header = (
        f"# =============================================================================\n"
        f"# {stack_name} — Locket Infisical-injection sidecar (v0.2.2 / v0.18.0-rc.1)\n"
        f"# =============================================================================\n"
    )
    dumped = header + yaml.safe_dump(doc, sort_keys=False, default_flow_style=False, width=110)
    return True, reasons, dumped


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit and remediate bonneagar sidecar.yaml files")
    ap.add_argument("--check", action="store_true", help="Check only; exit 1 if any file needs remediation")
    ap.add_argument("--stack", default="", help="Limit to a single stack directory name")
    args = ap.parse_args()

    candidates = sorted(
        list(STACKS_DIR.glob("*/sidecar.yaml")) + list(STACKS_DIR.glob("*/*/sidecar.yaml"))
    )
    if args.stack:
        candidates = [p for p in candidates if p.parent.name == args.stack]

    changed_files = 0
    for path in candidates:
        changed, reasons, new_text = remediate_sidecar_file(path)
        if changed:
            changed_files += 1
            rel = path.relative_to(BONNEAGAR_DIR)
            if args.check:
                print(f"[DRIFT] {rel}: {', '.join(reasons)}")
            else:
                path.write_text(new_text)
                print(f"[FIXED] {rel}: {', '.join(reasons)}")

    print(
        f"Summary: {changed_files}/{len(candidates)} sidecar.yaml file(s) "
        f"{'need remediation' if args.check else 'remediated'}."
    )
    if args.check and changed_files > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
