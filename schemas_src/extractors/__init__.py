"""Canonical registry of all transpiled `@structured_extractor` callables."""
from __future__ import annotations

from cianfhoghlaim.structured_output import EXTRACTORS

from . import _shared as __shared
from . import british_isles as _british_isles
from . import ciancheiltis as _ciancheiltis
from . import processing as _processing
from . import sruth as _sruth
from . import tuatha as _tuatha

def __getattr__(name: str):
    return getattr(EXTRACTORS, name)

__all__ = ["EXTRACTORS"]
from . import sruth_cta_disability_welfare as _sruth_cta_disability_welfare  # noqa: F401
from . import sruth_ni_primary_care_mchp as _sruth_ni_primary_care_mchp  # noqa: F401
