"""Thin re-export of the canonical routing table for sruth/cianchosaint."""

from __future__ import annotations

from meaisinfhoghlaim.models.routing import (
    DEFAULT_OCR_MODEL,
    DEFAULT_TEXT_MODEL,
    DIAGRAM_OCR_MODEL,
    IRISH_TEXT_MODEL,
    ROUTING_TABLE,
    RoutingConfig,
    get_model_name,
    list_supported_routes,
    route_language,
)


def get_structured_client(source_group: str, language: str) -> str:
    """Return the structured-output client name for a (source_group, language) pair."""
    return f"{route_language(source_group, language).client}Client"


__all__ = [
    "DEFAULT_OCR_MODEL",
    "DEFAULT_TEXT_MODEL",
    "DIAGRAM_OCR_MODEL",
    "IRISH_TEXT_MODEL",
    "ROUTING_TABLE",
    "RoutingConfig",
    "get_model_name",
    "get_structured_client",
    "list_supported_routes",
    "route_language",
]
