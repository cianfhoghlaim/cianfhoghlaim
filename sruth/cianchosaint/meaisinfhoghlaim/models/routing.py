"""Thin re-export of the canonical routing table for sruth/cianchosaint."""

from __future__ import annotations

from meaisinfhoghlaim.models.routing import (
    DEFAULT_OCR_MODEL,
    DEFAULT_TEXT_MODEL,
    DIAGRAM_OCR_MODEL,
    IRISH_TEXT_MODEL,
    ROUTING_TABLE,
    RoutingConfig,
    get_baml_client,
    get_model_name,
    list_supported_routes,
    route_language,
)

__all__ = [
    "DEFAULT_OCR_MODEL",
    "DEFAULT_TEXT_MODEL",
    "DIAGRAM_OCR_MODEL",
    "IRISH_TEXT_MODEL",
    "ROUTING_TABLE",
    "RoutingConfig",
    "get_baml_client",
    "get_model_name",
    "list_supported_routes",
    "route_language",
]
