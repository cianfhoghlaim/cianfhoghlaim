"""Canonical env-var matrix for Cianfhoghlaim code-side callers (bridge package)."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Final

REPO_ROOT = Path(__file__).resolve().parents[5]
if (REPO_ROOT / "observability" / "env_config.py").exists() and str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from observability.env_config import (  # type: ignore[import-not-found]
        BESZEL_URL,
        COGNEE_BACKEND,
        COGNEE_BACKEND_FALLBACK,
        COGNEE_BACKEND_PRIMARY,
        DOZZLE_URL,
        ENABLE_EVAL_TELEMETRY,
        ENV_VAR_MATRIX,
        FALKORDB_HOST,
        FALKORDB_PASSWORD,
        FALKORDB_PORT,
        FALKORDB_URL,
        IN_DOCKER,
        LANCEDB_URL,
        LANGFUSE_HOST_URL,
        LANGFUSE_URL,
        LITELLM_HOST_URL,
        LITELLM_URL,
        LLM_GUARD_URL,
        LOGFIRE_TOKEN,
        MLFLOW_HOST_URL,
        MLFLOW_URL,
        OTEL_GRPC_URL,
        OTEL_HTTP_URL,
        normalize_host_url,
        resolve_cognee_backend_with_fallback,
    )
except ImportError:
    IN_DOCKER: Final[bool] = Path("/.dockerenv").exists() or os.getenv("IN_DOCKER") == "1"  # type: ignore[no-redef]

    def normalize_host_url(url: str) -> str:
        return url

    COGNEE_BACKEND_PRIMARY: Final[str] = "falkordb"  # type: ignore[no-redef]
    COGNEE_BACKEND_FALLBACK: Final[str] = "memgraph"  # type: ignore[no-redef]
    LITELLM_URL: Final[str] = (  # type: ignore[no-redef]
        os.getenv("CIANFHOGHLAIM_LITELLM_URL")
        or os.getenv("LITELLM_BASE_URL")
        or os.getenv("LITELLM_URL")
        or "http://127.0.0.1:4000/v1"
    )
    LITELLM_HOST_URL: Final[str] = LITELLM_URL  # type: ignore[no-redef]
    LANGFUSE_URL: Final[str] = (  # type: ignore[no-redef]
        os.getenv("CIANFHOGHLAIM_LANGFUSE_URL")
        or os.getenv("LANGFUSE_HOST")
        or os.getenv("LANGFUSE_URL")
        or "http://127.0.0.1:3001"
    )
    LANGFUSE_HOST_URL: Final[str] = LANGFUSE_URL  # type: ignore[no-redef]
    MLFLOW_URL: Final[str] = (  # type: ignore[no-redef]
        os.getenv("CIANFHOGHLAIM_MLFLOW_URL")
        or os.getenv("MLFLOW_TRACKING_URI")
        or os.getenv("MLFLOW_URL")
        or "http://127.0.0.1:5050"
    )
    MLFLOW_HOST_URL: Final[str] = MLFLOW_URL  # type: ignore[no-redef]
    OTEL_HTTP_URL: Final[str] = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://127.0.0.1:4318")  # type: ignore[no-redef]
    OTEL_GRPC_URL: Final[str] = os.getenv("CIANFHOGHLAIM_OTEL_GRPC_URL", "http://127.0.0.1:4317")  # type: ignore[no-redef]
    DOZZLE_URL: Final[str] = os.getenv("DOZZLE_URL", "http://127.0.0.1:7070")  # type: ignore[no-redef]
    BESZEL_URL: Final[str] = os.getenv("BESZEL_URL", "http://127.0.0.1:8090")  # type: ignore[no-redef]
    LLM_GUARD_URL: Final[str] = os.getenv("LLM_GUARD_URL", "http://127.0.0.1:8190")  # type: ignore[no-redef]
    ENABLE_EVAL_TELEMETRY: Final[bool] = (  # type: ignore[no-redef]
        os.getenv("CIANFHOGHLAIM_ENABLE_EVAL_TELEMETRY", "true").strip().lower() in {"1", "true", "yes", "on"}
    )
    FALKORDB_HOST: Final[str] = os.getenv("FALKORDB_HOST", "127.0.0.1")  # type: ignore[no-redef]
    FALKORDB_PORT: Final[int] = int(os.getenv("FALKORDB_PORT", "6379"))  # type: ignore[no-redef]
    FALKORDB_PASSWORD: Final[str | None] = os.getenv("FALKORDB_PASSWORD") or None  # type: ignore[no-redef]
    FALKORDB_URL: Final[str] = (  # type: ignore[no-redef]
        os.getenv("CIANFHOGHLAIM_FALKORDB_URL")
        or os.getenv("FALKORDB_URL")
        or f"redis://{FALKORDB_HOST}:{FALKORDB_PORT}"
    )
    LANCEDB_URL: Final[str] = (  # type: ignore[no-redef]
        os.getenv("CIANFHOGHLAIM_LANCEDB_URL")
        or os.getenv("LANCEDB_URL")
        or os.getenv("LANCEDB_URI")
        or "http://127.0.0.1:8182"
    )
    LOGFIRE_TOKEN: Final[str] = (  # type: ignore[no-redef]
        os.getenv("CIANFHOGHLAIM_LOGFIRE_TOKEN")
        or os.getenv("LOGFIRE_TOKEN")
        or ""
    )
    COGNEE_BACKEND: Final[str] = (  # type: ignore[no-redef]
        os.getenv("CIANFHOGHLAIM_COGNEE_BACKEND")
        or os.getenv("COGNEE_BACKEND")
        or COGNEE_BACKEND_PRIMARY
    ).strip().lower()
    ENV_VAR_MATRIX: Final[dict[str, dict[str, str]]] = {}  # type: ignore[no-redef]

    def resolve_cognee_backend_with_fallback(raise_on_error: bool = False) -> str:
        if COGNEE_BACKEND in ("falkordb", "memgraph"):
            return COGNEE_BACKEND
        if COGNEE_BACKEND == "postgres":
            return COGNEE_BACKEND_PRIMARY
        if raise_on_error:
            raise RuntimeError(f"Unknown Cognee backend: {COGNEE_BACKEND!r}")
        return COGNEE_BACKEND_FALLBACK


__all__ = [
    "BESZEL_URL",
    "COGNEE_BACKEND",
    "COGNEE_BACKEND_FALLBACK",
    "COGNEE_BACKEND_PRIMARY",
    "DOZZLE_URL",
    "ENABLE_EVAL_TELEMETRY",
    "ENV_VAR_MATRIX",
    "FALKORDB_HOST",
    "FALKORDB_PASSWORD",
    "FALKORDB_PORT",
    "FALKORDB_URL",
    "IN_DOCKER",
    "LANCEDB_URL",
    "LANGFUSE_HOST_URL",
    "LANGFUSE_URL",
    "LITELLM_HOST_URL",
    "LITELLM_URL",
    "LLM_GUARD_URL",
    "LOGFIRE_TOKEN",
    "MLFLOW_HOST_URL",
    "MLFLOW_URL",
    "OTEL_GRPC_URL",
    "OTEL_HTTP_URL",
    "normalize_host_url",
    "resolve_cognee_backend_with_fallback",
]
