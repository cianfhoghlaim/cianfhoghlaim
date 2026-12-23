"""University of Galway (UoG) Modules — CocoIndex 1.4 App."""

from __future__ import annotations

import os

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.unified_factory import FlowSpec, build_corpus_app

SPEC = FlowSpec(
    app_name="uog_modules_embedding",
    table_name="cianfhoghlaim.ireland.uog.modules_chunks",
    source_dir=os.environ.get("UOG_MODULES_SOURCE_DIR", "downloads/ireland/uog/modules"),
    ducklake_tables=(
        "cianfhoghlaim.education.ie.university_modules",
        "ie_university_of_galway_deep.university_modules",
    ),
    text_columns=("module_description", "description", "learning_outcomes", "module_title"),
    jurisdiction="ireland",
    subject="uog_modules",
    language="en",
    doc_kind="module_catalogue",
)

app = build_corpus_app(SPEC)

__all__ = ["COCOINDEX_AVAILABLE", "EMBEDDER", "LANCE_DB", "SPEC", "app", "shared_lifespan"]
