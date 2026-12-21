"""cianfhoghlaim.dlt — DLT ingestion layer + cross-jurisdiction registry + common helpers.

Post-v7 flattening: this directory IS the canonical location of the
`cianfhoghlaim.dlt` Python sub-module. Earlier layouts used a
`dlt/sources/` directory; the canonical entries now live as direct
siblings (`dlt/british_isles/`, `dlt/commonwealth/`, etc.).
"""
# Post-v7: import from the canonical sibling submodules directly.
from dlt_sources import (
    british_isles,
    common,
)

__all__ = ["british_isles", "common"]
__version__ = "0.4.0"
