"""tuatha.agents.media_intel.explorer — the per-medium + cross-medium explorer.

Marimo-backed notebook surface for the per-medium coverage
table + the cross-medium consistency score.
"""
from __future__ import annotations

import math
from typing import Any

CANONICAL_MEDIA_CLASSES = ("comic", "prose", "animation", "gameplay", "official")


def _normalize_medium(medium: str) -> str:
    m = (medium or "unknown").strip().lower()
    if m == "game":
        return "gameplay"
    return m


def _descriptor_axis_vector(descriptor: dict[str, Any], element: str) -> list[float]:
    """Project a 7-axis MediaDescriptor into a 7-d numeric feature vector conditioned on `element`."""
    target = element.strip().lower()
    power = descriptor.get("power_event") or {}
    vis = descriptor.get("visual_grammar") or {}
    pal = descriptor.get("palette") or {}
    vfx = descriptor.get("vfx_vocabulary") or {}
    beat = descriptor.get("narrative_beat") or {}
    trans = descriptor.get("transferability") or {}
    prov = descriptor.get("provenance") or {}

    pe_elem = str(power.get("element", "")).lower()
    elem_match = 1.0 if target and (target == pe_elem or target in pe_elem) else 0.25
    vis_score = 1.0 if vis.get("composition") else 0.2
    pal_score = min(1.0, 0.25 + 0.25 * len(pal.get("dominant_hex") or []))
    vfx_score = 1.0 if vfx.get("particle_class") and vfx.get("particle_class") != "none" else 0.35
    beat_score = 1.0 if beat.get("arc_position") else 0.2
    trans_score = 1.0 if trans.get("in_game_mechanic") else 0.3
    prov_score = 1.0 if prov.get("shippable") is False else 0.0
    return [elem_match, vis_score, pal_score, vfx_score, beat_score, trans_score, prov_score]


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return round(dot / (na * nb), 4)


async def per_medium_coverage(media_descriptors: list[dict[str, Any]]) -> dict[str, int]:
    """Count the descriptors per medium class."""
    counts: dict[str, int] = {}
    for d in media_descriptors:
        medium = d.get("medium", "unknown")
        counts[medium] = counts.get(medium, 0) + 1
    return counts


async def cross_medium_consistency(
    media_descriptors: list[dict[str, Any]],
    element: str,
) -> dict[str, float]:
    """Compute the per-medium cosine similarity over the 7-axis descriptor space."""
    if not media_descriptors:
        return {m: 0.0 for m in CANONICAL_MEDIA_CLASSES}

    by_medium: dict[str, list[list[float]]] = {m: [] for m in CANONICAL_MEDIA_CLASSES}
    all_vecs: list[list[float]] = []
    for d in media_descriptors:
        m = _normalize_medium(str(d.get("medium", "")))
        vec = _descriptor_axis_vector(d, element)
        all_vecs.append(vec)
        if m in by_medium:
            by_medium[m].append(vec)

    if not all_vecs:
        return {m: 0.0 for m in CANONICAL_MEDIA_CLASSES}

    centroid = [
        sum(v[i] for v in all_vecs) / len(all_vecs)
        for i in range(7)
    ]

    result: dict[str, float] = {}
    for m in CANONICAL_MEDIA_CLASSES:
        vecs = by_medium[m]
        if not vecs:
            result[m] = 0.0
        else:
            avg_sim = sum(_cosine_similarity(v, centroid) for v in vecs) / len(vecs)
            result[m] = round(avg_sim, 4)
    return result


async def summarise_corpus(media_descriptors: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a bilingual EN/GA summary of the corpus state."""
    counts = await per_medium_coverage(media_descriptors)
    total = sum(counts.values())
    return {
        "corpus": "media_intel",
        "total_descriptors": total,
        "per_medium": counts,
        "summary_en": f"The 5-class media-intel corpus has {total} descriptors.",
        "summary_ga": f"Tá {total} tuairiscí sa chorpas 5-aicme.",
    }


__all__ = [
    "cross_medium_consistency",
    "per_medium_coverage",
    "summarise_corpus",
]
