"""atla_korra_aang_film scrape DLT resource.

Class C moving-media source. Animation frame stills and thumbnails are NEVER
stored; only the non-expressive textual descriptor + Aang's 6-stage
longitudinal Book 1→Book 2→Book 3→Avatar State/Energybending mastery
progression (`progression_stage`) is written under Republic of Ireland
`CRRA 2000` & `S.I. No. 567/2021` Regulation 4.
"""
from __future__ import annotations

import datetime
import os
import uuid
from collections.abc import Iterator
from typing import Any

import dlt

CANONICAL_LICENCE = "CRRA-2000-SI-567-2021-TDM-description-only"
CANONICAL_BASIS = "SI_567_2021_Reg4_TDM_NonExpressive"

AANG_PROGRESSION_FRAMES: list[dict[str, Any]] = [
    {
        "id": "aang_stage1_book1_air_nomad_foundation",
        "title": "ATLA Book 1 (S1E3 'The Southern Air Temple') — Air Nomad Spiral Evasion & Glider Currents",
        "wikipedia_url": "https://en.wikipedia.org/wiki/The_Southern_Air_Temple",
        "frame": 1,
        "element": "Air",
        "palette_hex": "#7EC8E3",
        "progression_stage": {
            "stage_index": 1,
            "arc_or_book": "ATLA Book 1: Water (Air Foundation)",
            "capability_unlocked": "Bagua-inspired circular air-scooter and slipstream redirection",
            "visual_evolution": "Translucent pale-cyan wind ribbons following wide spiral arcs with zero rigid collision lines.",
            "pedagogical_mastery_mapping": "Novice",
        },
    },
    {
        "id": "aang_stage2_book1_waterbending_flow",
        "title": "ATLA Book 1 (S1E9 'The Waterbending Scroll' -> Northern Water Tribe) — Push-and-Pull Tidal Flow",
        "wikipedia_url": "https://en.wikipedia.org/wiki/The_Waterbending_Scroll",
        "frame": 2,
        "element": "Water",
        "palette_hex": "#1D6FA5",
        "progression_stage": {
            "stage_index": 2,
            "arc_or_book": "ATLA Book 1: Water",
            "capability_unlocked": "Tai Chi push-and-pull phase transitions (liquid whip to ice shield)",
            "visual_evolution": "Cohesive cobalt-blue fluid arcs transitioning smoothly between specular liquid ribbons and crystalline frost facets.",
            "pedagogical_mastery_mapping": "Apprentice",
        },
    },
    {
        "id": "aang_stage3_book2_earthbending_root",
        "title": "ATLA Book 2 (S2E9 'Bitter Work') — Neutral Jing Immovable Stance & Rock Fracture",
        "wikipedia_url": "https://en.wikipedia.org/wiki/Bitter_Work",
        "frame": 3,
        "element": "Earth",
        "palette_hex": "#5C8001",
        "progression_stage": {
            "stage_index": 3,
            "arc_or_book": "ATLA Book 2: Earth",
            "capability_unlocked": "Hung Gar rooted stance overcoming Aang's evasive bias through direct structural counter-force",
            "visual_evolution": "Angular ochre-and-moss strata blocks rising orthogonally with crisp dust-shear planes.",
            "pedagogical_mastery_mapping": "Practitioner",
        },
    },
    {
        "id": "aang_stage4_book2_seismic_sense",
        "title": "ATLA Book 2 (S2E18 'The Guru' / Toph Training) — Blindfolded Seismic Sense Wavefront Perception",
        "wikipedia_url": "https://en.wikipedia.org/wiki/The_Guru_(Avatar:_The_Last_Airbender)",
        "frame": 4,
        "element": "Earth (Seismic Sub-discipline)",
        "palette_hex": "#8FB339",
        "progression_stage": {
            "stage_index": 4,
            "arc_or_book": "ATLA Book 2: Earth (Mastery Consolidation)",
            "capability_unlocked": "Seismic Sense — listening through ground-wave propagation before acting",
            "visual_evolution": "Monochrome wireframe concentric pulse rings radiating outward across terrain contours.",
            "pedagogical_mastery_mapping": "Practitioner",
        },
    },
    {
        "id": "aang_stage5_book3_sun_warriors_fire",
        "title": "ATLA Book 3 (S3E13 'The Firebending Masters') — Dancing Dragon Breath-of-Life Fire",
        "wikipedia_url": "https://en.wikipedia.org/wiki/The_Firebending_Masters",
        "frame": 5,
        "element": "Fire",
        "palette_hex": "#F77F00",
        "progression_stage": {
            "stage_index": 5,
            "arc_or_book": "ATLA Book 3: Fire",
            "capability_unlocked": "Generative breath-controlled Dancing Dragon firebending & lightning redirection",
            "visual_evolution": "Multi-hued polychromatic gold-crimson-violet dragon vortex replacing destructive monochrome orange blasts.",
            "pedagogical_mastery_mapping": "Master",
        },
    },
    {
        "id": "aang_stage6_finale_avatar_state_energybending",
        "title": "ATLA Book 3 Finale (S3E21 'Sozin's Comet: Avatar Aang') — Elemental Sphere & Lion Turtle Energybending",
        "wikipedia_url": "https://en.wikipedia.org/wiki/Sozin%27s_Comet",
        "frame": 6,
        "element": "Spirit / Energybending (4+1 Synthesis)",
        "palette_hex": "#F8F9FA",
        "progression_stage": {
            "stage_index": 6,
            "arc_or_book": "ATLA Book 3 Finale: Avatar State & Energybending",
            "capability_unlocked": "Simultaneous four-ring elemental gyroscope + non-lethal Lion Turtle spirit energybending",
            "visual_evolution": "Four concentric orbital rings (compressed stone, gale torus, water band, solar corona) resolving into calm bioluminescent spirit light.",
            "pedagogical_mastery_mapping": "Master",
        },
    },
    {
        "id": "korra_s4e13_spirit_portal_harmony",
        "title": "The Legend of Korra (S4E13 'The Last Stand') — Spirit-Energy Deflection & Portal Synthesis",
        "wikipedia_url": "https://en.wikipedia.org/wiki/The_Last_Stand_(The_Legend_of_Korra)",
        "frame": 7,
        "element": "Spirit",
        "palette_hex": "#9B5DE5",
        "progression_stage": {
            "stage_index": 6,
            "arc_or_book": "Legend of Korra Book 4: Balance",
            "capability_unlocked": "Spirit-beam harmonic stabilization & compassionate cross-realm bridge creation",
            "visual_evolution": "Prismatic violet-gold standing wave collapsing into a tranquil vertical aurora column.",
            "pedagogical_mastery_mapping": "Master",
        },
    },
]

_V1_FRAMES = AANG_PROGRESSION_FRAMES


def _live_llm_enabled() -> bool:
    return os.environ.get("LIVE_LLM", "").lower() in {"1", "true", "yes"}


@dlt.resource(
    name="avatar_animation_descriptors",
    write_disposition="merge",
    primary_key=("work", "stage_id"),
)
def avatar_frame_descriptors(
    frames: list[dict[str, Any]] | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield longitudinal ATLA + Korra progression descriptors via `from schemas_src import extractors as b`."""
    resolved_frames = _V1_FRAMES if frames is None else frames
    firecrawl_key_present = bool(os.environ.get("FIRECRAWL_API_KEY"))
    work_title = "Avatar: The Last Airbender + The Legend of Korra continuity"

    for frame in resolved_frames:
        source_url = frame["wikipedia_url"]
        source_timestamp = datetime.datetime.now(tz=datetime.UTC).isoformat()

        record: dict[str, Any] | None = None
        if _live_llm_enabled() and frame.get("local_image") is not None:
            try:
                from schemas_src import extractors as b

                descriptor = b.ExtractAnimationDescriptor(
                    image=frame["local_image"],
                    audio=None,
                    subtitle=f"Stage: {frame['title']}",
                    source_url=source_url,
                    source_frame=int(frame["frame"]),
                    work=work_title,
                    language="en",
                    evidence=f"Longitudinal progression stage: {frame['title']}",
                )
                record = descriptor.model_dump(mode="json")
            except Exception:
                record = None

        if record is None:
            record = {
                "stage_id": frame["id"],
                "title": frame["title"],
                "work": work_title,
                "medium": "animation",
                "language": "en",
                "element": frame["element"],
                "source_url": source_url,
                "source_timestamp": source_timestamp,
                "palette": {
                    "primary_hex": frame["palette_hex"],
                },
                "progression_stage": dict(frame["progression_stage"]),
                "provenance": {
                    "rights_holder": "Nickelodeon / Paramount",
                    "licence": CANONICAL_LICENCE,
                    "irish_copyright_basis": CANONICAL_BASIS,
                    "derivation_class": "description_only",
                    "shippable": False,
                    "shippable_art_path": None,
                },
            }
        else:
            record["stage_id"] = frame["id"]
            record["title"] = frame["title"]
            record["progression_stage"] = (
                record.get("progression_stage") or dict(frame["progression_stage"])
            )
            record["provenance"] = {
                "rights_holder": "Nickelodeon / Paramount",
                "licence": CANONICAL_LICENCE,
                "irish_copyright_basis": CANONICAL_BASIS,
                "derivation_class": "description_only",
                "shippable": False,
                "shippable_art_path": None,
            }
            record.pop("thumb_blob", None)

        record["_acquisition_id"] = str(uuid.uuid4())
        record["_firecrawl_plan"] = "plan_a_keyless"
        record["_firecrawl_key_present"] = firecrawl_key_present
        yield record
