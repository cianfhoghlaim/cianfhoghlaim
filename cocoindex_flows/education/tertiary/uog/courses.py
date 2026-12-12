"""University of Galway (UoG) Courses — CocoIndex v1 App.

Parameterized via ``cocoindex_flows._factory.unified_factory.build_corpus_app``.
"""

from __future__ import annotations

import os

from cocoindex_flows._factory.unified_factory import FlowSpec, build_corpus_app
from cocoindex_flows._shared._lifespan import COCOINDEX_AVAILABLE, shared_lifespan

SPEC = FlowSpec(
    app_name="uog_courses_embedding",
    table_name="cianfhoghlaim.ireland.uog.courses_chunks",
    source_dir=os.environ.get("UOG_COURSES_SOURCE_DIR", "downloads/ireland/uog/courses"),
    jurisdiction="ireland",
    subject="uog_courses",
    language="en",
    doc_kind="course_catalogue",
)

app = build_corpus_app(SPEC)

__all__ = ["COCOINDEX_AVAILABLE", "SPEC", "app", "shared_lifespan"]
