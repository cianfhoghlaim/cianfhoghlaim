"""Smoke tests for the Pydantic v2 + `StructuredClientRegistry` structured-output extraction layer."""

from __future__ import annotations

import inspect
import sys
from pathlib import Path

MONOREPO_ROOT = Path(__file__).resolve().parents[3]
if str(MONOREPO_ROOT) not in sys.path:
    sys.path.append(str(MONOREPO_ROOT))


def test_structured_extract_palette_signature() -> None:
    from schemas_src import extractors, types

    ext = getattr(extractors, "ExtractSourcePalette", None)
    assert ext is not None
    sig = inspect.signature(ext)
    assert "source_url" in sig.parameters
    assert "pdf_path" in sig.parameters

    palette_cls = getattr(types, "SourcePalette", None)
    assert palette_cls is not None
    for field_name in (
        "source_key",
        "source_name",
        "jurisdiction",
        "primary",
        "secondary",
        "accent",
        "background",
        "text",
        "heading_font",
        "body_font",
    ):
        assert field_name in palette_cls.model_fields


def test_structured_extract_equivalencies_signature() -> None:
    from schemas_src import extractors, types

    ext = getattr(extractors, "ExtractEquivalencies", None)
    assert ext is not None
    sig = inspect.signature(ext)
    for expected_arg in ("topic", "source_jurisdiction", "target_jurisdictions"):
        assert expected_arg in sig.parameters

    mapping_cls = getattr(types, "TopicMapping", None)
    assert mapping_cls is not None
    for field_name in ("source_topic", "source_jurisdiction", "equivalents", "confidence"):
        assert field_name in mapping_cls.model_fields


def test_structured_detect_curriculum_changes_signature() -> None:
    from schemas_src import extractors, types

    ext = getattr(extractors, "DetectCurriculumChanges", None)
    assert ext is not None
    sig = inspect.signature(ext)
    for expected_arg in ("before_text", "after_text", "source_url"):
        assert expected_arg in sig.parameters

    event_cls = getattr(types, "ChangeEvent", None)
    assert event_cls is not None
    for field_name in ("source_url", "change_type", "affected_topics", "summary"):
        assert field_name in event_cls.model_fields


def test_structured_client_registry_has_3_tier_chain() -> None:
    from cianfhoghlaim.structured_output import StructuredClientRegistry

    reg = StructuredClientRegistry()
    chain = reg.resolve_chain("Primary")
    assert len(chain) == 3
    assert [c.backend for c in chain] == ["google_ai_ultra", "vertex_ai", "openai_compatible"]
