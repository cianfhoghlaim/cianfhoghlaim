"""dlt_sources.destinations — layer-grouped destinations (CANONICAL home).

Per the **2026-08-24-wave-1-dlt-sources-domain-restructure-v1** openspec
change (§1.1, master plan §3.2, §7.1). This package is the SINGLE
CANONICAL home for every destination factory in the Cianfhoghlaim
monorepo.

The layer-grouped destinations namespace replaces the 6 legacy
destinations files (`destinations_cianfhoghlaim.py`,
`destinations_tuatha.py`, `named_destinations.py`,
`destinations_personal_archive.py`, `lakehouse/destinations.py`,
`lakehouse/personal_archive_destinations.py`) with a single package
organised by INFRASTRUCTURE LAYER:

    dlt_sources/destinations/
    ├── __init__.py          # named_destinations() factory + re-exports
    ├── _common.py           # credential validation + namespace defaults
    ├── ducklake.py          # DuckLake + Postgres catalog + Garage S3
    ├── motherduck.py        # MotherDuck managed DuckLake
    ├── filesystem.py        # local FS + S3 + GCS + Azure
    └── iceberg.py           # Iceberg REST catalog via Lakekeeper (:8181)

The single namespace is `ducklake_cianfhoghlaim` (per master plan §1.1)
— the 6 → 10 legacy DuckLake namespaces are aliased to this single
canonical namespace.

New code SHOULD import from this top-level package:

    from dlt_sources.common.destinations import named_destinations
    d = named_destinations("ducklake_cianfhoghlaim")

The legacy import paths continue to work via the deprecation shims at:

- `dlt_sources.common.destinations` (re-exports this package)
- `dlt_sources.common.destinations_cianfhoghlaim` (re-exports this package)
- `dlt_sources.common.named_destinations` (re-exports this package)
- `dlt_sources.lakehouse.destinations` (re-exports this package)
- `dlt_sources.lakehouse.personal_archive_destinations` (re-exports this package)
"""
from __future__ import annotations

from functools import partial
from typing import Any

from cianfhoghlaim.dlt_common.destinations import get_duckdb_destination

from . import _common as _common_mod
from . import blob_router as _blob_router_mod
from . import ducklake as _ducklake_mod
from . import filesystem as _filesystem_mod
from . import gdrive_rclone as _gdrive_rclone_mod
from . import iceberg as _iceberg_mod
from . import lancedb as _lancedb_mod
from . import motherduck as _motherduck_mod

# The canonical Cianfhoghlaim pattern (per the british-isles-education-pipeline
# BIEP v1 spec). DLT sources declare their destination by name; this
# factory resolves the name to a concrete `@dlt.destination` function
# at runtime.
#
# Per the Wave 4 master plan, the registry is the SINGLE SOURCE OF
# TRUTH for destination names. The 6 legacy namespaces
# (ducklake_oideachais, ducklake_educational, ducklake_crypteolas,
# ducklake_tertiary, ducklake_uog, ducklake_cie) are aliased to
# `ducklake_cianfhoghlaim` for backwards compatibility (Phase 5).
#
# Per the **2026-08-24-dlt-sources-to-multi-repo-scaffold-v1** §7.1
# change, the 5 per-quadrant registries
# (`ducklake_oideachais`, `ducklake_tuatha`, `ducklake_croilar`,
# `ducklake_agents`, `ducklake_media`) are exposed as well — they
# all wire through the canonical consolidated DuckLake namespace
# but with per-quadrant `metadata_schema` so each quadrant owns
# its own Postgres metadata schema inside the shared
# `md:cianfhoghlaim` catalog.
DESTINATIONS: dict[str, Any] = {
    # The canonical consolidated DuckLake namespace
    "cianfhoghlaim": _ducklake_mod.get_ducklake_destination,
    "ducklake_cianfhoghlaim": _ducklake_mod.get_ducklake_destination,
    # Per-quadrant registries (§7.1 + canonical domain naming)
    "ducklake_cianfhoghlaim_quadrant": partial(_ducklake_mod.get_ducklake_destination, metadata_schema="cianfhoghlaim"),
    "ducklake_ciandlithe_quadrant": partial(_ducklake_mod.get_ducklake_destination, metadata_schema="ciandlithe"),
    "ducklake_cianchosaint_quadrant": partial(_ducklake_mod.get_ducklake_destination, metadata_schema="cianchosaint"),
    "ducklake_oideachais_quadrant": _ducklake_mod.get_ducklake_destination_for_quadrant_oideachais,
    "ducklake_tuatha_quadrant": _ducklake_mod.get_ducklake_destination_for_quadrant_tuatha,
    "ducklake_croilar_quadrant": _ducklake_mod.get_ducklake_destination_for_quadrant_croilar,
    "ducklake_agents_quadrant": _ducklake_mod.get_ducklake_destination_for_quadrant_agents,
    "ducklake_media_quadrant": _ducklake_mod.get_ducklake_destination_for_quadrant_media,
    # Legacy aliases — all route to the consolidated namespace
    "ducklake_oideachais": _ducklake_mod.get_ducklake_destination,
    "ducklake_educational": _ducklake_mod.get_ducklake_destination,
    "ducklake_crypteolas": _ducklake_mod.get_ducklake_destination,
    "ducklake_tertiary": _ducklake_mod.get_ducklake_destination,
    "ducklake_uog": _ducklake_mod.get_ducklake_destination,
    "ducklake_cie": _ducklake_mod.get_ducklake_destination,
    # Local DuckDB (offline/dev fallback)
    "duckdb_local": get_duckdb_destination,
    # MotherDuck (optional cloud mirror)
    "motherduck": _motherduck_mod.get_motherduck_destination,
    "motherduck_ducklake": _motherduck_mod.get_motherduck_destination,
    # Filesystem (local + S3 + GCS + Azure — properly bound per backend)
    "filesystem_local": partial(_filesystem_mod.get_filesystem_destination, backend="local"),
    "filesystem_s3": partial(_filesystem_mod.get_filesystem_destination, backend="s3"),
    "filesystem_gcs": partial(_filesystem_mod.get_filesystem_destination, backend="gcs"),
    "filesystem_azure": partial(_filesystem_mod.get_filesystem_destination, backend="azure"),
    # Iceberg REST catalog (via Lakekeeper :8181)
    "iceberg_rest": _iceberg_mod.get_iceberg_destination,
    "iceberg_lakekeeper": _iceberg_mod.get_iceberg_destination,
    # LanceDB / Lance vector store (local stedding/lancedb or LanceDB Cloud)
    "lancedb": _lancedb_mod.get_lancedb_destination,
    "lance": _lancedb_mod.get_lancedb_destination,
    # Tier-0 Raw Blob Archive (zero-local-copy streaming via rclone -> Google Drive 20 TB)
    "gdrive_rclone": _gdrive_rclone_mod.get_gdrive_rclone_destination,
    "raw_blob_gdrive": _gdrive_rclone_mod.get_gdrive_rclone_destination,
}


def named_destinations(name: str) -> Any:
    """Resolve a destination name to a concrete dlt destination function.

    Usage:

        from dlt_sources.common.destinations import named_destinations

        @dlt.resource(
            name="mathematics_syllabus",
            write_disposition="merge",
            primary_key=["url"],
            destination=named_destinations("ducklake_cianfhoghlaim"),
        )
        def mathematics_syllabus(): ...

    Args:
        name: One of the keys in `DESTINATIONS` (e.g.
            `"ducklake_cianfhoghlaim"`, `"motherduck"`,
            `"filesystem_s3"`, `"iceberg_rest"`).

    Returns:
        A `@dlt.destination`-decorated function (callable) suitable
        for use as the `destination=` argument of a dlt resource or
        source.

    Raises:
        KeyError: If `name` is not in `DESTINATIONS`.

    Reference: openspec/changes/2026-08-24-wave-1-dlt-sources-domain-restructure-v1
    Reference: openspec/changes/2026-08-24-wave-4-ducklake-v1-hardening-v1
    """
    if name not in DESTINATIONS:
        raise KeyError(
            f"named_destinations: unknown destination name {name!r}. "
            f"Available: {sorted(DESTINATIONS.keys())}"
        )
    return DESTINATIONS[name]


__all__ = [
    "DESTINATIONS",
    "DESTINATION_CHOICES",
    # Re-export from _common for convenience
    "DUCKLAKE_NAMESPACE",
    "LEGACY_DUCKLAKE_NAMESPACE_ALIASES",
    "OPTIONAL_ENV_VARS",
    "QUADRANT_METADATA_SCHEMAS",
    "QUADRANT_TO_DUCKLAKE_KEY",
    "REQUIRED_ENV_VARS",
    "BlobBackend",
    "BlobRouterConfig",
    "DestinationChoice",
    "GarageS3BlobDestination",
    "LocalBlobDestination",
    "RcloneBlobConfig",
    "RcloneBlobDestination",
    # Direct destination factory exports
    "get_blob_destination",
    "get_duckdb_destination",
    "get_ducklake_destination",
    "get_filesystem_destination",
    "get_gdrive_rclone_destination",
    "get_iceberg_destination",
    "get_lancedb_destination",
    "get_motherduck_destination",
    "named_destinations",
    "resolve_blob_backend",
    "resolve_ducklake_destination_switch",
    "resolve_garage_bucket",
    "resolve_garage_s3_endpoint",
    "validate_credentials",
]

BlobBackend = _blob_router_mod.BlobBackend
BlobRouterConfig = _blob_router_mod.BlobRouterConfig
GarageS3BlobDestination = _blob_router_mod.GarageS3BlobDestination
LocalBlobDestination = _blob_router_mod.LocalBlobDestination
get_blob_destination = _blob_router_mod.get_blob_destination
resolve_blob_backend = _blob_router_mod.resolve_blob_backend
resolve_garage_bucket = _blob_router_mod.resolve_garage_bucket
resolve_garage_s3_endpoint = _blob_router_mod.resolve_garage_s3_endpoint

get_ducklake_destination = _ducklake_mod.get_ducklake_destination
get_motherduck_destination = _motherduck_mod.get_motherduck_destination
get_filesystem_destination = _filesystem_mod.get_filesystem_destination
get_gdrive_rclone_destination = _gdrive_rclone_mod.get_gdrive_rclone_destination
get_iceberg_destination = _iceberg_mod.get_iceberg_destination
get_lancedb_destination = _lancedb_mod.get_lancedb_destination
RcloneBlobConfig = _gdrive_rclone_mod.RcloneBlobConfig
RcloneBlobDestination = _gdrive_rclone_mod.RcloneBlobDestination
DestinationChoice = _ducklake_mod.DestinationChoice
DESTINATION_CHOICES = _ducklake_mod.DESTINATION_CHOICES
resolve_ducklake_destination_switch = _ducklake_mod.resolve_ducklake_destination_switch

# Re-export the canonical namespace constants + helpers from `_common`
# for downstream code that imports them from this package.
DUCKLAKE_NAMESPACE = _common_mod.DUCKLAKE_NAMESPACE
QUADRANT_METADATA_SCHEMAS = _common_mod.QUADRANT_METADATA_SCHEMAS
QUADRANT_TO_DUCKLAKE_KEY = _common_mod.QUADRANT_TO_DUCKLAKE_KEY
LEGACY_DUCKLAKE_NAMESPACE_ALIASES = _common_mod.LEGACY_DUCKLAKE_NAMESPACE_ALIASES
REQUIRED_ENV_VARS = _common_mod.REQUIRED_ENV_VARS
OPTIONAL_ENV_VARS = _common_mod.OPTIONAL_ENV_VARS
validate_credentials = _common_mod.validate_credentials
