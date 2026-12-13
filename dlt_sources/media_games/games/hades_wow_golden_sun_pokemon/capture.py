"""hades_wow_golden_sun_pokemon capture DLT resource.

Class D games source. Local-capture only — zero raw screenshots or pixel
thumbnails are ever stored in outputs. Strictly description-only under
Republic of Ireland `CRRA 2000` & `S.I. No. 567/2021` Regulation 4.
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

_V1_CAPTURE_TARGETS: list[dict[str, str]] = [
    {
        "id": "golden_sun_title_to_venus_lighthouse",
        "title": "Golden Sun — title screen → Venus Lighthouse (headless libretro mgba)",
        "rights_holder": "Camelot Software Planning / Nintendo",
        "stedding_path": "stedding://retro/gba/golden_sun/title_to_venus_lighthouse/",
        "session_log": "headless 60s; libretro mgba core; ludusavi save state slot 1",
        "power_mechanism": "Four-element Djinn set/standby/summon economy cycling Venus, Mars, Jupiter, and Mercury states.",
        "palette_primary": "#D4A017",
    },
    {
        "id": "hades_1_first_boon_roll",
        "title": "Hades 1 — first 10 boon-grant UI states (sunshine stream capture)",
        "rights_holder": "Supergiant Games",
        "stedding_path": "stedding://sunshine/hades_1/first_boon_roll/",
        "session_log": "live capture; sunshine stream; record the first 10 boon-grant events",
        "power_mechanism": "Three-choice modal Olympian boon card presentation with rarity border glow and slot-specific modifier tags.",
        "palette_primary": "#E85D04",
    },
    {
        "id": "hades_2_arcana_and_selene_hex",
        "title": "Hades II — Arcana card loadout & Selene Moon Hex progression",
        "rights_holder": "Supergiant Games",
        "stedding_path": "stedding://sunshine/hades_2/arcana_and_selene_hex/",
        "session_log": "live capture; sunshine stream; Arcana grasp budget + lunar hex path",
        "power_mechanism": "Grasp-budgeted passive Arcana grid paired with branching lunar phase hex skill tree.",
        "palette_primary": "#6C63FF",
    },
    {
        "id": "wow_first_quest_chain",
        "title": "World of Warcraft — first level-1 quest chain HUD + power-usage frames",
        "rights_holder": "Blizzard Entertainment",
        "stedding_path": "stedding://sunshine/wow/first_quest_chain/",
        "session_log": "live capture; sunshine stream; first level-1 quest chain + the first combat",
        "power_mechanism": "Cooldown-gated hotbar rotation with quest objective tracker and progressive talent unlock signalling.",
        "palette_primary": "#2B6CB0",
    },
    {
        "id": "pokemon_red_blue_brock_battle",
        "title": "Pokémon Red/Blue — first gym battle (Brock) type-chart UI",
        "rights_holder": "Nintendo / Creatures Inc. / GAME FREAK",
        "stedding_path": "stedding://retro/gb/pokemon_red_blue/brock_battle/",
        "session_log": "headless 30s; libretro gambatte core; ludusavi save state slot 1",
        "power_mechanism": "Turn-based elemental effectiveness multiplier matrix with companion evolution milestones.",
        "palette_primary": "#38A169",
    },
]


def _live_llm_enabled() -> bool:
    return os.environ.get("LIVE_LLM", "").lower() in {"1", "true", "yes"}


@dlt.resource(
    name="gameplay_capture_descriptors",
    write_disposition="merge",
    primary_key=("work", "source_url"),
)
def gameplay_capture_descriptors(
    targets: list[dict[str, str]] | None = None,
) -> Iterator[dict[str, Any]]:
    """Per-capture-target gameplay descriptor using `from baml_client import b`."""
    resolved_targets = _V1_CAPTURE_TARGETS if targets is None else targets
    for target in resolved_targets:
        source_url = target["stedding_path"]
        source_timestamp = datetime.datetime.now(tz=datetime.UTC).isoformat()

        record: dict[str, Any] | None = None
        if _live_llm_enabled() and target.get("local_image") is not None:
            try:
                from baml_client import b

                descriptor = b.ExtractGameplayDescriptor(
                    image=target["local_image"],  # type: ignore[arg-type]
                    session_log=target["session_log"],
                    source_url=source_url,
                    source_timestamp=source_timestamp,
                    work=target["title"],
                    language="en",
                    evidence=f"Capture: {target['title']}",
                )
                record = descriptor.model_dump(mode="json")
            except Exception:
                record = None

        if record is None:
            record = {
                "work": target["title"],
                "medium": "game",
                "language": "en",
                "source_url": source_url,
                "source_timestamp": source_timestamp,
                "power_event": {
                    "mechanism": target.get("power_mechanism", ""),
                    "session_log": target["session_log"],
                },
                "palette": {
                    "primary_hex": target.get("palette_primary", "#D4A017"),
                },
                "provenance": {
                    "rights_holder": target.get("rights_holder", "Supergiant Games"),
                    "licence": CANONICAL_LICENCE,
                    "irish_copyright_basis": CANONICAL_BASIS,
                    "derivation_class": "description_only",
                    "shippable": False,
                    "shippable_art_path": None,
                },
            }
        else:
            record["provenance"] = {
                "rights_holder": target.get("rights_holder", "Supergiant Games"),
                "licence": CANONICAL_LICENCE,
                "irish_copyright_basis": CANONICAL_BASIS,
                "derivation_class": "description_only",
                "shippable": False,
                "shippable_art_path": None,
            }
            record.pop("thumb_blob", None)

        record["_acquisition_id"] = str(uuid.uuid4())
        record["_firecrawl_plan"] = "n/a"
        record["_firecrawl_key_present"] = bool(os.environ.get("FIRECRAWL_API_KEY"))
        yield record
