"""Cross-medium media intelligence DLT source (`dlt_sources.media_intel`).

Strictly description-only (`shippable = false`): aligns structured pedagogical
and design-pattern descriptors across animation (Avatar), comics (Hickman X-Men /
DC Absolute), games (Hades / GBA homage), prose (Wheel of Time), and Celtic
history research for the Tuatha British Isles MMO & BIEP Comparative Study.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt

from .curriculum_media_bridge import tuatha_curriculum_media_bridge_source

CROSS_MEDIA_COMPARISONS: tuple[dict[str, Any], ...] = (
    {
        "comparison_id": "tuatha_elemental_palette_hades_avatar",
        "media_kinds": ["games", "animation"],
        "primary_work": "hades_roguelike",
        "secondary_work": "avatar_last_airbender",
        "pedagogical_lens": "Elemental Visual Grammar & Particle Companion Feedback",
        "curriculum_targets": ["IE_LC_Art", "UK_GCSE_Media_Studies"],
        "vernacular_multiplier": 1.5,
        "shippable": False,
        "score": 0.94,
    },
    {
        "comparison_id": "tuatha_worldbuilding_hickman_wot_celtic",
        "media_kinds": ["comics", "prose", "celtic_history"],
        "primary_work": "hickman_xmen_infographics",
        "secondary_work": "wheel_of_time_prose",
        "pedagogical_lens": "Systemic Governance Diagrams & Oral Folklore Lineage",
        "curriculum_targets": ["IE_LC_English_Comparative", "NI_CCEA_GCSE_English_Lit"],
        "vernacular_multiplier": 1.5,
        "shippable": False,
        "score": 0.91,
    },
    {
        "comparison_id": "tuatha_formative_progression_hades_gba",
        "media_kinds": ["games", "curriculum"],
        "primary_work": "hades_boon_tier_grammar",
        "secondary_work": "golden_sun_djinn_pedagogy",
        "pedagogical_lens": "5-Rung Evidence Ladder & Adaptive Formative Mastery",
        "curriculum_targets": ["IE_LC_Computer_Science", "ENG_NCCE_KS4_Computing"],
        "vernacular_multiplier": 1.5,
        "shippable": False,
        "score": 0.93,
    },
)


@dlt.source(name="media_intel")
def media_intel_source():
    """Yield cross-medium pedagogical comparisons and syllabus bridge alignments."""
    now = datetime.now(UTC).isoformat()

    @dlt.resource(
        name="media_intel_comparisons",
        write_disposition="merge",
        primary_key="comparison_id",
    )
    def comparisons() -> Iterator[dict[str, Any]]:
        for row in CROSS_MEDIA_COMPARISONS:
            yield {**row, "ingested_at": now}

    bridge_source = tuatha_curriculum_media_bridge_source()
    return [comparisons, *bridge_source.resources.values()]


__all__ = [
    "CROSS_MEDIA_COMPARISONS",
    "media_intel_source",
    "tuatha_curriculum_media_bridge_source",
]
