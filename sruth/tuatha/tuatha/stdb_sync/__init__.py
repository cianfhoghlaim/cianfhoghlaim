"""SpacetimeDB 2.10+ staged syllabus static-data publisher (BitCraftPublic pattern)."""

from .publish_syllabus_static_data import (
    build_chemistry_seed_bundle,
    publish_static_data_bundle,
)

__all__ = ["build_chemistry_seed_bundle", "publish_static_data_bundle"]
