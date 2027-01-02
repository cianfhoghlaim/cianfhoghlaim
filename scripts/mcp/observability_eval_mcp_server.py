#!/usr/bin/env python3
"""Zero-Plaintext Observability, Security & Valid-Eval MCP Server (`scripts/mcp/observability_eval_mcp_server.py`).

Stdio JSON-RPC 2.0 MCP server giving Antigravity, Paseo, and Google ADK coding sessions
direct, zero-plaintext access to 6 live diagnostic & evaluation tools:
  1. `obs_session_brief`       — Consolidated 5-pillar health, 5-track valid eval scores, disk/container alerts & env parity
  2. `obs_run_valid_evals`     — Execute the 5-track valid evaluation engine (`observability.valid_eval_suite`) on demand
  3. `obs_query_mlflow_traces` — Query recent MLflow 3.18 traces & canonical experiments (`adk_agents`, `structured_output`, etc.)
  4. `obs_tail_container_logs` — Tail recent `ERROR`/`WARN` structured JSON container logs (with `trace_id`), secret-scrubbed
  5. `obs_host_vital_signs`    — Inspect local `bunchloch` & remote `arm1-oci` disk %, memory, load, and unhealthy containers
  6. `obs_audit_env_vars`      — Run zero-plaintext `.infisical.env` / `.env` / 120+ stack `secrets.env` contract audit
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dlt_sources.local.dev_pedagogy_source import sanitize_public_text  # noqa: E402
from observability.env_config import BESZEL_URL, DOZZLE_URL, MLFLOW_HOST_URL, OTEL_HTTP_URL  # noqa: E402
from observability.valid_eval_suite import BRIEF_CACHE_PATH, run_valid_eval_suite  # noqa: E402
from scripts.lint.check_env_contracts import run_env_contract_audit  # noqa: E402

TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "obs_session_brief",
        "description": "Return a consolidated <1s brief of 5-pillar observability health, latest 5-track valid eval scores, host disk/container alerts, and zero-plaintext env contract status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "refresh_evals": {"type": "boolean", "description": "Re-run Tier-A valid evals before returning brief"},
            },
        },
    },
    {
        "name": "obs_run_valid_evals",
        "description": "Execute the 5-track valid evaluation suite (Structured Output, 7 ADK Trajectories, Citation/RAG Grounding, Celtic CER/WER, LLM-Guard DLP) and persist scores to DuckDB & MLflow 3.18.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "tier": {"type": "string", "enum": ["A", "B"], "default": "A"},
            },
        },
    },
    {
        "name": "obs_query_mlflow_traces",
        "description": "Query MLflow 3.18 canonical experiments and recent OTLP traces.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "experiment_id": {"type": "string", "default": "0"},
                "max_results": {"type": "integer", "default": 10},
            },
        },
    },
    {
        "name": "obs_tail_container_logs",
        "description": "Fetch recent secret-scrubbed container log lines (including correlated trace_id/span_id JSON events) from local bunchloch or arm1-oci.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "container": {"type": "string", "description": "Container name (e.g. cianfhoghlaim-logfire-otel, mlflow, dozzle)"},
                "host": {"type": "string", "enum": ["bunchloch", "arm1-oci"], "default": "bunchloch"},
                "lines": {"type": "integer", "default": 25},
            },
            "required": ["container"],
        },
    },
    {
        "name": "obs_host_vital_signs",
        "description": "Inspect root disk usage, unhealthy containers, and observability endpoints on bunchloch and optionally arm1-oci.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_remote_oci": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "obs_audit_env_vars",
        "description": "Run zero-plaintext environment contract audit across .infisical.env, local .env, and all Bonneagar stack secrets.env templates.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _local_vital_signs(include_remote: bool = False) -> dict[str, Any]:
    usage = shutil.disk_usage(REPO_ROOT)
    disk_pct = round((usage.used / usage.total) * 100.0, 1)
    unhealthy: list[str] = []
    running_count = 0
    proc = subprocess.run(
        ["docker", "ps", "--format", "{{.Names}}\t{{.Status}}"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    if proc.returncode == 0:
        for line in proc.stdout.splitlines():
            if not line.strip():
                continue
            running_count += 1
            if "unhealthy" in line.lower():
                unhealthy.append(line.split("\t")[0])

    out: dict[str, Any] = {
        "bunchloch": {
            "disk_used_pct": disk_pct,
            "disk_free_gb": round(usage.free / (1024**3), 1),
            "running_containers": running_count,
            "unhealthy_containers": unhealthy,
        },
        "endpoints": {
            "mlflow": MLFLOW_HOST_URL,
            "otel_http": OTEL_HTTP_URL,
            "dozzle": DOZZLE_URL,
            "beszel": BESZEL_URL,
        },
    }
    if include_remote:
        ssh_host = os.getenv("OCI_SSH_HOST", "oci.arm1")
        rproc = subprocess.run(
            [
                "ssh",
                "-o",
                "BatchMode=yes",
                "-o",
                "ConnectTimeout=6",
                ssh_host,
                "df -P / | awk 'NR==2 {print $5}' && sudo docker ps --filter health=unhealthy --format '{{.Names}}'",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if rproc.returncode == 0:
            lines = [ln.strip() for ln in rproc.stdout.splitlines() if ln.strip()]
            out["arm1_oci"] = {
                "disk_used_pct": lines[0] if lines else "unknown",
                "unhealthy_containers": lines[1:] if len(lines) > 1 else [],
            }
    return out


def build_session_brief(*, refresh_evals: bool = False) -> dict[str, Any]:
    if refresh_evals or not BRIEF_CACHE_PATH.is_file():
        eval_summary = run_valid_eval_suite(tier="A", write_brief=True)
    else:
        eval_summary = json.loads(BRIEF_CACHE_PATH.read_text(encoding="utf-8"))
    env_audit = run_env_contract_audit()
    vitals = _local_vital_signs(include_remote=False)
    return {
        "valid_evals": {
            "all_passed": eval_summary.get("all_passed"),
            "tracks_passed": eval_summary.get("tracks_passed"),
            "tracks_total": eval_summary.get("tracks_total"),
            "mean_composite_score": eval_summary.get("mean_composite_score"),
            "generated_at": eval_summary.get("generated_at"),
            "failing_tracks": [t["track"] for t in eval_summary.get("tracks", []) if not t.get("passed")],
        },
        "env_contracts": {
            "passed": env_audit["passed"],
            "template_keys": env_audit["infisical_template"]["key_count"],
            "local_dotenv_keys": env_audit["local_dotenv"].get("key_count", 0),
            "missing_critical_keys": env_audit["local_dotenv"].get("missing_critical_runtime_keys", []),
        },
        "host_vitals": vitals,
    }


def _call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "obs_session_brief":
        return build_session_brief(refresh_evals=bool(arguments.get("refresh_evals", False)))
    if name == "obs_run_valid_evals":
        return run_valid_eval_suite(tier=str(arguments.get("tier", "A")), write_brief=True)
    if name == "obs_audit_env_vars":
        return run_env_contract_audit()
    if name == "obs_host_vital_signs":
        return _local_vital_signs(include_remote=bool(arguments.get("include_remote_oci", False)))
    if name == "obs_query_mlflow_traces":
        exp_id = str(arguments.get("experiment_id", "0"))
        limit = min(50, max(1, int(arguments.get("max_results", 10))))
        url = f"{MLFLOW_HOST_URL.rstrip('/')}/api/2.0/mlflow/traces?experiment_ids={exp_id}&max_results={limit}"
        try:
            with urllib.request.urlopen(url, timeout=3.0) as r:
                return json.loads(r.read().decode("utf-8"))
        except (OSError, urllib.error.URLError) as exc:
            return {"reachable": False, "mlflow_url": MLFLOW_HOST_URL, "detail": str(exc)}
    if name == "obs_tail_container_logs":
        cont = str(arguments.get("container", "")).strip()
        if not cont or not all(c.isalnum() or c in "-_." for c in cont):
            return {"error": "invalid container name"}
        lines = min(100, max(5, int(arguments.get("lines", 25))))
        host = str(arguments.get("host", "bunchloch"))
        cmd = (
            ["docker", "logs", "--tail", str(lines), cont]
            if host == "bunchloch"
            else ["ssh", "-o", "BatchMode=yes", os.getenv("OCI_SSH_HOST", "oci.arm1"), f"sudo docker logs --tail {lines} {cont}"]
        )
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
        combined = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
        scrubbed = [sanitize_public_text(ln) for ln in combined.splitlines() if ln.strip()]
        return {"host": host, "container": cont, "lines": scrubbed[-lines:]}
    raise ValueError(f"Unknown tool: {name}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "cianfhoghlaim-observability-eval", "version": "1.0.0"},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SPEC}}
    if method == "tools/call":
        params = req.get("params") or {}
        tname = str(params.get("name") or "")
        targs = params.get("arguments") or {}
        try:
            payload = _call_tool(tname, targs)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}], "isError": False},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": f"Tool error: {exc}"}], "isError": True},
            }
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    if "--print-brief" in sys.argv:
        print(json.dumps(build_session_brief(refresh_evals="--refresh" in sys.argv), indent=2))
        return 0
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            resp = handle_rpc_request(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
        except Exception:
            continue
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
