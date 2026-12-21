"""Backwards-compatible re-export shim for `baml_src._shared.clients`.

Consolidated into `baml_src/_shared/clients.py`; retained so downstream
imports (`from baml_src.clients_biep_v3 import ...`) continue to work.
"""
from __future__ import annotations

from ._shared.clients import (
    CANONICAL_CLIENTS,
    BIEPV3Extract,
    BIEPV3ExtractFast,
    BIEPV3ExtractStrong,
    BIEPV3LocalFallback,
    BIEPV3VertexFallback,
    BIEPV3Vision,
)

__all__ = [
    "CANONICAL_CLIENTS",
    "BIEPV3Extract",
    "BIEPV3ExtractFast",
    "BIEPV3ExtractStrong",
    "BIEPV3LocalFallback",
    "BIEPV3VertexFallback",
    "BIEPV3Vision",
]
