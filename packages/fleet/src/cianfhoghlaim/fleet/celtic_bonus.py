"""Canonical Celtic & Insular Vernacular 1.5× ANAM Reward Calculator.

Enforces G7 verified-syllabus provenance (`provenance_sha256` MUST be non-empty)
and awards the **1.5× Native Celtic / Insular Vernacular Multiplier** plus ANAM
spirit companion evolution unlock (`OghamGlyphProjection` / `Ogma`) whenever a
learner completes a formative item in the jurisdiction's native Celtic or
insular vernacular (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `sco`, `uls`, `nrf`).

Zero cross-`sruth` imports.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

CELTIC_MULTIPLIER: float = 1.5
STANDARD_MULTIPLIER: float = 1.0

ALL_CELTIC_AND_INSULAR_VERNACULARS: frozenset[str] = frozenset(
    {
        "ga",
        "gd",
        "cy",
        "gv",
        "kw",
        "br",
        "sco",
        "uls",
        "nrf",
        "nrf-je",
        "nrf-gg",
    }
)

JURISDICTION_ALIASES: dict[str, str] = {
    "ie": "IE",
    "ireland": "IE",
    "republic_of_ireland": "IE",
    "roi": "IE",
    "ncca.ie": "IE",
    "en": "EN",
    "england": "EN",
    "cornwall": "EN",
    "uk": "EN",
    "aqa.org.uk": "EN",
    "ocr.org.uk": "EN",
    "sc": "SC",
    "scotland": "SC",
    "sqa.org.uk": "SC",
    "wl": "WL",
    "wales": "WL",
    "cymru": "WL",
    "wjec.co.uk": "WL",
    "ni": "NI",
    "northern_ireland": "NI",
    "ccea.org.uk": "NI",
    "im": "IM",
    "iom": "IM",
    "isle_of_man": "IM",
    "gov.im/education": "IM",
    "je": "JE",
    "jersey": "JE",
    "gov.je/education": "JE",
    "gg": "GG",
    "guernsey": "GG",
    "gov.gg/education": "GG",
    "br": "BR",
    "brittany": "BR",
    "breizh": "BR",
}

LANGUAGE_ALIASES: dict[str, str] = {
    "ga": "ga",
    "gle": "ga",
    "gaeilge": "ga",
    "irish": "ga",
    "ga-ie": "ga",
    "gd": "gd",
    "gla": "gd",
    "gaidhlig": "gd",
    "gàidhlig": "gd",
    "scottish_gaelic": "gd",
    "cy": "cy",
    "cym": "cy",
    "cymraeg": "cy",
    "welsh": "cy",
    "gv": "gv",
    "glv": "gv",
    "gaelg": "gv",
    "manx": "gv",
    "kw": "kw",
    "cor": "kw",
    "kernewek": "kw",
    "cornish": "kw",
    "br": "br",
    "bre": "br",
    "brezhoneg": "br",
    "breton": "br",
    "sco": "sco",
    "scots": "sco",
    "uls": "uls",
    "ulster_scots": "uls",
    "ulster-scots": "uls",
    "nrf": "nrf",
    "nrf-je": "nrf-je",
    "jerriais": "nrf-je",
    "jèrriais": "nrf-je",
    "nrf-gg": "nrf-gg",
    "guernesiaise": "nrf-gg",
    "dgernesiais": "nrf-gg",
    "en": "en",
    "eng": "en",
    "english": "en",
}

JURISDICTION_NATIVE_VERNACULARS: dict[str, frozenset[str]] = {
    "IE": frozenset({"ga"}),
    "EN": frozenset({"kw"}),
    "SC": frozenset({"gd", "sco"}),
    "WL": frozenset({"cy"}),
    "NI": frozenset({"ga", "uls", "sco"}),
    "IM": frozenset({"gv"}),
    "JE": frozenset({"nrf", "nrf-je"}),
    "GG": frozenset({"nrf", "nrf-gg"}),
    "BR": frozenset({"br"}),
}


@dataclass(frozen=True)
class AnamReward:
    """Computed ANAM spirit reward with G7 provenance and Celtic vernacular multiplier."""

    base_anam: int
    jurisdiction: str
    language_used: str
    provenance_sha256: str
    correctness: float
    multiplier: float
    awarded_anam: int
    celtic_bonus_applied: bool
    companion_evolution_unlocked: bool
    companion_formation: str
    celtic_deity_patron: str

    def __getitem__(self, key: str) -> Any:
        return getattr(self, key)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_jurisdiction(jurisdiction: str) -> str:
    cleaned = (jurisdiction or "").strip().lower().replace(" ", "_")
    return JURISDICTION_ALIASES.get(cleaned, (jurisdiction or "").strip().upper())


def normalize_language(language_used: str) -> str:
    cleaned = (language_used or "").strip().lower().replace(" ", "_")
    return LANGUAGE_ALIASES.get(cleaned, cleaned)


def is_native_vernacular_for_jurisdiction(jurisdiction: str, language_used: str) -> bool:
    norm_jur = normalize_jurisdiction(jurisdiction)
    norm_lang = normalize_language(language_used)
    allowed = JURISDICTION_NATIVE_VERNACULARS.get(norm_jur)
    if allowed is not None:
        return norm_lang in allowed
    return norm_lang in ALL_CELTIC_AND_INSULAR_VERNACULARS


def _select_companion_formation(
    awarded_anam: int,
    celtic_bonus_applied: bool,
    correctness: float,
) -> tuple[str, str]:
    if celtic_bonus_applied and correctness >= 0.5:
        return ("OghamGlyphProjection", "Ogma")
    if correctness >= 0.9 and awarded_anam >= 15:
        return ("ScoutWisp", "TheDagda")
    if correctness >= 0.75:
        return ("KineticSwarm", "Manannan")
    if correctness >= 0.4:
        return ("ProtectiveBarrier", "Brigid")
    return ("AmbientCloak", "Lugh")


def calculate_anam_reward(
    base_anam: int,
    jurisdiction: str,
    language_used: str,
    provenance_sha256: str,
    correctness: float,
) -> AnamReward:
    """Calculate earned ANAM spirit points enforcing G7 syllabus provenance.

    Raises:
        ValueError: If `provenance_sha256` is empty/whitespace (G7 guardrail),
            `base_anam < 0`, or `correctness` is outside `[0.0, 1.0]`.
    """
    if not provenance_sha256 or not provenance_sha256.strip():
        raise ValueError(
            "G7 Provenance Violation: provenance_sha256 cannot be empty when awarding ANAM."
        )
    if base_anam < 0:
        raise ValueError(f"base_anam must be non-negative (got {base_anam})")
    if not (0.0 <= correctness <= 1.0):
        raise ValueError(f"correctness must be within [0.0, 1.0] (got {correctness})")

    norm_jur = normalize_jurisdiction(jurisdiction)
    norm_lang = normalize_language(language_used)
    celtic_match = is_native_vernacular_for_jurisdiction(norm_jur, norm_lang)

    multiplier = CELTIC_MULTIPLIER if celtic_match else STANDARD_MULTIPLIER
    raw_award = float(base_anam) * float(correctness) * multiplier
    awarded_anam = int(math.floor(raw_award + 0.5))

    companion_evolution_unlocked = bool(celtic_match and correctness > 0.0 and awarded_anam > 0)
    formation, deity = _select_companion_formation(
        awarded_anam=awarded_anam,
        celtic_bonus_applied=celtic_match,
        correctness=correctness,
    )

    return AnamReward(
        base_anam=int(base_anam),
        jurisdiction=norm_jur,
        language_used=norm_lang,
        provenance_sha256=provenance_sha256.strip(),
        correctness=float(correctness),
        multiplier=multiplier,
        awarded_anam=awarded_anam,
        celtic_bonus_applied=celtic_match,
        companion_evolution_unlocked=companion_evolution_unlocked,
        companion_formation=formation,
        celtic_deity_patron=deity,
    )


__all__ = [
    "ALL_CELTIC_AND_INSULAR_VERNACULARS",
    "AnamReward",
    "CELTIC_MULTIPLIER",
    "JURISDICTION_NATIVE_VERNACULARS",
    "STANDARD_MULTIPLIER",
    "calculate_anam_reward",
    "is_native_vernacular_for_jurisdiction",
    "normalize_jurisdiction",
    "normalize_language",
]
