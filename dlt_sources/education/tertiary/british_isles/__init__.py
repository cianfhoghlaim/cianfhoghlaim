"""dlt_sources.education.tertiary.british_isles — British Isles tertiary.

Delegating re-export of the canonical factory at
`dlt_sources.british_isles.university.british_isles_tertiary_factory`.
"""
from __future__ import annotations

from typing import Literal

from dlt_sources.british_isles.university.british_isles_tertiary_factory import (
    NATION_TO_LEVEL_SYSTEM,
    BINation,
    BITertiaryDeepExtractionConfig,
    bitertiary_qub_source,
    bitertiary_ulster_source,
    bitertiary_universities_factory,
    create_bitertiary_pipeline,
    run_bitertiary_pipeline,
)


def british_isles_tertiary_source(
    destination: Literal["local", "motherduck", "bonneagar"] = "local",
):
    """Delegate to the canonical British Isles tertiary factory (QUB default)."""
    return bitertiary_qub_source(destination=destination)()


__all__ = [
    "BINation",
    "BITertiaryDeepExtractionConfig",
    "NATION_TO_LEVEL_SYSTEM",
    "bitertiary_qub_source",
    "bitertiary_ulster_source",
    "bitertiary_universities_factory",
    "british_isles_tertiary_source",
    "create_bitertiary_pipeline",
    "run_bitertiary_pipeline",
]
