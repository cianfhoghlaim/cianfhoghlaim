"""dlt_sources.destinations.filesystem — delegates to cianfhoghlaim.dlt_common."""
from __future__ import annotations

from cianfhoghlaim.dlt_common.destinations import (
    FilesystemBackend,
    get_filesystem_destination,
)

__all__ = ["FilesystemBackend", "get_filesystem_destination"]
