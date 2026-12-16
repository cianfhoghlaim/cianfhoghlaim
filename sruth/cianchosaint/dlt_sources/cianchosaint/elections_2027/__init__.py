"""Zone A (`ClearanceScope.PUBLIC`) 2027-2029 British Isles Electoral, Census & Statistical-Geography Atlas."""
from __future__ import annotations

from .electoral_and_census_atlas import (
    CONTEST_CATALOG,
    ENGLAND_GE_REGIONS,
    LIVERPOOL_2027_WARD_CLUSTERS,
    NI_2027_ASSEMBLY_CONSTITUENCIES,
    NI_2027_LOCAL_COUNCILS,
    ROI_GE_DAIL_CLUSTERS,
    STATISTICAL_UNIT_CROSSWALK,
    build_elections_2027_atlas_bundle,
)
from .simulator import simulate_electoral_scenario

__all__ = [
    "CONTEST_CATALOG",
    "ENGLAND_GE_REGIONS",
    "LIVERPOOL_2027_WARD_CLUSTERS",
    "NI_2027_ASSEMBLY_CONSTITUENCIES",
    "NI_2027_LOCAL_COUNCILS",
    "ROI_GE_DAIL_CLUSTERS",
    "STATISTICAL_UNIT_CROSSWALK",
    "build_elections_2027_atlas_bundle",
    "simulate_electoral_scenario",
]
