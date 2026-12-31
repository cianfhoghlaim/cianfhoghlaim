"""7-Vernacular Celtic NLP HuggingFace & Unsloth Dataset Factory.

Builds Parquet splits and MLCommons Croissant 1.0 JSON-LD metadata across the
7 insular Celtic & Scots vernaculars (``ga``, ``gd``, ``cy``, ``gv``, ``kw``,
``br``, ``sco`` — accepting ``uls`` and ISO-639-3 aliases cleanly) from
CLARIN-UK, Corpas na Gaeilge, TG4 Foghlaim, and regional Ulster/Turas heritage
corpora.

Target base model resolution delegates dynamically to Tier-1
``cianfhoghlaim.model_registry.MODEL_REGISTRY`` (no hardcoded model literal),
and dataset exports record lineage via ``observability.run_lineage.RunLineageRecorder``
when available.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from collections.abc import Sequence
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import pyarrow as pa
import pyarrow.parquet as pq
import structlog
from pydantic import BaseModel, Field, field_validator

try:
    from cianfhoghlaim.model_registry import MODEL_REGISTRY
except ImportError:  # pragma: no cover - standalone fallback
    MODEL_REGISTRY = None  # type: ignore[assignment]

logger = structlog.get_logger(__name__)

VernacularCode = Literal["ga", "gd", "cy", "gv", "kw", "br", "sco"]
VernacularInput = Literal["ga", "gd", "cy", "gv", "kw", "br", "sco", "uls"]
SplitName = Literal["train", "validation", "test"]

VERNACULAR_CODES: tuple[VernacularCode, ...] = (
    "ga",
    "gd",
    "cy",
    "gv",
    "kw",
    "br",
    "sco",
)

VERNACULAR_ISO_ALIASES: dict[str, VernacularCode] = {
    "ga": "ga",
    "gle": "ga",
    "gd": "gd",
    "gla": "gd",
    "cy": "cy",
    "cym": "cy",
    "gv": "gv",
    "mnx": "gv",
    "kw": "kw",
    "cor": "kw",
    "br": "br",
    "bre": "br",
    "sco": "sco",
    "uls": "sco",
    "ulster_scots": "sco",
    "ulster-scots": "sco",
}


def normalize_vernacular_code(code: str) -> VernacularCode:
    """Normalize ISO 639-1 / ISO 639-3 / Ulster-Scots (`uls` / `sco`) aliases to canonical `VernacularCode`."""
    cleaned = str(code).strip().lower()
    canonical = VERNACULAR_ISO_ALIASES.get(cleaned)
    if canonical is None:
        raise ValueError(f"Unsupported vernacular code: {code!r}")
    return canonical


def resolve_default_target_base_model() -> tuple[str, str]:
    """Resolve `(model_key, target_base_model_id)` dynamically from Tier-1 `MODEL_REGISTRY`."""
    if MODEL_REGISTRY is not None:
        for role in ("fallback", "fallback_medium", "fallback_light", "default"):
            try:
                key = MODEL_REGISTRY.resolve("text_llm", role)
                entry = MODEL_REGISTRY.get(key)
                if entry is not None:
                    resolved_id = entry.unsloth_id or entry.upstream_id or entry.key
                    return entry.key, resolved_id
                return key, key
            except (KeyError, ValueError):
                continue
    raise RuntimeError(
        "MODEL_REGISTRY is unavailable; pass explicit `target_base_model=...` to export_parquet_and_croissant."
    )


class VernacularSpec(BaseModel):
    """Canonical metadata for one of the 7 Celtic / insular vernaculars."""

    code: VernacularCode
    english_name: str
    autonym: str
    branch: Literal["Goidelic", "Brythonic", "Insular Germanic"]
    default_dialect: str
    dialects: tuple[str, ...]
    orthography: str
    iso_aliases: tuple[str, ...] = ()


VERNACULAR_METADATA: dict[VernacularCode, VernacularSpec] = {
    "ga": VernacularSpec(
        code="ga",
        english_name="Irish",
        autonym="Gaeilge",
        branch="Goidelic",
        default_dialect="caighdean",
        dialects=(
            "caighdean",
            "ulster",
            "east_belfast_turas",
            "connacht",
            "munster",
        ),
        orthography="An Caighdeán Oifigiúil (2017)",
        iso_aliases=("ga", "gle"),
    ),
    "gd": VernacularSpec(
        code="gd",
        english_name="Scottish Gaelic",
        autonym="Gàidhlig",
        branch="Goidelic",
        default_dialect="hebridean_standard",
        dialects=("hebridean_standard", "lewis", "skye", "argyll"),
        orthography="Gaelic Orthographic Conventions (GOC)",
        iso_aliases=("gd", "gla"),
    ),
    "cy": VernacularSpec(
        code="cy",
        english_name="Welsh",
        autonym="Cymraeg",
        branch="Brythonic",
        default_dialect="cymraeg_byw",
        dialects=("cymraeg_byw", "gogledd", "de"),
        orthography="Standard Literary / Cymraeg Byw",
        iso_aliases=("cy", "cym"),
    ),
    "gv": VernacularSpec(
        code="gv",
        english_name="Manx",
        autonym="Gaelg",
        branch="Goidelic",
        default_dialect="revived_standard",
        dialects=("revived_standard", "northern_manx", "southern_manx"),
        orthography="Standard Manx Orthography",
        iso_aliases=("gv", "mnx"),
    ),
    "kw": VernacularSpec(
        code="kw",
        english_name="Cornish",
        autonym="Kernewek",
        branch="Brythonic",
        default_dialect="swf_m",
        dialects=("swf_m", "swf_t", "kernewek_kemmyn", "unified"),
        orthography="Standard Written Form (SWF)",
        iso_aliases=("kw", "cor"),
    ),
    "br": VernacularSpec(
        code="br",
        english_name="Breton",
        autonym="Brezhoneg",
        branch="Brythonic",
        default_dialect="peurunvan",
        dialects=("peurunvan", "kerne", "leon", "treger", "gwened"),
        orthography="Peurunvan (Unified)",
        iso_aliases=("br", "bre"),
    ),
    "sco": VernacularSpec(
        code="sco",
        english_name="Scots / Ulster Scots",
        autonym="Scots / Ullans",
        branch="Insular Germanic",
        default_dialect="ulster_scots",
        dialects=("ulster_scots", "central_scots", "doric", "insular_scots"),
        orthography="Ulster-Scots / Scots Language Centre",
        iso_aliases=("sco", "uls"),
    ),
}

CORPUS_SOURCES: dict[str, dict[str, Any]] = {
    "clarin_uk": {
        "name": "CLARIN-UK Celtic & Insular Corpora",
        "url": "https://www.clarin.ac.uk/",
        "license": "CC-BY-4.0",
        "vernaculars": ["cy", "gd", "gv", "kw", "sco", "uls", "ga"],
    },
    "corpas_na_gaeilge": {
        "name": "Corpas na Gaeilge (RIA / Gaois)",
        "url": "https://corpas.ria.ie/",
        "license": "CC-BY-NC-SA-4.0",
        "vernaculars": ["ga"],
    },
    "tg4_foghlaim": {
        "name": "TG4 Foghlaim Broadcast & Pedagogical Transcripts",
        "url": "https://www.tg4.ie/ga/foghlaim/",
        "license": "CC-BY-NC-4.0",
        "vernaculars": ["ga"],
    },
    "turas_ulster": {
        "name": "East Belfast Turas & Ulster Gaelic Heritage Corpus",
        "url": "https://www.ebm.org.uk/turas/",
        "license": "CC-BY-4.0",
        "vernaculars": ["ga", "sco", "uls"],
    },
    "clarin_breton": {
        "name": "CLARIN / UD Breton Parallel Corpus",
        "url": "https://universaldependencies.org/",
        "license": "CC-BY-SA-4.0",
        "vernaculars": ["br"],
    },
}

_ULSTER_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bcad\s+é\b", re.IGNORECASE),
    re.compile(r"\bcha\s+[a-záéíóú]+", re.IGNORECASE),
    re.compile(r"\bfosta\b", re.IGNORECASE),
    re.compile(r"\bgoidé\b", re.IGNORECASE),
    re.compile(r"\bchan\s+fhuil\b", re.IGNORECASE),
)
_CONNACHT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bcéard\b", re.IGNORECASE),
    re.compile(r"\bchuile\b", re.IGNORECASE),
    re.compile(r"\bmuise\b", re.IGNORECASE),
    re.compile(r"\btá['’]s\s+agam\b", re.IGNORECASE),
)
_MUNSTER_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\banso\b", re.IGNORECASE),
    re.compile(r"\bansin\b", re.IGNORECASE),
    re.compile(r"\bciod\b", re.IGNORECASE),
    re.compile(r"\bní\s+fheadar\b", re.IGNORECASE),
)


def infer_caighdean_and_dialect(
    vernacular: VernacularInput | str,
    text: str,
    dialect_hint: str | None = None,
) -> tuple[bool, str]:
    """Infer ``(is_caighdean, dialect)`` for a vernacular utterance (accepts both ``sco`` and ``uls``)."""
    raw_code = str(vernacular).strip().lower()
    canonical = normalize_vernacular_code(raw_code)
    normalized_hint = (dialect_hint or "").strip().lower().replace("-", "_").replace(" ", "_")

    if canonical != "ga":
        spec = VERNACULAR_METADATA[canonical]
        if raw_code == "uls" and not normalized_hint:
            return False, "ulster_scots"
        dialect = normalized_hint or spec.default_dialect
        return False, dialect

    if normalized_hint in {"caighdean", "caighdeán", "standard", "official"}:
        return True, "caighdean"
    if normalized_hint in {"ulster", "ulaidh", "donegal", "belfast"}:
        return False, "ulster"
    if normalized_hint in {"east_belfast_turas", "turas"}:
        return False, "east_belfast_turas"
    if normalized_hint in {"connacht", "connachta", "conamara", "galway"}:
        return False, "connacht"
    if normalized_hint in {"munster", "mumhain", "corca_dhuibhne", "kerry", "cork"}:
        return False, "munster"

    for pat in _ULSTER_PATTERNS:
        if pat.search(text):
            return False, "ulster"
    for pat in _CONNACHT_PATTERNS:
        if pat.search(text):
            return False, "connacht"
    for pat in _MUNSTER_PATTERNS:
        if pat.search(text):
            return False, "munster"

    return True, "caighdean"


class CelticNLPExample(BaseModel):
    """Normalized training example for 7-vernacular Celtic LoRA fine-tuning."""

    example_id: str
    vernacular: VernacularCode
    source_corpus: str
    dialect: str
    is_caighdean: bool = False
    style_register: str = "standard"
    instruction: str
    input_text: str
    output_text: str
    english_gloss: str = ""
    phonetic_ipa: str = ""
    license: str = "CC-BY-4.0"
    quality_score: float = Field(default=1.0, ge=0.0, le=1.0)
    split: SplitName = "train"

    @field_validator("vernacular", mode="before")
    @classmethod
    def _validate_vernacular_alias(cls, value: Any) -> VernacularCode:
        return normalize_vernacular_code(str(value))

    def to_unsloth_messages(self) -> list[dict[str, str]]:
        """Format as ChatML messages for local Unsloth LoRA SFT."""
        spec = VERNACULAR_METADATA[self.vernacular]
        variety_label = (
            "An Caighdeán Oifigiúil" if self.is_caighdean else f"dialect={self.dialect}"
        )
        system_prompt = (
            f"You are a faithful {spec.english_name} ({spec.autonym}) linguist and tutor "
            f"({variety_label}, register={self.style_register}). Never invent unattested words."
        )
        user_content = (
            f"{self.instruction}\n\n{self.input_text}".strip()
            if self.input_text
            else self.instruction
        )
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": self.output_text},
        ]


class DatasetExportResult(BaseModel):
    """Summary of an exported Parquet + Croissant JSON-LD dataset bundle."""

    dataset_name: str
    output_dir: Path
    parquet_files: dict[str, Path]
    croissant_path: Path
    total_examples: int
    vernacular_counts: dict[str, int]
    caighdean_count: int
    dialect_counts: dict[str, int]
    sha256_by_file: dict[str, str]
    target_base_model: str = ""
    lineage_run_id: str | None = None


def _make_example_id(source_corpus: str, vernacular: str, seed_text: str) -> str:
    digest = hashlib.sha256(f"{source_corpus}:{vernacular}:{seed_text}".encode()).hexdigest()[:12]
    return f"{source_corpus}_{vernacular}_{digest}"


def build_seed_examples() -> list[CelticNLPExample]:
    """Deterministic offline seed examples covering all 7 vernaculars & corpora."""
    raw_specs: list[tuple[VernacularCode, str, str | None, str, str, str, str, str, SplitName]] = [
        (
            "ga",
            "corpas_na_gaeilge",
            "caighdean",
            "Translate accurately into standard Irish (An Caighdeán Oifigiúil).",
            "The university library preserves historical manuscripts.",
            "Caomhnaíonn leabharlann na hollscoile lámhscríbhinní stairiúla.",
            "The university library preserves historical manuscripts.",
            "/ˈkiːwn̪ˠiːn̪ʲ ˈlʲauɾˠl̪ˠən̪ˠ n̪ˠə ˈhɔl̪ˠsˠkɔlʲə/",
            "train",
        ),
        (
            "ga",
            "turas_ulster",
            "east_belfast_turas",
            "Respond naturally in Ulster Irish (East Belfast Turas variety).",
            "Cad é mar atá tú inniu?",
            "Tá mé go maith fosta, go raibh maith agat!",
            "How are you today? I am well too, thank you!",
            "/kədʲeː mˠaɾˠ əˈt̪ˠaː t̪ˠuː ɪˈnʲu/",
            "train",
        ),
        (
            "ga",
            "tg4_foghlaim",
            "connacht",
            "Transcribe and gloss this Connacht broadcast phrase from TG4 Foghlaim.",
            "Céard a bhí ar siúl ag an gcruinniú?",
            "Céard a bhí ar siúl ag an gcruinniú? — What was happening at the meeting?",
            "What was happening at the meeting?",
            "/ceːɾˠd̪ˠ ə vʲiː ɛɾʲ ʃuːl̪ˠ/",
            "validation",
        ),
        (
            "ga",
            "corpas_na_gaeilge",
            "munster",
            "Identify the dialect and gloss this Munster Irish expression.",
            "Ní fheadar cá bhfuil sé anso.",
            "Munster Irish: 'I do not know where he is here.'",
            "I do not know where he is here.",
            "/nʲiː ˈad̪ˠəɾˠ kɑː vʲɪlʲ ʃeː ən̪ˠˈsˠɔ/",
            "test",
        ),
        (
            "gd",
            "clarin_uk",
            "hebridean_standard",
            "Translate into Scottish Gaelic (Gàidhlig).",
            "Good morning, how are you?",
            "Madainn mhath, ciamar a tha thu?",
            "Good morning, how are you?",
            "/ˈmat̪ɪɲ va ˈkʲʰiməɾ ə ha u/",
            "train",
        ),
        (
            "cy",
            "clarin_uk",
            "cymraeg_byw",
            "Translate into Welsh (Cymraeg).",
            "The Welsh language is thriving in schools across Wales.",
            "Mae'r iaith Gymraeg yn ffynnu mewn ysgolion ledled Cymru.",
            "The Welsh language is thriving in schools across Wales.",
            "/mɑːɨr jɑːɨθ ɡəmˈrɑːɨɡ ən ˈfənɨ/",
            "train",
        ),
        (
            "gv",
            "clarin_uk",
            "revived_standard",
            "Translate into Manx (Gaelg).",
            "Welcome to the Isle of Man.",
            "Failt erriu dys Ellan Vannin.",
            "Welcome to the Isle of Man.",
            "/fæːltʲ ˈɛrju dəs ˈɛlʲən ˈvanʲɪnʲ/",
            "train",
        ),
        (
            "kw",
            "clarin_uk",
            "swf_m",
            "Translate into Cornish (Kernewek, SWF).",
            "Thank you very much for your help.",
            "Meur ras bras rag agas gweres.",
            "Thank you very much for your help.",
            "/møːr rɑːs brɑːs/",
            "train",
        ),
        (
            "br",
            "clarin_breton",
            "peurunvan",
            "Translate into Breton (Brezhoneg, Peurunvan).",
            "Good evening, welcome to Brittany.",
            "Noz vat, degemer mat e Breizh.",
            "Good evening, welcome to Brittany.",
            "/noːz vɑt deˈɡeːmɛr mɑt e brɛjs/",
            "validation",
        ),
        (
            "sco",
            "clarin_uk",
            "ulster_scots",
            "Translate into Ulster Scots (Ullans).",
            "It is a fine bright morning.",
            "It's a braw bricht mornin.",
            "It is a fine bright morning.",
            "/ɪts ə brɔː brɪxt ˈmɔrnɪn/",
            "test",
        ),
    ]

    examples: list[CelticNLPExample] = []
    for (
        vernacular,
        corpus,
        dialect_hint,
        instruction,
        input_text,
        output_text,
        gloss,
        ipa,
        split,
    ) in raw_specs:
        is_caighdean, dialect = infer_caighdean_and_dialect(
            vernacular, f"{input_text} {output_text}", dialect_hint
        )
        examples.append(
            CelticNLPExample(
                example_id=_make_example_id(corpus, vernacular, output_text),
                vernacular=vernacular,
                source_corpus=corpus,
                dialect=dialect,
                is_caighdean=is_caighdean,
                style_register="broadcast" if corpus == "tg4_foghlaim" else "standard",
                instruction=instruction,
                input_text=input_text,
                output_text=output_text,
                english_gloss=gloss,
                phonetic_ipa=ipa,
                license=CORPUS_SOURCES[corpus]["license"],
                split=split,
            )
        )
    return examples


_PARQUET_SCHEMA = pa.schema(
    [
        ("example_id", pa.string()),
        ("vernacular", pa.string()),
        ("source_corpus", pa.string()),
        ("dialect", pa.string()),
        ("is_caighdean", pa.bool_()),
        ("style_register", pa.string()),
        ("instruction", pa.string()),
        ("input_text", pa.string()),
        ("output_text", pa.string()),
        ("english_gloss", pa.string()),
        ("phonetic_ipa", pa.string()),
        ("license", pa.string()),
        ("quality_score", pa.float64()),
        ("split", pa.string()),
        ("messages_json", pa.string()),
    ]
)


class CelticHFDatasetFactory:
    """Builds Parquet + Croissant JSON-LD datasets for 7 Celtic & Insular vernaculars."""

    def __init__(self, examples: Sequence[CelticNLPExample] | None = None) -> None:
        self._examples: list[CelticNLPExample] = list(examples) if examples is not None else []

    @property
    def examples(self) -> list[CelticNLPExample]:
        return list(self._examples)

    def add_examples(self, examples: Sequence[CelticNLPExample]) -> int:
        self._examples.extend(examples)
        return len(examples)

    def load_clarin_uk_records(self, records: Sequence[dict[str, Any]]) -> list[CelticNLPExample]:
        """Normalize CLARIN-UK JSON/CSV records into ``CelticNLPExample`` rows (accepts ``sco`` and ``uls``)."""
        loaded: list[CelticNLPExample] = []
        for rec in records:
            raw_vernacular = str(rec.get("vernacular", "cy"))
            vernacular = normalize_vernacular_code(raw_vernacular)
            text = str(rec.get("text", "")).strip()
            gloss = str(rec.get("english_gloss", "")).strip()
            is_caighdean, dialect = infer_caighdean_and_dialect(
                raw_vernacular, text, rec.get("dialect")
            )
            spec = VERNACULAR_METADATA[vernacular]
            ex = CelticNLPExample(
                example_id=str(
                    rec.get("id") or _make_example_id("clarin_uk", vernacular, text)
                ),
                vernacular=vernacular,
                source_corpus="clarin_uk",
                dialect=dialect,
                is_caighdean=is_caighdean,
                style_register=str(rec.get("register", "standard")),
                instruction=str(
                    rec.get("instruction")
                    or f"Translate into {spec.english_name} ({spec.autonym})."
                ),
                input_text=gloss or str(rec.get("input_text", "")),
                output_text=text,
                english_gloss=gloss,
                phonetic_ipa=str(rec.get("phonetic_ipa", "")),
                license=str(rec.get("license", "CC-BY-4.0")),
                quality_score=float(rec.get("quality_score", 1.0)),
                split=rec.get("split", "train"),
            )
            loaded.append(ex)
        self._examples.extend(loaded)
        return loaded

    def load_corpas_na_gaeilge_records(
        self, records: Sequence[dict[str, Any]]
    ) -> list[CelticNLPExample]:
        """Normalize Corpas na Gaeilge records with Caighdeán/dialect tagging."""
        loaded: list[CelticNLPExample] = []
        for rec in records:
            irish_text = str(rec.get("irish_text") or rec.get("text") or "").strip()
            gloss = str(rec.get("english_gloss", "")).strip()
            is_caighdean, dialect = infer_caighdean_and_dialect(
                "ga", irish_text, rec.get("dialect")
            )
            ex = CelticNLPExample(
                example_id=str(
                    rec.get("id") or _make_example_id("corpas_na_gaeilge", "ga", irish_text)
                ),
                vernacular="ga",
                source_corpus="corpas_na_gaeilge",
                dialect=dialect,
                is_caighdean=is_caighdean,
                style_register=str(rec.get("register", "literary")),
                instruction=str(
                    rec.get("instruction")
                    or "Provide an attested Irish sentence matching the requested variety."
                ),
                input_text=gloss or str(rec.get("prompt", "")),
                output_text=irish_text,
                english_gloss=gloss,
                phonetic_ipa=str(rec.get("phonetic_ipa", "")),
                license=str(rec.get("license", "CC-BY-NC-SA-4.0")),
                quality_score=float(rec.get("quality_score", 1.0)),
                split=rec.get("split", "train"),
            )
            loaded.append(ex)
        self._examples.extend(loaded)
        return loaded

    def load_tg4_foghlaim_records(
        self, records: Sequence[dict[str, Any]]
    ) -> list[CelticNLPExample]:
        """Normalize TG4 Foghlaim broadcast/pedagogical transcript records."""
        loaded: list[CelticNLPExample] = []
        for rec in records:
            transcript = str(rec.get("transcript") or rec.get("text") or "").strip()
            gloss = str(rec.get("english_gloss", "")).strip()
            is_caighdean, dialect = infer_caighdean_and_dialect(
                "ga", transcript, rec.get("dialect")
            )
            ex = CelticNLPExample(
                example_id=str(
                    rec.get("id") or _make_example_id("tg4_foghlaim", "ga", transcript)
                ),
                vernacular="ga",
                source_corpus="tg4_foghlaim",
                dialect=dialect,
                is_caighdean=is_caighdean,
                style_register="broadcast",
                instruction=str(
                    rec.get("instruction")
                    or "Explain and translate this TG4 Foghlaim Irish broadcast excerpt."
                ),
                input_text=transcript,
                output_text=str(rec.get("explanation") or gloss or transcript),
                english_gloss=gloss,
                phonetic_ipa=str(rec.get("phonetic_ipa", "")),
                license=str(rec.get("license", "CC-BY-NC-4.0")),
                quality_score=float(rec.get("quality_score", 1.0)),
                split=rec.get("split", "train"),
            )
            loaded.append(ex)
        self._examples.extend(loaded)
        return loaded

    def export_parquet_and_croissant(
        self,
        output_dir: Path,
        *,
        dataset_name: str = "ciancheiltis-7vernacular-nlp",
        target_base_model: str | None = None,
    ) -> DatasetExportResult:
        """Export split Parquet files and MLCommons Croissant 1.0 JSON-LD, recording lineage."""
        if not self._examples:
            raise ValueError("Cannot export an empty dataset; add or load examples first.")

        if target_base_model is None:
            resolved_model_key, resolved_target_model = resolve_default_target_base_model()
        else:
            resolved_model_key = target_base_model
            resolved_target_model = target_base_model

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        by_split: dict[str, list[CelticNLPExample]] = {}
        for ex in self._examples:
            by_split.setdefault(ex.split, []).append(ex)

        parquet_files: dict[str, Path] = {}
        sha256_by_file: dict[str, str] = {}
        distribution_entries: list[dict[str, Any]] = []

        for split_name in sorted(by_split.keys()):
            rows = by_split[split_name]
            table_data: dict[str, list[Any]] = {
                "example_id": [r.example_id for r in rows],
                "vernacular": [r.vernacular for r in rows],
                "source_corpus": [r.source_corpus for r in rows],
                "dialect": [r.dialect for r in rows],
                "is_caighdean": [r.is_caighdean for r in rows],
                "style_register": [r.style_register for r in rows],
                "instruction": [r.instruction for r in rows],
                "input_text": [r.input_text for r in rows],
                "output_text": [r.output_text for r in rows],
                "english_gloss": [r.english_gloss for r in rows],
                "phonetic_ipa": [r.phonetic_ipa for r in rows],
                "license": [r.license for r in rows],
                "quality_score": [r.quality_score for r in rows],
                "split": [r.split for r in rows],
                "messages_json": [
                    json.dumps(r.to_unsloth_messages(), ensure_ascii=False) for r in rows
                ],
            }
            table = pa.table(table_data, schema=_PARQUET_SCHEMA)
            pq_path = output_dir / f"{split_name}.parquet"
            pq.write_table(table, pq_path, compression="snappy")
            file_bytes = pq_path.read_bytes()
            digest = hashlib.sha256(file_bytes).hexdigest()
            parquet_files[split_name] = pq_path
            sha256_by_file[pq_path.name] = digest
            distribution_entries.append(
                {
                    "@type": "cr:FileObject",
                    "@id": f"parquet-{split_name}",
                    "name": pq_path.name,
                    "contentUrl": pq_path.name,
                    "encodingFormat": "application/x-parquet",
                    "sha256": digest,
                    "contentSize": f"{len(file_bytes)} B",
                }
            )

        vernacular_counts = dict(sorted(Counter(e.vernacular for e in self._examples).items()))
        dialect_counts = dict(sorted(Counter(e.dialect for e in self._examples).items()))
        caighdean_count = sum(1 for e in self._examples if e.is_caighdean)

        croissant_doc: dict[str, Any] = {
            "@context": {
                "@language": "en",
                "@vocab": "https://schema.org/",
                "cr": "http://mlcommons.org/croissant/",
                "dct": "http://purl.org/dc/terms/",
                "sc": "https://schema.org/",
                "cianfhoghlaim": "https://cianfhoghlaim.ie/ns/celtic-nlp#",
                "conformsTo": "dct:conformsTo",
                "recordSet": "cr:recordSet",
                "field": "cr:field",
                "source": "cr:source",
                "fileObject": "cr:fileObject",
                "extract": "cr:extract",
                "column": "cr:column",
                "dataType": {"@id": "cr:dataType", "@type": "@vocab"},
            },
            "@type": "sc:Dataset",
            "conformsTo": "http://mlcommons.org/croissant/1.0",
            "name": dataset_name,
            "description": (
                "7-vernacular Celtic & insular NLP corpus (ga, gd, cy, gv, kw, br, sco/uls) "
                "synthesised from CLARIN-UK, Corpas na Gaeilge, TG4 Foghlaim, and "
                "Ulster/Turas heritage records for local Unsloth LoRA fine-tuning."
            ),
            "version": "1.0.0",
            "datePublished": datetime.now(UTC).date().isoformat(),
            "inLanguage": sorted(vernacular_counts.keys()),
            "license": "https://creativecommons.org/licenses/by/4.0/",
            "distribution": distribution_entries,
            "recordSet": [
                {
                    "@type": "cr:RecordSet",
                    "@id": "celtic_nlp_examples",
                    "name": "celtic_nlp_examples",
                    "description": "Attested 7-vernacular instruction-tuning rows with dialect and Caighdeán tags.",
                    "field": [
                        {
                            "@type": "cr:Field",
                            "@id": f"celtic_nlp_examples/{field.name}",
                            "name": field.name,
                            "dataType": (
                                "sc:Boolean"
                                if pa.types.is_boolean(field.type)
                                else "sc:Float"
                                if pa.types.is_floating(field.type)
                                else "sc:Text"
                            ),
                            "source": {
                                "fileObject": {"@id": distribution_entries[0]["@id"]},
                                "extract": {"column": field.name},
                            },
                        }
                        for field in _PARQUET_SCHEMA
                    ],
                }
            ],
            "cianfhoghlaim:unslothLoraConfig": {
                "targetBaseModel": resolved_target_model,
                "localEndpoint": "http://127.0.0.1:8888",
                "chatColumn": "messages_json",
                "zeroCloudEgress": True,
                "vernacularCounts": vernacular_counts,
                "caighdeanCount": caighdean_count,
                "dialectCounts": dialect_counts,
            },
        }

        croissant_path = output_dir / "croissant.json"
        croissant_bytes = (json.dumps(croissant_doc, indent=2, ensure_ascii=False) + "\n").encode(
            "utf-8"
        )
        croissant_path.write_bytes(croissant_bytes)
        croissant_sha256 = hashlib.sha256(croissant_bytes).hexdigest()

        lineage_run_id: str | None = None
        with suppress(Exception):
            try:
                from observability.run_lineage import RunLineageRecorder
            except ModuleNotFoundError:
                import importlib.util as _ilu
                import sys as _sys

                _rl_path = Path(__file__).resolve().parents[3] / "observability" / "run_lineage.py"
                _spec = _ilu.spec_from_file_location("_root_observability_run_lineage", _rl_path)
                assert _spec is not None and _spec.loader is not None
                _mod = _ilu.module_from_spec(_spec)
                _sys.modules[_spec.name] = _mod
                _spec.loader.exec_module(_mod)
                RunLineageRecorder = _mod.RunLineageRecorder  # type: ignore[misc]

            lineage_run_id = RunLineageRecorder().record_file_processing(
                pipeline_stage="hf_dataset_export",
                source_path=str(croissant_path),
                source_sha256=croissant_sha256,
                jurisdiction="celtic_british_isles",
                subject_slug=dataset_name,
                model_key=resolved_model_key,
                converter_or_structured_fn="CelticHFDatasetFactory.export_parquet_and_croissant",
                status="completed",
                output_table=str(output_dir),
                rows_emitted=len(self._examples),
            )

        logger.info(
            "celtic_hf_dataset.exported",
            dataset_name=dataset_name,
            total_examples=len(self._examples),
            vernaculars=sorted(vernacular_counts.keys()),
            target_base_model=resolved_target_model,
            lineage_run_id=lineage_run_id,
            output_dir=str(output_dir),
        )

        return DatasetExportResult(
            dataset_name=dataset_name,
            output_dir=output_dir,
            parquet_files=parquet_files,
            croissant_path=croissant_path,
            total_examples=len(self._examples),
            vernacular_counts=vernacular_counts,
            caighdean_count=caighdean_count,
            dialect_counts=dialect_counts,
            sha256_by_file=sha256_by_file,
            target_base_model=resolved_target_model,
            lineage_run_id=lineage_run_id,
        )


__all__ = [
    "CORPUS_SOURCES",
    "VERNACULAR_CODES",
    "VERNACULAR_ISO_ALIASES",
    "VERNACULAR_METADATA",
    "CelticHFDatasetFactory",
    "CelticNLPExample",
    "DatasetExportResult",
    "VernacularCode",
    "VernacularInput",
    "VernacularSpec",
    "build_seed_examples",
    "infer_caighdean_and_dialect",
    "normalize_vernacular_code",
    "resolve_default_target_base_model",
]
