"""Runtime `DynamicSchemaBuilder` helper for the NCCA strand/outcome catalog.

Pure Pydantic v2 dynamic strand schema builder (`pydantic.create_model`).
`pydantic.create_model()`, eliminating all compiled Rust client version skew.
"""
from __future__ import annotations

import pathlib
from typing import Any

import yaml

from cianfhoghlaim.structured_output import DynamicSchemaBuilder

_THIS_DIR = pathlib.Path(__file__).resolve().parent
_DEFAULT_CATALOG_PATH = _THIS_DIR / "strand_catalog.yaml"


def load_catalog(catalog_path: pathlib.Path | str | None = None) -> dict[str, Any]:
    path = pathlib.Path(catalog_path) if catalog_path else _DEFAULT_CATALOG_PATH
    if not path.exists():
        return {
            "strands": [],
            "outcomes": [],
            "specifications": [],
            "assessment_components": [],
        }
    with path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    for section in ("strands", "outcomes", "specifications", "assessment_components"):
        data.setdefault(section, [])
    return data


def build_ncca_strand_schema_builder(
    catalog: dict[str, Any] | None = None,
    catalog_path: pathlib.Path | str | None = None,
) -> DynamicSchemaBuilder:
    """Build a `DynamicSchemaBuilder` populated with the NCCA strand/outcome catalog."""
    builder = DynamicSchemaBuilder()
    cat = catalog if catalog is not None else load_catalog(catalog_path)

    section_map = (
        ("strands", "CurriculumStrand"),
        ("outcomes", "LearningOutcome"),
        ("specifications", "CurriculumSpecStrand"),
        ("assessment_components", "AssessmentComponentStrand"),
    )
    for section, class_name in section_map:
        cls_builder = builder.class_builder(class_name)
        for item in cat.get(section, []):
            for prop_name, prop_type in (item.get("properties") or {}).items():
                cls_builder.add_property(prop_name, prop_type)
    return builder


# Backwards-compatible alias for any callers migrating from `build_ncca_strand_type_builder`
build_ncca_strand_type_builder = build_ncca_strand_schema_builder

__all__ = [
    "build_ncca_strand_schema_builder",
    "build_ncca_strand_type_builder",
    "load_catalog",
]
