"""agents/adk/tools/media_library.py — the cross-media design-pattern library.

Per the 2026-10-10-media-intel-and-curriculum-hydration-v1 saga change
and the Republic of Ireland Copyright Compliance posture (`CRRA 2000` &
`S.I. No. 567/2021` Reg 3/4 Text and Data Mining non-expressive abstraction).

This module is the canonical inspiration surface for the Tuatha British
Isles MMO. It generalises the retro-only ``RETRO_LIBRARY`` into a
**four-class** description-only media library:

  - Class A — **Comics** — DC *Absolute Superman* (Sol / Dust of Krypton AI
    particle companion) + Jonathan Hickman's Marvel saga (*FF*, *Avengers /
    New Avengers*, *Infinity*, *Secret Wars*, *House of X / Powers of X*
    data-page typographic infographic grammar & mutant circuits)
  - Class B — **The Wheel of Time** — prose (+ per-chapter) — channeling
  - Class C — **Avatar: The Last Airbender / Legend of Korra** — animation —
    the 4+1 elements & Aang's longitudinal Book 1→2→3→Energybending mastery
  - Class D — **Hades / Hades II** — game — Olympian boons / rogue-lite

Every entry is **description-only**: the module records the *design
pattern* (power economy, visual grammar, palette, companion swarm kinematics)
and never any literal pixel, panel, frame, or game asset.
``MediaEntry.provenance.shippable`` is enforced ``False`` at construction;
``assert_description_only()`` re-checks the whole library.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

logger = logging.getLogger(__name__)

CANONICAL_IRISH_LICENCE = "CRRA-2000-SI-567-2021-TDM-description-only"
CANONICAL_IRISH_COPYRIGHT_BASIS = "SI_567_2021_Reg4_TDM_NonExpressive"


class MediaClass(StrEnum):
    """The four media-intel classes + the legacy retro tier."""

    COMIC = "comic"
    PROSE = "prose"
    ANIMATION = "animation"
    GAME = "game"
    RETRO = "retro"


class MediaMedium(StrEnum):
    """The medium of the source work (mirrors the Pydantic v2 MediaMedium enum)."""

    COMIC = "Comic"
    PROSE = "Prose"
    ANIMATION = "Animation"
    GAME = "Game"
    FILM = "Film"


class PowerSystemKind(StrEnum):
    """Mirrors ``schemas_src/media/media_power_system.py::PowerSystemKind``."""

    DIVINE_BOON = "DivineBoon"
    ELEMENTAL_BENDING = "ElementalBending"
    MUTANT_GENE = "MutantGene"
    CHANNELING = "Channeling"
    COSMIC = "Cosmic"
    OTHER = "Other"


@dataclass(frozen=True)
class Provenance:
    """Description-only provenance under Irish CRRA 2000 & S.I. No. 567/2021.

    ``shippable`` is strictly ``False`` and ``shippable_art_path`` is always ``None``.
    """

    rights_holder: str
    licence: str = CANONICAL_IRISH_LICENCE
    irish_copyright_basis: str = CANONICAL_IRISH_COPYRIGHT_BASIS
    derivation_class: str = "description_only"
    shippable: bool = field(default=False)
    shippable_art_path: str | None = field(default=None)

    def __post_init__(self) -> None:
        if self.shippable is not False:
            raise ValueError(
                "MediaEntry provenance must be description-only "
                f"(shippable must be False, got {self.shippable!r})"
            )
        if self.shippable_art_path is not None:
            raise ValueError(
                "MediaEntry provenance must never store or ship pixel art paths "
                f"(shippable_art_path must be None, got {self.shippable_art_path!r})"
            )
        if "fair-use" in self.licence.lower():
            raise ValueError(
                "Irish CRRA 2000 / S.I. 567/2021 compliance forbids US 'fair-use' "
                f"licence labels (got {self.licence!r})"
            )


@dataclass(frozen=True)
class MediaEntry:
    """One reference work in the media-intel library.

    Attributes:
        key: The stable slug (e.g. ``"dc_absolute_superman"``).
    """

    key: str
    title: str
    media_class: MediaClass
    medium: MediaMedium
    power_system_kind: PowerSystemKind
    structured_function: str
    model_family: str
    model_role: str
    source_url: str
    provenance: Provenance
    first_appearance: str | None = None
    artifact: bool = False
    notes: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.provenance.shippable:
            raise ValueError(
                f"MediaEntry {self.key!r} declares shippable provenance; "
                "the media library is description-only"
            )

    @property
    def identity(self) -> tuple[MediaClass, str]:
        return (self.media_class, self.key)


def _prov(
    rights_holder: str,
    licence: str = CANONICAL_IRISH_LICENCE,
    irish_copyright_basis: str = CANONICAL_IRISH_COPYRIGHT_BASIS,
) -> Provenance:
    return Provenance(
        rights_holder=rights_holder,
        licence=licence,
        irish_copyright_basis=irish_copyright_basis,
    )


MEDIA_LIBRARY: list[MediaEntry] = [
    # ── Class D — Games ────────────────────────────────────────────
    MediaEntry(
        key="hades",
        title="Hades",
        media_class=MediaClass.GAME,
        medium=MediaMedium.GAME,
        power_system_kind=PowerSystemKind.DIVINE_BOON,
        structured_function="ExtractHadesBoon",
        model_family="ocr_vision",
        model_role="hades_boon",
        source_url="https://www.supergiantgames.com/games/hades/",
        provenance=_prov("Supergiant Games"),
        first_appearance="2020",
        notes=(
            "Olympian boon economy: 9 Olympians, rarity tiers, duo boons. "
            "The rogue-lite power economy the MMO's Celtic deity boon system is modelled on."
        ),
        tags=("roguelite", "boon-system", "greek-mythology"),
    ),
    MediaEntry(
        key="hades_2",
        title="Hades II",
        media_class=MediaClass.GAME,
        medium=MediaMedium.GAME,
        power_system_kind=PowerSystemKind.DIVINE_BOON,
        structured_function="ExtractHadesBoon",
        model_family="ocr_vision",
        model_role="hades_boon",
        source_url="https://www.supergiantgames.com/games/hades-ii/",
        provenance=_prov("Supergiant Games"),
        first_appearance="2024",
        notes="Adds the Arcana cards + the Selene / Moon hex boon axis.",
        tags=("roguelite", "boon-system", "greek-mythology"),
    ),
    # ── Class C — Animation ────────────────────────────────────────
    MediaEntry(
        key="avatar_the_last_airbender",
        title="Avatar: The Last Airbender",
        media_class=MediaClass.ANIMATION,
        medium=MediaMedium.ANIMATION,
        power_system_kind=PowerSystemKind.ELEMENTAL_BENDING,
        structured_function="ExtractAnimationDescriptor",
        model_family="ocr_vision",
        model_role="media_descriptor",
        source_url="https://en.wikipedia.org/wiki/Avatar:_The_Last_Airbender",
        provenance=_prov("Nickelodeon / Paramount"),
        first_appearance="2005",
        notes=(
            "The 4+1 element vocabulary (air/water/earth/fire/energybending) + "
            "Aang's 6-stage longitudinal mastery progression across Book 1 (Water), "
            "Book 2 (Earth / Seismic Sense), Book 3 (Fire / Sun Warriors), and "
            "Avatar State / Lion Turtle Energybending."
        ),
        tags=("elemental", "martial-arts", "coming-of-age", "longitudinal-progression"),
    ),
    MediaEntry(
        key="the_legend_of_korra",
        title="The Legend of Korra",
        media_class=MediaClass.ANIMATION,
        medium=MediaMedium.ANIMATION,
        power_system_kind=PowerSystemKind.ELEMENTAL_BENDING,
        structured_function="ExtractAnimationDescriptor",
        model_family="ocr_vision",
        model_role="media_descriptor",
        source_url="https://en.wikipedia.org/wiki/The_Legend_of_Korra",
        provenance=_prov("Nickelodeon / Paramount"),
        first_appearance="2012",
        notes="Adds pro-bending team mechanics + the spirit-energy axis.",
        tags=("elemental", "steampunk", "sequel"),
    ),
    # ── Class A — Comics ───────────────────────────────────────────
    MediaEntry(
        key="dc_absolute_superman",
        title="Absolute Superman (Jason Aaron & Rafa Sandoval)",
        media_class=MediaClass.COMIC,
        medium=MediaMedium.COMIC,
        power_system_kind=PowerSystemKind.COSMIC,
        structured_function="ExtractComicParticle",
        model_family="ocr_vision",
        model_role="sol_particle_companion",
        source_url="https://www.dc.com/comics/absolute-superman-2024/absolute-superman-1",
        provenance=_prov("DC Comics"),
        first_appearance="2024",
        notes=(
            "Sol / Dust of Krypton sentient red-dust AI companion cape and swarm "
            "morphology formations (AmbientCloak, ProtectiveBarrier, KineticSwarm, "
            "OghamGlyphProjection, ScoutWisp). Direct functional design-pattern "
            "inspiration for Tuatha's ANAM Celtic spirit companion that evolves "
            "as learners earn ANAM through bilingual curriculum mastery."
        ),
        tags=("dc-comics", "sol-companion", "particle-swarm", "anam-inspiration"),
    ),
    MediaEntry(
        key="xmen_hickman",
        title="X-Men: House of X / Powers of X & Krakoa Saga (Jonathan Hickman)",
        media_class=MediaClass.COMIC,
        medium=MediaMedium.COMIC,
        power_system_kind=PowerSystemKind.MUTANT_GENE,
        structured_function="ExtractComicDescriptor",
        model_family="ocr_vision",
        model_role="xmen_scene",
        source_url="https://www.marvel.com/comics/guides/1174/x-men",
        provenance=_prov("Marvel Comics"),
        first_appearance="2019",
        notes=(
            "Jonathan Hickman's Krakoa-era X-Men saga (House of X, Powers of X, "
            "X-Men 2019): Omega-level mutant taxonomy, Five-person Resurrection "
            "mutant circuits, and Tom Muller's stark white/high-contrast data-page "
            "typographic infographic grammar (radial circuits, concentric dominion "
            "hierarchies, and colour-coded tabular rosters)."
        ),
        tags=("mutant", "mutant-circuit", "data-page", "infographic-grammar"),
    ),
    MediaEntry(
        key="marvel_hickman_avengers_secret_wars",
        title="Marvel Hickman Saga (FF, Avengers, New Avengers, Infinity, Secret Wars)",
        media_class=MediaClass.COMIC,
        medium=MediaMedium.COMIC,
        power_system_kind=PowerSystemKind.COSMIC,
        structured_function="ExtractComicDescriptor",
        model_family="ocr_vision",
        model_role="xmen_scene",
        source_url="https://en.wikipedia.org/wiki/Secret_Wars_(2015_miniseries)",
        provenance=_prov("Marvel Comics"),
        first_appearance="2009",
        notes=(
            "Jonathan Hickman's overarching Marvel architectural saga spanning "
            "Fantastic Four / FF (Future Foundation Bridge & Council of Reeds), "
            "Avengers (2012) Avengers Machine roster wheel, New Avengers (2013) "
            "Incursion cosmology diagrams, Infinity (2013) Builders galactic map "
            "cartography, Secret Wars (2015) Battleworld barony taxonomy, and "
            "House of X / Powers of X data-page typographic infographic grammar "
            "& mutant circuits."
        ),
        tags=("hickman-saga", "data-page", "infographic-grammar", "cosmology-chart"),
    ),
    # ── Class B — Prose (per-chapter) ──────────────────────────────
    MediaEntry(
        key="wheel_of_time",
        title="The Wheel of Time",
        media_class=MediaClass.PROSE,
        medium=MediaMedium.PROSE,
        power_system_kind=PowerSystemKind.CHANNELING,
        structured_function="ExtractWotChapterSchema",
        model_family="text_llm",
        model_role="Primary",
        source_url="https://en.wikipedia.org/wiki/The_Wheel_of_Time",
        provenance=_prov("Tor Books / Bandersnatch Group"),
        first_appearance="1990",
        notes=(
            "Per-chapter schema: saidar / saidin / True Power / Tel'aran'rhiod "
            "/ wolfbrothers, indexed chapter by chapter across all 14 books "
            "so the pipeline can identify WHEN a power is used."
        ),
        tags=("channeling", "epic-fantasy", "per-chapter"),
    ),
    # ── The legacy retro tier (kept; marked artifact) ──────────────
    MediaEntry(
        key="number_munchers",
        title="Number Munchers",
        media_class=MediaClass.RETRO,
        medium=MediaMedium.GAME,
        power_system_kind=PowerSystemKind.OTHER,
        structured_function="ExtractGameplayPattern",
        model_family="ocr_vision",
        model_role="media_descriptor",
        source_url="https://en.wikipedia.org/wiki/Number_Munchers",
        provenance=_prov("MECC"),
        first_appearance="1990",
        artifact=True,
        notes="Legacy placeholder tier — retained as the 'where we came from' reference.",
        tags=("retro", "maths", "education"),
    ),
    MediaEntry(
        key="golden_sun",
        title="Golden Sun",
        media_class=MediaClass.RETRO,
        medium=MediaMedium.GAME,
        power_system_kind=PowerSystemKind.OTHER,
        structured_function="ExtractGameplayPattern",
        model_family="ocr_vision",
        model_role="media_descriptor",
        source_url="https://en.wikipedia.org/wiki/Golden_Sun",
        provenance=_prov("Camelot / Nintendo"),
        first_appearance="2001",
        artifact=True,
        notes="Djinn summon progression; the retro tier's clearest power economy.",
        tags=("retro", "jrpg", "djinn"),
    ),
]


def list_media() -> list[MediaEntry]:
    """Return every media-library entry."""
    return list(MEDIA_LIBRARY)


def get_media(key: str) -> MediaEntry | None:
    """Return the entry for ``key`` or ``None``."""
    for entry in MEDIA_LIBRARY:
        if entry.key == key:
            return entry
    return None


def by_class(media_class: MediaClass) -> list[MediaEntry]:
    """Filter entries by their media class."""
    return [e for e in MEDIA_LIBRARY if e.media_class == media_class]


def by_power_system(kind: PowerSystemKind) -> list[MediaEntry]:
    """Filter entries by their power-system kind."""
    return [e for e in MEDIA_LIBRARY if e.power_system_kind == kind]


def first_class_media() -> list[MediaEntry]:
    """Return the non-artifact entries (the four current classes)."""
    return [e for e in MEDIA_LIBRARY if not e.artifact]


def resolve_model(entry: MediaEntry, *, language: str | None = None) -> str | None:
    """Resolve the entry's model key via ``MODEL_REGISTRY``.

    Returns ``None`` (and logs) when the family/role is not registered,
    so callers can degrade gracefully. Never returns a hardcoded string.
    """
    if entry.model_family == "text_llm" and entry.model_role == "Primary":
        return None
    try:
        from typing import cast

        from meaisinfhoghlaim.models import ModelFamily, model_for
    except ImportError:
        logger.debug("media_library: MODEL_REGISTRY not importable")
        return None
    try:
        return model_for(
            cast(ModelFamily, entry.model_family),
            entry.model_role,
            language=language,
        )
    except (KeyError, ValueError):
        logger.debug(
            "media_library: no MODEL_REGISTRY entry for family=%s role=%s",
            entry.model_family,
            entry.model_role,
        )
        return None


def power_descriptor_targets() -> list[dict[str, Any]]:
    """Yield the (media_class → Pydantic v2 function → model) routing table.

    Consumed by ``cocoindex_flows/media/media_power_embedding.py`` and the
    marimo comparative-study dashboard.
    """
    targets: list[dict[str, Any]] = []
    for entry in first_class_media():
        targets.append(
            {
                "key": entry.key,
                "title": entry.title,
                "media_class": entry.media_class.value,
                "medium": entry.medium.value,
                "power_system_kind": entry.power_system_kind.value,
                "structured_function": entry.structured_function,
                "model_family": entry.model_family,
                "model_role": entry.model_role,
                "resolved_model": resolve_model(entry),
                "licence": entry.provenance.licence,
                "irish_copyright_basis": entry.provenance.irish_copyright_basis,
                "shippable": entry.provenance.shippable,
            }
        )
    return targets


def assert_description_only() -> None:
    """Raise if any entry declares shippable provenance or invalid copyright basis."""
    violations = [
        e.key
        for e in MEDIA_LIBRARY
        if e.provenance.shippable is not False
        or e.provenance.shippable_art_path is not None
        or "fair-use" in e.provenance.licence.lower()
    ]
    if violations:
        raise AssertionError(
            f"media_library shippable/copyright violation(s): {', '.join(violations)}"
        )


def summary() -> dict[str, Any]:
    """Return a summary dict for dashboards + the control panel."""
    by_class_counts: dict[str, int] = {}
    for entry in MEDIA_LIBRARY:
        by_class_counts[entry.media_class.value] = (
            by_class_counts.get(entry.media_class.value, 0) + 1
        )
    return {
        "total": len(MEDIA_LIBRARY),
        "first_class": len(first_class_media()),
        "artifacts": sum(1 for e in MEDIA_LIBRARY if e.artifact),
        "by_class": by_class_counts,
        "irish_copyright_basis": CANONICAL_IRISH_COPYRIGHT_BASIS,
        "licence": CANONICAL_IRISH_LICENCE,
        "all_description_only": all(not e.provenance.shippable for e in MEDIA_LIBRARY),
    }


__all__ = [
    "CANONICAL_IRISH_COPYRIGHT_BASIS",
    "CANONICAL_IRISH_LICENCE",
    "MEDIA_LIBRARY",
    "MediaClass",
    "MediaEntry",
    "MediaMedium",
    "PowerSystemKind",
    "Provenance",
    "assert_description_only",
    "by_class",
    "by_power_system",
    "first_class_media",
    "get_media",
    "list_media",
    "power_descriptor_targets",
    "resolve_model",
    "summary",
]
