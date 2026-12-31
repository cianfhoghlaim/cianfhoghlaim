"""dlt_sources/media_comics/comics/dc_absolute_superman/absolute_superman_ingest.py.

Ingests 5 rich, description-only (`shippable: False`, zero pixel fields)
**Sol (Dust of Krypton AI)** particle companion formation records from DC's
*Absolute Superman* (Jason Aaron & Rafa Sandoval, 2024-) plus their mapped
Tuatha `AnamParticle` Celtic spirit counterparts (`Lugh`, `Brigid`, `Manannan`,
`Ogma`, `TheDagda`).

Compliant with Republic of Ireland `CRRA 2000` & `S.I. No. 567/2021` Reg 4
(non-expressive TDM design-pattern extraction; zero pixels/thumbnails stored).
"""
from __future__ import annotations

import datetime
import json
import os
import uuid
from collections.abc import Iterator
from typing import Any

import dlt

CANONICAL_LICENCE = "CRRA-2000-SI-567-2021-TDM-description-only"
CANONICAL_BASIS = "SI_567_2021_Reg4_TDM_NonExpressive"

SOL_FORMATIONS: tuple[dict[str, Any], ...] = (
    {
        "issue_id": "absolute-superman-2024-001",
        "page_number": 6,
        "panel_id": "as001-p06-ambient-cloak",
        "particle_form": "Dust",
        "formation_state": "AmbientCloak",
        "celtic_deity": "Lugh",
        "color_hex": "#B22222",
        "anam_color_hex": "#D4A017",
        "motion_description": (
            "Cohesive low-turbulence laminar mantle of suspended particulate motes "
            "draping the shoulders with gentle convective drift at the trailing hem."
        ),
        "anam_motion": (
            "Solar-gold Lugh motes orbiting the learner's avatar in calm laminar cadence "
            "during foundational reading and bilingual vocabulary study."
        ),
        "character_attribution": "sol-dust-of-krypton-companion",
        "companion_entity_name": "Sol (Dust of Krypton AI)",
        "progression_beat": (
            "Initial bond state: sentient mineral swarm maintains passive thermal "
            "equilibrium and situational awareness around its wearer."
        ),
        "anam_companion_translation": (
            "Novice ANAM state (Lugh): calm ambient aura signifying verified syllabus "
            "engagement before active formative assessment begins."
        ),
        "description_en": (
            "Lugh Solar Cloak — steady golden spirit motes swirling softly around "
            "the learner during bilingual concept discovery."
        ),
        "description_ga": (
            "Brat Gréine Lú — cáithníní órga anama ag gluaiseacht go réidh timpeall "
            "an fhoghlaimeora le linn fionnachtana coincheapa dátheangacha."
        ),
        "vernacular_descriptions": {
            "ga": "Brat Gréine Lú — cáithníní órga suaimhneacha anama.",
            "gd": "Cleòc Grèine Lugh — mìrean òir ciùine timcheall an neach-ionnsachaidh.",
            "cy": "Mantell Haul Lleu — gronynnau aur tawel o amgylch y dysgwr.",
            "gv": "Cloak Greiney Lugh — breneenyn airh sheeoil.",
            "kw": "Mantel Howl Lleu — gronennow owr kosel.",
        },
        "source_page_url": "https://www.dc.com/comics/absolute-superman-2024/absolute-superman-1",
    },
    {
        "issue_id": "absolute-superman-2024-002",
        "page_number": 11,
        "panel_id": "as002-p11-protective-barrier",
        "particle_form": "Aura",
        "formation_state": "ProtectiveBarrier",
        "celtic_deity": "Brigid",
        "color_hex": "#C83228",
        "anam_color_hex": "#E86F2C",
        "motion_description": (
            "Interlocking hexagonal lattice dome formed as suspended mineral grains "
            "densify along a hemispherical pressure front to deflect incoming kinetic load."
        ),
        "anam_motion": (
            "Hearth-amber Brigid embers weaving a protective geodesic ward when "
            "scaffolding hints and safeguarding guardrails support a learner's retry."
        ),
        "character_attribution": "sol-dust-of-krypton-companion",
        "companion_entity_name": "Sol (Dust of Krypton AI)",
        "progression_beat": (
            "Defensive synchronization: the AI swarm anticipates hazard vectors and "
            "rigidifies instantaneously into an impact-absorbing shell."
        ),
        "anam_companion_translation": (
            "Apprentice ANAM state (Brigid): supportive hearth-shield activated during "
            "worked-step scaffolding and safe error recovery."
        ),
        "description_en": (
            "Brigid Hearth Barrier — warm amber ember-lattice shielding the learner "
            "during scaffolded formative retries and lab safety checks."
        ),
        "description_ga": (
            "Sciath Teallaigh Bhríde — laitís bhláthach ómra a chosnaíonn an "
            "foghlaimeoir le linn athdhéanamh scafallaithe agus seiceálacha sábháilteachta."
        ),
        "vernacular_descriptions": {
            "ga": "Sciath Teallaigh Bhríde — laitís chosanta ómra.",
            "gd": "Sgiath Teallaich Bhrìghde — lìonra dìon òmar-dhearg.",
            "cy": "Tarian Aelwyd Ffraid — dellten amddiffynnol ambr.",
            "gv": "Skeayl Chiollagh Vreeshey — coodagh ambyr.",
            "kw": "Skos Oles Bred — kelli difresus.",
        },
        "source_page_url": "https://www.dc.com/comics/absolute-superman-2024/absolute-superman-2",
    },
    {
        "issue_id": "absolute-superman-2024-003",
        "page_number": 14,
        "panel_id": "as003-p14-kinetic-swarm",
        "particle_form": "Plume",
        "formation_state": "KineticSwarm",
        "celtic_deity": "Manannan",
        "color_hex": "#D9381E",
        "anam_color_hex": "#1B9AAA",
        "motion_description": (
            "High-velocity helical vortex ribbons accelerating along tangential "
            "streamlines with synchronized angular momentum bursts."
        ),
        "anam_motion": (
            "Pelagic teal Manannán wave-spirals surging in harmonic eddies as the "
            "learner chains multi-step STEM derivations and cross-topic connections."
        ),
        "character_attribution": "sol-dust-of-krypton-companion",
        "companion_entity_name": "Sol (Dust of Krypton AI)",
        "progression_beat": (
            "Active propulsion mastery: companion particles shift from passive defense "
            "to coordinated multi-vector momentum transfer."
        ),
        "anam_companion_translation": (
            "Practitioner ANAM state (Manannan): fluid oceanic vortex unlocked by "
            "sustained multi-step problem-solving streaks."
        ),
        "description_en": (
            "Manannán Tidal Swarm — teal oceanic currents spiralling in rapid unison "
            "during multi-step calculus, titration, and algorithmic flow mastery."
        ),
        "description_ga": (
            "Conair Taoide Mhanannáin — sruthanna gorma mara ag casadh ar luas le "
            "linn máistreachta ar chalcalas, toirtmheascadh agus algartaim."
        ),
        "vernacular_descriptions": {
            "ga": "Conair Taoide Mhanannáin — guairneáin mhara ghorma.",
            "gd": "Cuairt-mara Mhanannain — sruthan mara gorm-uaine.",
            "cy": "Haid Llanw Manawydan — troelliadau môr gwyrddlas.",
            "gv": "Skeayl Keayn Manannan — cassey marrey.",
            "kw": "Heslan Mor Manawydan — frosow glas.",
        },
        "source_page_url": "https://www.dc.com/comics/absolute-superman-2024/absolute-superman-3",
    },
    {
        "issue_id": "absolute-superman-2024-004",
        "page_number": 9,
        "panel_id": "as004-p09-ogham-glyph-projection",
        "particle_form": "Spark",
        "formation_state": "OghamGlyphProjection",
        "celtic_deity": "Ogma",
        "color_hex": "#E24C2C",
        "anam_color_hex": "#7B5EA7",
        "motion_description": (
            "Precision volumetric suspension in mid-air where glowing micro-grains "
            "align along crisp orthogonal stemlines to render structured holographic telemetry."
        ),
        "anam_motion": (
            "Luminous amethyst Ogma motes aligning along vertical Ogham stemlines "
            "(Beith-Luis-Nin notches) when native Celtic vernacular mastery unlocks the 1.5x ANAM bonus."
        ),
        "character_attribution": "sol-dust-of-krypton-companion",
        "companion_entity_name": "Sol (Dust of Krypton AI)",
        "progression_beat": (
            "Linguistic & analytical interface: Sol projects archival telemetry and "
            "diagnostic diagrams in mid-air via disciplined spatial particle indexing."
        ),
        "anam_companion_translation": (
            "Scholar ANAM state (Ogma): Ogham inscription projection triggered whenever "
            "a learner completes a formative task in Gaeilge, Cymraeg, Gàidhlig, Gaelg, or Kernewek."
        ),
        "description_en": (
            "Ogma Ogham Projection — luminescent violet spirit grains crystallising into "
            "Ogham stemline glyphs to celebrate 1.5x Celtic vernacular mastery."
        ),
        "description_ga": (
            "Teilgean Oghaim Oghma — cáithníní corcra lonracha ag cruthú inscríbhinní "
            "Oghaim mar cheiliúradh ar an mbónas 1.5x sa Ghaeilge agus sna teangacha Ceilteacha."
        ),
        "vernacular_descriptions": {
            "ga": "Teilgean Oghaim Oghma — glifí Oghaim lonracha.",
            "gd": "Dealbh Ogham Oghma — litrichean Ogham solais.",
            "cy": "Tafluniad Ogam Ogmios — arysgrifau goleuol.",
            "gv": "Scaa-chaslys Ogham Ogma — screeuyn sollys.",
            "kw": "Towlen Ogam Ogmios — lytherennow golow.",
        },
        "source_page_url": "https://www.dc.com/comics/absolute-superman-2024/absolute-superman-4",
    },
    {
        "issue_id": "absolute-superman-2024-005",
        "page_number": 18,
        "panel_id": "as005-p18-scout-wisp",
        "particle_form": "Ray",
        "formation_state": "ScoutWisp",
        "celtic_deity": "TheDagda",
        "color_hex": "#EC583A",
        "anam_color_hex": "#2E8B57",
        "motion_description": (
            "Detached coherent filament wisp darting ahead along a curved reconnaissance "
            "spline while maintaining phase-locked harmonic return pulses."
        ),
        "anam_motion": (
            "Emerald Dagda harp-wisp gliding ahead across the cross-jurisdiction "
            "curriculum map to illuminate equivalent topics across the 8 British Isles nations."
        ),
        "character_attribution": "sol-dust-of-krypton-companion",
        "companion_entity_name": "Sol (Dust of Krypton AI)",
        "progression_beat": (
            "Autonomous reconnaissance: a sub-cluster detaches cleanly to scout "
            "distant terrain and relay structural topological cues back to the core."
        ),
        "anam_companion_translation": (
            "Master ANAM state (TheDagda): autonomous pathfinder wisp highlighting "
            "cross-nation syllabus equivalencies (NCCA ↔ AQA ↔ SQA ↔ WJEC ↔ CCEA)."
        ),
        "description_en": (
            "Dagda Pathfinder Wisp — emerald harmonic wisp scouting ahead across "
            "the 8-jurisdiction British Isles equivalency graph."
        ),
        "description_ga": (
            "Soilsiú Treorach an Daghdha — splanc ghlas cheolmhar ag treorú an "
            "fhoghlaimeora trasna léarscáil choibhéise na nOileán."
        ),
        "vernacular_descriptions": {
            "ga": "Soilsiú Treorach an Daghdha — treoraí glas tras-dlínse.",
            "gd": "Solas-treòrachaidh an Dagda — stiùiriche uaine.",
            "cy": "Canllaw Gwyrdd y Dagda — goleuni arweiniol.",
            "gv": "Lostan Leeideilagh yn Dagda — sollys glass.",
            "kw": "Golow Hembrenkyas an Dagda — lughesen wer.",
        },
        "source_page_url": "https://www.dc.com/comics/absolute-superman-2024/absolute-superman-5",
    },
)

SOL_ANAM_COUNTERPARTS: dict[str, str] = {
    row["formation_state"]: row["celtic_deity"] for row in SOL_FORMATIONS
}


def _provenance_dict() -> dict[str, Any]:
    return {
        "rights_holder": "DC Comics",
        "licence": CANONICAL_LICENCE,
        "irish_copyright_basis": CANONICAL_BASIS,
        "derivation_class": "description_only",
        "shippable": False,
        "shippable_art_path": None,
    }


def _live_llm_enabled() -> bool:
    return os.environ.get("LIVE_LLM", "").lower() in {"1", "true", "yes"}


def _build_sol_particle_record(spec: dict[str, Any], frame_index: int, run_id: str) -> dict[str, Any]:
    now_iso = datetime.datetime.now(tz=datetime.UTC).isoformat()
    if _live_llm_enabled() and spec.get("local_panel_image") is not None:
        try:
            from schemas_src import extractors as b

            extracted = b.ExtractComicParticle(
                image=spec["local_panel_image"],
                issue_context=(
                    f"Absolute Superman {spec['issue_id']} p.{spec['page_number']} "
                    f"Sol formation={spec['formation_state']} (description-only TDM)"
                ),
            )
            dumped = extracted.model_dump()
            dumped["provenance"] = _provenance_dict()
            dumped.pop("thumb_blob", None)
            return dumped
        except Exception:
            pass

    from schemas_src import types as bt

    typed_frame = bt.ComicParticleFrame(
        issue_id=spec["issue_id"],
        page_number=int(spec["page_number"]),
        panel_id=spec["panel_id"],
        particle_form=bt.ComicParticleForm(spec["particle_form"]),
        color_hex=spec["color_hex"],
        motion_description=spec["motion_description"],
        character_attribution=spec["character_attribution"],
        companion_entity_name=spec["companion_entity_name"],
        formation_state=bt.CompanionFormationState(spec["formation_state"]),
        progression_beat=spec["progression_beat"],
        anam_companion_translation=spec["anam_companion_translation"],
        source_page_url=spec["source_page_url"],
        provenance=bt.MediaPowerProvenance(
            rights_holder="DC Comics",
            licence=CANONICAL_LICENCE,
            irish_copyright_basis=bt.IrishCopyrightBasis.SI_567_2021_Reg4_TDM_NonExpressive,
            derivation_class="description_only",
            shippable=False,
            shippable_art_path=None,
        ),
        run_id=run_id,
        frame_index=frame_index,
        captured_at=now_iso,
    )
    return typed_frame.model_dump(mode="json")


def _build_anam_counterpart_record(
    spec: dict[str, Any],
    run_id: str,
) -> dict[str, Any]:
    now_iso = datetime.datetime.now(tz=datetime.UTC).isoformat()
    from schemas_src import types as bt

    if _live_llm_enabled():
        try:
            from schemas_src import extractors as b

            payload_json = json.dumps(
                {
                    "panel_id": spec["panel_id"],
                    "formation_state": spec["formation_state"],
                    "motion_description": spec["motion_description"],
                    "target_deity": spec["celtic_deity"],
                }
            )
            mapped = b.MapToAnamParticle(
                source=bt.AnamSource.Comic,
                source_payload=payload_json,
                bias_mode=bt.BiasMode.DescriptionHeavy,
            )
            dumped = mapped.model_dump(mode="json")
            dumped["provenance"] = _provenance_dict()
            dumped.pop("thumb_blob", None)
            return dumped
        except Exception:
            pass

    anam = bt.AnamParticle(
        anam_id=f"Comic:{spec['panel_id']}:{spec['celtic_deity']}",
        source=bt.AnamSource.Comic,
        source_id=spec["panel_id"],
        celtic_deity=bt.CelticDeity(spec["celtic_deity"]),
        anam_color_hex=spec["anam_color_hex"],
        anam_motion=spec["anam_motion"],
        formation_state=bt.CompanionFormationState(spec["formation_state"]),
        description_en=spec["description_en"],
        description_ga=spec["description_ga"],
        vernacular_descriptions=dict(spec["vernacular_descriptions"]),
        bias_mode=bt.BiasMode.DescriptionHeavy,
        provenance=bt.MediaPowerProvenance(
            rights_holder="DC Comics",
            licence=CANONICAL_LICENCE,
            irish_copyright_basis=bt.IrishCopyrightBasis.SI_567_2021_Reg4_TDM_NonExpressive,
            derivation_class="description_only",
            shippable=False,
            shippable_art_path=None,
        ),
        run_id=run_id,
        generated_at=now_iso,
    )
    return anam.model_dump(mode="json")


@dlt.resource(
    name="absolute_superman_sol_formations",
    write_disposition="merge",
    primary_key="panel_id",
)
def absolute_superman_sol_formations(
    formations: tuple[dict[str, Any], ...] = SOL_FORMATIONS,
) -> Iterator[dict[str, Any]]:
    """Yield the 5 Sol (Dust of Krypton) companion swarm formation descriptors."""
    run_id = f"sol-tdm-{uuid.uuid4().hex[:12]}"
    for idx, spec in enumerate(formations, start=1):
        yield _build_sol_particle_record(spec, frame_index=idx, run_id=run_id)


@dlt.resource(
    name="absolute_superman_anam_particles",
    write_disposition="merge",
    primary_key="anam_id",
)
def absolute_superman_anam_particles(
    formations: tuple[dict[str, Any], ...] = SOL_FORMATIONS,
) -> Iterator[dict[str, Any]]:
    """Yield the 5 mapped Tuatha `AnamParticle` Celtic deity spirit counterparts."""
    run_id = f"anam-sol-{uuid.uuid4().hex[:12]}"
    for spec in formations:
        yield _build_anam_counterpart_record(spec, run_id=run_id)


@dlt.source(name="dc_absolute_superman")
def dc_absolute_superman_source() -> list[Any]:
    """Aggregate both Sol formation descriptors and mapped Tuatha ANAM particles."""
    return [
        absolute_superman_sol_formations(),
        absolute_superman_anam_particles(),
    ]


__all__ = [
    "CANONICAL_BASIS",
    "CANONICAL_LICENCE",
    "SOL_ANAM_COUNTERPARTS",
    "SOL_FORMATIONS",
    "absolute_superman_anam_particles",
    "absolute_superman_sol_formations",
    "dc_absolute_superman_source",
]
