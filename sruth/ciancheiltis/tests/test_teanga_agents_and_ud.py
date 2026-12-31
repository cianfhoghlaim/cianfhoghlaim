"""Unit tests for the 10-agent Teanga ADK fleet, UD per-language treebanks, and root DLT language shim."""

from __future__ import annotations

import inspect
from pathlib import Path

import duckdb
import pytest


def test_teanga_exports_all_ten_agents() -> None:
    import teanga
    import teanga.agents as teanga_agents

    expected_names = {
        "celtic_corpus_search_agent",
        "duchas_htr_agent",
        "gaelic_lexicographer_agent",
        "irish_translation_agent",
        "ncca_syllabus_lookup_agent",
        "toponym_resolution_agent",
        "scottish_gaelic_translation_agent",
        "cornish_translation_agent",
        "manx_translation_agent",
        "breton_translation_agent",
    }

    assert len(teanga.TEANGA_AGENTS) == 10
    assert {agent.name for agent in teanga.TEANGA_AGENTS} == expected_names
    for name in expected_names:
        assert hasattr(teanga, name), f"teanga missing export {name}"
        assert hasattr(teanga_agents, name), f"teanga.agents missing export {name}"


def test_teanga_config_resolves_ocr_vision_for_local_vision() -> None:
    from cianfhoghlaim.model_registry import MODEL_REGISTRY
    from teanga.config import TeangaConfig

    cfg = TeangaConfig.from_env({"TEANGA_PREFER_LOCAL": "true"})
    assert cfg.local_vision_model in MODEL_REGISTRY
    entry = MODEL_REGISTRY[cfg.local_vision_model]
    assert entry.family == "ocr_vision"
    assert entry.available is True


@pytest.mark.asyncio
async def test_all_ten_teanga_agent_runners_execute_without_type_error_or_stub(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")

    # Seed a small local DuckDB file to also exercise DuckDB-backed tool paths
    db_file = tmp_path / "teanga_test.duckdb"
    con = duckdb.connect(str(db_file))
    try:
        con.execute(
            "CREATE TABLE tearma_terms (term_ga VARCHAR, term_en VARCHAR, domain VARCHAR)"
        )
        con.execute(
            "INSERT INTO tearma_terms VALUES ('ríomhaireacht', 'computing', 'computer_science')"
        )
    finally:
        con.close()
    monkeypatch.setenv("DUCKDB_PATH", str(db_file))

    from teanga import (
        run_breton_translate,
        run_celtic_search,
        run_cornish_translate,
        run_duchas_htr,
        run_irish_translate,
        run_lex_lookup,
        run_manx_translate,
        run_ncca_lookup,
        run_scottish_gaelic_translate,
        run_toponym,
    )

    # 1. Corpus search
    corpus_hits = await run_celtic_search("Gaeilge", "gle")
    assert isinstance(corpus_hits, list) and len(corpus_hits) >= 1
    assert all(hit.get("stub") is False for hit in corpus_hits)
    assert all(hit.get("language") == "gle" for hit in corpus_hits)

    # 2. Dúchas HTR
    htr_pages = await run_duchas_htr(
        ["https://doras.gaois.ie/islandora/object/cbes:0001:12/full/1024,/0/default.jpg"],
        1,
    )
    assert isinstance(htr_pages, list) and len(htr_pages) == 1
    assert htr_pages[0]["stub"] is False
    assert "<TEI" in htr_pages[0]["tei_xml"]
    assert htr_pages[0]["page_number"] == 12
    assert htr_pages[0]["mean_confidence"] > 0.8

    # 3. Gaelic & Celtic lexicographer (attested + DuckDB + mutated form)
    lex_ga = await run_lex_lookup("theanga", "ga")  # lenited form of 'teanga'
    assert lex_ga["stub"] is False
    assert lex_ga["lemma"] == "teanga"
    assert lex_ga["attested"] is True

    lex_db = await run_lex_lookup("ríomhaireacht", "ga")
    assert lex_db["stub"] is False
    assert "computing" in lex_db["definition"]

    # 4. NCCA bilingual syllabus lookup
    ncca_res = await run_ncca_lookup("mathematics", "LO-1.1.1", "calculus")
    assert ncca_res["stub"] is False
    assert ncca_res["lo_code"] == "LO-1.1.1"
    assert ncca_res["title_en"] and ncca_res["title_ga"]

    # 5. Toponym resolver
    topo_res = await run_toponym("Gaillimh")
    assert topo_res["stub"] is False
    assert topo_res["english_name"] == "Galway"
    assert topo_res["resolved"] is True

    # 6–10. Five Celtic translation agents (Irish, Scottish Gaelic, Cornish, Manx, Breton)
    translation_cases = [
        (run_irish_translate, "ga", "Fáilte"),
        (run_scottish_gaelic_translate, "gd", "Fàilte"),
        (run_cornish_translate, "kw", "Dynnargh"),
        (run_manx_translate, "gv", "Failt"),
        (run_breton_translate, "br", "Degemer mat"),
    ]
    for runner, tgt_code, expected_word in translation_cases:
        out = await runner("Welcome", "en", tgt_code)
        assert out["stub"] is False
        assert out["target_lang"] == tgt_code
        assert out["translated_text"] == expected_word


def test_ud_parse_per_language_urls_and_offline_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")

    from dlt_sources.language.ud_parse import (
        UD_CONLLU_URLS,
        UD_TREEBANK_SPECS,
        resolve_ud_treebank_spec,
        ud_parse_source,
    )

    assert UD_TREEBANK_SPECS["gle"].conllu_filename == "ga_idt-ud-train.conllu"
    assert "UD_Irish-IDT" in (UD_CONLLU_URLS["gle"] or "")
    assert UD_CONLLU_URLS["ga"] == UD_CONLLU_URLS["gle"]

    assert UD_TREEBANK_SPECS["cym"].conllu_filename == "cy_ccg-ud-train.conllu"
    assert "UD_Welsh-CCG" in (UD_CONLLU_URLS["cym"] or "")

    assert UD_TREEBANK_SPECS["gla"].conllu_filename == "gd_arcosg-ud-train.conllu"
    assert "UD_Scottish_Gaelic-ARCOSG" in (UD_CONLLU_URLS["gla"] or "")

    assert UD_TREEBANK_SPECS["bre"].conllu_filename == "br_keb-ud-test.conllu"
    assert "UD_Breton-KEB" in (UD_CONLLU_URLS["bre"] or "")

    assert UD_TREEBANK_SPECS["mnx"].conllu_filename == "gv_cadhan-ud-test.conllu"
    assert "UD_Manx-Cadhan" in (UD_CONLLU_URLS["gv"] or "")

    # Confirm non-Irish languages NEVER point to ga_idt-ud-train.conllu
    for non_irish in ("cym", "gla", "bre", "mnx", "gv", "cor", "kw"):
        spec = resolve_ud_treebank_spec(non_irish)
        assert spec is not None
        assert "ga_idt-ud-train.conllu" not in (spec.raw_url or "")
        assert spec.conllu_filename != "ga_idt-ud-train.conllu"

    # Cornish deterministic seed fallback
    cor_spec = resolve_ud_treebank_spec("kw")
    assert cor_spec is not None and cor_spec.is_seed_fallback is True

    # Offline execution across all 6 Celtic languages
    src = ud_parse_source(["gle", "cym", "gla", "bre", "gv", "kw"])
    tb_rows = list(src.resources["treebanks"])
    sent_rows = list(src.resources["sentences"])

    assert len(tb_rows) == 6
    assert {r["language"] for r in tb_rows} == {"gle", "cym", "gla", "bre", "mnx", "cor"}
    assert len(sent_rows) >= 6
    assert {r["language"] for r in sent_rows} == {"gle", "cym", "gla", "bre", "mnx", "cor"}
    for row in sent_rows:
        assert row["text"]
        assert len(row["tokens"]) >= 5


def test_root_dlt_sources_language_shim_and_offline_sources(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib
    import sys

    monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")
    monorepo_root = Path(__file__).resolve().parents[3]
    ciancheiltis_root = Path(__file__).resolve().parents[1]

    saved_sys_path = list(sys.path)
    saved_dlt = {
        k: v
        for k, v in list(sys.modules.items())
        if k in ("dlt_sources", "observability")
        or k.startswith(("dlt_sources.", "observability."))
    }
    try:
        for k in list(saved_dlt):
            sys.modules.pop(k, None)
        # Ensure monorepo root precedes `sruth/ciancheiltis` (which pytest prepends due to tests/__init__.py)
        sys.path = [p for p in sys.path if Path(p or ".").resolve() != ciancheiltis_root]
        sys.path.insert(0, str(monorepo_root))
        importlib.invalidate_caches()

        import dlt_sources.language as root_lang
        from dlt_sources.language import (
            ainm_source,
            canuint_audio_source,
            canuint_dialect_summary_source,
            canuint_search_source,
            canuint_source,
            canuint_word_alignment_source,
            clarin_source,
            duchas_images_source,
            duchas_source,
            eur_lex_source,
            gaois_combined_source,
            gaois_source,
            heritage_source,
            hidden_heritages_extended_source,
            hidden_heritages_source,
            lcga_exam_papers_source,
            local_documents_by_subject_source,
            local_education_documents_source,
            logainm_source,
            ncca_syllabus_source,
            tearma_search_source,
            tearma_source,
            ud_parse_source,
            universal_dependencies_source,
            wikipedia_teanga_source,
        )

        assert (
            Path(root_lang.__file__ or "").resolve()
            == (monorepo_root / "dlt_sources" / "language" / "__init__.py").resolve()
        )

        for fn in (
            ainm_source,
            canuint_source,
            canuint_audio_source,
            canuint_dialect_summary_source,
            canuint_search_source,
            canuint_word_alignment_source,
            duchas_source,
            duchas_images_source,
            gaois_source,
            gaois_combined_source,
            heritage_source,
            hidden_heritages_source,
            hidden_heritages_extended_source,
            local_documents_by_subject_source,
            local_education_documents_source,
            logainm_source,
            tearma_source,
            tearma_search_source,
            universal_dependencies_source,
            eur_lex_source,
            ncca_syllabus_source,
            wikipedia_teanga_source,
            clarin_source,
            ud_parse_source,
            lcga_exam_papers_source,
        ):
            assert callable(fn)

        assert hasattr(root_lang, "ud_parse")
        eur = eur_lex_source(lang_pair="ga-en", year_from=2015, year_to=2025)
        pairs = list(eur.resources["aligned_pairs"])
        assert len(pairs) >= 2
        assert all(p["src_text"] and p["tgt_text"] for p in pairs)
    finally:
        for k in [
            m
            for m in list(sys.modules)
            if m in ("dlt_sources", "observability")
            or m.startswith(("dlt_sources.", "observability."))
        ]:
            sys.modules.pop(k, None)
        sys.modules.update(saved_dlt)
        sys.path[:] = saved_sys_path
        importlib.invalidate_caches()


def test_hf_dataset_factory_uls_alias_and_lineage(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    lineage_db = tmp_path / "lineage.duckdb"
    monkeypatch.setenv("CIANFHOGHLAIM_LINEAGE_DB", str(lineage_db))

    from sruth.ciancheiltis.meaisinfhoghlaim.hf_dataset_factory import (
        CelticHFDatasetFactory,
        CelticNLPExample,
        infer_caighdean_and_dialect,
        normalize_vernacular_code,
    )

    assert normalize_vernacular_code("uls") == "sco"
    assert normalize_vernacular_code("sco") == "sco"
    is_caighdean, dialect = infer_caighdean_and_dialect("uls", "It's a braw mornin")
    assert is_caighdean is False
    assert dialect == "ulster_scots"

    ex = CelticNLPExample(
        example_id="uls_001",
        vernacular="uls",  # type: ignore[arg-type]
        source_corpus="turas_ulster",
        dialect="ulster_scots",
        instruction="Translate to Ulster Scots.",
        input_text="Good morning",
        output_text="Guid mornin",
    )
    assert ex.vernacular == "sco"

    factory = CelticHFDatasetFactory([ex])
    factory.load_clarin_uk_records(
        [{"vernacular": "uls", "text": "Walcome hame", "english_gloss": "Welcome home"}]
    )
    res = factory.export_parquet_and_croissant(tmp_path / "export_uls")
    assert res.total_examples == 2
    assert res.target_base_model
    assert res.lineage_run_id is not None
    assert lineage_db.is_file()


def test_celtic_cocoindex_flows_use_stedding_duckdb_and_structured_prompts_fixed() -> None:
    from cocoindex_flows.british_isles.republic_of_ireland import canuint_embedding
    from cocoindex_flows.celtic import gaois_embedding, ud_celtic_embedding
    from cocoindex_flows.corpus import duchas_embedding
    from schemas_src import types

    for mod in (duchas_embedding, gaois_embedding, ud_celtic_embedding, canuint_embedding):
        src = inspect.getsource(mod)
        assert "/tmp/cianfhoghlaim.duckdb" not in src
        assert "resolve_stedding_root" in src
        assert "tuatha_workbench.duckdb" in src

    repo_root = Path(__file__).resolve().parents[3]
    schema_text = (
        repo_root / "schemas_src" / "extractors" / "ciancheiltis.py"
    ).read_text(encoding="utf-8")
    assert "theme: {{ theme }}" in schema_text
    assert hasattr(types, "GrammarTopic")
    assert hasattr(types, "VocabularySet")
    assert hasattr(types, "OutcomeAssessment")
