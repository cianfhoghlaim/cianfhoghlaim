"""University of Galway (UoG) Courses — CocoIndex 1.4 App."""

from __future__ import annotations

import os

from ..._factory.unified_factory import FlowSpec, build_corpus_app
from ..._shared._lifespan import COCOINDEX_AVAILABLE, EMBEDDER, LANCE_DB, shared_lifespan

SPEC = FlowSpec(
    app_name="uog_courses_embedding",
    table_name="cianfhoghlaim.ireland.uog.courses_chunks",
    source_dir=os.environ.get("UOG_COURSES_SOURCE_DIR", "downloads/ireland/uog/courses"),
    ducklake_tables=(
        "cianfhoghlaim.education.ie.university_courses",
        "ie_university_of_galway_deep.university_courses",
    ),
    text_columns=("description", "learning_outcomes", "course_title"),
    jurisdiction="ireland",
    subject="uog_courses",
    language="en",
    doc_kind="course_catalogue",
)

app = build_corpus_app(SPEC)

__all__ = ["COCOINDEX_AVAILABLE", "EMBEDDER", "LANCE_DB", "SPEC", "app", "shared_lifespan"]
