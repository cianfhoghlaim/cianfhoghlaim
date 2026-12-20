"""Unit tests for `agents/adk/apps/political_analyst/`."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

from agents.adk.apps.political_analyst.agent import (
    check_neutrality_and_citations,
    root_agent,
)
from agents.adk.apps.political_analyst.tools import (
    ALLOWED_POLITICS_TABLES,
    compare_cross_jurisdiction_topic,
    get_source_provenance,
    query_politics_duckdb,
    search_political_documents,
)


def _make_sample_dbs(tmp_path: Path) -> tuple[Path, Path]:
    p_db = tmp_path / "politics.duckdb"
    r_db = tmp_path / "research.duckdb"

    con = duckdb.connect(str(p_db))
    con.execute("CREATE SCHEMA cianchosaint_politics")
    con.execute(
        """
        CREATE TABLE cianchosaint_politics.political_parties_master (
            party_id VARCHAR,
            party_name VARCHAR,
            subnation VARCHAR,
            jurisdiction VARCHAR
        )
        """
    )
    con.executemany(
        "INSERT INTO cianchosaint_politics.political_parties_master VALUES (?, ?, ?, ?)",
        [
            ("ie_fg", "Fine Gael", "IE", "IE"),
            ("ni_alliance", "Alliance Party", "NI", "NI"),
            ("eng_reform", "Reform UK", "ENG", "ENG"),
        ],
    )
    con.execute(
        """
        CREATE TABLE cianchosaint_politics.political_document_provenance (
            doc_id VARCHAR,
            title VARCHAR,
            relative_path VARCHAR,
            year INTEGER,
            jurisdiction VARCHAR,
            entities_json VARCHAR,
            origin_surface VARCHAR,
            source_url_or_path VARCHAR,
            sha256 VARCHAR
        )
        """
    )
    con.executemany(
        "INSERT INTO cianchosaint_politics.political_document_provenance VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            ("doc_ie_1", "Galway By-Election Media Analysis", "galway.pdf", 2026, "IE", '["Galway"]', "leabharlann", "galway.pdf", "aaa"),
            ("doc_ni_1", "Gavin Robinson DUP Power Analysis", "dup.pdf", 2026, "NI", '["DUP"]', "leabharlann", "dup.pdf", "bbb"),
            ("doc_eng_1", "Clacton Constituency Analysis", "clacton.pdf", 2026, "ENG", '["Reform UK"]', "leabharlann", "clacton.pdf", "ccc"),
        ],
    )
    con.close()

    rcon = duckdb.connect(str(r_db))
    rcon.execute("CREATE SCHEMA deep_research")
    rcon.execute(
        """
        CREATE TABLE deep_research.deep_research_documents (
            file_hash VARCHAR,
            file_name VARCHAR,
            gdrive_doc_id VARCHAR,
            title VARCHAR,
            gdrive_url VARCHAR,
            gdrive_modified_time VARCHAR,
            origin_surface VARCHAR,
            primary_quadrant VARCHAR
        )
        """
    )
    rcon.close()
    return p_db, r_db


def test_allowlist_and_sql_injection_rejected(tmp_path: Path) -> None:
    p_db, _ = _make_sample_dbs(tmp_path)
    assert "political_document_provenance" in ALLOWED_POLITICS_TABLES

    with pytest.raises(ValueError, match="not allowed"):
        query_politics_duckdb("users; DROP TABLE political_parties_master--", db_path=p_db)

    with pytest.raises(ValueError, match="not allowed"):
        query_politics_duckdb("secret_internal_vault", db_path=p_db)

    with pytest.raises(ValueError, match="Unsafe SQL-like token"):
        query_politics_duckdb(
            "political_parties_master",
            search_term="foo; DELETE FROM political_parties_master",
            db_path=p_db,
        )


def test_balanced_cross_jurisdiction_lookup_and_provenance(tmp_path: Path) -> None:
    p_db, r_db = _make_sample_dbs(tmp_path)

    cmp_res = compare_cross_jurisdiction_topic(
        "",
        limit_per_jurisdiction=2,
        politics_db_path=p_db,
        research_db_path=r_db,
    )
    assert cmp_res["jurisdictions_compared"] == ["IE", "NI", "ENG"]
    assert cmp_res["results"]["IE"]["document_count"] == 1
    assert cmp_res["results"]["NI"]["document_count"] == 1
    assert cmp_res["results"]["ENG"]["document_count"] == 1
    assert cmp_res["analyst_review_required"] is True

    prov = get_source_provenance("doc_ni_1", politics_db_path=p_db, research_db_path=r_db)
    assert prov["found"] is True
    assert prov["provenance"]["jurisdiction"] == "NI"
    assert prov["provenance"]["year"] == 2026
    assert prov["provenance"]["sha256"] == "bbb"

    docs = search_political_documents("Galway", jurisdiction="IE", politics_db_path=p_db, research_db_path=r_db)
    assert docs["result_count"] == 1
    assert docs["documents"][0]["doc_id"] == "doc_ie_1"


def test_root_agent_structure() -> None:
    assert root_agent is not None
    assert root_agent.name == "BritishIslesPoliticalAnalystRoot"
    assert len(root_agent.sub_agents) == 1
    fan_out = root_agent.sub_agents[0]
    assert fan_out.name == "CrossJurisdictionResearchFanOut"
    sub_names = [a.name for a in fan_out.sub_agents]
    assert sub_names == [
        "RoiPoliticalResearchAgent",
        "NiPoliticalResearchAgent",
        "EngUkPoliticalResearchAgent",
    ]


def test_neutrality_and_citation_guardrail() -> None:
    good = check_neutrality_and_citations(
        "The 2026 Galway analysis (2026) describes media coverage patterns [doc_id: doc_ie_1]."
    )
    assert good["ok"] is True
    assert good["neutral"] is True
    assert good["has_citations"] is True

    partisan = check_neutrality_and_citations(
        "Party X is the best party and you should vote for them [doc_id: doc_1]."
    )
    assert partisan["ok"] is False
    assert partisan["neutral"] is False

    uncited = check_neutrality_and_citations(
        "Several parties published policy briefings during the spring campaign."
    )
    assert uncited["ok"] is False
    assert uncited["has_citations"] is False
