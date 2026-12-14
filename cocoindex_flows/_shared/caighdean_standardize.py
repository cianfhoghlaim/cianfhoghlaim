"""
Caighdean Text Standardization Transform.

Normalizes pre-standard Irish (1602-1948, Cló Gaelach / seanchló & Bailiúchán na Scol)
to modern *An Caighdeán Oifigiúil* standard Irish.
Based on Kevin Scannell's caighdean tool (https://github.com/kscanne/caighdean) with an
embedded zero-dependency pre-1948 orthography & morphological rule engine when external
`CAIGHDEAN_DATA_DIR` (`pairs.txt` / `multi.txt`) is absent.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

# Path to optional external kscanne/caighdean data files
CAIGHDEAN_DATA_DIR = Path(__file__).parents[4] / "taighde" / "teanga" / "kscanne" / "caighdean"

# ---------------------------------------------------------------------------
# Built-in Cló Gaelach (seanchló) & pre-1948 -> An Caighdeán Oifigiúil engine
# ---------------------------------------------------------------------------

PUNCTUM_DELENS_LOWER: dict[str, str] = {
    "ḃ": "bh",
    "ċ": "ch",
    "ḋ": "dh",
    "ḟ": "fh",
    "ġ": "gh",
    "ṁ": "mh",
    "ṗ": "ph",
    "ṡ": "sh",
    "ṫ": "th",
}

PUNCTUM_DELENS_TITLE: dict[str, str] = {
    "Ḃ": "Bh",
    "Ċ": "Ch",
    "Ḋ": "Dh",
    "Ḟ": "Fh",
    "Ġ": "Gh",
    "Ṁ": "Mh",
    "Ṗ": "Ph",
    "Ṡ": "Sh",
    "Ṫ": "Th",
}

PUNCTUM_DELENS_UPPER: dict[str, str] = {
    k: v.upper() for k, v in PUNCTUM_DELENS_TITLE.items()
}

INSULAR_LETTER_MAP: dict[str, str] = {
    "Ᵹ": "G",
    "Ꝿ": "g",
    "Ꞃ": "R",
    "ꞃ": "r",
    "Ꞅ": "S",
    "ꞅ": "s",
    "Ꞇ": "T",
    "ꞇ": "t",
    "ſ": "s",
}

_COMBINING_DOT_RE = re.compile(r"([bcdfgmpstBCDFGMPST])\u0307")

BUILTIN_MULTI_PAIRS: dict[str, str] = {
    "aoinne amháin": "aon duine amháin",
    "cad é mar": "cad é mar",
    "go d-tí": "go dtí",
    "i n-aice": "in aice",
    "i n-aghaidh": "in aghaidh",
    "i n-éinfheacht": "in éineacht",
    "os cionn": "os cionn",
    "tar éis": "tar éis",
}

# Pre-1948 / Dúchas Bailiúchán na Scol lexical standardizations (lowercase key -> standard)
BUILTIN_PRE_STANDARD_PAIRS: dict[str, str] = {
    "aca": "acu",
    "adhbhar": "ábhar",
    "aimsir": "aimsir",
    "aoinne": "aon duine",
    "athrughadh": "athrú",
    "baile": "baile",
    "bailiughadh": "bailiú",
    "banríoghan": "banríon",
    "biadh": "bia",
    "bhéadh": "bheadh",
    "bhíodh": "bhíodh",
    "bliadhain": "bliain",
    "bliadhna": "bliana",
    "bóthar": "bóthar",
    "buidhe": "buí",
    "buidheachas": "buíochas",
    "ceannaidhe": "ceannaí",
    "ceud": "céad",
    "ceudna": "céanna",
    "céadna": "céanna",
    "choidhche": "choíche",
    "chuaidh": "chuaigh",
    "chum": "chun",
    "cionnus": "conas",
    "cloidheamh": "claíomh",
    "coitchionn": "coitianta",
    "comhairle": "comhairle",
    "comhnuidhe": "cónaí",
    "croidhe": "croí",
    "cruaidh": "crua",
    "cruthughadh": "cruthú",
    "cúig": "cúig",
    "daoine": "daoine",
    "deigh": "diaidh",
    "dhein": "rinne",
    "dlighidh": "dlí",
    "dochtuir": "dochtúir",
    "dochtúir": "dochtúir",
    "draoidheacht": "draíocht",
    "éigin": "éigin",
    "éinne": "aon duine",
    "fearamhail": "fearúil",
    "fearrde": "fearrde",
    "feirmeóir": "feirmeoir",
    "filidheacht": "filíocht",
    "foillsiughadh": "foilsiú",
    "fuaramar": "fuaireamar",
    "gadaidhe": "gadaí",
    "gaedhealg": "Gaeilge",
    "gaedhilg": "Gaeilge",
    "gaedhilge": "Gaeilge",
    "gaoidhilg": "Gaeilge",
    "geallamhaint": "gealltanas",
    "guidhe": "guí",
    "iasgaire": "iascaire",
    "imthigh": "imigh",
    "imthighthe": "imithe",
    "indiu": "inniu",
    "inné": "inné",
    "laethe": "laethanta",
    "leanbh": "leanbh",
    "luighe": "luí",
    "madraidh": "madraí",
    "marbh": "marbh",
    "míniughadh": "míniú",
    "muinntear": "muintir",
    "muinntir": "muintir",
    "muinntire": "muintire",
    "múinteóir": "múinteoir",
    "naomhtha": "naofa",
    "nodlaig": "Nollaig",
    "oidhche": "oíche",
    "ordughadh": "ordú",
    "páidreacha": "paidreacha",
    "phill": "fill",
    "ríogh": "rí",
    "ríoghacht": "ríocht",
    "sagart": "sagart",
    "scéalaidhe": "scéalaí",
    "scéalaidheacht": "scéalaíocht",
    "scríobhadh": "scríobhadh",
    "scrúdughadh": "scrúdú",
    "seanchaidhe": "seanchaí",
    "seanchaidhthe": "seanchaithe",
    "sgeul": "scéal",
    "sgeulaidhe": "scéalaí",
    "sgeulta": "scéalta",
    "sgéal": "scéal",
    "sgéalaidhe": "scéalaí",
    "sgéalta": "scéalta",
    "sgoil": "scoil",
    "sgoláire": "scoláire",
    "sgríobh": "scríobh",
    "slighe": "slí",
    "solus": "solas",
    "suidhe": "suí",
    "teine": "tine",
    "tháinig": "tháinig",
    "thainig": "tháinig",
    "tigh": "teach",
    "tighe": "tí",
    "tighearna": "tiarna",
    "tighthe": "tithe",
    "timcheall": "timpeall",
    "timchioll": "timpeall",
    "tosnughadh": "tosú",
    "tráigh": "trá",
    "uilig": "uile",
}

BUILTIN_OK_FORMS: frozenset[str] = frozenset(
    {
        "a",
        "ag",
        "agus",
        "an",
        "ar",
        "baile",
        "bheadh",
        "bhí",
        "bia",
        "bliain",
        "bliana",
        "céad",
        "chun",
        "croí",
        "d'imigh",
        "d'inis",
        "do",
        "fear",
        "fearrde",
        "gaeilge",
        "go",
        "i",
        "in",
        "isteach",
        "le",
        "mór",
        "na",
        "ní",
        "ó",
        "oíche",
        "raibh",
        "roimh",
        "san",
        "scéal",
        "scéalaí",
        "scéalta",
        "scoil",
        "sé",
        "siad",
        "sin",
        "teach",
        "tháinig",
        "tine",
    }
)

_TOKEN_WRAP_RE = re.compile(r"^([^\wḃċḋḟġṁṗṡṫḂĊḊḞĠṀṖṠṪ⁊'-]*)(.*?)([^\wḃċḋḟġṁṗṡṫḂĊḊḞĠṀṖṠṪ⁊']*)$", re.UNICODE)
_APOSTROPHE_PREFIX_RE = re.compile(r"^([dmbDMB]')(.+)$")
_HYPHEN_PREFIX_RE = re.compile(r"^([nthNTH]-)(.+)$")
_ECLIPSIS_PREFIXES: tuple[tuple[str, str], ...] = (
    ("mb", "b"),
    ("gc", "c"),
    ("nd", "d"),
    ("bhf", "f"),
    ("ng", "g"),
    ("bp", "p"),
    ("dt", "t"),
)


def normalize_seanchlo_characters(text: str) -> str:
    """Expand Cló Gaelach punctum delens (`ḃ..ṫ`), Insular letters, and Tironian et (`⁊`)."""
    if not text:
        return text

    out = text
    for src, dst in INSULAR_LETTER_MAP.items():
        if src in out:
            out = out.replace(src, dst)

    # Normalize decomposed combining dot above (`c\u0307` -> `ch` / `CH` / `Ch`)
    def _replace_combining(match: re.Match[str]) -> str:
        ch = match.group(1)
        return f"{ch}h" if ch.islower() else f"{ch}h"

    out = _COMBINING_DOT_RE.sub(_replace_combining, out)

    # Tironian et (`⁊` U+204A)
    out = re.sub(r"⁊rl\.?", lambda m: "srl." if m.group(0).endswith(".") else "srl", out)
    out = re.sub(r"(?<=\S)⁊(?=\S)", " agus ", out)
    out = out.replace("⁊", "agus")

    # Word-aware uppercase vs title-case punctum delens expansion
    def _expand_token_punctum(token: str) -> str:
        alpha_chars = [c for c in token if c.isalpha()]
        all_upper = len(alpha_chars) > 1 and all(c.isupper() for c in alpha_chars)
        upper_map = PUNCTUM_DELENS_UPPER if all_upper else PUNCTUM_DELENS_TITLE
        chars: list[str] = []
        for ch in token:
            if ch in PUNCTUM_DELENS_LOWER:
                chars.append(PUNCTUM_DELENS_LOWER[ch])
            elif ch in upper_map:
                chars.append(upper_map[ch])
            else:
                chars.append(ch)
        return "".join(chars)

    parts = re.findall(r"\S+|\s+", out)
    return "".join(_expand_token_punctum(p) if not p.isspace() else p for p in parts)


def _apply_case_template(source_word: str, target_word: str) -> str:
    """Preserve capitalization style from `source_word` onto `target_word`, respecting proper nouns."""
    if not source_word or not target_word:
        return target_word
    # If target_word is inherently capitalized (e.g., "Gaeilge", "Nollaig"), keep it capitalized
    if target_word[0].isupper():
        if source_word.isupper() and len(source_word) > 1:
            return target_word.upper()
        return target_word
    if source_word.isupper() and len(source_word) > 1:
        return target_word.upper()
    if source_word[0].isupper():
        return target_word[0].upper() + target_word[1:]
    return target_word


def _apply_morphological_rules(word_lower: str) -> str | None:
    """Apply pre-1948 -> *An Caighdeán Oifigiúil* orthographic & `-adh` / `-igh` suffix rules."""
    if len(word_lower) < 4:
        return None

    candidate = word_lower

    # Pre-reform initial `sg-` -> `sc-`
    if candidate.startswith("sg"):
        candidate = "sc" + candidate[2:]
    elif candidate.startswith("shg"):
        candidate = "shc" + candidate[3:]

    # Pre-reform `-adh` / `-ughadh` / `-óchadh` verbal & verbal-noun rules
    if candidate.endswith("iughadh") and len(candidate) > 7:
        candidate = candidate[:-7] + "iú"
    elif candidate.endswith("ughadh") and len(candidate) > 6:
        candidate = candidate[:-6] + "ú"
    elif candidate.endswith("eóchadh") and len(candidate) > 7:
        candidate = candidate[:-7] + "eodh"
    elif candidate.endswith("óchadh") and len(candidate) > 6:
        candidate = candidate[:-6] + "ódh"

    # Pre-reform `-idheacht` / `-aidheacht` / `-aidhe` / `-idhe`
    elif candidate.endswith("aidheacht") and len(candidate) > 9:
        candidate = candidate[:-9] + "aíocht"
    elif candidate.endswith("uidheacht") and len(candidate) > 9:
        candidate = candidate[:-9] + "aíocht"
    elif candidate.endswith("idheacht") and len(candidate) > 8:
        candidate = candidate[:-8] + "íocht"
    elif candidate.endswith("aidhthe") and len(candidate) > 7:
        candidate = candidate[:-7] + "aithe"
    elif candidate.endswith("aidhe") and len(candidate) > 5:
        candidate = candidate[:-5] + "aí"
    elif candidate.endswith("uidhe") and len(candidate) > 5:
        candidate = candidate[:-5] + "aí"
    elif candidate.endswith("idhe") and len(candidate) > 4:
        candidate = candidate[:-4] + "í"

    # Pre-reform `-igh` / `-uigh` / `-ighthe` / `-uighthe` verbal & participle rules
    elif candidate.endswith("uighthe") and len(candidate) > 7:
        candidate = candidate[:-7] + "aithe"
    elif candidate.endswith("ighthe") and len(candidate) > 6:
        candidate = candidate[:-6] + "ithe"
    elif candidate.endswith("uigheann") and len(candidate) > 8:
        candidate = candidate[:-8] + "aíonn"
    elif candidate.endswith("igheann") and len(candidate) > 7:
        candidate = candidate[:-7] + "íonn"
    elif candidate.endswith("uighim") and len(candidate) > 6:
        candidate = candidate[:-6] + "aím"
    elif candidate.endswith("ighim") and len(candidate) > 5:
        candidate = candidate[:-5] + "ím"
    elif candidate.endswith("uigh") and len(candidate) > 5:
        candidate = candidate[:-4] + "aigh"

    # Adjectival `-amhail` / `-eamhail` -> `-úil` / `-iúil` and agent `-eóir` -> `-eoir`
    elif candidate.endswith("eamhail") and len(candidate) > 7:
        candidate = candidate[:-7] + "iúil"
    elif candidate.endswith("amhail") and len(candidate) > 6:
        candidate = candidate[:-6] + "úil"
    elif candidate.endswith("eóir") and len(candidate) > 5:
        candidate = candidate[:-4] + "eoir"

    return candidate if candidate != word_lower else None


@dataclass
class TransformResult:
    """Result of a text transformation."""

    original: str
    transformed: str
    changes: list[tuple[str, str]] = field(default_factory=list)
    confidence: float = 1.0
    source: str = "caighdean"

    @property
    def was_modified(self) -> bool:
        """Check if text was modified."""
        return self.original != self.transformed

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "original": self.original,
            "transformed": self.transformed,
            "changes": self.changes,
            "confidence": self.confidence,
            "source": self.source,
            "modified": self.was_modified,
        }


class TextTransform(ABC):
    """Abstract base class for text transformations."""

    @abstractmethod
    def transform(self, text: str, **kwargs: Any) -> TransformResult:
        """Transform text and return result."""
        pass

    def batch_transform(
        self,
        texts: list[str],
        **kwargs: Any,
    ) -> list[TransformResult]:
        """Transform multiple texts."""
        return [self.transform(text, **kwargs) for text in texts]


class CaighdeanTransform(TextTransform):
    """
    Irish text standardization using *An Caighdeán Oifigiúil* rules & lexicon.

    Converts pre-standard / Cló Gaelach (seanchló) Irish spellings to modern
    standard Irish out-of-the-box using the built-in lexical map + morphological
    rules, optionally augmented by external `kscanne/caighdean` `pairs.txt` /
    `multi.txt` data files when present.
    """

    def __init__(
        self,
        data_dir: Path | str | None = None,
        language: str = "ga",
        load_data: bool = True,
    ):
        self.data_dir = Path(data_dir) if data_dir else CAIGHDEAN_DATA_DIR
        self.language = language

        # Seed with built-in pre-1948 / Dúchas Bailiúchán na Scol lexical map
        self._pairs: dict[str, str] = dict(BUILTIN_PRE_STANDARD_PAIRS) if language == "ga" else {}
        self._multi: dict[str, str] = dict(BUILTIN_MULTI_PAIRS) if language == "ga" else {}
        self._ok_forms: set[str] = set(BUILTIN_OK_FORMS) if language == "ga" else set()
        self._using_builtin_fallback: bool = True

        if load_data:
            self._load_data()

    def _load_data(self) -> None:
        """Load optional external standardization data files on top of built-in lexicon."""
        pairs_file = self.data_dir / "pairs.txt"
        if pairs_file.exists():
            loaded_pairs = self._load_pairs_file(pairs_file)
            self._pairs.update(loaded_pairs)
            self._using_builtin_fallback = False
            logger.info("caighdean_pairs_loaded", count=len(self._pairs), file="pairs.txt")
        else:
            logger.debug(
                "caighdean_using_builtin_engine",
                builtin_pairs=len(self._pairs),
                data_dir=str(self.data_dir),
            )

        multi_file = self.data_dir / "multi.txt"
        if multi_file.exists():
            self._multi.update(self._load_pairs_file(multi_file))
            logger.info("caighdean_multi_loaded", count=len(self._multi), file="multi.txt")

        ok_file = self.data_dir / "ok.txt"
        if ok_file.exists():
            with open(ok_file, encoding="utf-8") as f:
                self._ok_forms.update(line.strip().lower() for line in f if line.strip())
            logger.info("caighdean_ok_forms_loaded", count=len(self._ok_forms), file="ok.txt")

        if self.language == "gd":
            gd_file = self.data_dir / "ok-gd.txt"
            if gd_file.exists():
                with open(gd_file, encoding="utf-8") as f:
                    self._ok_forms.update(line.strip().lower() for line in f if line.strip())
        elif self.language == "gv":
            gv_file = self.data_dir / "ok-gv.txt"
            if gv_file.exists():
                with open(gv_file, encoding="utf-8") as f:
                    self._ok_forms.update(line.strip().lower() for line in f if line.strip())

    def _load_pairs_file(self, filepath: Path) -> dict[str, str]:
        """Load a tab-delimited `pre_standard\tstandard` pairs file."""
        pairs: dict[str, str] = {}
        try:
            with open(filepath, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        parts = line.split("\t")
                        if len(parts) >= 2:
                            pre_standard = parts[0].strip().lower()
                            standard = parts[1].strip()
                            if pre_standard and standard:
                                pairs[pre_standard] = standard
        except (OSError, UnicodeDecodeError, ValueError) as e:
            logger.error("caighdean_load_pairs_failed", path=str(filepath), error=str(e))
        return pairs

    def _lookup_core_stem(self, stem: str) -> tuple[str, bool]:
        """Lookup or morphologically normalize an unpunctuated word stem."""
        if not stem:
            return stem, False

        stem_lower = stem.lower()

        # Explicit lexical pair overrides ok_forms ONLY if pre != post
        if stem_lower in self._pairs:
            target = self._pairs[stem_lower]
            mapped = _apply_case_template(stem, target)
            return mapped, mapped != stem

        if stem_lower in self._ok_forms:
            return stem, False

        # Handle Irish initial lenition (`bh`, `ch`, `dh`, `fh`, `gh`, `mh`, `ph`, `sh`, `th`)
        if (
            len(stem_lower) > 3
            and stem_lower[1] == "h"
            and stem_lower[0] in "bcdfgmpst"
        ):
            unlenited = stem[0] + stem[2:]
            unlenited_lower = unlenited.lower()
            if unlenited_lower in self._pairs:
                base_std = self._pairs[unlenited_lower]
                if base_std and base_std[0].lower() == stem_lower[0]:
                    h_char = "H" if stem.isupper() and len(stem) > 1 else "h"
                    re_lenited = base_std[0] + h_char + base_std[1:]
                    mapped = _apply_case_template(stem, re_lenited)
                    return mapped, mapped != stem

        # Handle Irish eclipsis (`urú`: `nGaedhilg -> nGaeilge`, `mbliadhna -> mbliana`)
        for eclipsis, radical in _ECLIPSIS_PREFIXES:
            if stem_lower.startswith(eclipsis) and len(stem_lower) > len(eclipsis) + 2:
                prefix_len = len(eclipsis) - len(radical)
                eclipsis_prefix = stem[:prefix_len]
                radical_word = stem[prefix_len:]
                rad_std, rad_changed = self._lookup_core_stem(radical_word)
                if rad_changed:
                    combined = eclipsis_prefix + rad_std
                    return combined, combined != stem

        # Morphological rules (only for Irish `ga`)
        if self.language == "ga":
            morph = _apply_morphological_rules(stem_lower)
            if morph and morph != stem_lower:
                mapped = _apply_case_template(stem, morph)
                return mapped, mapped != stem

        return stem, False

    def standardize_word(self, word: str) -> tuple[str, bool]:
        """Standardize a single word (including punctum delens, prefixes, and punctuation)."""
        if not word:
            return word, False

        expanded = normalize_seanchlo_characters(word)
        changed_seanchlo = expanded != word

        # If expansion introduced whitespace (e.g. `⁊` -> `agus`), standardize each sub-token
        if " " in expanded:
            sub_parts = [
                self.standardize_word(sub)[0] if not sub.isspace() else sub
                for sub in re.findall(r"\S+|\s+", expanded)
            ]
            joined = "".join(sub_parts)
            return joined, joined != word

        m = _TOKEN_WRAP_RE.match(expanded)
        if not m:
            return expanded, changed_seanchlo
        lead_punct, core, trail_punct = m.groups()
        if not core:
            return expanded, changed_seanchlo

        # Handle `d'`, `m'`, `b'` prefixes (e.g. `d'imthigh` -> `d'imigh`)
        ap_match = _APOSTROPHE_PREFIX_RE.match(core)
        if ap_match:
            ap_prefix, rest = ap_match.groups()
            std_rest, _ = self._lookup_core_stem(rest)
            rebuilt = f"{lead_punct}{ap_prefix}{std_rest}{trail_punct}"
            return rebuilt, rebuilt != word

        # Handle `n-`, `t-`, `h-` prefixes (`h-oidhche` -> `hoíche` before vowel, `n-oidhche` -> `n-oíche`)
        hy_match = _HYPHEN_PREFIX_RE.match(core)
        if hy_match:
            hy_prefix, rest = hy_match.groups()
            std_rest, _ = self._lookup_core_stem(rest)
            if hy_prefix.lower() == "h-" and std_rest and std_rest[0].lower() in "aeiouáéíóú":
                # In An Caighdeán Oifigiúil, `h-oidhche` drops the hyphen -> `hoíche`
                h_char = hy_prefix[0]
                rebuilt = f"{lead_punct}{h_char}{std_rest}{trail_punct}"
                return rebuilt, rebuilt != word
            rebuilt = f"{lead_punct}{hy_prefix}{std_rest}{trail_punct}"
            return rebuilt, rebuilt != word

        std_core, _ = self._lookup_core_stem(core)
        rebuilt = f"{lead_punct}{std_core}{trail_punct}"
        return rebuilt, rebuilt != word

    def standardize(self, text: str, **kwargs: Any) -> str:
        """Convenience helper returning the standardized string directly."""
        return self.transform(text, **kwargs).transformed

    def transform(self, text: str, **kwargs: Any) -> TransformResult:
        """Standardize pre-reform / Cló Gaelach Irish text into *An Caighdeán Oifigiúil*."""
        if not text:
            return TransformResult(original="", transformed="", confidence=1.0)

        track_changes = kwargs.get("track_changes", True)
        changes: list[tuple[str, str]] = []

        # Pass 1: Multi-word expressions (after lightweight seanchló expansion on multi targets)
        standardized = text
        for pre_standard, standard in self._multi.items():
            if pre_standard.lower() in standardized.lower():
                pattern = re.compile(re.escape(pre_standard), re.IGNORECASE)
                if pattern.search(standardized):
                    if track_changes:
                        changes.append((pre_standard, standard))
                    standardized = pattern.sub(standard, standardized)

        # Pass 2: Token-by-token seanchló + lexical + morphological standardization
        tokens = re.findall(r"\S+|\s+", standardized)
        result_tokens: list[str] = []

        for tok in tokens:
            if tok.strip():
                std_tok, changed = self.standardize_word(tok)
                if changed and track_changes:
                    changes.append((tok, std_tok))
                result_tokens.append(std_tok)
            else:
                result_tokens.append(tok)

        final_text = "".join(result_tokens)

        word_count = len([w for w in tokens if w.strip()])
        change_ratio = len(changes) / max(word_count, 1)
        confidence = max(0.5, 1.0 - (change_ratio * 0.35))

        return TransformResult(
            original=text,
            transformed=final_text,
            changes=changes,
            confidence=confidence,
            source="caighdean-builtin" if self._using_builtin_fallback else "caighdean",
        )

    def is_standard(self, word: str) -> bool:
        """Check if a word is already in modern standard form."""
        w_lower = word.lower()
        if w_lower in self._ok_forms:
            return True
        std, changed = self.standardize_word(word)
        return not changed and std == word

    def get_standardization(self, word: str) -> str | None:
        """Get standardization for a word, or None if already standard."""
        std, changed = self.standardize_word(word)
        return std if changed else self._pairs.get(word.lower())


class CaighdeanCLITransform(TextTransform):
    """
    Caighdean transform using the original Perl CLI (`caighdean.pl`).

    Requires Perl installed and `caighdean.pl` available in `caighdean_dir`.
    """

    def __init__(
        self,
        caighdean_dir: Path | str | None = None,
    ):
        self.caighdean_dir = Path(caighdean_dir) if caighdean_dir else CAIGHDEAN_DATA_DIR
        self._check_availability()

    def _check_availability(self) -> bool:
        script_path = self.caighdean_dir / "caighdean.pl"
        if not script_path.exists():
            logger.warning("caighdean_script_missing", path=str(script_path))
            return False

        try:
            result = subprocess.run(
                ["perl", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode != 0:
                logger.warning("perl_not_available", returncode=result.returncode)
                return False
        except (subprocess.TimeoutExpired, subprocess.SubprocessError, OSError) as e:
            logger.warning("perl_check_failed", error=str(e))
            return False

        return True

    def transform(self, text: str, **kwargs: Any) -> TransformResult:
        if not text:
            return TransformResult(original="", transformed="", confidence=1.0)

        script_path = self.caighdean_dir / "caighdean.pl"

        try:
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".txt", delete=False, encoding="utf-8"
            ) as f:
                f.write(text)

            result = subprocess.run(
                ["perl", str(script_path)],
                input=text,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(self.caighdean_dir),
                encoding="utf-8",
            )

            if result.returncode == 0:
                standardized = result.stdout.strip()
                return TransformResult(
                    original=text,
                    transformed=standardized,
                    confidence=0.95,
                    source="caighdean-cli",
                )
            logger.error(
                "caighdean_cli_error",
                stderr=result.stderr,
                returncode=result.returncode,
            )
            return TransformResult(
                original=text,
                transformed=text,
                confidence=0.0,
                source="caighdean-cli-error",
            )
        except subprocess.TimeoutExpired:
            logger.error("caighdean_cli_timeout", timeout_seconds=30)
            return TransformResult(
                original=text,
                transformed=text,
                confidence=0.0,
                source="caighdean-cli-timeout",
            )
        except (subprocess.SubprocessError, OSError) as e:
            logger.error("caighdean_cli_failed", error=str(e))
            return TransformResult(
                original=text,
                transformed=text,
                confidence=0.0,
                source="caighdean-cli-error",
            )


def get_caighdean_transform(
    use_cli: bool = False,
    language: str = "ga",
) -> TextTransform:
    """Get appropriate Caighdean transform."""
    if use_cli:
        return CaighdeanCLITransform()
    return CaighdeanTransform(language=language)


# =============================================================================
# CocoIndex Integration
# =============================================================================


def create_caighdean_cocoindex_transform() -> Any:
    """Create a CocoIndex 1.4 memoized function for Caighdean standardization."""
    try:
        import cocoindex as coco
    except ImportError as exc:
        raise ImportError("cocoindex not available") from exc

    caighdean = CaighdeanTransform()

    @coco.fn(memo=True)
    def caighdean_standardize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Standardize text content in rows."""
        results = []
        for row in rows:
            content = row.get("content") or row.get("text") or row.get("markdown", "")
            if content:
                result = caighdean.transform(content)
                row["content_original"] = content
                row["content"] = result.transformed
                row["standardization_changes"] = len(result.changes)
                row["standardization_confidence"] = result.confidence
            results.append(row)
        return results

    return caighdean_standardize


# ============================================================================
# Phase 1.3 pre-extraction helpers (Wikitext + TN6 + Teanglann audio links)
# ============================================================================

_WIKITEXT_LINK_ALIAS = re.compile(r"\[\[([^\]|]+)\|([^\]]+)\]\]")
_WIKITEXT_LINK_PLAIN = re.compile(r"\[\[([^\]]+)\]\]")
_WIKITEXT_TEMPLATE = re.compile(r"\{\{[^}]*\}\}")
_WIKITEXT_REF_FULL = re.compile(r"<ref(?:\s[^>]*)?>.*?</ref>", re.DOTALL)
_WIKITEXT_REF_SELF = re.compile(r"<ref(?:\s[^>]*)?/>")
_WIKITEXT_IMAGE = re.compile(r"\[\[(?:File|Íomhá|Image|Mage|Íoslódáil):[^\]]+\]\]")
_WIKITEXT_TABLE = re.compile(r"\{\|[^|]*\|([^{]*)\|\}")
_WIKITEXT_ITALIC = re.compile(r"''(.*?)''")
_WIKITEXT_BOLD = re.compile(r"'''(.*?)'''")
_WIKITEXT_BR = re.compile(r"<br\s*/?>")
_WIKITEXT_SPAN = re.compile(r"<span(?:\s[^>]*)?>.*?</span>", re.DOTALL)


def strip_wikitext(text: str) -> tuple[str, list[str]]:
    """Strip MediaWiki + Irish-language wiki markup."""
    cleaned = _WIKITEXT_TEMPLATE.sub("", text)
    cleaned = _WIKITEXT_REF_FULL.sub("", cleaned)
    cleaned = _WIKITEXT_REF_SELF.sub("", cleaned)
    cleaned = _WIKITEXT_IMAGE.sub("", cleaned)
    cleaned = _WIKITEXT_TABLE.sub(r"\1", cleaned)
    cleaned = _WIKITEXT_BR.sub("", cleaned)
    cleaned = _WIKITEXT_SPAN.sub("", cleaned)
    cleaned = _WIKITEXT_LINK_ALIAS.sub(r"\2", cleaned)
    cleaned = _WIKITEXT_LINK_PLAIN.sub(r"\1", cleaned)
    cleaned = _WIKITEXT_BOLD.sub(r"\1", cleaned)
    cleaned = _WIKITEXT_ITALIC.sub(r"\1", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned, []


_TN6_MARKDOWN_LINK = re.compile(r"\[([^\]]+)\]\((?:https?://[^)]+)\)")
_TN6_HTML_LINK = re.compile(
    r"<a\s+[^>]*href=['\"](?:https?://[^'\"]+)['\"][^>]*>(.*?)</a>", re.DOTALL
)
_TN6_MARKDOWN_REF = re.compile(r"\[([^\]]+)\]\[[^\]]*\]")
_TN6_BARE_URL = re.compile(r"https?://[^\s<>\"']+")


def strip_tn6_hyperlinks(text: str) -> str:
    """Strip hyperlinks per the Téamaí Náisiúnta 6 (TN6) standard."""
    cleaned = _TN6_MARKDOWN_LINK.sub(r"\1", text)
    cleaned = _TN6_HTML_LINK.sub(r"\1", cleaned)
    cleaned = _TN6_MARKDOWN_REF.sub(r"\1", cleaned)
    cleaned = _TN6_BARE_URL.sub("", cleaned)
    return cleaned


_TEANGLANN_AUDIO_URL = re.compile(
    r"https?://(?:www\.)?teanglann\.ie/[^\s<>\"']+\.(?:mp3|ogg)",
    re.IGNORECASE,
)


def capture_teanglann_audio_links(text: str) -> list[str]:
    """Capture distinct Teanglann.ie audio link URLs in document order."""
    seen: set[str] = set()
    result: list[str] = []
    for match in _TEANGLANN_AUDIO_URL.finditer(text):
        url = match.group(0)
        if url not in seen:
            seen.add(url)
            result.append(url)
    return result


def standardize_full_clean(text: str) -> tuple[str, list[str]]:
    """Apply the full Phase 1.3 cleanup pipeline (wikitext + TN6 + Teanglann)."""
    audio_links = capture_teanglann_audio_links(text)
    cleaned, _ = strip_wikitext(text)
    cleaned = strip_tn6_hyperlinks(cleaned)
    return cleaned, audio_links


if __name__ == "__main__":
    import argparse
    import logging
    import sys

    parser = argparse.ArgumentParser(description="Standardize Irish text with Caighdean")
    parser.add_argument("text", nargs="?", help="Text to standardize (or use stdin)")
    parser.add_argument("--cli", action="store_true", help="Use Perl CLI version")
    parser.add_argument("--file", "-f", help="Input file path")
    parser.add_argument("--language", "-l", default="ga", choices=["ga", "gd", "gv"])
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    if args.verbose:
        logging.basicConfig(level=logging.DEBUG, format="%(message)s")
        structlog.configure(
            wrapper_class=structlog.make_filtering_bound_logger(logging.DEBUG),
        )

    transform = get_caighdean_transform(use_cli=args.cli, language=args.language)

    if args.file:
        with open(args.file, encoding="utf-8") as f:
            input_text = f.read()
    elif args.text:
        input_text = args.text
    else:
        input_text = sys.stdin.read()

    res = transform.transform(input_text)
    print(res.transformed)
