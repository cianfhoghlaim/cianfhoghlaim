"""tests.structured_output.test_learning_graph_extract — Pydantic v2 learning-graph schema smoke tests."""

from __future__ import annotations

import sys
from pathlib import Path

MONOREPO_ROOT = Path(__file__).resolve().parents[4]
if str(MONOREPO_ROOT) not in sys.path:
    sys.path.append(str(MONOREPO_ROOT))


def test_defines_8_canonical_learning_graph_classes() -> None:
    from schemas_src import types

    for cls_name in (
        "LearningGraph",
        "LearningGraphRow",
        "LearningGraphColumn",
        "LearningGraphCell",
        "PrerequisiteEdge",
        "PedagogyPrinciple",
        "CurriculumJourney",
        "SkillRibbon",
    ):
        assert hasattr(types, cls_name), f"Missing class {cls_name} in schemas_src.types"


def test_defines_6_per_subject_classes_and_extractors() -> None:
    from schemas_src import extractors, types

    for cls_name in (
        "CSLearningGraph",
        "MathsLearningGraph",
        "EnglishLearningGraph",
        "GaeilgeLearningGraph",
        "ChemistryLearningGraph",
        "GeographyLearningGraph",
    ):
        assert hasattr(types, cls_name), f"Missing per-subject class {cls_name}"

    for fn_name in (
        "ExtractComputerScienceLearningGraph",
        "ExtractMathematicsLearningGraph",
        "ExtractEnglishLearningGraph",
        "ExtractGaeilgeLearningGraph",
        "ExtractChemistryLearningGraph",
        "ExtractGeographyLearningGraph",
    ):
        assert hasattr(extractors, fn_name), f"Missing per-subject extractor {fn_name}"


def test_defines_pedagogy_overlay_classes_and_extractors() -> None:
    from schemas_src import extractors, types

    assert hasattr(types, "AnnotatedLearningGraph")
    assert hasattr(types, "PedagogySource")
    assert hasattr(extractors, "ExtractPedagogyPrinciples")
    assert hasattr(extractors, "ApplyPedagogyPrinciples")
