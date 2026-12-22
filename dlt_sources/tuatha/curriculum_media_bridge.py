"""Tuatha Gamified Graphic Novel & Animation → British Isles Syllabus Mapping (Case Study 5).

Sourced from `Tuatha Gamified Learning Integration Plan.pdf`.
Strictly description-only (`shippable = false`): stores ONLY structured pedagogical
descriptors, visual-grammar palettes, and syllabus learning-outcome alignments
(IE Leaving Cert, NI CCEA / UK GCSE & A-Level, Celtic vernaculars) — NEVER
copyrighted comic panels, frames, or game art pixels.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt


@dlt.source(name="tuatha_curriculum_media_bridge")
def tuatha_curriculum_media_bridge_source():
    """Description-only (`shippable=false`) media-to-syllabus alignment source."""
    now = datetime.now(UTC).isoformat()

    @dlt.resource(
        name="tuatha_media_syllabus_alignments",
        write_disposition="merge",
        primary_key=["alignment_id"],
    )
    def tuatha_media_syllabus_alignments() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "alignment_id": "hades_lc_english_comparative",
                "media_class": "hades_roguelike",
                "curriculum_framework": "IE Leaving Certificate English (Comparative Study)",
                "pedagogical_axis": "Cultural Context & Theme/Issue — Mythic Persistence & Agency",
                "vernacular_multiplier": 1.5,
                "shippable": False,
                "description_only": True,
                "ingested_at": now,
            },
            {
                "alignment_id": "avatar_lc_art_visual_grammar",
                "media_class": "avatar_animation",
                "curriculum_framework": "IE Leaving Certificate Art & UK GCSE Media Studies",
                "pedagogical_axis": "Elemental Colour Palette, Storyboard Framing & Visual Storytelling",
                "vernacular_multiplier": 1.5,
                "shippable": False,
                "description_only": True,
                "ingested_at": now,
            },
            {
                "alignment_id": "xmen_hickman_ccea_gcse_ethics",
                "media_class": "graphic_novel_hickman",
                "curriculum_framework": "NI CCEA GCSE / A-Level English Literature & Citizenship",
                "pedagogical_axis": "Infographic Worldbuilding, Governance Systems & Minority Rights Allegory",
                "vernacular_multiplier": 1.5,
                "shippable": False,
                "description_only": True,
                "ingested_at": now,
            },
            {
                "alignment_id": "wot_celtic_mythology_parallel",
                "media_class": "wheel_of_time_epic",
                "curriculum_framework": "BIEP v3 Celtic Vernaculars & Comparative Mythology (ga/cy/gd)",
                "pedagogical_axis": "Oral Tradition Motifs, Cyclic Time & Folklore Lineage",
                "vernacular_multiplier": 1.5,
                "shippable": False,
                "description_only": True,
                "ingested_at": now,
            },
        ]

    return tuatha_media_syllabus_alignments


__all__ = ["tuatha_curriculum_media_bridge_source"]
