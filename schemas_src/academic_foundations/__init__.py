"""Typed Pydantic v2 academic foundations & SE schematics catalog."""
from .uog_handwritten_and_assignment_catalog import (
    ACADEMIC_ABSTRACTION_BRIDGES,
    CANONICAL_SE_SCHEMATICS,
    AcademicSchematicSpec,
    ArtefactRole,
    ModuleToCodebaseBridge,
    build_fts_lesson_rows,
    map_repo_path_to_modules,
    search_academic_catalog,
)

__all__ = [
    "ACADEMIC_ABSTRACTION_BRIDGES",
    "CANONICAL_SE_SCHEMATICS",
    "AcademicSchematicSpec",
    "ArtefactRole",
    "ModuleToCodebaseBridge",
    "build_fts_lesson_rows",
    "map_repo_path_to_modules",
    "search_academic_catalog",
]
