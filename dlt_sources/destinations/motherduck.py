"""dlt_sources.destinations.motherduck — delegates to cianfhoghlaim.dlt_common."""
from __future__ import annotations

import os
from typing import Any

from cianfhoghlaim.dlt_common.destinations import get_motherduck_destination

DEFAULT_MOTHERDUCK_DATABASE: str = os.getenv(
    "CIANFHOGHLAIM_MOTHERDUCK_DB",
    "md:cianfhoghlaim",
)

__all__ = [
    "DEFAULT_MOTHERDUCK_DATABASE",
    "get_motherduck_destination",
]
