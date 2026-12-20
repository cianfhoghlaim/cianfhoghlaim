"""Dual structural bridge/tunnel/canopy deck masking for bare-earth DTMs & DSMs.

Mitigates two known terrain artifacts in cross-border road-gradient pipelines:
1. Bare-earth DTM bridge trap (e.g. OS Terrain 50 `.asc`, GSI DTM): stripped
   bridge/viaduct decks produce phantom abutment gradients unless masked via OSM
   structure tags (`bridge=yes`, `tunnel=yes`, `viaduct=yes`, `highway=*_link`).
2. Copernicus DEM GLO-30 DSM canopy jump (where FABDEM is quarantined for
   CC BY-NC-SA 4.0): dense woodland polygons overhanging rural roads inflate
   elevation unless interpolated between bare-ground nodes.

Where co-registered 1 m LiDAR DSM and DTM exist, elevated decks with
`DSM - DTM > 3.5 m` are recovered directly (`lidar_dsm_deck_recovered`).

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

DECK_RECOVERY_THRESHOLD_M = 3.5

ElevationMaskMethod = Literal[
    "none_native_bare_earth",
    "osm_structure_interpolated",
    "canopy_interpolated",
    "lidar_dsm_deck_recovered",
]

_MASKED_BOOL_TAGS: tuple[str, ...] = ("bridge", "tunnel", "viaduct")
_TRUTHY_OSM_VALUES: frozenset[str] = frozenset({"yes", "true", "1", "viaduct", "building_passage"})


@dataclass(frozen=True)
class RoadProfileNode:
    """One elevation sample along a road link in native planar metres."""

    distance_m: float
    dtm_elev_m: float
    dsm_elev_m: float | None = None
    osm_tags: Mapping[str, str] | None = None
    in_woodland_canopy: bool = False


@dataclass(frozen=True)
class MaskedElevationSample:
    """Masked elevation sample with explicit QA provenance."""

    distance_m: float
    raw_elev_m: float
    masked_elev_m: float
    elevation_mask_applied: bool
    elevation_mask_method: ElevationMaskMethod


@dataclass(frozen=True)
class MaskedProfileResult:
    samples: tuple[MaskedElevationSample, ...]
    masked_node_count: int
    deck_recovered_count: int
    canopy_interpolated_count: int
    osm_interpolated_count: int
    max_abs_raw_grade_pct: float
    max_abs_masked_grade_pct: float


def is_osm_structure_masked(osm_tags: Mapping[str, str] | None) -> bool:
    """Return True if OSM tags indicate a bridge, tunnel, viaduct, or *_link slip road."""
    if not osm_tags:
        return False
    for key in _MASKED_BOOL_TAGS:
        val = str(osm_tags.get(key) or "").strip().lower()
        if val in _TRUTHY_OSM_VALUES:
            return True
    highway = str(osm_tags.get("highway") or "").strip().lower()
    if highway.endswith("_link"):
        return True
    return False


def is_lidar_elevated_deck(
    dtm_elev_m: float,
    dsm_elev_m: float | None,
    *,
    threshold_m: float = DECK_RECOVERY_THRESHOLD_M,
) -> bool:
    """Return True when co-registered LiDAR shows `DSM - DTM > threshold_m`."""
    if dsm_elev_m is None:
        return False
    return (dsm_elev_m - dtm_elev_m) > threshold_m


def _max_abs_grade_pct(distances: Sequence[float], elevations: Sequence[float]) -> float:
    max_grade = 0.0
    for i in range(1, len(distances)):
        run_m = distances[i] - distances[i - 1]
        if run_m <= 0.0:
            continue
        grade = abs((elevations[i] - elevations[i - 1]) / run_m) * 100.0
        if grade > max_grade:
            max_grade = grade
    return round(max_grade, 4)


def _linear_interpolate(
    distances: Sequence[float],
    elevations: Sequence[float | None],
) -> list[float]:
    """Linearly interpolate `None` gaps between nearest valid bare-ground endpoints."""
    n = len(elevations)
    out = [0.0] * n
    valid_idxs = [i for i, v in enumerate(elevations) if v is not None]
    if not valid_idxs:
        return out

    # Fill leading edge
    first_i = valid_idxs[0]
    first_v = float(elevations[first_i])  # type: ignore[arg-type]
    for i in range(first_i + 1):
        out[i] = first_v

    # Fill interior gaps linearly
    for pos in range(len(valid_idxs) - 1):
        left_i = valid_idxs[pos]
        right_i = valid_idxs[pos + 1]
        left_v = float(elevations[left_i])  # type: ignore[arg-type]
        right_v = float(elevations[right_i])  # type: ignore[arg-type]
        out[left_i] = left_v
        span_d = distances[right_i] - distances[left_i]
        for j in range(left_i + 1, right_i):
            if span_d <= 0.0:
                out[j] = left_v
            else:
                t = (distances[j] - distances[left_i]) / span_d
                out[j] = left_v + t * (right_v - left_v)

    # Fill trailing edge
    last_i = valid_idxs[-1]
    last_v = float(elevations[last_i])  # type: ignore[arg-type]
    for i in range(last_i, n):
        out[i] = last_v

    return out


def apply_dual_structural_mask(
    nodes: Sequence[RoadProfileNode],
    *,
    dem_source_key: str = "os_terrain_50_asc",
    deck_threshold_m: float = DECK_RECOVERY_THRESHOLD_M,
) -> MaskedProfileResult:
    """Apply Pass 1 (OSM/canopy interpolation) and Pass 2 (LiDAR DSM deck recovery).

    Args:
        nodes: Ordered elevation samples along a road link (monotonically increasing `distance_m`).
        dem_source_key: Registry key for the DEM; when `"copernicus_glo30"`, woodland
            canopy polygons trigger DSM canopy interpolation.
        deck_threshold_m: Threshold in metres for `DSM - DTM > threshold_m` deck recovery.
    """
    if not nodes:
        return MaskedProfileResult(
            samples=(),
            masked_node_count=0,
            deck_recovered_count=0,
            canopy_interpolated_count=0,
            osm_interpolated_count=0,
            max_abs_raw_grade_pct=0.0,
            max_abs_masked_grade_pct=0.0,
        )

    distances = [n.distance_m for n in nodes]
    raw_elevs = [n.dtm_elev_m for n in nodes]
    is_glo30 = dem_source_key.strip().lower() == "copernicus_glo30"

    methods: list[ElevationMaskMethod] = []
    interp_inputs: list[float | None] = []
    deck_recovered = 0
    canopy_interp = 0
    osm_interp = 0

    for node in nodes:
        # Pass 2: If co-registered LiDAR shows an elevated deck above threshold, recover deck height
        if is_lidar_elevated_deck(node.dtm_elev_m, node.dsm_elev_m, threshold_m=deck_threshold_m):
            methods.append("lidar_dsm_deck_recovered")
            interp_inputs.append(float(node.dsm_elev_m))  # type: ignore[arg-type]
            deck_recovered += 1
            continue

        # Pass 1a: OSM bridge/tunnel/viaduct/*_link interpolation
        if is_osm_structure_masked(node.osm_tags):
            methods.append("osm_structure_interpolated")
            interp_inputs.append(None)
            osm_interp += 1
            continue

        # Pass 1b: Copernicus GLO-30 DSM woodland canopy interpolation
        if is_glo30 and node.in_woodland_canopy:
            methods.append("canopy_interpolated")
            interp_inputs.append(None)
            canopy_interp += 1
            continue

        methods.append("none_native_bare_earth")
        interp_inputs.append(node.dtm_elev_m)

    # If every single node was masked, keep raw DTM values safely rather than collapsing to 0.0
    if all(v is None for v in interp_inputs):
        masked_elevs = list(raw_elevs)
    else:
        masked_elevs = _linear_interpolate(distances, interp_inputs)

    samples: list[MaskedElevationSample] = []
    for i, node in enumerate(nodes):
        method = methods[i]
        applied = method != "none_native_bare_earth"
        samples.append(
            MaskedElevationSample(
                distance_m=node.distance_m,
                raw_elev_m=round(node.dtm_elev_m, 3),
                masked_elev_m=round(masked_elevs[i], 3),
                elevation_mask_applied=applied,
                elevation_mask_method=method,
            )
        )

    return MaskedProfileResult(
        samples=tuple(samples),
        masked_node_count=deck_recovered + canopy_interp + osm_interp,
        deck_recovered_count=deck_recovered,
        canopy_interpolated_count=canopy_interp,
        osm_interpolated_count=osm_interp,
        max_abs_raw_grade_pct=_max_abs_grade_pct(distances, raw_elevs),
        max_abs_masked_grade_pct=_max_abs_grade_pct(distances, masked_elevs),
    )


__all__ = [
    "DECK_RECOVERY_THRESHOLD_M",
    "ElevationMaskMethod",
    "MaskedElevationSample",
    "MaskedProfileResult",
    "RoadProfileNode",
    "apply_dual_structural_mask",
    "is_lidar_elevated_deck",
    "is_osm_structure_masked",
]
