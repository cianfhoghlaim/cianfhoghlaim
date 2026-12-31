"""Tests for the Phase 2 educational prompt rewrites (`tuatha.schemas` + NCCA/hackathon/educational agents)."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MONOREPO_ROOT = REPO_ROOT.parents[1]
if str(MONOREPO_ROOT) not in sys.path:
    sys.path.insert(0, str(MONOREPO_ROOT))

SCHEMAS_PY = REPO_ROOT / "tuatha" / "schemas" / "__init__.py"
SUBJECTS_DIR = REPO_ROOT / "tuatha" / "subjects"
HACKATHON_DIR = REPO_ROOT / "tuatha" / "agents" / "hackathon"
EDUCATIONAL_DIR = REPO_ROOT / "tuatha" / "agents" / "educational"

NCCA_SUBJECTS = [
    "mathematics",
    "applied_mathematics",
    "chemistry",
    "computer_science",
    "english",
    "gaeilge",
    "geography",
    "history",
]

QPACK_PREFIXES = {
    "mathematics": "Maths",
    "applied_mathematics": "AppM",
    "chemistry": "Chemistry",
    "computer_science": "ComputerScience",
    "english": "English",
    "gaeilge": "Gaeilge",
    "geography": "Geography",
    "history": "History",
    "accounting": "Accounting",
    "biology": "Biology",
    "business": "Business",
    "french": "French",
    "irish": "Irish",
    "physics": "Physics",
}

HACKATHON_AGENTS = [
    "marking_grader",
    "adaptive_tutor",
    "equivalency_generator",
    "curriculum_change_sensor",
]

EDUCATIONAL_AGENTS = [
    "academic_history_agent",
    "celtic_grammar_agent",
    "celtic_morphology_agent",
]


class TestQpackStructuredCanonical:
    """Canonical prompt template tests for transpiled `@structured_extractor` qpack specs."""

    def test_schemas_module_exists(self) -> None:
        assert SCHEMAS_PY.is_file()

    def test_all_qpack_use_subject_agent_client(self) -> None:
        content = SCHEMAS_PY.read_text(encoding="utf-8")
        assert "client='subject_agent'" in content or 'client="subject_agent"' in content
        for slug, prefix in QPACK_PREFIXES.items():
            assert f"def Generate{prefix}Syllabus(" in content, f"{slug}: missing Generate{prefix}Syllabus"

    def test_all_qpack_have_english_only_and_bilingual_guards(self) -> None:
        content = SCHEMAS_PY.read_text(encoding="utf-8")
        assert "English only" in content
        assert "Irish" in content or "gaeilge" in content

    def test_all_qpack_have_ncca_lo_numbering_and_difficulty(self) -> None:
        content = SCHEMAS_PY.read_text(encoding="utf-8")
        assert "NCCA LO NUMBERING" in content
        assert "LO-<strand>.<index>" in content
        assert "Difficulty:" in content
        assert "1 = recall" in content
        assert "flagged_for_review" in content


class TestNccASubjectAgents:
    def _read(self, slug: str) -> str:
        return (SUBJECTS_DIR / f"{slug}.py").read_text(encoding="utf-8")

    def test_all_subject_agents_use_subject_agent_role(self) -> None:
        for slug in NCCA_SUBJECTS:
            content = self._read(slug)
            assert 'resolve_model("text_llm", "subject_agent")' in content

    def test_no_subject_agent_uses_old_silent_coercion(self) -> None:
        for slug in NCCA_SUBJECTS:
            content = self._read(slug)
            assert 'resolve_model("ocr_vision", "media_descriptor")' not in content

    def test_all_subject_agents_have_evidence_ladder(self) -> None:
        for slug in NCCA_SUBJECTS:
            content = self._read(slug)
            assert "EVIDENCE LADDER" in content

    def test_all_subject_agents_have_english_only(self) -> None:
        for slug in NCCA_SUBJECTS:
            content = self._read(slug)
            if slug == "gaeilge":
                assert "Béarla amháin" in content or "English by default" in content
            else:
                assert "LANGUAGE: English only" in content

    def test_all_subject_agents_use_bind_subject_tools(self) -> None:
        for slug in NCCA_SUBJECTS:
            content = self._read(slug)
            assert "bind_subject_tools(" in content


class TestHackathonAgents:
    def _read(self, slug: str) -> str:
        return (HACKATHON_DIR / f"{slug}.py").read_text(encoding="utf-8")

    def test_all_hackathon_agents_use_hackathon_agent_role(self) -> None:
        for slug in HACKATHON_AGENTS:
            content = self._read(slug)
            assert 'resolve_model("text_llm", "hackathon_agent")' in content

    def test_all_hackathon_agents_have_english_only(self) -> None:
        for slug in HACKATHON_AGENTS:
            content = self._read(slug)
            assert "LANGUAGE: English only" in content

    def test_jurisdiction_list_is_canonical(self) -> None:
        canonical_names = ["NCCA", "AQA", "SQA", "WJEC", "CCEA", "IoM"]
        for slug in HACKATHON_AGENTS:
            content = self._read(slug)
            for name in canonical_names:
                assert name in content
            assert "DESC" not in content


class TestEducationalAgents:
    def test_all_educational_agents_use_educational_agent_role(self) -> None:
        for slug in EDUCATIONAL_AGENTS:
            content = (EDUCATIONAL_DIR / f"{slug}.py").read_text(encoding="utf-8")
            assert 'resolve_model("text_llm", "educational_agent")' in content


class TestStubToolsDeleted:
    def test_only_corpus_tools_remain(self) -> None:
        tools_dir = REPO_ROOT / "tuatha" / "tools"
        remaining = sorted(
            p.name for p in tools_dir.glob("*.py") if not p.name.startswith("__")
        )
        expected = {"corpus_tools.py", "curriculum_search.py", "gaeilge_gramadach_review.py"}
        assert set(remaining) == expected


class TestCapturePackage:
    def test_macos_deprecated_md_exists(self) -> None:
        assert (REPO_ROOT / "tuatha" / "capture" / "macos" / "DEPRECATED.md").exists()

    def test_hermes_client_exists(self) -> None:
        assert (REPO_ROOT / "tuatha" / "capture" / "hermes_client.py").exists()

    def test_capture_package_init_exists(self) -> None:
        assert (REPO_ROOT / "tuatha" / "capture" / "__init__.py").exists()


class TestObservationPackage:
    def test_observation_init_exists(self) -> None:
        assert (REPO_ROOT / "tuatha" / "dagster" / "observation" / "__init__.py").exists()

    def test_observation_eval_metrics_exists(self) -> None:
        assert (REPO_ROOT / "tuatha" / "dagster" / "observation" / "eval_metrics.py").exists()

    def test_observation_eval_runner_exists(self) -> None:
        assert (REPO_ROOT / "tuatha" / "dagster" / "observation" / "eval_runner.py").exists()

    def test_observation_otel_bridge_exists(self) -> None:
        assert (
            REPO_ROOT / "tuatha" / "dagster" / "observation" / "otel_langfuse_bridge.py"
        ).exists()

    def test_observation_asset_checks_exists(self) -> None:
        assert (REPO_ROOT / "tuatha" / "dagster" / "observation" / "asset_checks.py").exists()

    def test_all_7_trajectory_evaluators_defined(self) -> None:
        content = (REPO_ROOT / "tuatha" / "dagster" / "observation" / "eval_metrics.py").read_text(encoding="utf-8")
        for name in [
            "AnamColorAnchorTrajectoryEvaluator",
            "MarkingAccuracyTrajectoryEvaluator",
            "FeedbackQualityTrajectoryEvaluator",
            "FormativeItemUniquenessTrajectoryEvaluator",
            "AdaptiveTutorRelevanceTrajectoryEvaluator",
            "EquivalencyConsistencyTrajectoryEvaluator",
            "SyllabusCoverageTrajectoryEvaluator",
        ]:
            assert f"class {name}" in content, f"Missing {name}"

    def test_3_eval_set_yamls_exist(self) -> None:
        for name in ["anam", "marking", "tutor"]:
            assert (REPO_ROOT / "tuatha" / "dagster" / "observation" / "eval_sets" / f"{name}.yaml").exists()


class TestQpackStructuredFunctions:
    def test_all_qpack_have_5_functions(self) -> None:
        content = SCHEMAS_PY.read_text(encoding="utf-8")
        for slug, prefix in QPACK_PREFIXES.items():
            for fn in (
                f"Generate{prefix}Syllabus",
                f"Generate{prefix}PastPaper",
                f"Generate{prefix}MarkingScheme",
                f"Generate{prefix}FormativeItem",
                f"Score{prefix}FormativeResponse",
            ):
                assert f"def {fn}(" in content, f"{slug}: missing {fn}"
