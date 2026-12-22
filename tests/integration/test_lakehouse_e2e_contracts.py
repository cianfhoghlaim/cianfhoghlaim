"""Comprehensive End-to-End Lakehouse Integration Contract Tests.

Verifies the full cascading platform contract offline (`USE_LOCAL_SCRAPES=true`):
1. `packages/*` substrate (`model_registry`, `dlt_common`, `agui_bridge`, `observability`, `fleet`, `theming`)
2. BAML schema & 3-tier Google AI Ultra -> Vertex -> Unsloth Gemma 4 client routing + air-gapped vault registry
3. DLT sources (`USE_LOCAL_SCRAPES=true`, zero retired `dlt_sources.language` dependency) -> DuckLake `lake` catalog
4. CocoIndex 1.4 R1-R4 App conformance, `google/embeddinggemma-2` 768-d Matryoshka contract, & LanceDB hybrid search
5. Dagster 1.13+ 5-layer `Definitions` graph & L2 Gaelic fada / fidelity `@asset_check`
6. Agent registry, observability `verify_5_layer_contract()`, memory layer, curriculum retrieval, & AG-UI 1.0 FastAPI SSE
"""
from __future__ import annotations

import asyncio
import importlib
import os
from pathlib import Path

import dagster as dg

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_packages_substrate_and_agui_bridge_end_to_end() -> None:
    """Verify all shared `cianfhoghlaim.*` workspace bridges import and interoperate cleanly."""
    from cianfhoghlaim.agui_bridge import (
        AgentEvent,
        AGUIEventType,
        EventTranslator,
        SessionManager,
        encode_sse_event,
        parse_agui_event,
    )
    from cianfhoghlaim.dlt_common import (
        BRITISH_ISLES_SUBNATIONS,
        STANDARD_BI_SCHEMA_CONTRACT,
        lakehouse_connection,
        open_lance_store,
    )
    from cianfhoghlaim.fleet import (
        PRIMARY_OCR_TOOLS,
        TuathaConfig,
        calculate_anam_reward,
        list_tools,
    )
    from cianfhoghlaim.model_registry import (
        EMBEDDING_GEMMA_2_SPEC,
        GOOGLE_AI_ULTRA_MODELS,
        MODEL_REGISTRY,
        build_baml_client_registry,
    )
    from cianfhoghlaim.observability import env_config
    from cianfhoghlaim.theming import CANONICAL_SUBNATION_SLUGS, list_theme_names

    assert len(GOOGLE_AI_ULTRA_MODELS) >= 3
    assert MODEL_REGISTRY.resolve("text_llm", "default") == "gemini-4-neon-aistudio"
    assert EMBEDDING_GEMMA_2_SPEC["dims"] == 768
    assert build_baml_client_registry(source_path="stedding/dlithe_vault/doc.pdf") is not None

    assert len(BRITISH_ISLES_SUBNATIONS) == 8
    assert STANDARD_BI_SCHEMA_CONTRACT["data_type"] == "freeze"
    assert set(CANONICAL_SUBNATION_SLUGS.keys()) == {"ie", "eng", "ni", "sct", "wls", "im", "je", "gg"}
    assert len(list_theme_names()) >= 8
    assert env_config.LITELLM_URL

    cfg = TuathaConfig.from_env()
    assert cfg.litellm.resolve_model("text_llm", "default")
    assert len(PRIMARY_OCR_TOOLS) == 4
    assert "ocr_gemma4_26b" in list_tools()
    reward = calculate_anam_reward(
        base_anam=20,
        jurisdiction="ie",
        language_used="ga",
        provenance_sha256="a" * 64,
        correctness=1.0,
    )
    assert reward.celtic_bonus_applied is True
    assert reward.awarded_anam == 30

    # Translate full AG-UI 1.0 lifecycle -> text -> tool call -> result -> finish
    async def _run_translation() -> list[dict]:
        translator = EventTranslator(thread_id="t-e2e", run_id="r-e2e", agent_name="curriculum_agent")
        seq = [
            AgentEvent(type="RUN_STARTED", content="Leaving Cert Gaeilge"),
            AgentEvent(type="TEXT_DELTA", delta="Creatchuraclam "),
            AgentEvent(type="TOOL_CALL_START", tool_call_id="tc-1", tool_name="search_curriculum"),
            AgentEvent(type="TOOL_CALL_ARGS", tool_call_id="tc-1", tool_args={"query": "Aistear"}),
            AgentEvent(type="TOOL_CALL_END", tool_call_id="tc-1"),
            AgentEvent(type="TOOL_CALL_RESULT", tool_call_id="tc-1", tool_result={"hits": 2}),
            AgentEvent(type="TEXT_DELTA", delta="na Gaeilge."),
            AgentEvent(type="RUN_FINISHED"),
        ]
        emitted: list[dict] = []
        for item in seq:
            async for ev in translator.translate(item):
                sse = encode_sse_event(ev)
                assert "data: " in sse
                parsed = parse_agui_event(ev)
                assert isinstance(parsed.type, AGUIEventType)
                emitted.append(ev)
        return emitted

    events = asyncio.run(_run_translation())
    event_types = [e["type"] for e in events]
    assert event_types[0] == "RUN_STARTED"
    assert "TEXT_MESSAGE_START" in event_types
    assert "TEXT_MESSAGE_CONTENT" in event_types
    assert "TOOL_CALL_START" in event_types
    assert "TOOL_CALL_RESULT" in event_types
    assert event_types[-1] == "RUN_FINISHED"
    assert SessionManager is not None
    assert lakehouse_connection is not None
    assert open_lance_store is not None


def test_baml_dlt_ducklake_cocoindex_dagster_chain(monkeypatch) -> None:
    """Verify BAML -> DLT (`USE_LOCAL_SCRAPES=true`) -> DuckLake -> CocoIndex 1.4 -> LanceDB -> Dagster."""
    monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")
    assert os.environ["USE_LOCAL_SCRAPES"] == "true"

    # 1. BAML compiled extractors & 3-tier clients
    from baml_client import b
    from baml_client import types as baml_types

    assert hasattr(baml_types, "BritishIslesSubnation")
    for fn_name in (
        "ExtractCurriculumSyllabus",
        "ExtractExamPaperLayout",
        "ExtractMarkingSchemeGuideline",
        "ExtractIrelandJCSyllabus",
        "ExtractEnglandCanonicalQualSpec",
        "ExtractCCEASyllabus",
        "ExtractScotlandSyllabus",
        "ExtractEnglandSubjectSpec",
        "ExtractWalesSubjectSpec",
        "ExtractScotlandSubjectSpec",
        "ExtractNorthernIrelandSubjectSpec",
        "ExtractIsleOfManSubjectSpec",
        "ExtractJerseySubjectSpec",
        "ExtractGuernseySubjectSpec",
        "GenerateOralStudyPlan",
    ):
        assert hasattr(b, fn_name), f"Missing BAML extractor b.{fn_name}"

    for client_path in (
        REPO_ROOT / "baml_src" / "clients.baml",
        *(REPO_ROOT / "baml_src" / "clients").glob("*.baml"),
    ):
        client_src = client_path.read_text(encoding="utf-8")
        for banned in ("minimax", "deepseek", "dashscope", "opencode", "openclaw"):
            assert banned not in client_src.lower(), f"Banned provider {banned} found in {client_path.name}"

    # 2. DLT 8-subnation pipelines, refactored domains, destinations, & DuckLake attachment
    from cianfhoghlaim.dlt_common import lakehouse_connection, open_lance_store
    from dlt_sources.crypteolas.defi.subgraphs import the_graph_source
    from dlt_sources.british_isles.education_pipelines import BI_EDUCATION_PIPELINES
    from dlt_sources.common.destinations import named_destinations
    from dlt_sources.common.destinations.ducklake import DUCKLAKE_NAME, get_ducklake_namespace
    from dlt_sources.ciancheiltis.universal_dependencies import ud_source
    from dlt_sources.tuatha.curriculum_media_bridge import tuatha_curriculum_media_bridge_source

    assert callable(the_graph_source)
    assert callable(ud_source)
    assert callable(tuatha_curriculum_media_bridge_source)
    assert named_destinations("ducklake_cianfhoghlaim") is not None
    assert named_destinations("lancedb") is not None
    assert DUCKLAKE_NAME == "lake"
    assert get_ducklake_namespace() == "cianfhoghlaim"
    assert set(BI_EDUCATION_PIPELINES.keys()) >= {"ie", "eng", "ni", "sct", "wls", "im", "je", "gg"}

    lang_mod = importlib.import_module(
        "orchestration.defs.2_materials.language_pipelines.generic_language_assets"
    )
    resolved_lang_sources = lang_mod._resolve_language_sources()
    assert len(resolved_lang_sources) >= 15

    with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
        subjects_cnt = con.execute("SELECT COUNT(*) FROM lake.education.subjects").fetchone()[0]
        ext_row = con.execute(
            "SELECT COUNT(*), COALESCE(SUM(char_count), 0), COALESCE(SUM(fada_count), 0) "
            "FROM lake.cianfhoghlaim.extracted_documents"
        ).fetchone()
    assert subjects_cnt >= 640
    assert ext_row[0] >= 2
    assert ext_row[1] >= 1000
    assert ext_row[2] > 0

    # 3. CocoIndex 1.4 10-domain taxonomy, EmbeddingGemma-2 768-d, & LanceDB hybrid RRF retrieval
    from cocoindex_flows._shared.cocoindex_query_api import (
        CANONICAL_APP_TABLE_MAP,
        get_search,
    )
    from cocoindex_flows.corpus.ducklake_extracted import search_extracted_chunks
    from cocoindex_flows.infrastructure.cocoindex_v1_conformance import check_module

    assert len(CANONICAL_APP_TABLE_MAP) >= 50
    assert callable(get_search("codebase_indexing", top_k=3))
    conformance_res = check_module("cocoindex_flows.languages.tg4_foghlaim")
    assert getattr(conformance_res, "passed", True) is True

    lance_db = open_lance_store()
    listing = lance_db.list_tables()
    lance_tables = set(getattr(listing, "tables", listing))
    assert "cianfhoghlaim_extracted_chunks" in lance_tables

    hits = search_extracted_chunks("Aistear early childhood framework", limit=3)
    assert len(hits) >= 1

    # 4. Dagster L2 asset check execution against DuckLake
    pilot_mod = importlib.import_module("orchestration.defs.2_materials.biep_e2e_pilot")
    chk_res = pilot_mod.biep_pilot_l2_fada_and_fidelity_check(dg.build_asset_check_context())
    assert chk_res.passed is True


def test_agents_registry_observability_memory_and_agui_api_contract() -> None:
    """Verify canonical Agent layout, 25-entry registry, 5-layer observability, memory layer, and FastAPI AG-UI endpoints."""
    from fastapi.testclient import TestClient

    from agents.adk.curriculum.curriculum_agent import curriculum_agent
    from agents.adk.orchestrators.root_agent import cian_root_agent
    from agents.adk.research.bunchloch_research_agent import bunchloch_research_agent
    from agents.adk.stages.stage_agents import jc_subject_agent, lc_subject_agent
    from agents.api._cianfhoghlaim_api import ducklake_reader
    from agents.api.app import app, create_app
    from agents.core.memory import get_default_memory_layer, reset_default_memory_layer
    from agents.core.observability import verify_5_layer_contract
    from agents.core.registry import AGENT_REGISTRY, verify_agents
    from agents.core.routing import ROUTING_KEYWORDS
    from agents.meaisinfhoghlaim.media_intel import extract_comic_descriptor_tool
    from agents.meaisinfhoghlaim.oss_browser_mcp import OssBrowserMCPClient
    from agents.meaisinfhoghlaim.registry import AGENTS
    from agents.services.image_generation import ImageGenerator
    from agents.services.translation import CelticTranslator
    from agents.tools.curriculum import get_curriculum_subjects, search_curriculum
    from agents.workflows.tertiary_deep_research import run_tertiary_deep_research
    from cocoindex_flows._shared.reranker import RerankConfig

    assert len(AGENT_REGISTRY) == 25
    assert len(AGENTS) >= 25
    assert callable(extract_comic_descriptor_tool)
    assert verify_agents() is None or verify_agents()
    assert len(ROUTING_KEYWORDS) >= 12
    assert cian_root_agent is not None
    assert curriculum_agent is not None
    assert bunchloch_research_agent is not None
    assert lc_subject_agent is not None and jc_subject_agent is not None
    assert OssBrowserMCPClient is not None
    assert ImageGenerator is not None and CelticTranslator is not None
    assert callable(run_tertiary_deep_research)
    assert callable(create_app)

    local_rerank = RerankConfig(provider="local", api_key=None, model="BAAI/bge-reranker-v2-m3")
    assert local_rerank.provider == "local"

    obs_status = verify_5_layer_contract()
    assert isinstance(obs_status, dict)
    assert len(obs_status) >= 5

    reset_default_memory_layer()
    mem = get_default_memory_layer()
    assert mem.kind == "lancedb"
    assert asyncio.run(mem.is_available()) is True

    results = asyncio.run(search_curriculum("Bitheolaíocht GCE CCEA", language="ga", limit=2))
    assert len(results) >= 1

    lc_subjects = asyncio.run(get_curriculum_subjects(level="leaving_cert", nation="ireland"))
    assert len(lc_subjects) >= 1
    assert all(s.get("source") == "ducklake:lake.education.subjects" for s in lc_subjects)
    assert ducklake_reader.source_active() is True

    client = TestClient(app)
    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    agents_resp = client.get("/api/agui/agents")
    assert agents_resp.status_code == 200
    assert agents_resp.json()["count"] >= 12
