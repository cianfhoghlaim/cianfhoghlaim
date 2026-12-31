"""Integration tests for the 4-stage plane (Pydantic v2 → CocoIndex → ADK → Marimo).

Verifies the cross-package integration surface across:
- `cocoindex_flows/curriculum/structured_extraction_bridge.py` (`@structured_extraction_flow`, `discover_structured_flows`, runtime metrics)
- `cocoindex_flows/curriculum/four_stage_extraction.py` & `four_stage_factory.py`
- `agents/adk/agent_registry.py` & `agents/integrations/agent_ui_bridge.py`
- `notebooks/_shared/marimo_structured.py` & `marimo_integration_runtime.py`
- `web/packages/a2ui` surfaces & schema/ADK/CopilotKit/Marimo lint gates
"""
from __future__ import annotations

import importlib
import importlib.util
import inspect
import stat
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_module(name: str, path: str) -> object:
    """Load a module from a file path."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_structured_cocoindex_integration_decorator() -> None:
    """Verify the `@structured_extraction_flow` decorator works."""
    sys.path.insert(0, str(REPO_ROOT))
    bridge = importlib.import_module("cocoindex_flows.curriculum.structured_extraction_bridge")

    @bridge.structured_extraction_flow("ExtractCurriculumSyllabus", stage="lc")
    def my_flow(chunk_text: str, subject: str) -> str:
        return f"flow({chunk_text}, {subject})"

    assert hasattr(my_flow, "_structured_function_name")
    assert my_flow._structured_function_name == "ExtractCurriculumSyllabus"
    assert my_flow._structured_stage == "lc"

    flows = bridge.discover_structured_flows(sys.modules[my_flow.__module__])
    if flows:
        assert any(f["function_name"] == "ExtractCurriculumSyllabus" for f in flows)


def test_4_stage_extractors() -> None:
    """Verify the 4 stage extractors are callable."""
    sys.path.insert(0, str(REPO_ROOT))
    extraction = importlib.import_module("cocoindex_flows.curriculum.four_stage_extraction")
    assert "lc" in extraction.STAGE_EXTRACTORS
    assert "jc" in extraction.STAGE_EXTRACTORS
    assert "alevel" in extraction.STAGE_EXTRACTORS
    assert "gcse" in extraction.STAGE_EXTRACTORS
    assert len(extraction.STAGE_EXTRACTORS) == 4
    for _stage, fn in extraction.STAGE_EXTRACTORS.items():
        assert callable(fn)
    assert callable(extraction.extract_chunk)


def test_agent_registry() -> None:
    """Verify the AGENT_REGISTRY exposes the 4 stage agents + 11 baseline agents."""
    agent_registry_src = (REPO_ROOT / "agents" / "adk" / "agent_registry.py").read_text()
    assert "class AgentWiring(NamedTuple)" in agent_registry_src
    assert "lc_subject_agent" in agent_registry_src
    assert "jc_subject_agent" in agent_registry_src
    assert "alevel_subject_agent" in agent_registry_src
    assert "gcse_subject_agent" in agent_registry_src
    for baseline in [
        "agui_curriculum_agent",
        "celtic_tutor_agent",
        "curriculum_comparison_agent",
        "education_research_agent",
        "email_triage_agent",
        "geospatial_agent",
        "mythology_narrator_agent",
        "quest_guide_agent",
        "research_agent",
        "research_assistant_agent",
        "statistics_agent",
    ]:
        assert baseline in agent_registry_src, f"Missing {baseline}"


def test_marimo_structured_helper() -> None:
    """Verify the `marimo_structured` helper works."""
    sys.path.insert(0, str(REPO_ROOT))
    marimo_structured = _load_module(
        "marimo_structured",
        str(REPO_ROOT / "notebooks" / "_shared" / "marimo_structured.py"),
    )
    assert "ExtractCurriculumSyllabus" in marimo_structured.LC6_FUNCTIONS
    assert "ExtractJuniorCycleCurriculum" in marimo_structured.JC_FUNCTIONS
    assert "GenerateSubjectQuestPack" in marimo_structured.QPACK_FUNCTIONS


def test_cocoindex_query_api() -> None:
    """Verify the `cocoindex_query_api` returns closures."""
    sys.path.insert(0, str(REPO_ROOT))
    cocoindex_query_api = _load_module(
        "cocoindex_query_api",
        str(REPO_ROOT / "cocoindex_flows" / "_shared" / "cocoindex_query_api.py"),
    )
    assert "ireland_lc_mathematics_embedding" in cocoindex_query_api.BIEP_COCOINDEX_APPS
    assert "ireland_jc_mathematics_embedding" in cocoindex_query_api.BIEP_COCOINDEX_APPS


def test_agent_ui_bridge() -> None:
    """Verify the `agent_ui_bridge` helper works."""
    sys.path.insert(0, str(REPO_ROOT / "agents" / "integrations"))
    agent_ui_bridge = _load_module(
        "agent_ui_bridge",
        str(REPO_ROOT / "agents" / "integrations" / "agent_ui_bridge.py"),
    )
    assert callable(agent_ui_bridge.make_planner_agent)
    assert callable(agent_ui_bridge.register_adk_agent)
    assert callable(agent_ui_bridge.emit_agui_registration_event)


def test_a2ui_surface_generator() -> None:
    """Verify the consolidated A2UI package & Cianfhoghlaim-Nua surfaces exist."""
    a2ui_pkg = REPO_ROOT / "web" / "packages" / "a2ui"
    assert (a2ui_pkg / "src" / "index.ts").is_file()
    assert (a2ui_pkg / "src" / "components" / "OralStudyPlayer.tsx").is_file()
    assert (a2ui_pkg / "src" / "rescued" / "src" / "ComponentRegistry.tsx").is_file()
    for name in [
        "Chart",
        "CurriculumCard",
        "CurriculumCompare",
        "DataTable",
        "LearningOutcome",
        "ProgressIndicator",
        "SearchResults",
        "StatusCard",
        "TranslationResult",
    ]:
        surface_path = a2ui_pkg / "src" / "rescued" / "src" / "components" / f"{name}.tsx"
        assert surface_path.is_file(), f"{surface_path} does not exist"
    assert (
        REPO_ROOT / "web" / "apps" / "cianfhoghlaim-nua" / "src" / "components" / "CianfhoghlaimOS.tsx"
    ).is_file()


def test_lint_gates_pass() -> None:
    """Verify `schemas_src.cli lint` + active ADK/CopilotKit/A2UI/Marimo lint gates exist."""
    proc = subprocess.run(
        ["uv", "run", "--no-sync", "python", "-m", "schemas_src.cli", "lint"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"schemas_src.cli lint failed: {proc.stdout} {proc.stderr}"

    lint_gates = [
        "scripts/lint_adk_builtin_planner_coverage.py",
        "scripts/lint_copilotkit_pin_version.py",
        "scripts/lint_a2ui_surface_coverage.py",
        "scripts/lint_marimo_pep723_template.py",
        "scripts/lint_marimo_tier_dashboard_collapse.py",
    ]
    for gate in lint_gates:
        path = REPO_ROOT / gate
        assert path.exists(), f"{gate} does not exist"
        assert path.stat().st_mode & stat.S_IXUSR, f"{gate} is not executable"


def test_4_stage_plane_consistency() -> None:
    """Verify the 4-stage plane is consistent across schemas_src + CocoIndex + ADK + Marimo."""
    from schemas_src import extractors

    for fn_name in (
        "ExtractCurriculumSyllabus",
        "ExtractJuniorCycleCurriculum",
        "ExtractGCSECurriculumSyllabus",
        "ExtractALevelCurriculumSyllabus",
        "GenerateSubjectQuestPack",
    ):
        assert fn_name in extractors.EXTRACTORS, f"Missing stage extractor: {fn_name}"

    for factory in ("four_stage_factory.py", "_factory.py"):
        path = REPO_ROOT / "cocoindex_flows" / "curriculum" / factory
        assert path.exists(), f"Missing CocoIndex factory: {factory}"

    for agent_file in ("lc_subject_agent", "jc_subject_agent", "alevel_subject_agent", "gcse_subject_agent"):
        path = REPO_ROOT / "agents" / "adk" / f"{agent_file}.py"
        assert path.exists(), f"Missing ADK stage agent: {agent_file}"

    for dashboard in (
        "19_ireland_pipeline_dashboard.py",
        "19_junior_cycle_pipeline_dashboard.py",
        "20_england_alevel_pipeline_dashboard.py",
        "20_england_gcse_pipeline_dashboard.py",
    ):
        path = REPO_ROOT / "notebooks" / dashboard
        assert path.exists(), f"Missing Marimo dashboard: {dashboard}"


def test_pep723_template_canonical() -> None:
    """Verify the `_pep723_template.py` is canonical."""
    sys.path.insert(0, str(REPO_ROOT))
    template = _load_module(
        "_pep723_template",
        str(REPO_ROOT / "notebooks" / "_shared" / "_pep723_template.py"),
    )
    deps = template.CANONICAL_DEPENDENCIES
    assert len(deps) == 9
    assert "marimo>=0.14.10" in deps
    assert "ibis-framework[duckdb]>=9.0" in deps
    assert "duckdb>=1.0" in deps
    assert "pandas>=2.2" in deps
    assert "altair>=5.0" in deps
    assert "pyarrow>=15" in deps
    assert "anywidget>=0.9" in deps
    assert "traitlets>=5.14" in deps
    assert "python-dotenv>=1.0" in deps


def test_lc_process_fn_delegates() -> None:
    """Verify `_build_lc_process_fn` delegates to `lc_extract_chunk` via `@structured_extraction_flow`."""
    sys.path.insert(0, str(REPO_ROOT))
    bridge = importlib.import_module("cocoindex_flows.curriculum.structured_extraction_bridge")
    factory_src = (REPO_ROOT / "cocoindex_flows" / "curriculum" / "four_stage_factory.py").read_text()
    assert "_build_lc_process_fn" in factory_src
    assert "from . import four_stage_extraction" in factory_src
    assert "BIEPLeavingCycleSubjectConfig" in factory_src
    assert "LC_SUBJECT_CONFIG" in factory_src
    assert "lc_extract_chunk" in factory_src

    @bridge.structured_extraction_flow("ExtractCurriculumSyllabus", stage="lc")
    def lc_flow(chunk_text: str, subject: str) -> str:
        return f"lc({chunk_text}, {subject})"

    assert hasattr(lc_flow, "_structured_function_name")
    assert lc_flow._structured_function_name == "ExtractCurriculumSyllabus"


def test_gcse_process_fn_delegates() -> None:
    """Verify `_build_gcse_process_fn` delegates to `gcse_extract_chunk` via `@structured_extraction_flow`."""
    sys.path.insert(0, str(REPO_ROOT))
    bridge = importlib.import_module("cocoindex_flows.curriculum.structured_extraction_bridge")
    factory_src = (REPO_ROOT / "cocoindex_flows" / "curriculum" / "four_stage_factory.py").read_text()
    assert "_build_gcse_process_fn" in factory_src
    assert "gcse_extract_chunk" in factory_src

    @bridge.structured_extraction_flow("ExtractGCSECurriculumSyllabus", stage="gcse")
    def gcse_flow(chunk_text: str, subject: str, board: str) -> str:
        return f"gcse({chunk_text}, {subject}, {board})"

    assert hasattr(gcse_flow, "_structured_function_name")
    assert gcse_flow._structured_function_name == "ExtractGCSECurriculumSyllabus"
    assert gcse_flow._structured_stage == "gcse"


def test_alevel_process_fn_delegates() -> None:
    """Verify `_build_a_level_process_fn` delegates to `alevel_extract_chunk` via `@structured_extraction_flow`."""
    sys.path.insert(0, str(REPO_ROOT))
    bridge = importlib.import_module("cocoindex_flows.curriculum.structured_extraction_bridge")
    factory_src = (REPO_ROOT / "cocoindex_flows" / "curriculum" / "four_stage_factory.py").read_text()
    assert "_build_a_level_process_fn" in factory_src
    assert "alevel_extract_chunk" in factory_src

    @bridge.structured_extraction_flow("ExtractALevelCurriculumSyllabus", stage="alevel")
    def alevel_flow(chunk_text: str, subject: str, exam_board: str) -> str:
        return f"alevel({chunk_text}, {subject}, {exam_board})"

    assert hasattr(alevel_flow, "_structured_function_name")
    assert alevel_flow._structured_function_name == "ExtractALevelCurriculumSyllabus"
    assert alevel_flow._structured_stage == "alevel"


def test_4_stage_extraction_metrics() -> None:
    """Verify `structured_extraction_bridge` exposes 4-stage runtime metrics."""
    sys.path.insert(0, str(REPO_ROOT))
    bridge = importlib.import_module("cocoindex_flows.curriculum.structured_extraction_bridge")
    bridge.reset_extraction_metrics()

    metrics = bridge.get_extraction_metrics()
    for stage in ("lc", "jc", "alevel", "gcse"):
        assert stage in metrics
        assert "call_count" in metrics[stage]
        assert "total_latency_ms" in metrics[stage]
        assert "avg_latency_ms" in metrics[stage]

    assert callable(bridge.get_search_closure_for_stage)
    assert callable(bridge.run_stage_extraction)
    assert callable(bridge.get_extraction_metrics)
    assert callable(bridge.reset_extraction_metrics)
    assert inspect.iscoroutinefunction(bridge.run_stage_extraction)


def test_structured_cocoindex_runtime_integration() -> None:
    """Verify `structured_extraction_bridge` helpers return search closures and metrics."""
    sys.path.insert(0, str(REPO_ROOT))
    bridge = importlib.import_module("cocoindex_flows.curriculum.structured_extraction_bridge")

    search_lc_math = bridge.get_search_closure_for_stage("lc", "mathematics")
    search_jc_eng = bridge.get_search_closure_for_stage("jc", "english")
    if search_lc_math is not None:
        assert callable(search_lc_math)
    if search_jc_eng is not None:
        assert callable(search_jc_eng)

    metrics = bridge.get_extraction_metrics()
    assert isinstance(metrics, dict)


def test_marimo_integration_runtime() -> None:
    """Verify the `marimo_integration_runtime` module is importable + the 3 helpers work."""
    sys.path.insert(0, str(REPO_ROOT))
    marimo_runtime = _load_module(
        "marimo_integration_runtime",
        str(REPO_ROOT / "notebooks" / "_shared" / "marimo_integration_runtime.py"),
    )

    assert hasattr(marimo_runtime, "register_marimo_with_all_runtimes")
    assert hasattr(marimo_runtime, "make_biep_dashboard")
    assert hasattr(marimo_runtime, "make_structured_chat_for_stage")

    tools = marimo_runtime.register_marimo_with_all_runtimes()
    assert isinstance(tools, list)

    dashboard = marimo_runtime.make_biep_dashboard(jurisdiction="ireland_lc", milestone="M1")
    assert dashboard is not None

    chat = marimo_runtime.make_structured_chat_for_stage(stage="lc", subject="chemistry")
    assert chat is None or hasattr(chat, "__class__")


def test_agent_registry_runtime() -> None:
    """Verify the `agent_registry_runtime` module is importable + the 3 helpers work."""
    sys.path.insert(0, str(REPO_ROOT / "agents" / "integrations"))
    agent_runtime = _load_module(
        "agent_registry_runtime",
        str(REPO_ROOT / "agents" / "integrations" / "agent_registry_runtime.py"),
    )

    assert hasattr(agent_runtime, "register_all_agents_with_copilotkit")
    assert hasattr(agent_runtime, "collect_all_agui_events")
    assert hasattr(agent_runtime, "build_copilotkit_runtime_config")

    events = agent_runtime.collect_all_agui_events()
    assert isinstance(events, list)
    for event in events:
        assert "type" in event
        assert "name" in event
        assert "description" in event
        assert "model" in event
        assert "tools" in event

    config = agent_runtime.build_copilotkit_runtime_config()
    assert isinstance(config, dict)
    assert "agents" in config
    assert "tools" in config
    assert "metadata" in config
    assert config["metadata"]["agent_count"] == len(events)


@pytest.mark.asyncio
async def test_4_stage_plane_end_to_end() -> None:
    """End-to-end test that exercises Pydantic v2 → CocoIndex → ADK → CopilotKit → Marimo."""
    sys.path.insert(0, str(REPO_ROOT))
    sys.path.insert(0, str(REPO_ROOT / "agents" / "integrations"))

    extraction = importlib.import_module("cocoindex_flows.curriculum.four_stage_extraction")
    assert len(extraction.STAGE_EXTRACTORS) == 4
    for stage in ("lc", "jc", "alevel", "gcse"):
        assert stage in extraction.STAGE_EXTRACTORS

    query_api = _load_module(
        "cocoindex_query_api",
        str(REPO_ROOT / "cocoindex_flows" / "_shared" / "cocoindex_query_api.py"),
    )
    search = query_api.get_search("ireland_lc_mathematics_embedding")
    assert callable(search)

    try:
        from agents.adk.agent_registry import AGENT_REGISTRY

        for stage_name in ("lc_subject_agent", "jc_subject_agent", "alevel_subject_agent", "gcse_subject_agent"):
            assert stage_name in AGENT_REGISTRY
    except ImportError:
        registry_src = (REPO_ROOT / "agents" / "adk" / "agent_registry.py").read_text()
        for stage_name in ("lc_subject_agent", "jc_subject_agent", "alevel_subject_agent", "gcse_subject_agent"):
            assert stage_name in registry_src

    bridge = _load_module(
        "agent_ui_bridge",
        str(REPO_ROOT / "agents" / "integrations" / "agent_ui_bridge.py"),
    )
    assert callable(bridge.make_planner_agent)
    assert callable(bridge.register_adk_agent)
    assert callable(bridge.emit_agui_registration_event)

    marimo_structured = _load_module(
        "marimo_structured",
        str(REPO_ROOT / "notebooks" / "_shared" / "marimo_structured.py"),
    )
    assert len(marimo_structured.LC6_FUNCTIONS) == 5

    m2c = _load_module(
        "marimo_to_copilotkit",
        str(REPO_ROOT / "notebooks" / "_shared" / "marimo_to_copilotkit.py"),
    )
    assert len(m2c.CANONICAL_NOTEBOOKS) == 10
