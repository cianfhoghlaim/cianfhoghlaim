"""Auto-discovery bridge for the MacBook (`bunchloch`) -> `arm1-oci` Lakehouse SSH tunnel.

Reads `/tmp/cianfhoghlaim-lakehouse-tunnel.env` (or `$TMPDIR/cianfhoghlaim-lakehouse-tunnel.env`)
written by `mise run data:lakehouse:connect start` (`bonneagar/scripts/lakehouse-tunnel.sh`)
and populates default environment variables when running on the host outside Docker,
without overriding any variable explicitly set by the caller.
"""

from __future__ import annotations

import os
from pathlib import Path

_CANONICAL_TUNNEL_ENV = Path("/tmp/cianfhoghlaim-lakehouse-tunnel.env")


def _candidate_tunnel_files() -> list[Path]:
    candidates = [_CANONICAL_TUNNEL_ENV]
    tmpdir = os.getenv("TMPDIR")
    if tmpdir:
        p = Path(tmpdir) / "cianfhoghlaim-lakehouse-tunnel.env"
        if p not in candidates:
            candidates.append(p)
    return candidates


def read_lakehouse_tunnel_ports() -> dict[str, str]:
    """Parse key=value pairs from the active lakehouse tunnel env file, if present."""
    for path in _candidate_tunnel_files():
        if path.is_file():
            out: dict[str, str] = {}
            for raw in path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
            if out:
                return out
    return {}


def load_lakehouse_tunnel_env() -> dict[str, str]:
    """Populate default DuckLake, Garage S3, Iceberg, Lance, Graph, and MLflow env vars from tunnel."""
    in_docker = Path("/.dockerenv").exists() or os.getenv("IN_DOCKER") == "1"
    if in_docker:
        return {}

    ports = read_lakehouse_tunnel_ports()
    if not ports:
        return {}

    if pg_port := ports.get("LAKEHOUSE_POSTGRES_PORT"):
        os.environ.setdefault("DUCKLAKE_POSTGRES_HOST", "127.0.0.1")
        os.environ.setdefault("DUCKLAKE_POSTGRES_PORT", pg_port)

    if s3_port := ports.get("LAKEHOUSE_GARAGE_S3_PORT"):
        s3_url = f"http://127.0.0.1:{s3_port}"
        os.environ.setdefault("GARAGE_S3_ENDPOINT", s3_url)
        os.environ.setdefault("AWS_ENDPOINT_URL", s3_url)

    if lk_port := ports.get("LAKEHOUSE_LAKEKEEPER_PORT"):
        os.environ.setdefault("LAKEKEEPER_URI", f"http://127.0.0.1:{lk_port}")

    if ln_port := ports.get("LAKEHOUSE_LANCE_NAMESPACE_PORT"):
        os.environ.setdefault("LANCEDB_URI", f"rest://127.0.0.1:{ln_port}")

    if fk_port := ports.get("LAKEHOUSE_FALKORDB_PORT"):
        os.environ.setdefault("FALKORDB_HOST", "127.0.0.1")
        os.environ.setdefault("FALKORDB_PORT", fk_port)

    if mg_port := ports.get("LAKEHOUSE_MEMGRAPH_PORT"):
        os.environ.setdefault("MEMGRAPH_HOST", "127.0.0.1")
        os.environ.setdefault("MEMGRAPH_PORT", mg_port)

    if cg_port := ports.get("LAKEHOUSE_COGNEE_PORT"):
        os.environ.setdefault("COGNEE_API_URL", f"http://127.0.0.1:{cg_port}")

    if gr_port := ports.get("LAKEHOUSE_GRAPHITI_PORT"):
        os.environ.setdefault("GRAPHITI_API_URL", f"http://127.0.0.1:{gr_port}")

    if mf_port := ports.get("LAKEHOUSE_MLFLOW_PORT"):
        os.environ.setdefault("MLFLOW_TRACKING_URI", f"http://127.0.0.1:{mf_port}")

    return ports


__all__ = ["load_lakehouse_tunnel_env", "read_lakehouse_tunnel_ports"]
