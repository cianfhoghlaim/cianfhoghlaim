"""Unit tests for Plan 01 Sprint 1 bug fixes (graph sync, LanceDB v2 schema, OpenSpec draft bundle)."""
from __future__ import annotations

import dataclasses
from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb
import pytest

from agents.meaisinfhoghlaim.firecrawl_mcp.memory.deep_research_graph_sync import (
    sync_deep_research_graph_and_temporal,
)
from cianfhoghlaim.dlt_common.plan_compiler import compile_plans_from_duckdb
from cianfhoghlaim.dlt_common.project_taxonomy import detect_retired_references
from cocoindex_flows.corpus import deep_research_flow as dr_flow


def _seed_research_duckdb(
    db_path: Path,
    docs: list[dict[str, Any]],
) -> None:
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS deep_research")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS deep_research.deep_research_documents (
                document_id VARCHAR PRIMARY KEY,
                slug VARCHAR,
                file_name VARCHAR,
                title VARCHAR,
                research_intent VARCHAR,
                primary_quadrant VARCHAR,
                secondary_quadrants_json VARCHAR,
                assigned_teams_json VARCHAR,
                jurisdictions_json VARCHAR,
                taxonomy_tags_json VARCHAR,
                reconciled_epic_id VARCHAR,
                requires_code_change BOOLEAN,
                temporal_anchors_json VARCHAR,
                stale_refs_json VARCHAR,
                citation_count INTEGER,
                table_count INTEGER,
                gdrive_doc_id VARCHAR,
                privacy_tier VARCHAR,
                ingested_at VARCHAR
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS deep_research.deep_research_sections (
                section_id VARCHAR PRIMARY KEY,
                document_id VARCHAR,
                file_name VARCHAR,
                section_index INTEGER,
                heading_path VARCHAR,
                section_title VARCHAR,
                markdown_body VARCHAR
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS deep_research.deep_research_citations (
                citation_id VARCHAR PRIMARY KEY,
                document_id VARCHAR,
                domain_host VARCHAR
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS deep_research.deep_research_work_items (
                work_item_id VARCHAR PRIMARY KEY,
                document_id VARCHAR,
                title VARCHAR,
                requires_code_change BOOLEAN,
                component_layer VARCHAR,
                rationale VARCHAR
            )
            """
        )
        for d in docs:
            con.execute(
                "INSERT OR REPLACE INTO deep_research.deep_research_documents VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [
                    d["document_id"],
                    d["slug"],
                    d["file_name"],
                    d["title"],
                    d.get("research_intent", "codebase_implementation_plan"),
                    d.get("primary_quadrant", "sruth/cianchosaint"),
                    "[]",
                    '["policing_defence_osint"]',
                    '["NI", "IE"]',
                    '["road_safety"]',
                    d.get("reconciled_epic_id", "epic-07-sruth-cianchosaint-osint-and-bipp-v2"),
                    d.get("requires_code_change", True),
                    '["2026-12-20"]',
                    d.get("stale_refs_json", "[]"),
                    2,
                    1,
                    d.get("gdrive_doc_id", ""),
                    d.get("privacy_tier", "zero_egress_stedding"),
                    "2026-12-20T12:00:00+00:00",
                ],
            )
            con.execute(
                "INSERT OR REPLACE INTO deep_research.deep_research_sections VALUES (?,?,?,?,?,?,?)",
                [
                    f"{d['document_id']}::sec_000",
                    d["document_id"],
                    d["file_name"],
                    0,
                    d.get("heading_path", "Overview"),
                    d.get("section_title", "Overview"),
                    d["markdown_body"],
                ],
            )
            con.execute(
                "INSERT OR REPLACE INTO deep_research.deep_research_citations VALUES (?,?,?)",
                [f"c_{d['document_id']}", d["document_id"], "gov.uk"],
            )
            con.execute(
                "INSERT OR REPLACE INTO deep_research.deep_research_work_items VALUES (?,?,?,?,?,?)",
                [
                    f"w_{d['document_id']}",
                    d["document_id"],
                    f"Implement {d['title']}",
                    bool(d.get("requires_code_change", True)),
                    "dlt_source",
                    "Test rationale",
                ],
            )
    finally:
        con.close()


class _FakeGraphitiStore:
    def __init__(self, *, available: bool = True) -> None:
        self.available = available
        self.calls: list[dict[str, Any]] = []

    async def add_episode(
        self,
        *,
        name: str,
        episode_body: str,
        source_description: str = "cianfhoghlaim_deep_research",
        reference_time: datetime | None = None,
    ) -> dict[str, Any]:
        if not self.available:
            return {"ok": False, "status": "unavailable", "error": "offline"}
        self.calls.append(
            {
                "name": name,
                "episode_body": episode_body,
                "source_description": source_description,
                "reference_time": reference_time,
            }
        )
        return {"ok": True, "status": "pushed", "error": None}


def test_graph_sync_real_add_episode_and_offline_fallback(tmp_path: Path) -> None:
    db_path = tmp_path / "dr.duckdb"
    _seed_research_duckdb(
        db_path,
        [
            {
                "document_id": "dr_001",
                "slug": "road_risk",
                "file_name": "road_risk__abc123.md",
                "title": "Geospatial Road Risk",
                "markdown_body": "Details about H3 risk scoring.",
            }
        ],
    )

    fake_live = _FakeGraphitiStore(available=True)
    res_live = sync_deep_research_graph_and_temporal(
        duckdb_path=db_path,
        push_live_graphiti=True,
        graphiti_store=fake_live,
    )
    assert res_live["edges_written"] >= 5
    assert res_live["graphiti_status"] == "pushed"
    assert res_live["graphiti_live_pushed"] == 1
    assert len(fake_live.calls) == 1
    assert fake_live.calls[0]["name"] == "Geospatial Road Risk"
    assert fake_live.calls[0]["reference_time"].year == 2026
    assert "gov.uk (1)" in fake_live.calls[0]["episode_body"]

    fake_offline = _FakeGraphitiStore(available=False)
    res_off = sync_deep_research_graph_and_temporal(
        duckdb_path=db_path,
        push_live_graphiti=True,
        graphiti_store=fake_offline,
    )
    assert res_off["graphiti_status"] == "unavailable"
    assert res_off["graphiti_live_pushed"] == 0
    assert res_off["edges_written"] >= 5


def test_lancedb_unified_schema_upsert_and_legacy_guard(tmp_path: Path) -> None:
    import lancedb

    # Verify dataclass parity when CocoIndex is installed
    if dr_flow.COCOINDEX_AVAILABLE and hasattr(dr_flow, "DeepResearchChunk"):
        dc_fields = {f.name for f in dataclasses.fields(dr_flow.DeepResearchChunk)}
        expected = set(dr_flow.UNIFIED_CHUNK_BASE_FIELDS) | {"embedding"}
        assert dc_fields == expected

    lance_dir = tmp_path / "lancedb"
    db_a = tmp_path / "a.duckdb"
    db_b = tmp_path / "b.duckdb"
    _seed_research_duckdb(
        db_a,
        [
            {
                "document_id": "dr_aaa",
                "slug": "doc_a",
                "file_name": "doc_a__1111.md",
                "title": "Doc A",
                "gdrive_doc_id": "1111AAAA",
                "markdown_body": "Alpha content for road risk analysis.",
            }
        ],
    )
    _seed_research_duckdb(
        db_b,
        [
            {
                "document_id": "dr_bbb",
                "slug": "doc_b",
                "file_name": "doc_b__2222.md",
                "title": "Doc B",
                "gdrive_doc_id": "2222BBBB",
                "markdown_body": "Beta content for counterfeit phone X-ray datasets.",
            }
        ],
    )

    r1 = dr_flow.index_deep_research_from_duckdb(
        duckdb_path=db_a, lance_dir=lance_dir, use_embeddings=False, write_mode="upsert"
    )
    assert r1["chunks_indexed"] == 1
    assert r1["vector_column"] == "embedding"

    r2 = dr_flow.index_deep_research_from_duckdb(
        duckdb_path=db_b, lance_dir=lance_dir, use_embeddings=False, write_mode="upsert"
    )
    assert r2["write_mode"] == "upsert"

    ldb = lancedb.connect(str(lance_dir))
    rows = ldb.open_table(dr_flow.TABLE_NAME).to_arrow().to_pylist()
    assert {r["document_id"] for r in rows} == {"dr_aaa", "dr_bbb"}
    assert {r["gdrive_doc_id"] for r in rows} == {"1111AAAA", "2222BBBB"}

    # Update Doc A in place — count stays 2
    _seed_research_duckdb(
        db_a,
        [
            {
                "document_id": "dr_aaa",
                "slug": "doc_a",
                "file_name": "doc_a__1111.md",
                "title": "Doc A",
                "gdrive_doc_id": "1111AAAA",
                "markdown_body": "Alpha UPDATED content.",
            }
        ],
    )
    dr_flow.index_deep_research_from_duckdb(
        duckdb_path=db_a, lance_dir=lance_dir, use_embeddings=False, write_mode="upsert"
    )
    rows_after = ldb.open_table(dr_flow.TABLE_NAME).to_arrow().to_pylist()
    assert len(rows_after) == 2
    updated = next(r for r in rows_after if r["document_id"] == "dr_aaa")
    assert "UPDATED" in updated["text"]

    # Legacy schema (`vector` column) fails closed until rebuild
    ldb.create_table(
        "legacy_chunks",
        data=[{"chunk_id": "old", "text": "legacy", "vector": [0.1, 0.2]}],
        mode="overwrite",
    )
    with pytest.raises(RuntimeError, match="--rebuild-lance"):
        dr_flow.index_deep_research_from_duckdb(
            duckdb_path=db_a,
            lance_dir=lance_dir,
            lance_table="legacy_chunks",
            use_embeddings=False,
            write_mode="upsert",
        )


def test_retired_refs_and_openspec_draft_bundle(tmp_path: Path) -> None:
    hits = detect_retired_references(
        "Use a Java-primary Spring Boot service with opencode.json and gemini-2.5-pro-deep-research."
    )
    keys = {h.retired_key for h in hits}
    assert {"opencode", "java_primary_assumption", "legacy_gemini_2_model"}.issubset(keys)

    db_path = tmp_path / "dr.duckdb"
    _seed_research_duckdb(
        db_path,
        [
            {
                "document_id": "dr_plan",
                "slug": "psni_playbook",
                "file_name": "psni_playbook.md",
                "title": "PSNI Road Safety Playbook",
                "stale_refs_json": '[{"retired_key": "java_primary_assumption", "match_count": 1, "canonical_replacement": "Use Python + TS."}]',
                "markdown_body": "Actionable playbook.",
            }
        ],
    )
    out_dir = tmp_path / "compiled"
    compiled = compile_plans_from_duckdb(duckdb_path=db_path, output_dir=out_dir)
    assert len(compiled) == 1
    entry = compiled[0]
    assert Path(entry["output_path"]).is_file()
    assert Path(entry["proposal_path"]).is_file()
    assert Path(entry["tasks_path"]).is_file()
    assert Path(entry["spec_delta_path"]).is_file()
    assert Path(entry["legacy_spec_delta_path"]).is_file()
    assert "## Why" in Path(entry["proposal_path"]).read_text(encoding="utf-8")
    assert "## Verification" in Path(entry["tasks_path"]).read_text(encoding="utf-8")
    assert "## ADDED Requirements" in Path(entry["spec_delta_path"]).read_text(encoding="utf-8")
