# CIANDLITHE wholesale-copy of cianfhoghlaim/cianfhoghlaim @ main branch.
# CIANDLITHE wholesale-copy of cianfhoghlaim/cianfhoghlaim @ main branch.
#
# Original: cianfhoghlaim/cianfhoghlaim (per the openspec/changes/ciandlithe-repo-bootstrap-v2/specs/ciandlithe-bootstrap-v2/spec.md).
# Migrated to ciandlithe: 2026-08-23
# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
#
# This file is part of the ciandlithe DLT common helper layer. The
# namespace rename from cianfhoghlaim -> ciandlithe has NOT been
# applied to the body of this file (yet); the wholesale-copy is
# intentionally verbatim so that the diff against the upstream
# cianfhoghlaim/cianfhoghlaim commit is preserved for traceability.
# Subsequent openspec changes will apply namespace refactors
# incrementally as the per-domain pipeline bases (BIPP v1 / BIDP v1 /
# BIIP v1) are constructed.
#
# Per the openspec/changes/ciandlithe-repo-bootstrap-v2/proposal.md:
# "Each migrated file SHALL start with a comment block stating
# `Original: cianfhoghlaim/cianfhoghlaim @ <commit-sha>` and
# `Migrated to ciandlithe: <date>` and `Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)`"
#

"""
Named dlt destinations — the canonical Cianfhoghlaim pattern.

The named destination registry decouples DLT sources from the
physical destination backend. A source declares its destination
by name (e.g. `warehouse`, `lakehouse`, `local_duckdb`); the
factory resolves the name to a concrete `@dlt.destination`
function at runtime.

Per the british-isles-education-pipeline (BIEP) v1 spec, the
6 BIEP v1 LC subjects (Mathematics, Chemistry, Geography,
Gaeilge, English, Computer Science) write their per-subject
NCCA syllabus resources to the `warehouse` named destination
on the remote runtime, with a local DuckDB fallback for dev.

Usage:

    from dlt_sources.common.named_destinations import (
        named_destination,
        DESTINATIONS,
    )

    @dlt.resource(
        name="mathematics_syllabus",
        write_disposition="merge",
        primary_key=["url"],
        destination=named_destination("warehouse"),
    )
    def mathematics_syllabus(): ...

Reference: openspec/changes/2026-07-16-biiep-v1-lc-per-subject-syllabus-ingestion-v1/
"""
from __future__ import annotations
import dlt


import os
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

import dlt_sources

# ============================================================================
# PRIVATE_VAULT zero-egress destination firewall
# ============================================================================

AIRGAPPED_ALLOWED_HOSTS: frozenset[str] = frozenset(
    {
        "127.0.0.1",
        "localhost",
        "::1",
        "ai-vault.cianfhoghlaim.ie",
    }
)

_FORBIDDEN_CLOUD_DESTINATION_MARKERS: tuple[str, ...] = (
    "md:",
    "motherduck",
    "planetscale",
    "r2.cloudflarestorage",
    "convex.cloud",
    "pscale",
)

_CLOUD_SECRET_ENV_KEYS: tuple[str, ...] = (
    "MOTHERDUCK_TOKEN",
    "PLANETSCALE_DATABASE_URL",
    "CLOUDFLARE_API_TOKEN",
)


class ZeroEgressViolationError(RuntimeError):
    """Raised when a PRIVATE_VAULT operation targets a non-airgapped endpoint or cloud destination."""


def assert_airgapped_endpoint(url: str) -> str:
    """Validate that ``url`` targets only a loopback host or the private vault Pangolin host.

    Allowed hosts: ``127.0.0.1``, ``localhost``, ``::1``, ``ai-vault.cianfhoghlaim.ie``.
    Raises :class:`ZeroEgressViolationError` for any external or unparseable host.
    """
    raw = (url or "").strip()
    if not raw:
        raise ZeroEgressViolationError("empty endpoint URL is not permitted in PRIVATE_VAULT mode")
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host not in AIRGAPPED_ALLOWED_HOSTS:
        raise ZeroEgressViolationError(
            f"endpoint host {host!r} (from {raw!r}) violates PRIVATE_VAULT zero-egress policy; "
            f"allowed hosts: {sorted(AIRGAPPED_ALLOWED_HOSTS)}"
        )
    return url


def enforce_private_vault_destination_firewall(
    destination_or_url: str | None = None,
    *,
    strip_env: bool = True,
) -> dict[str, Any]:
    """Enforce zero-egress destination rules for PRIVATE_VAULT execution.

    - Rejects cloud destinations (``md:``, ``motherduck``, ``planetscale``,
      ``r2.cloudflarestorage``, ``convex.cloud``, ``pscale``, or any non-allowlisted
      URL host) by raising :class:`ZeroEgressViolationError`.
    - When ``strip_env=True``, removes cloud credential env vars
      (``MOTHERDUCK_TOKEN``, ``PLANETSCALE_DATABASE_URL``, ``CLOUDFLARE_API_TOKEN``)
      from ``os.environ`` and returns a dict listing only the stripped key names
      (never their values).
    """
    if destination_or_url is not None:
        candidate = destination_or_url.strip()
        lowered = candidate.lower()
        for marker in _FORBIDDEN_CLOUD_DESTINATION_MARKERS:
            if marker in lowered:
                raise ZeroEgressViolationError(
                    f"destination {candidate!r} contains forbidden cloud marker {marker!r} "
                    "under PRIVATE_VAULT zero-egress policy"
                )
        if "://" in candidate:
            assert_airgapped_endpoint(candidate)

    stripped_keys: list[str] = []
    if strip_env:
        for key in _CLOUD_SECRET_ENV_KEYS:
            if key in os.environ:
                os.environ.pop(key, None)
                stripped_keys.append(key)

    return {"stripped_keys": stripped_keys}

# ============================================================================
# Named destination registry
# ============================================================================
#
# A named destination is a tuple of (callable, env_marker):
# - `callable` returns a configured `@dlt.destination(...)` factory
# - `env_marker` is the env var that activates the named destination
#   (when unset, the named destination falls back to local DuckDB)

DESTINATIONS: dict[str, dict[str, Any]] = {
    # The canonical BIEP v1 NCCA destination — the remote "warehouse"
    # is the MotherDuck `cianfhoghlaim` database (md:cianfhoghlaim);
    # when `USE_LOCAL_SCRAPES=true` or `MOTHERDUCK_TOKEN` is unset we
    # transparently fall back to a local DuckDB at
    # `cianfhoghlaim.warehouse.duckdb`.
    "warehouse": {
        "callable": "_warehouse_destination",
        "env_marker": "MOTHERDUCK_TOKEN",
        "default_backend": "duckdb",
    },
    # The Lakehouse (DuckLake on Garage S3 + Postgres catalog) —
    # the production write target for any source that needs
    # transactional ACID across object storage.
    "lakehouse": {
        "callable": "_lakehouse_destination",
        "env_marker": "DUCKLAKE_CATALOG_URL",
        "default_backend": "duckdb",
    },
    # Local-only DuckDB (used by all unit tests + dev runs).
    "local_duckdb": {
        "callable": "_local_duckdb_destination",
        "env_marker": None,
        "default_backend": "duckdb",
    },
}


def _warehouse_destination() -> Any:
    """Return the configured warehouse destination.

    Honours `USE_LOCAL_SCRAPES=true` and the absence of
    `MOTHERDUCK_TOKEN` by falling back to a local DuckDB.
    """
    use_local = os.getenv("USE_LOCAL_SCRAPES", "false").lower() in {"1", "true", "yes"}
    motherduck_token = os.getenv("MOTHERDUCK_TOKEN")
    if use_local or not motherduck_token:
        return dlt.destinations.duckdb(
            credentials=":local:",
            dataset_name="cianfhoghlaim.leaving_cert",
        )
    return dlt.destinations.motherduck(
        credentials=f"md:cianfhoghlaim?motherduck_token={motherduck_token}",
        dataset_name="leaving_cert",
    )


def _lakehouse_destination() -> Any:
    """Return the DuckLake destination (production write target)."""
    catalog_url = os.getenv("DUCKLAKE_CATALOG_URL")
    if not catalog_url:
        return dlt.destinations.duckdb(
            credentials=":local:",
            dataset_name="cianfhoghlaim.lakehouse",
        )
    return dlt.destinations.ducklake(
        credentials=catalog_url,
        dataset_name="cianfhoghlaim",
    )


def _local_duckdb_destination() -> Any:
    """Return a local-only DuckDB (always local)."""
    return dlt.destinations.duckdb(
        credentials=":local:",
        dataset_name="cianfhoghlaim.dev",
    )


_CALLABLES: dict[str, Callable[[], Any]] = {
    "_warehouse_destination": _warehouse_destination,
    "_lakehouse_destination": _lakehouse_destination,
    "_local_duckdb_destination": _local_duckdb_destination,
}


def named_destination(name: str) -> Any:
    """Resolve a named destination to a concrete dlt destination.

    Args:
        name: The destination name (one of `DESTINATIONS`).

    Returns:
        A configured `@dlt.destination` factory.

    Raises:
        ValueError: If `name` is not registered.
    """
    if name not in DESTINATIONS:
        raise ValueError(
            f"unknown destination {name!r}; "
            f"valid: {sorted(DESTINATIONS.keys())}"
        )
    spec = DESTINATIONS[name]
    factory = _CALLABLES[spec["callable"]]
    return factory()


__all__ = [
    "AIRGAPPED_ALLOWED_HOSTS",
    "DESTINATIONS",
    "ZeroEgressViolationError",
    "assert_airgapped_endpoint",
    "enforce_private_vault_destination_firewall",
    "named_destination",
]
