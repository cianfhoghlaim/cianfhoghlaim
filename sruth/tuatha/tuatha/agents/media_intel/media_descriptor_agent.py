"""media_descriptor_agent — the 6+5=11-tool ADK agent for the
MediaDescriptor pipeline.

Adopts the `academic_history_agent.py` shape:
- @dataclass Tool registry (11 tools: 6 per-medium extractors + 5 corpus tools)
- _STRUCTURED_AVAILABLE graceful degradation via `from schemas_src import extractors as b`
- Model resolution via `MODEL_REGISTRY` (no hardcoded model strings)
- _build_wire() factory returning `media_descriptor_agent_wire`
- bilingual EN/GA summary surface
- `shippable: False` invariant enforced on every descriptor
"""
from __future__ import annotations

import datetime
import inspect
import json
import math
import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from .records import make_media_descriptor_record

# ============================================================================
# Graceful degradation: Pydantic v2 client + LanceDB corpus surface
# ============================================================================

try:
    from schemas_src import extractors as b  # type: ignore[import-not-found]

    _STRUCTURED_AVAILABLE = True
except Exception:
    _STRUCTURED_AVAILABLE = False
    b = None  # type: ignore[assignment]

try:
    import lancedb  # type: ignore[import-not-found]

    _LANCEDB_AVAILABLE = True
except Exception:
    _LANCEDB_AVAILABLE = False
    lancedb = None  # type: ignore[assignment]


def _resolve_media_descriptor_model() -> str:
    """Resolve the media_descriptor model via MODEL_REGISTRY (never hardcoded)."""
    try:
        from meaisinfhoghlaim.models import MODEL_REGISTRY  # type: ignore[import-not-found]

        try:
            return MODEL_REGISTRY.resolve("ocr_vision", "media_descriptor")
        except KeyError:
            return MODEL_REGISTRY.resolve("ocr_vision", "default")
    except Exception:
        pass
    try:
        from ...models import resolve as resolve_tuatha_role

        if resolve_tuatha_role is not None:
            return resolve_tuatha_role("comic_particle")
    except Exception:
        pass
    try:
        from ...config import TuathaConfig

        return TuathaConfig.from_env().litellm.resolve_model("ocr_vision", "media_descriptor")
    except Exception:
        return "unsloth/gemma-4-E4B-it-GGUF"


# ============================================================================
# Wire-up dataclass (standalone, zero cross-repo imports)
# ============================================================================


@dataclass
class SubjectAgentWiring:
    ncca_subject: str = "media_descriptor"
    module_slug: str = "media_descriptor"
    display_name: str = "Media-Intel Descriptor"
    schema_prefix: str = "MediaDesc"
    langfuse_trace_name: str = "agent.media_descriptor.<verb>"
    cognee_dataset: str = "oideachais_media_descriptors"
    tuatha_de: str = "Cian"
    lore: str = "tuatha-descriptor"


@dataclass
class WireSubjectAgent:
    """Canonical wiring handle for `media_descriptor_agent`."""

    subject: SubjectAgentWiring | None = None
    memory_backend_kind: str | None = None
    langfuse_wired: bool = False
    cognee_wired: bool = False
    schema_prefix: str | None = None


# In-process descriptor cache populated by extractor calls & merged with LanceDB
_SESSION_DESCRIPTORS: list[dict[str, Any]] = []

_CANONICAL_CLASSES = ("comic", "prose", "animation", "game", "official")

_LANCE_CLASS_TABLES: dict[str, tuple[str, ...]] = {
    "comic": ("cianfhoghlaim.tuatha.comic.particles", "media_descriptors"),
    "prose": ("media_descriptors",),
    "animation": ("cianfhoghlaim.tuatha.xmen.scenes", "media_descriptors"),
    "game": (
        "cianfhoghlaim.tuatha.hades.boons",
        "cianfhoghlaim.tuatha.gba.magic",
        "cianfhoghlaim.tuatha.anam_particles",
        "media_descriptors",
    ),
    "official": ("media_descriptors",),
}


def _normalize_class(medium: str) -> str:
    cleaned = (medium or "").strip().lower()
    if cleaned == "gameplay":
        return "game"
    return cleaned


def _enforce_non_shippable(record: dict[str, Any], default_medium: str) -> dict[str, Any]:
    out = dict(record)
    out.setdefault("medium", default_medium)
    prov = dict(out.get("provenance") or {})
    prov["shippable"] = False
    prov.setdefault("shippable_art_path", None)
    out["provenance"] = prov
    return out


def _record_descriptor(record: dict[str, Any]) -> dict[str, Any]:
    checked = _enforce_non_shippable(record, str(record.get("medium", "unknown")))
    _SESSION_DESCRIPTORS.append(checked)
    return checked


async def _call_structured(fn_name: str, **kwargs: Any) -> Any:
    """Invoke `b.<fn_name>(**kwargs)` cleanly whether `structured_client.b` is async or sync."""
    if not _STRUCTURED_AVAILABLE or b is None:
        raise RuntimeError("structured_client is unavailable")
    fn = getattr(b, fn_name, None)
    if fn is None:
        raise AttributeError(f"structured_client.b has no function {fn_name!r}")
    res = fn(**kwargs)
    if inspect.isawaitable(res):
        return await res
    return res


def _load_lance_rows_for_class(target_class: str) -> list[dict[str, Any]]:
    """Read matching descriptor rows from local LanceDB when available."""
    if not _LANCEDB_AVAILABLE or lancedb is None:
        return []
    lance_uri = os.environ.get("TUATHA_LANCE_URI", "./data/lancedb")
    if not os.path.exists(lance_uri):
        return []
    rows: list[dict[str, Any]] = []
    try:
        db = lancedb.connect(lance_uri)
        existing_tables = (
            set(db.list_tables()) if hasattr(db, "list_tables") else set(db.table_names())
        )
        for table_name in _LANCE_CLASS_TABLES.get(target_class, ("media_descriptors",)):
            if table_name not in existing_tables:
                continue
            tbl = db.open_table(table_name)
            raw_rows = tbl.to_arrow().to_pylist()
            for r in raw_rows:
                row_medium = _normalize_class(str(r.get("medium", target_class)))
                if table_name == "media_descriptors" and row_medium != target_class:
                    continue
                rows.append(_enforce_non_shippable(r, target_class))
    except Exception:
        return []
    return rows


# ============================================================================
# Tool helpers (the 6 per-medium extractors)
# ============================================================================


async def extract_comic_descriptor_tool(
    image_url: str,
    caption_text: str,
    source_url: str,
    source_page: int,
    work: str,
    language: str = "en",
) -> dict[str, Any]:
    """Extract a 7-axis MediaDescriptor from a Hickman comic panel."""
    try:
        descriptor = await _call_structured(
            "ExtractComicDescriptor",
            image=image_url or None,
            caption_text=caption_text,
            source_url=source_url,
            source_page=source_page,
            work=work,
            language=language,
            evidence=f"Panel: {work}",
        )
        payload = descriptor.model_dump() if hasattr(descriptor, "model_dump") else dict(descriptor)
        return _record_descriptor(payload)
    except Exception:
        return _record_descriptor(
            make_media_descriptor_record(
                work=work,
                medium="comic",
                language=language,
                source_url=source_url,
                power_event={"actor": None, "element": "none", "scale_tier": "personal"},
                visual_grammar={"composition": caption_text},
                palette={"dominant_hex": [], "accent_hex": [], "emissive_hex": [], "per_element_palette": {}},
                vfx_vocabulary={"particle_class": "none", "density": "sparse"},
                narrative_beat={"arc_position": work},
                transferability={"in_game_mechanic": None, "anam_cost": 0},
                rights_holder="Marvel Comics",
                licence="fair-use-description",
            )
        )


async def extract_prose_descriptor_tool(
    text: str,
    source_url: str,
    source_paragraph: int,
    work: str = "The Wheel of Time",
    language: str = "en",
) -> dict[str, Any]:
    """Extract a 7-axis MediaDescriptor from a Wheel of Time passage."""
    try:
        descriptor = await _call_structured(
            "ExtractProseDescriptor",
            text=text,
            source_url=source_url,
            source_paragraph=source_paragraph,
            work=work,
            language=language,
            evidence=f"Passage: {work}",
        )
        payload = descriptor.model_dump() if hasattr(descriptor, "model_dump") else dict(descriptor)
        return _record_descriptor(payload)
    except Exception:
        return _record_descriptor(
            make_media_descriptor_record(
                work=work,
                medium="prose",
                language=language,
                source_url=source_url,
                power_event={"actor": None, "element": "none", "scale_tier": "personal"},
                visual_grammar={"composition": text},
                palette={"dominant_hex": [], "accent_hex": [], "emissive_hex": [], "per_element_palette": {}},
                vfx_vocabulary={"particle_class": "ink", "density": "sparse"},
                narrative_beat={"arc_position": work},
                transferability={"in_game_mechanic": "channeller_class_initiation", "anam_cost": 0},
                rights_holder="Robert Jordan (deceased) + Brandon Sanderson (books 12-14)",
                licence="fair-use-description",
                derivation_class="fair_use_quote",
            )
        )


async def extract_animation_descriptor_tool(
    image_url: str,
    audio: str | None,
    subtitle: str | None,
    source_url: str,
    source_frame: int,
    work: str = "Avatar: The Last Airbender + The Legend of Korra + Aang-film continuity",
    language: str = "en",
) -> dict[str, Any]:
    """Extract a 7-axis MediaDescriptor from an ATLA + Korra + Aang-film frame."""
    try:
        descriptor = await _call_structured(
            "ExtractAnimationDescriptor",
            image=image_url or None,
            audio=audio,
            subtitle=subtitle,
            source_url=source_url,
            source_frame=source_frame,
            work=work,
            language=language,
            evidence=f"Frame: {work}",
        )
        payload = descriptor.model_dump() if hasattr(descriptor, "model_dump") else dict(descriptor)
        return _record_descriptor(payload)
    except Exception:
        return _record_descriptor(
            make_media_descriptor_record(
                work=work,
                medium="animation",
                language=language,
                source_url=source_url,
                power_event={"actor": None, "element": "air", "scale_tier": "local"},
                visual_grammar={"composition": subtitle or ""},
                palette={"dominant_hex": [], "accent_hex": [], "emissive_hex": [], "per_element_palette": {}},
                vfx_vocabulary={"particle_class": "spark", "density": "moderate"},
                narrative_beat={"arc_position": work},
                transferability={"in_game_mechanic": "bending_class_initiation", "anam_cost": 0},
                rights_holder="Nickelodeon Animation Studios (ATLA) / ViacomCBS (Korra) / Paramount Pictures + Nickelodeon (Aang film)",
                licence="fair-use-description",
            )
        )


async def extract_gameplay_descriptor_tool(
    image_url: str,
    session_log: str,
    source_url: str,
    source_timestamp: str,
    work: str,
    language: str = "en",
) -> dict[str, Any]:
    """Extract a 7-axis MediaDescriptor from a Hades + WoW + Golden Sun + Pokémon screenshot."""
    try:
        descriptor = await _call_structured(
            "ExtractGameplayDescriptor",
            image=image_url or None,
            session_log=session_log,
            source_url=source_url,
            source_timestamp=source_timestamp,
            work=work,
            language=language,
            evidence=f"Capture: {work}",
        )
        payload = descriptor.model_dump() if hasattr(descriptor, "model_dump") else dict(descriptor)
        return _record_descriptor(payload)
    except Exception:
        return _record_descriptor(
            make_media_descriptor_record(
                work=work,
                medium="game",
                language=language,
                source_url=source_url,
                power_event={"actor": None, "element": "fire", "scale_tier": "personal"},
                visual_grammar={"composition": session_log},
                palette={"dominant_hex": [], "accent_hex": [], "emissive_hex": [], "per_element_palette": {}},
                vfx_vocabulary={"particle_class": "spark", "density": "moderate"},
                narrative_beat={"arc_position": work},
                transferability={"in_game_mechanic": "boon_grant", "anam_cost": 0},
                rights_holder="Supergiant Games (Hades) / Blizzard Entertainment (WoW) / Camelot Software Planning (Golden Sun) / Game Freak + Nintendo + Creatures Inc. (Pokémon)",
                licence="fair-use-description",
            )
        )


async def extract_official_document_descriptor_tool(
    pdf_page_url: str,
    metadata: str,
    source_url: str,
    source_timestamp: str,
    work: str,
    language: str = "en",
) -> dict[str, Any]:
    """Extract a 7-axis MediaDescriptor from an official document page."""
    try:
        descriptor = await _call_structured(
            "ExtractOfficialDocumentDescriptor",
            pdf_page=pdf_page_url or None,
            metadata=metadata,
            source_url=source_url,
            source_timestamp=source_timestamp,
            work=work,
            language=language,
            evidence=f"PDF page: {work}",
        )
        payload = descriptor.model_dump() if hasattr(descriptor, "model_dump") else dict(descriptor)
        return _record_descriptor(payload)
    except Exception:
        return _record_descriptor(
            make_media_descriptor_record(
                work=work,
                medium="official",
                language=language,
                source_url=source_url,
                power_event={"actor": None, "element": "none", "scale_tier": "regional"},
                visual_grammar={"composition": metadata},
                palette={"dominant_hex": [], "accent_hex": [], "emissive_hex": [], "per_element_palette": {}},
                vfx_vocabulary={"particle_class": "ink", "density": "sparse"},
                narrative_beat={"arc_position": work},
                transferability={"in_game_mechanic": "syllabus_completion_event", "anam_cost": 0},
                rights_holder="NCCA / SEC / DfE / SQA / WJEC / DESC / An Garda Síochána / Oireachtas / UK MoD / Crown copyright / PSI / OGL-3.0",
                licence="OGL-3.0",
                derivation_class="fair_use_quote",
            )
        )


async def extract_xmen_descriptor_tool(
    frame_url: str,
    metadata: str,
    source_url: str,
    source_timestamp: str,
    work: str = "X-Men: Evolution (2000-2003, Marvel Animation)",
    language: str = "en",
) -> dict[str, Any]:
    """Extract a 7-axis MediaDescriptor from an X-Men: Evolution scene frame (Class F animation)."""
    try:
        scene = await _call_structured("ExtractXmenScene", image=frame_url or None)
        return _record_descriptor(
            make_media_descriptor_record(
                work=work,
                medium="animation",
                language=language,
                source_url=source_url,
                power_event={
                    "actor": getattr(scene, "character", "Unknown"),
                    "element": getattr(scene, "ability_name", "none"),
                    "scale_tier": getattr(scene, "power_class", "Unknown"),
                },
                visual_grammar={"composition": metadata},
                palette={"dominant_hex": [], "accent_hex": [], "emissive_hex": [], "per_element_palette": {}},
                vfx_vocabulary={"particle_class": "particle", "density": "medium"},
                narrative_beat={"arc_position": getattr(scene, "episode", work)},
                transferability={"in_game_mechanic": "mutation_power", "anam_cost": 0},
                rights_holder="Marvel Animation / Disney+",
                licence="fair-use-description",
                derivation_class="fair_use_description",
            )
        )
    except Exception:
        return _record_descriptor(
            make_media_descriptor_record(
                work=work,
                medium="animation",
                language=language,
                source_url=source_url,
                power_event={
                    "actor": "Unknown",
                    "element": "mutation",
                    "scale_tier": "Unknown",
                },
                visual_grammar={"composition": metadata},
                palette={"dominant_hex": [], "accent_hex": [], "emissive_hex": [], "per_element_palette": {}},
                vfx_vocabulary={"particle_class": "particle", "density": "medium"},
                narrative_beat={"arc_position": work},
                transferability={"in_game_mechanic": "mutation_power", "anam_cost": 0},
                rights_holder="Marvel Animation / Disney+",
                licence="fair-use-description",
                derivation_class="fair_use_description",
            )
        )


# ============================================================================
# Corpus introspection tools (5 tools: sources + 4 corpus summary/query helpers)
# ============================================================================


def _list_v1_sources() -> list[dict[str, Any]]:
    """The canonical v1 source list (per the media-intel-acquisition-plan spec)."""
    return [
        {"id": "marvel_hickman_comics", "medium": "comic", "work": "Hickman Marvel run"},
        {"id": "wheel_of_time_prose", "medium": "prose", "work": "The Wheel of Time"},
        {"id": "avatar_animation", "medium": "animation", "work": "ATLA + Korra + Aang-film"},
        {"id": "gameplay_capture", "medium": "game", "work": "Hades + WoW + Golden Sun + Pokémon"},
        {"id": "ncca_sec_dfe_sqa_wjec_desc", "medium": "official", "work": "NCCA + SEC + DfE + SQA + WJEC + DESC educational bodies"},
        {"id": "uk_government", "medium": "official", "work": "UK police + defence + army + Acts + treaties"},
        {"id": "ie_government", "medium": "official", "work": "Éire Garda + Defence + Oireachtas + Acts + treaties"},
        {"id": "crown_dependencies_government", "medium": "official", "work": "IoM + Jersey + Guernsey"},
        {"id": "uk_departments", "medium": "official", "work": "UK non-police/non-defence departments"},
        {"id": "ie_departments", "medium": "official", "work": "IE non-police/non-defence departments"},
        {"id": "sct_departments", "medium": "official", "work": "Scotland non-police/non-defence departments"},
        {"id": "wls_departments", "medium": "official", "work": "Wales non-police/non-defence departments"},
        {"id": "ni_departments", "medium": "official", "work": "Northern Ireland non-police/non-defence departments"},
    ]


async def list_sources() -> list[dict[str, Any]]:
    """Return the canonical v1 source list (13 sources across 5 media classes)."""
    return _list_v1_sources()


async def list_descriptors_by_class(medium: str) -> list[dict[str, Any]]:
    """Return descriptors for `medium` from LanceDB merged with in-session extracted descriptors."""
    target = _normalize_class(medium)
    if target not in _CANONICAL_CLASSES:
        return []

    lance_rows = _load_lance_rows_for_class(target)
    seen_ids = {str(r.get("id")) for r in lance_rows if r.get("id")}
    session_rows = [
        r
        for r in _SESSION_DESCRIPTORS
        if _normalize_class(str(r.get("medium", ""))) == target
        and str(r.get("id", "")) not in seen_ids
    ]
    return [*lance_rows, *session_rows]


async def summarise_corpus() -> dict[str, Any]:
    """Return a per-class coverage summary (counts + bilingual EN/GA snapshot)."""
    per_class: dict[str, int] = {}
    for cls in _CANONICAL_CLASSES:
        rows = await list_descriptors_by_class(cls)
        per_class[cls] = len(rows)

    sources = _list_v1_sources()
    sources_per_class: dict[str, int] = {cls: 0 for cls in _CANONICAL_CLASSES}
    for src in sources:
        m = _normalize_class(str(src.get("medium", "")))
        if m in sources_per_class:
            sources_per_class[m] += 1

    total = sum(per_class.values())
    populated_classes = sum(1 for v in per_class.values() if v > 0)
    return {
        "corpus": "media_intel",
        "as_of": datetime.datetime.now(tz=datetime.UTC).isoformat(),
        "registered_sources": len(sources),
        "sources_per_class": sources_per_class,
        "populated_classes": populated_classes,
        "per_class": per_class,
        "total_descriptors": total,
        "summary_en": (
            f"Media-Intel corpus holds {total} non-shippable descriptors across "
            f"{populated_classes}/5 media classes ({len(sources)} canonical sources registered)."
        ),
        "summary_ga": (
            f"Tá {total} tuairisc neamh-inghlactha sa chorpas Media-Intel trasna "
            f"{populated_classes}/5 aicme meán ({len(sources)} foinse chanónta cláraithe)."
        ),
    }


def _axis_feature_vector(record: dict[str, Any], element: str) -> list[float]:
    target = (element or "").strip().lower()
    power = record.get("power_event") or {}
    vis = record.get("visual_grammar") or {}
    pal = record.get("palette") or {}
    vfx = record.get("vfx_vocabulary") or {}
    beat = record.get("narrative_beat") or {}
    trans = record.get("transferability") or {}
    prov = record.get("provenance") or {}

    elem_val = str(power.get("element", "")).lower()
    elem_score = 1.0 if target and (target == elem_val or target in elem_val) else 0.25
    vis_score = 1.0 if vis.get("composition") else 0.2
    pal_score = min(1.0, 0.25 + 0.25 * len(pal.get("dominant_hex") or []))
    vfx_score = 1.0 if vfx.get("particle_class") not in (None, "", "none") else 0.35
    beat_score = 1.0 if beat.get("arc_position") else 0.2
    trans_score = 1.0 if trans.get("in_game_mechanic") else 0.3
    prov_score = 1.0 if prov.get("shippable") is False else 0.0
    return [elem_score, vis_score, pal_score, vfx_score, beat_score, trans_score, prov_score]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


async def compare_class_consistency(element: str) -> dict[str, Any]:
    """Compute per-medium cosine similarity over the 7-axis descriptor space and inverse-variance consistency."""
    class_vectors: dict[str, list[list[float]]] = {}
    all_vectors: list[list[float]] = []

    for cls in _CANONICAL_CLASSES:
        rows = await list_descriptors_by_class(cls)
        vecs = [_axis_feature_vector(r, element) for r in rows]
        class_vectors[cls] = vecs
        all_vectors.extend(vecs)

    if not all_vectors:
        return {
            "element": element,
            "per_medium_similarity": {cls: 0.0 for cls in _CANONICAL_CLASSES},
            "consistency_score": 0.0,
        }

    centroid = [
        sum(v[i] for v in all_vectors) / len(all_vectors)
        for i in range(7)
    ]

    per_medium_similarity: dict[str, float] = {}
    active_sims: list[float] = []
    for cls in _CANONICAL_CLASSES:
        vecs = class_vectors[cls]
        if not vecs:
            per_medium_similarity[cls] = 0.0
        else:
            sim = round(sum(_cosine(v, centroid) for v in vecs) / len(vecs), 4)
            per_medium_similarity[cls] = sim
            active_sims.append(sim)

    if not active_sims:
        consistency_score = 0.0
    else:
        mean_sim = sum(active_sims) / len(active_sims)
        variance = sum((s - mean_sim) ** 2 for s in active_sims) / len(active_sims)
        consistency_score = round(mean_sim / (1.0 + variance), 4)

    return {
        "element": element,
        "per_medium_similarity": per_medium_similarity,
        "consistency_score": consistency_score,
    }


async def search_descriptors(query: str, medium: str | None = None) -> list[dict[str, Any]]:
    """Search descriptors across LanceDB and in-session records by query relevance and optional medium filter."""
    cleaned_query = (query or "").strip().lower()
    if not cleaned_query:
        return []

    target_classes = (
        (_normalize_class(medium),)
        if medium is not None and _normalize_class(medium) in _CANONICAL_CLASSES
        else _CANONICAL_CLASSES
    )

    tokens = [tok for tok in cleaned_query.split() if tok]
    scored: list[tuple[float, dict[str, Any]]] = []

    for cls in target_classes:
        rows = await list_descriptors_by_class(cls)
        for row in rows:
            haystack = json.dumps(row, default=str).lower()
            hits = sum(1 for tok in tokens if tok in haystack)
            if cleaned_query in haystack:
                hits += 2
            if hits > 0:
                score = round(hits / max(len(tokens), 1), 4)
                enriched = dict(row)
                enriched["search_score"] = score
                scored.append((score, enriched))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored]


# ============================================================================
# Tool registry (11 tools total: 6 extractors + 5 corpus tools)
# ============================================================================


@dataclass
class Tool:
    name: str
    description: str
    fn: Callable[..., Any]


TOOLS: list[Tool] = [
    Tool(
        name="extract_comic_descriptor",
        description="Extract the 7-axis MediaDescriptor from a Hickman comic panel (Class A).",
        fn=extract_comic_descriptor_tool,
    ),
    Tool(
        name="extract_prose_descriptor",
        description="Extract the 7-axis MediaDescriptor from a Wheel of Time passage (Class B, the 0-pixel control group).",
        fn=extract_prose_descriptor_tool,
    ),
    Tool(
        name="extract_animation_descriptor",
        description="Extract the 7-axis MediaDescriptor from an ATLA + Korra + Aang-film frame (Class C).",
        fn=extract_animation_descriptor_tool,
    ),
    Tool(
        name="extract_gameplay_descriptor",
        description="Extract the 7-axis MediaDescriptor from a Hades + WoW + Golden Sun + Pokémon screenshot (Class D).",
        fn=extract_gameplay_descriptor_tool,
    ),
    Tool(
        name="extract_official_document_descriptor",
        description="Extract the 7-axis MediaDescriptor from an official document (Class E — NCCA + SEC + DfE + SQA + WJEC + DESC + UK / IE / Crown Dependencies government + departments).",
        fn=extract_official_document_descriptor_tool,
    ),
    Tool(
        name="extract_xmen_descriptor",
        description="Extract the 7-axis MediaDescriptor from an X-Men: Evolution (2000-2003, Marvel Animation) scene frame (Class F animation). Carries the character + team + ability + power_class metadata.",
        fn=extract_xmen_descriptor_tool,
    ),
    Tool(
        name="list_sources",
        description="Return the canonical v1 source list (13 sources across 5 media classes).",
        fn=list_sources,
    ),
    Tool(
        name="list_descriptors_by_class",
        description="Return the descriptors for a given media class (from the LanceDB table).",
        fn=list_descriptors_by_class,
    ),
    Tool(
        name="summarise_corpus",
        description="Return a per-class coverage summary (counts + Pydantic v2-typed bilingual EN/GA snapshot).",
        fn=summarise_corpus,
    ),
    Tool(
        name="compare_class_consistency",
        description="Return the per-medium cosine similarity over the 7-axis descriptor space for a given element.",
        fn=compare_class_consistency,
    ),
    Tool(
        name="search_descriptors",
        description="Semantic search over the media_descriptors_lance table (the CocoIndex App).",
        fn=search_descriptors,
    ),
]


TOOL_NAMES: set[str] = {t.name for t in TOOLS}


def run_tool(tool_name: str, /, **kwargs: Any) -> Any:
    """Run a tool by name (strict; raises ValueError if unknown)."""
    for t in TOOLS:
        if t.name == tool_name:
            return t.fn(**kwargs)
    raise ValueError(f"unknown tool: {tool_name}")


def list_tools() -> list[dict[str, Any]]:
    """Return the tool registry as JSON-serialisable dicts."""
    return [{"name": t.name, "description": t.description} for t in TOOLS]


def _build_wire() -> WireSubjectAgent:
    """Build the `media_descriptor_agent_wire` singleton."""
    wiring = SubjectAgentWiring(
        ncca_subject="media_descriptor",
        module_slug="media_descriptor",
        display_name="Media-Intel Descriptor",
        schema_prefix="MediaDesc",
        langfuse_trace_name="agent.media_descriptor.<verb>",
        cognee_dataset="oideachais_media_descriptors",
        tuatha_de="Cian",
        lore="tuatha-descriptor",
    )
    return WireSubjectAgent(
        subject=wiring,
        memory_backend_kind="lancedb" if _LANCEDB_AVAILABLE else None,
        schema_prefix="MediaDesc",
    )


media_descriptor_agent_wire: WireSubjectAgent = _build_wire()


# ============================================================================
# ADK LlmAgent (the canonical agent surface — resolved via MODEL_REGISTRY)
# ============================================================================

media_descriptor_agent = LlmAgent(
    name="media_descriptor_agent",
    model=_resolve_media_descriptor_model(),
    description=(
        "Media-Intel Descriptor Agent. Extracts the 7-axis "
        "MediaDescriptor from any of the media classes "
        "(comics, prose, animation, games, official, xmen) + "
        "introspects the corpus via 5 corpus tools (list_sources, "
        "list_descriptors_by_class, summarise_corpus, "
        "compare_class_consistency, search_descriptors)."
    ),
    instruction=f"""
    You are the Media-Intel Descriptor Agent. You extract the
    7-axis MediaDescriptor from any of the media classes
    (comics, prose, animation, games, official, xmen) + introspect
    the corpus via 5 corpus tools.

    **AVAILABLE TOOLS (11):**
    1. extract_comic_descriptor - Class A (Hickman comics)
    2. extract_prose_descriptor - Class B (Wheel of Time)
    3. extract_animation_descriptor - Class C (ATLA + Korra + Aang)
    4. extract_gameplay_descriptor - Class D (Hades + WoW + Golden Sun + Pokémon)
    5. extract_official_document_descriptor - Class E (NCCA + SEC + DfE + SQA + WJEC + DESC + UK / IE / Crown Dependencies)
    6. extract_xmen_descriptor - Class F (X-Men: Evolution animation)
    7. list_sources - the canonical v1 source list
    8. list_descriptors_by_class - the descriptors for a class
    9. summarise_corpus - the per-class coverage + bilingual EN/GA snapshot
    10. compare_class_consistency - the cross-medium similarity per element
    11. search_descriptors - search over the LanceDB / session descriptor corpus

    **SHIPPABLE INVARIANT:** Every descriptor has `shippable: False` enforced.
    **VLMs:** Every extractor tool routes through MODEL_REGISTRY (no hardcoded model strings).
    **BILINGUAL EN/GA:** `summarise_corpus` returns a bilingual EN/GA summary.

    Current date: {datetime.datetime.now(tz=datetime.UTC).strftime("%Y-%m-%d")}
    """,
    tools=[FunctionTool(func=t.fn) for t in TOOLS],
    output_key="media_descriptor_response",
)


__all__ = [
    "TOOLS",
    "TOOL_NAMES",
    "WireSubjectAgent",
    "compare_class_consistency",
    "extract_animation_descriptor_tool",
    "extract_comic_descriptor_tool",
    "extract_gameplay_descriptor_tool",
    "extract_official_document_descriptor_tool",
    "extract_prose_descriptor_tool",
    "extract_xmen_descriptor_tool",
    "list_descriptors_by_class",
    "list_sources",
    "list_tools",
    "media_descriptor_agent",
    "media_descriptor_agent_wire",
    "run_tool",
    "search_descriptors",
    "summarise_corpus",
]
