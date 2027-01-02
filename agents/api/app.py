"""Unified Cianfhoghlaim FastAPI + AG-UI 1.0 + DuckLake + LanceDB Application (`agents.api.app`).

Consolidates the historical split across `_cianfhoghlaim_api/main.py`,
`_cianfhoghlaim_api/main_simple.py`, and `curriculum_endpoint.py` into a single
coherent API factory (`create_app()`) with full 5-layer observability, DuckLake
(`lakehouse_connection`), LanceDB (`open_lance_store`), and AG-UI 1.0 SSE endpoints.
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from cianfhoghlaim.observability import (
    configure_logging as setup_logging,
)
from cianfhoghlaim.observability import (
    ensure_initialized as ensure_logfire_initialized,
    get_langfuse_client,
    init_langfuse,
    init_mlflow,
    init_observability,
    instrument_fastapi,
    is_initialized,
    is_llmobs_enabled,
    langfuse_flush,
    langfuse_shutdown,
    setup_datadog_apm,
)
from cianfhoghlaim.observability.adk_otel import (
    AguiTraceMiddleware,
    init_adk_full_observability,
)

logger = logging.getLogger(__name__)


class HealthResponse(BaseModel):
    """Unified health check response."""

    status: str
    version: str
    services: dict[str, str]
    observability: dict[str, str]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Application lifespan manager with 5-pillar observability initialization."""
    setup_logging()
    ensure_logfire_initialized()
    init_adk_full_observability(service_name="cianfhoghlaim-agents-api")
    init_observability()
    init_mlflow(experiment_name="cianfhoghlaim-adk-agents")
    init_langfuse()
    logger.info("Cianfhoghlaim Unified Agent API started.")
    yield
    langfuse_flush()
    langfuse_shutdown()
    logger.info("Cianfhoghlaim Unified Agent API stopped.")


def create_app() -> FastAPI:
    """Create and configure the canonical Cianfhoghlaim FastAPI application."""
    application = FastAPI(
        title="Cianfhoghlaim Unified Agent & Lakehouse API",
        description=(
            "Unified British Isles & Celtic Education Agent API providing 768-d "
            "EmbeddingGemma2 semantic search, DuckLake SQL, Geospatial GeoJSON, "
            "and AG-UI 1.0 SSE streaming across the 25-agent fleet."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    setup_datadog_apm(application)
    instrument_fastapi(application)
    application.add_middleware(AguiTraceMiddleware)

    cors_origins = [
        o.strip()
        for o in os.getenv(
            "CORS_ALLOWED_ORIGINS",
            "https://demo.cianfhoghlaim.ie,https://app.cianfhoghlaim.ie,https://cianfhoghlaim.ie,http://localhost:3087,http://localhost:3000,http://localhost:4010",
        ).split(",")
        if o.strip()
    ]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "Accept",
            "X-Proxy-Auth-Signature",
            "X-Proxy-Auth-Timestamp",
        ],
    )

    from ._cianfhoghlaim_api.middleware import AuthMiddleware

    application.add_middleware(AuthMiddleware)

    from ._cianfhoghlaim_api.routes import (
        agent,
        agui_registry,
        cross_archive_graph,
        curriculum,
        geospatial,
        leaving_cert,
        official_media,
        search,
    )

    application.include_router(search.router)
    application.include_router(geospatial.router)
    application.include_router(curriculum.router)
    application.include_router(leaving_cert.router)
    application.include_router(agent.router)
    application.include_router(agent.agui_router)
    application.include_router(agui_registry.router)
    application.include_router(cross_archive_graph.router)
    application.include_router(official_media.router)

    for optional_mod in ("tts", "copilotkit", "hono_search", "hono_upstream_webhook"):
        try:
            mod = __import__(
                f"agents.api._cianfhoghlaim_api.routes.{optional_mod}",
                fromlist=["router"],
            )
            opt_router = getattr(mod, "router", None)
            if opt_router is not None:
                application.include_router(opt_router)
        except Exception as exc:
            logger.debug("Optional router %s skipped: %s", optional_mod, exc)

    @application.get("/health", response_model=HealthResponse)
    async def health_check() -> HealthResponse:
        services = {
            "api": "healthy",
            "duckdb": "unknown",
            "lancedb": "unknown",
        }
        observability = {
            "logfire": "enabled" if ensure_logfire_initialized() else "local_otlp_or_disabled",
            "google_adk_otel": "enabled",
            "mlflow": "unknown",
            "dozzle": os.getenv("DOZZLE_URL", "https://dozzle.cianfhoghlaim.ie"),
            "beszel": os.getenv("BESZEL_APP_URL", "https://beszel.cianfhoghlaim.ie"),
            "langfuse": "unknown",
            "datadog_apm": "enabled" if is_initialized() else "disabled",
            "datadog_llmobs": "enabled" if is_llmobs_enabled() else "disabled",
        }

        try:
            from cianfhoghlaim.dlt_common import lakehouse_connection

            with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
                conn.execute("SELECT 1").fetchone()
            services["duckdb"] = "healthy"
        except Exception:
            services["duckdb"] = "unavailable"

        try:
            from cianfhoghlaim.dlt_common import open_lance_store

            open_lance_store()
            services["lancedb"] = "healthy"
        except Exception:
            services["lancedb"] = "unavailable"

        try:
            import mlflow

            observability["mlflow"] = (
                "connected"
                if (mlflow.active_run() is not None or mlflow.get_tracking_uri())
                else "configured"
            )
        except Exception:
            observability["mlflow"] = "unavailable"

        try:
            observability["langfuse"] = (
                "connected" if get_langfuse_client() is not None else "disabled"
            )
        except Exception:
            observability["langfuse"] = "unavailable"

        overall = (
            "healthy"
            if services["duckdb"] == "healthy" and services["lancedb"] == "healthy"
            else "degraded"
        )
        return HealthResponse(
            status=overall,
            version="1.0.0",
            services=services,
            observability=observability,
        )

    @application.get("/")
    async def root() -> dict[str, Any]:
        return {
            "name": "Cianfhoghlaim Unified Agent & Lakehouse API",
            "version": "1.0.0",
            "docs": "/docs",
            "endpoints": {
                "search": "/search",
                "geospatial": "/geo",
                "curriculum": "/api/curriculum",
                "agent": "/agent",
                "agui_stream": "/api/agent",
                "agui_registry": "/api/agui/agents",
                "agui_run": "/api/agui/run",
                "health": "/health",
            },
        }

    @application.exception_handler(Exception)
    async def global_exception_handler(_request: Any, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"detail": f"Internal server error: {exc!s}"},
        )

    return application


app = create_app()


def main() -> None:
    """Run the unified API server."""
    import uvicorn

    uvicorn.run("agents.api.app:app", host="0.0.0.0", port=8000, reload=True)


__all__ = ["HealthResponse", "app", "create_app", "lifespan", "main"]
