"""Comprehensive Wave 2 Cross-Domain End-to-End Spine Integration Tests.

Verifies the canonical wiring across Domains 1-8:
- Domain 1: Unified `observability.env_config`, DuckLake `lake` catalog, LanceDB `data/lancedb`
- Domain 2: Canonical 8-subnation `BI_EDUCATION_PIPELINES` (`<iso>_education_pipeline`) + DuckLake tables
- Domain 3: `extracted_documents` Gaelic fada preservation + Tier-3 `stedding/` vault StructuredClientRegistry
- Domain 4: `search_extracted_chunks()` BM25/vector retrieval + CocoIndex co-import safety
- Domain 5: Dagster L1 canonical schema routing (`cianfhoghlaim`/`ciandlithe`/`cianchosaint`) + L2 fada check
- Domain 6: `MEMORY_LAYERS` canonical ports, `search_curriculum()`, and FastAPI `/health` + `/api/agui/*`
- Domain 8: Strict zero cross-`sruth/*` vertical import isolation
"""
from __future__ import annotations

import ast
import asyncio
import importlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_domain1_env_and_storage_spine() -> None:
    from cianfhoghlaim.dlt_common import lakehouse_connection, open_lance_store
    from observability.env_config import (
        COGNEE_URL,
        FALKORDB_PORT_CANONICAL,
        GRAPHITI_URL,
        HONO_API_URL,
        LANCEDB_HOST_URL,
        POSTGRES_PORT_RESOLVED,
        PYTHON_AGENTS_API_URL,
    )

    assert ":8100" in COGNEE_URL
    assert ":8101" in GRAPHITI_URL
    assert ":8182" in LANCEDB_HOST_URL
    assert int(FALKORDB_PORT_CANONICAL) == 6379
    assert int(POSTGRES_PORT_RESOLVED) == 5433
    assert ":8010" in PYTHON_AGENTS_API_URL
    assert ":4010" in HONO_API_URL

    with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
        count = con.execute("SELECT COUNT(*) FROM lake.education.subjects").fetchone()[0]
    assert count >= 640

    db = open_lance_store()
    listing = db.list_tables()
    tables = set(getattr(listing, "tables", listing))
    assert "cianfhoghlaim_extracted_chunks" in tables


def test_domain2_dlt_education_pipelines_and_ducklake() -> None:
    from cianfhoghlaim.dlt_common import lakehouse_connection
    from dlt_sources.british_isles.education_pipelines import BI_EDUCATION_PIPELINES
    from dlt_sources.common.destinations.ducklake import DUCKLAKE_NAME

    assert DUCKLAKE_NAME == "lake"
    expected_isos = {"ie", "eng", "ni", "sct", "wls", "im", "je", "gg"}
    assert expected_isos.issubset(set(BI_EDUCATION_PIPELINES.keys()))
    for iso, pipe in BI_EDUCATION_PIPELINES.items():
        assert pipe.domain_schema == "cianfhoghlaim"
        assert pipe.pipeline_slug == f"{iso}_education_pipeline"

    with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
        ie_docs = con.execute("SELECT COUNT(*) FROM lake.cianfhoghlaim.ie_documents").fetchone()[0]
        ni_docs = con.execute("SELECT COUNT(*) FROM lake.cianfhoghlaim.ni_documents").fetchone()[0]
    assert ie_docs >= 1
    assert ni_docs >= 1


def test_domain3_extracted_documents_and_vault_routing() -> None:
    from cianfhoghlaim.dlt_common import lakehouse_connection
    from cianfhoghlaim.model_registry.offline_registry import build_structured_client_registry

    with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
        row = con.execute(
            """
            SELECT COUNT(*), COALESCE(SUM(char_count), 0), COALESCE(SUM(fada_count), 0)
            FROM lake.cianfhoghlaim.extracted_documents
            """
        ).fetchone()
    assert row[0] >= 2
    assert row[1] >= 1000
    assert row[2] > 0  # Gaelic síneadh fada preserved

    for vault_path in (
        "stedding/dlithe_vault/sample.pdf",
        "stedding/chosaint_vault/sample.pdf",
        "stedding/identity/sample.pdf",
    ):
        assert build_structured_client_registry(source_path=vault_path) is not None


def test_domain4_lancedb_search_and_cocoindex_coimport() -> None:
    from cocoindex_flows.local.ducklake_extracted_indexer import search_extracted_chunks

    # Co-importing bi_factory with per-jurisdiction modules must not collide
    importlib.import_module("cocoindex_flows.biep_parity.bi_factory")
    importlib.import_module("cocoindex_flows.biep_parity.ni_education_embedding")
    importlib.import_module("cocoindex_flows.biep_parity.en_education_embedding")

    ga_hits = search_extracted_chunks("Bitheolaíocht GCE CCEA", limit=2)
    assert len(ga_hits) >= 1
    assert any("Biology" in (h.get("filename") or "") for h in ga_hits)

    en_hits = search_extracted_chunks("Aistear early childhood framework", limit=2)
    assert len(en_hits) >= 1


def test_domain5_dagster_canonical_schema_and_pilot_check() -> None:
    import dagster as dg

    from orchestration.components.layer1_ingestion import CelticIngestionComponent

    assert (
        CelticIngestionComponent(source_id="ie.ncca", domain="curriculum", nation="ie")
        ._resolve_canonical_dataset_name()
        == "cianfhoghlaim"
    )
    assert (
        CelticIngestionComponent(source_id="ie.piab", domain="law", nation="ie")
        ._resolve_canonical_dataset_name()
        == "ciandlithe"
    )
    assert (
        CelticIngestionComponent(source_id="ie.rsa", domain="road_safety", nation="ie")
        ._resolve_canonical_dataset_name()
        == "cianchosaint"
    )

    pilot_mod = importlib.import_module("orchestration.defs.2_materials.biep_e2e_pilot")
    res = pilot_mod.biep_pilot_l2_fada_and_fidelity_check(dg.build_asset_check_context())
    assert res.passed is True


def test_domain6_memory_layer_curriculum_search_and_fastapi_agui() -> None:
    from fastapi.testclient import TestClient

    from agents.api.main import app
    from agents.memory_layer import (
        MEMORY_LAYERS,
        get_default_memory_layer,
        reset_default_memory_layer,
    )
    from agents.tools.curriculum_search import search_curriculum

    assert MEMORY_LAYERS["cognee"]["port"] == 8100
    assert MEMORY_LAYERS["graphiti"]["port"] == 8101
    assert MEMORY_LAYERS["lancedb"]["port"] == 8182
    assert MEMORY_LAYERS["falkordb"]["port"] == 6379
    assert MEMORY_LAYERS["memgraph"]["port"] == 7687

    reset_default_memory_layer()
    mem = get_default_memory_layer()
    assert mem.kind == "lancedb"
    assert asyncio.run(mem.is_available()) is True
    assert len(asyncio.run(mem.search("Bitheolaíocht GCE CCEA", top_k=2))) >= 1

    ga_results = asyncio.run(search_curriculum("Bitheolaíocht GCE CCEA", language="ga", limit=2))
    assert len(ga_results) >= 1
    assert all(r.language == "ga" for r in ga_results)

    client = TestClient(app)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["services"]["duckdb"] == "healthy"
    assert health.json()["services"]["lancedb"] == "healthy"

    agents_resp = client.get("/api/agui/agents")
    assert agents_resp.status_code == 200
    assert agents_resp.json()["count"] >= 12

    run_resp = client.post(
        "/api/agui/run",
        json={
            "agentId": "curriculum_agent",
            "messages": [{"role": "user", "content": "Aistear early childhood framework"}],
        },
    )
    assert run_resp.status_code == 200
    assert "RUN_STARTED" in run_resp.text
    assert "TOOL_CALL_RESULT" in run_resp.text
    assert "TEXT_MESSAGE_CONTENT" in run_resp.text
    assert "RUN_FINISHED" in run_resp.text


def test_domain8_sruth_vertical_isolation() -> None:
    sruth_root = REPO_ROOT / "sruth"
    verticals = {
        p.name for p in sruth_root.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))
    }
    violations: list[tuple[str, str]] = []
    for v in sorted(verticals):
        for py in (sruth_root / v).rglob("*.py"):
            if any(part in {".venv", "node_modules", "__pycache__", "target"} for part in py.parts):
                continue
            try:
                tree = ast.parse(py.read_text(encoding="utf-8", errors="ignore"))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                mods: list[str] = []
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    mods = [node.module]
                for mod_name in mods:
                    if mod_name.startswith("sruth."):
                        other = mod_name.split(".")[1]
                        if other in verticals and other != v:
                            violations.append((str(py), mod_name))
    assert violations == [], f"Cross-sruth import violations found: {violations}"
