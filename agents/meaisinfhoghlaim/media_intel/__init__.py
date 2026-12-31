"""Canonical Media-Intel 7-Axis Descriptor Tools (`agents.meaisinfhoghlaim.media_intel`).

Provides Pydantic v2-backed (`structured_client`) and deterministic description-only (`shippable=False`)
extractors for the 5 Media-Intel classes (Class A Comics, Class B Prose, Class C Animation,
Class D Gameplay, Class E Official Education/Government Documents) plus LanceDB/corpus
inspection helpers for `orchestration/defs/2_materials/media_intel/assets.py` and ADK agents.

Strictly respects vertical isolation (zero `sruth/*` or standalone `tuatha.*` imports)
and enforces `provenance.shippable = False` on all copyrighted reference descriptors.
"""
from __future__ import annotations

import hashlib
import logging
import os
from collections.abc import Callable
from typing import Any

from agents.adk.media.comic_scholarship_agent import media_descriptor_agent
from agents.adk.media.comic_scholarship_agent import wire as media_descriptor_agent_wire

logger = logging.getLogger(__name__)


def _live_structured_enabled() -> bool:
    return bool(
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or os.getenv("CIANFHOGHLAIM_ENABLE_LIVE_EXTRACTION") == "1"
    )


def make_media_descriptor_record(
    *,
    media_class: str,
    work: str,
    source_url: str = "",
    locator: str = "",
    summary: str = "",
    visual_grammar: str = "",
    narrative_structure: str = "",
    palette_hex: list[str] | None = None,
    pacing_cadence: str = "measured",
    pedagogical_lens: str = "LC Comparative Study & Art Visual Literacy",
    structured_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a canonical 7-axis description-only (`shippable = False`) MediaDescriptor record."""
    seed = f"{media_class}:{work}:{source_url}:{locator}"
    descriptor_id = f"md-{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:16]}"
    return {
        "descriptor_id": descriptor_id,
        "media_class": media_class,
        "work": work or "Untitled Work",
        "source_url": source_url,
        "locator": locator,
        "shippable": False,
        "provenance": {
            "source_url": source_url,
            "locator": locator,
            "work": work or "Untitled Work",
            "description_only": True,
            "shippable": False,
        },
        "axes": {
            "visual_grammar": visual_grammar or f"{media_class} structural composition for {work}",
            "palette_signature": palette_hex or ["#1B3B4B", "#D4AF37", "#2E6F7E"],
            "narrative_structure": narrative_structure or (summary[:240] if summary else f"{media_class} sequence"),
            "pacing_cadence": pacing_cadence,
            "worldbuilding_motif": f"Comparative analytical motif ({media_class})",
            "symbolic_register": f"Analytical study reference ({work or media_class})",
            "pedagogical_lens": pedagogical_lens,
        },
        "summary": summary or f"Description-only {media_class} analytical descriptor for {work or source_url}",
        "structured_extracted": structured_payload is not None,
        "structured_payload": structured_payload or {},
    }


def _try_structured_call(fn_name: str, kwargs: dict[str, Any]) -> dict[str, Any] | None:
    if not _live_structured_enabled():
        return None
    try:
        from schemas_src import extractors as structured_sync

        fn = getattr(structured_sync, fn_name, None)
        if not callable(fn):
            return None
        res = fn(**kwargs)
        if hasattr(res, "model_dump"):
            return dict(res.model_dump())
        if isinstance(res, dict):
            return res
    except Exception as exc:
        logger.debug("Media-intel Pydantic v2 %s fallback to deterministic descriptor: %s", fn_name, exc)
    return None


def extract_comic_descriptor_tool(
    image_url: str = "",
    caption_text: str = "",
    source_url: str = "",
    source_page: int = 1,
    work: str = "",
) -> dict[str, Any]:
    """Class A: Extract a 7-axis description-only comic MediaDescriptor."""
    structured_data = _try_structured_call(
        "ExtractComicDescriptor",
        {
            "caption_text": caption_text,
            "source_url": source_url or image_url,
            "source_page": source_page,
            "work": work,
        },
    )
    return make_media_descriptor_record(
        media_class="comic",
        work=work or caption_text or "Comic Study Capture",
        source_url=source_url or image_url,
        locator=f"page:{source_page}",
        summary=caption_text,
        visual_grammar="Panel grid geometry, gutter cadence, and typographic hierarchy",
        pedagogical_lens="LC Art Visual Studies & LC English Comparative Cultural Context",
        structured_payload=structured_data,
    )


def extract_prose_descriptor_tool(
    text: str = "",
    source_url: str = "",
    source_paragraph: int = 1,
    work: str = "The Wheel of Time",
) -> dict[str, Any]:
    """Class B: Extract a 7-axis description-only prose MediaDescriptor."""
    structured_data = _try_structured_call(
        "ExtractProseDescriptor",
        {
            "text": text,
            "source_url": source_url,
            "source_paragraph": source_paragraph,
            "work": work,
        },
    )
    return make_media_descriptor_record(
        media_class="prose",
        work=work,
        source_url=source_url,
        locator=f"paragraph:{source_paragraph}",
        summary=text[:300],
        visual_grammar="Point-of-view focalisation and sensory register",
        pedagogical_lens="LC English Comparative Study (Theme/Issue & Literary Genre)",
        structured_payload=structured_data,
    )


def extract_animation_descriptor_tool(
    image_url: str = "",
    audio: str | None = None,
    subtitle: str = "",
    source_url: str = "",
    source_frame: int = 1,
    work: str = "",
) -> dict[str, Any]:
    """Class C: Extract a 7-axis description-only animation MediaDescriptor."""
    _ = audio
    structured_data = _try_structured_call(
        "ExtractAnimationDescriptor",
        {
            "subtitle": subtitle,
            "source_url": source_url or image_url,
            "source_frame": source_frame,
            "work": work,
        },
    )
    return make_media_descriptor_record(
        media_class="animation",
        work=work or subtitle or "Animation Study Frame",
        source_url=source_url or image_url,
        locator=f"frame:{source_frame}",
        summary=subtitle,
        visual_grammar="Keyframe staging, elemental motion arc, and colour script",
        pacing_cadence="kinetic",
        pedagogical_lens="LC Art Film/Animation Appreciation & Comparative Vision/Viewpoint",
        structured_payload=structured_data,
    )


def extract_gameplay_descriptor_tool(
    image_url: str = "",
    session_log: str = "",
    source_url: str = "",
    source_timestamp: str = "",
    work: str = "",
) -> dict[str, Any]:
    """Class D: Extract a 7-axis description-only gameplay MediaDescriptor."""
    structured_data = _try_structured_call(
        "ExtractGameplayDescriptor",
        {
            "session_log": session_log,
            "source_url": source_url or image_url,
            "source_timestamp": source_timestamp,
            "work": work,
        },
    )
    return make_media_descriptor_record(
        media_class="gameplay",
        work=work or "Interactive Systems Study",
        source_url=source_url or image_url,
        locator=f"ts:{source_timestamp or '00:00'}",
        summary=session_log[:300],
        visual_grammar="Isometric readability, feedback telegraphing, and HUD affordance",
        pacing_cadence="responsive",
        pedagogical_lens="LC Computer Science Applied Systems & Formative Feedback Design",
        structured_payload=structured_data,
    )


def extract_official_document_descriptor_tool(
    pdf_page_url: str = "",
    metadata: str = "",
    source_url: str = "",
    source_timestamp: str = "",
    work: str = "",
) -> dict[str, Any]:
    """Class E: Extract a 7-axis MediaDescriptor for official syllabus & statutory documents."""
    structured_data = _try_structured_call(
        "ExtractOfficialDocumentDescriptor",
        {
            "pdf_page_url": pdf_page_url,
            "metadata": metadata,
            "source_url": source_url or pdf_page_url,
            "source_timestamp": source_timestamp,
            "work": work,
        },
    )
    return make_media_descriptor_record(
        media_class="official_document",
        work=work or "Official Statutory Specification",
        source_url=source_url or pdf_page_url,
        locator=source_timestamp or "page:1",
        summary=metadata,
        visual_grammar="Statutory specification hierarchy, rubric tables, and strand callouts",
        pedagogical_lens="British Isles Statutory Curriculum & Assessment Alignment",
        structured_payload=structured_data,
    )


def list_descriptors_by_class(media_class: str, limit: int = 25) -> list[dict[str, Any]]:
    """Query materialized descriptors for `media_class` from LanceDB if present."""
    try:
        from cianfhoghlaim.dlt_common import open_lance_store

        db = open_lance_store()
        listing = db.list_tables()
        existing = set(getattr(listing, "tables", listing))
        for tbl_name in ("media_descriptors_lance", "media.media_power_descriptors"):
            if tbl_name in existing:
                rows = db.open_table(tbl_name).to_arrow().to_pylist()
                matched = [
                    r
                    for r in rows
                    if str(r.get("media_class") or "").lower() == media_class.lower()
                ]
                return matched[:limit]
    except Exception as exc:
        logger.debug("list_descriptors_by_class LanceDB probe skipped: %s", exc)
    return []


def list_sources() -> list[str]:
    """Return canonical Media-Intel descriptor classes."""
    return ["comic", "prose", "animation", "gameplay", "official_document"]


def search_descriptors(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Hybrid search across materialized Media-Intel LanceDB tables."""
    try:
        from cianfhoghlaim.dlt_common import open_lance_store
        from cocoindex_flows._shared.cocoindex_query_api import hybrid_search_lance_table

        db = open_lance_store()
        listing = db.list_tables()
        existing = set(getattr(listing, "tables", listing))
        for tbl_name in (
            "media_descriptors_lance",
            "media.media_power_descriptors",
            "media.comic_scholarship_captures",
            "media.wheel_of_time_chapters",
        ):
            if tbl_name in existing:
                hits = hybrid_search_lance_table(tbl_name, query, top_k=limit)
                if hits:
                    return hits[:limit]
    except Exception as exc:
        logger.debug("search_descriptors LanceDB probe skipped: %s", exc)
    return []


def compare_class_consistency(class_a: str = "comic", class_b: str = "animation") -> dict[str, Any]:
    """Compare structural descriptor coverage between two media classes."""
    rows_a = list_descriptors_by_class(class_a)
    rows_b = list_descriptors_by_class(class_b)
    return {
        "class_a": class_a,
        "class_b": class_b,
        "count_a": len(rows_a),
        "count_b": len(rows_b),
        "shippable_enforced": True,
    }


def summarise_corpus() -> dict[str, Any]:
    """Summarise Media-Intel descriptor counts across classes."""
    counts = {cls: len(list_descriptors_by_class(cls, limit=500)) for cls in list_sources()}
    return {
        "classes": list_sources(),
        "counts_by_class": counts,
        "total_descriptors": sum(counts.values()),
        "description_only": True,
    }


TOOLS: dict[str, Callable[..., Any]] = {
    "extract_comic_descriptor_tool": extract_comic_descriptor_tool,
    "extract_prose_descriptor_tool": extract_prose_descriptor_tool,
    "extract_animation_descriptor_tool": extract_animation_descriptor_tool,
    "extract_gameplay_descriptor_tool": extract_gameplay_descriptor_tool,
    "extract_official_document_descriptor_tool": extract_official_document_descriptor_tool,
    "list_descriptors_by_class": list_descriptors_by_class,
    "list_sources": list_sources,
    "search_descriptors": search_descriptors,
    "compare_class_consistency": compare_class_consistency,
    "summarise_corpus": summarise_corpus,
}

TOOL_NAMES: list[str] = list(TOOLS.keys())


def list_tools() -> list[str]:
    """Return all registered Media-Intel tool names."""
    return list(TOOL_NAMES)


def run_tool(tool_name: str, **kwargs: Any) -> Any:
    """Dispatch a named Media-Intel tool by name."""
    if tool_name not in TOOLS:
        raise KeyError(f"Unknown media_intel tool {tool_name!r}; expected one of {TOOL_NAMES}")
    return TOOLS[tool_name](**kwargs)


__all__ = [
    "TOOLS",
    "TOOL_NAMES",
    "compare_class_consistency",
    "extract_animation_descriptor_tool",
    "extract_comic_descriptor_tool",
    "extract_gameplay_descriptor_tool",
    "extract_official_document_descriptor_tool",
    "extract_prose_descriptor_tool",
    "list_descriptors_by_class",
    "list_sources",
    "list_tools",
    "make_media_descriptor_record",
    "media_descriptor_agent",
    "media_descriptor_agent_wire",
    "run_tool",
    "search_descriptors",
    "summarise_corpus",
]
