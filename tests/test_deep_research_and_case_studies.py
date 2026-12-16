"""End-to-end tests for Gemini Deep Research Lakehouse, 7 Case Studies, 5-Nation Politics & Google AI Primitives."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ["DLT_DISABLE_PLUGINS"] = "true"
os.environ["USE_LOCAL_SCRAPES"] = "true"

REPO_ROOT = Path(__file__).resolve().parents[1]
STEDDING_DR_DIR = REPO_ROOT / "stedding" / "deep_research"


def test_docx_converter_preserves_tables_headings_links_and_strips_spans() -> None:
    from meaisinfhoghlaim.document_factory.converters.docx_converter import (
        DocxConverter,
        clean_google_docs_artifacts,
    )

    assert clean_google_docs_artifacts("Hello [span_232](start_span)[span_232](end_span) world") == "Hello world"

    if STEDDING_DR_DIR.exists():
        music_docx = STEDDING_DR_DIR / "CIANFHOGHLAIM & BONNEAGAR Music Pipeline.docx"
        if music_docx.exists():
            res = DocxConverter().extract_sync(music_docx)
            assert res.success is True
            assert res.metadata["table_count"] >= 5
            assert "| --- |" in res.content_text
            assert "[span_" not in res.content_text

        psni_docx = STEDDING_DR_DIR / "CIANCHOSAINT And PSNI Road Safety(1).docx"
        if psni_docx.exists():
            res = DocxConverter().extract_sync(psni_docx)
            assert res.success is True
            assert res.metadata["hyperlink_count"] >= 50
            assert res.metadata["media_count"] >= 10


def test_citation_extractor_handles_docx_and_pdf_works_cited() -> None:
    from dlt_sources.raw_files._citation_extractor import extract_citations

    if STEDDING_DR_DIR.exists():
        ig_pdf = STEDDING_DR_DIR / "Self-Hosted Instagram VLM Architecture.pdf"
        if ig_pdf.exists():
            cites = extract_citations(ig_pdf)
            assert cites["status"] == "success"
            assert cites["citation_count"] >= 35
            # Verify soft-wrapped URLs were rejoined cleanly
            urls = [c.url for c in cites["cited_urls"]]
            assert any("indexing-and-cognition/spec.md" in u for u in urls)

        ni_docx = STEDDING_DR_DIR / "Northern Ireland Education Pipeline and Open-Sourc....docx"
        if ni_docx.exists():
            cites = extract_citations(ni_docx)
            assert cites["status"] == "success"
            assert cites["citation_count"] >= 10


def test_project_taxonomy_and_retired_concept_reconciliation() -> None:
    from cianfhoghlaim.dlt_common.project_taxonomy import (
        ProjectQuadrant,
        ResearchIntentClass,
        classify_research_document,
        detect_retired_references,
    )

    cls_code = classify_research_document(
        title="Northern Ireland Education Pipeline",
        text="Re-architecting dlt_sources/ and baml_src/ for CCEA, ETI, and NITC Directed Time in Northern Ireland.",
    )
    assert cls_code.primary_quadrant == ProjectQuadrant.CIANFHOGHLAIM
    assert cls_code.requires_code_change is True

    cls_ctx = classify_research_document(
        title="Historical Background Brief",
        text="A pure thematic taxonomy of historical cross-community parliamentary debates in Stormont.",
    )
    assert cls_ctx.research_intent == ResearchIntentClass.CORPUS_AND_CONTEXT_SYNTHESIS
    assert cls_ctx.requires_code_change is False

    retired = detect_retired_references("Wire MCP in opencode.json and route via llama-swap with op://vault/key")
    keys = {r.retired_key for r in retired}
    assert {"opencode", "llama-swap", "1password_op_uri"}.issubset(keys)


def test_five_nation_14_party_hydrator_and_adfree_instagram(tmp_path: Path) -> None:
    from dlt_sources.official_media.instagram_adfree_collector import (
        build_firefox_ubo_launch_config,
        classify_media_format_heuristic,
    )
    from sruth.cianchosaint.dlt_sources.cianchosaint.politicians.british_isles_party_hydrator import (
        FIVE_NATION_PARTIES,
        run_political_timeline_hydration,
    )

    party_ids = {p.party_id for p in FIVE_NATION_PARTIES}
    expected = {
        "plaid-cymru",
        "snp",
        "sinn-fein-ni",
        "dup",
        "alliance-ni",
        "fine-gael",
        "fianna-fail",
        "sinn-fein-roi",
        "social-democrats",
        "labour-roi",
        "labour-uk",
        "reform-uk",
        "conservative-uk",
        "liberal-democrats-uk",
    }
    assert expected.issubset(party_ids)

    cfg = build_firefox_ubo_launch_config()
    assert cfg["browser"] == "firefox"
    assert cfg["ad_block_extension_id"] == "uBlock0@raymondhill.net"
    assert Path(cfg["env"]["PLAYWRIGHT_FIREFOX_POLICIES_JSON"]).exists()

    sponsorship, fmt, langs = classify_media_format_heuristic("Plaid Cymru Senedd budget plan 2026 in Cymraeg")
    assert sponsorship == "organic_public_comms"
    assert "cy" in langs
    assert fmt == "bilingual_vernacular_card"

    ad_sponsorship, _, _ = classify_media_format_heuristic("Paid partnership use discount code SAVE20")
    assert ad_sponsorship == "creator_paid_partnership"

    db_path = tmp_path / "politics.duckdb"
    res = run_political_timeline_hydration(party_ids=["all-14"], duckdb_path=db_path)
    assert res["counts"]["political_parties_master"] == 14
    assert res["counts"]["official_jurisdiction_portals"] >= 10
    assert res["counts"]["political_people_roles"] >= 25
    assert res["counts"]["political_social_media_timeline"] >= 35


def test_google_ai_primitives_and_adk_workflow(tmp_path: Path) -> None:
    from agents.adk.workflows.deep_research_workflow import (
        build_deep_research_adk_workflow,
        get_a2a_agent_card,
    )
    from cianfhoghlaim.model_registry.google_ai_primitives import (
        GeminiDecisionsClassifier,
        InteractionsDeepResearchClient,
    )

    client = InteractionsDeepResearchClient()
    out_md = tmp_path / "dr_stub.md"
    res = client.run("Test prompt", output_path=out_md, dry_run=True)
    assert res.status == "offline_stub"
    assert out_md.exists()

    clf = GeminiDecisionsClassifier()
    scores = clf.score_options(
        context_text="PSNI road safety and HMGCC policing guardrails in Northern Ireland",
        question="Which vertical?",
        options=["sruth/cianchosaint", "sruth/tuatha", "bonneagar"],
        source_path=tmp_path / "stedding" / "test.docx",
    )
    assert len(scores) == 3
    assert all(s.backend == "deterministic_heuristic" for s in scores)

    wf = build_deep_research_adk_workflow()
    assert wf is not None
    card = get_a2a_agent_card()
    assert card["name"] == "cianfhoghlaim-deep-research-lakehouse-agent"
    assert len(card["skills"]) == 5


def test_deep_research_ingestion_and_plan_compiler_e2e(tmp_path: Path) -> None:
    if not STEDDING_DR_DIR.exists():
        pytest.skip("stedding/deep_research not present")

    from cianfhoghlaim.dlt_common.plan_compiler import compile_plans_from_duckdb
    from dlt_sources.raw_files.gemini_deep_research import run_deep_research_ingestion

    db_path = tmp_path / "dr.duckdb"
    res = run_deep_research_ingestion(base_path=STEDDING_DR_DIR, duckdb_path=db_path)
    assert res["counts"]["deep_research_documents"] == 7
    assert res["counts"]["deep_research_citations"] >= 150
    assert res["counts"]["deep_research_sections"] >= 30

    compiled = compile_plans_from_duckdb(duckdb_path=db_path, output_dir=tmp_path / "plans")
    assert len(compiled) == 7
    assert any(p["requires_code_change"] for p in compiled)
