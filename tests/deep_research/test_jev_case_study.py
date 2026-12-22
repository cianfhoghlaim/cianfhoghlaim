"""Unit tests for Códeolas blog_feed engine, MotherDuck Jev case study, and 3-tier System1DecisionTriage."""
from __future__ import annotations

from pathlib import Path

from cianfhoghlaim.codeolas.fetchers.blog import (
    clean_html_to_markdown,
    extract_html_index_links,
    parse_xml_feed,
)
from cianfhoghlaim.codeolas.mcp_server import list_tool_names
from cianfhoghlaim.dlt_common.system1_decision_triage import (
    DEFAULT_LANG_TEMPERATURES,
    QuestionThresholdPolicy,
    System1DecisionTriage,
    build_motherduck_prompt_jev_sql,
)
from scripts.deep_research.jev_blog_deep_research_case_study import (
    extract_jev_blog_signals,
    synthesize_ai_ultra_deep_research_prompt,
    verify_research_findings,
)


def test_blog_feed_rss_atom_sitemap_and_html_parsers() -> None:
    rss = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel><title>MotherDuck Blog</title>
      <item>
        <title>Introducing Jev (prompt_jev) in MotherDuck</title>
        <link>https://motherduck.com/blog/introducing-jev</link>
        <pubDate>Wed, 16 Dec 2026 00:00:00 GMT</pubDate>
        <description>System 1 classification in SQL.</description>
      </item>
    </channel></rss>"""
    items = parse_xml_feed(rss, base_url="https://motherduck.com/rss.xml", url_prefix="/blog/")
    assert len(items) == 1
    assert items[0].url == "https://motherduck.com/blog/introducing-jev"

    atom = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <title>HMGCC Co-Creation Counterfeit Phone Challenge</title>
        <link rel="alternate" href="https://www.gov.uk/government/news/hmgcc-challenge"/>
        <updated>2026-12-17T10:00:00Z</updated>
        <summary>Hardware forensics challenge.</summary>
      </entry>
    </feed>"""
    atom_items = parse_xml_feed(atom, base_url="https://www.gov.uk/search/news.atom")
    assert len(atom_items) == 1
    assert "hmgcc-challenge" in atom_items[0].url

    html_doc = """<html><head>
      <link rel="alternate" type="application/rss+xml" href="/rss.xml"/>
    </head><body>
      <nav><a href="/about">About</a></nav>
      <a href="/blog/cocoindex-1-4-context-engineering">CocoIndex 1.4 Context Engineering</a>
    </body></html>"""
    alt, html_items = extract_html_index_links(
        html_doc, base_url="https://cocoindex.io/blog/", url_prefix="/blog/"
    )
    assert alt == "https://cocoindex.io/rss.xml"
    assert len(html_items) == 1
    assert "<h1>" not in clean_html_to_markdown("<h1>Title</h1><script>evil()</script><p>Body</p>")


def test_motherduck_jev_prompt_synthesis_verification_and_triage(tmp_path: Path) -> None:
    articles = [
        {
            "article_id": "art_jev_1",
            "title": "Prompt Jev: System 1 SQL Classification in MotherDuck",
            "url": "https://motherduck.com/blog/prompt-jev",
            "published_at": "2026-12-10",
            "summary": "TypeSafe AI Jev supports noul, choice, and score at 1% LLM cost.",
            "content": "MotherDuck integrates TypeSafe AI Jev via prompt_jev() for DuckLake.",
        }
    ]
    signals = extract_jev_blog_signals(articles)
    assert signals["jev_or_ai_matched_count"] == 1

    prompt = synthesize_ai_ultra_deep_research_prompt(signals)
    assert "prompt_jev" in prompt
    assert "gemini-decision-2" in prompt

    ver = verify_research_findings(prompt, known_source_urls={"https://motherduck.com/blog/prompt-jev"})
    assert ver["passed"] is True
    assert ver["retired_reference_count"] == 0
    assert ver["citations_matching_codeolas_mirror"] == 1

    sql = build_motherduck_prompt_jev_sql(
        table_name="md:cianfhoghlaim.codeolas.articles",
        id_column="article_id",
        text_column="title",
        prompt="Classify relevance",
        mode="choice",
        choices=["high", "low"],
        limit=100,
    )
    assert "prompt_jev(title," in sql
    assert "type := 'choice'" in sql

    triage = System1DecisionTriage()
    assert triage.resolve_backend(source_path=tmp_path / "stedding" / "vault.md") in {
        "local_gemma4",
        "offline_heuristic",
    }
    decisions = triage.triage_rows(articles, dry_run=True)
    assert len(decisions) == 1
    assert decisions[0].decision == "high_priority_engineering"
    assert decisions[0].escalate_to_system2 is False


def test_codeolas_mcp_exposes_new_context_tools() -> None:
    names = list_tool_names()
    assert "codeolas_recent_articles" in names
    assert "codeolas_context_brief" in names


def test_tri_band_noul_routing_and_companion_noul_guard() -> None:
    triage = System1DecisionTriage()
    noul_policy = QuestionThresholdPolicy(kind="noul", noul_no_max=0.30, noul_yes_min=0.70)

    # p=0.04 is a 96%-confident NO -> auto-NO, NOT escalated to System-2.
    val_no, conf_no, probs_no, esc_no = triage.evaluate_certainty_and_gate(
        {"noul": 0.04}, noul_policy, iso_lang="en"
    )
    assert val_no is False
    assert esc_no is False
    assert conf_no > 0.90
    assert probs_no["false"] > 0.95

    # p=0.50 is maximally uncertain -> escalated to System-2.
    _val_mid, conf_mid, _probs_mid, esc_mid = triage.evaluate_certainty_and_gate(
        {"noul": 0.50}, noul_policy, iso_lang="en"
    )
    assert esc_mid is True
    assert conf_mid == 0.0

    # p=0.92 is auto-YES -> NOT escalated.
    val_yes, _conf_yes, _probs_yes, esc_yes = triage.evaluate_certainty_and_gate(
        {"noul": 0.92}, noul_policy, iso_lang="en"
    )
    assert val_yes is True
    assert esc_yes is False

    # Companion Noul OOD guard discards Choice when boilerplate is confidently rejected.
    choice_policy = QuestionThresholdPolicy(kind="choice", companion_noul_min=0.50)
    choice_raw = {"probabilities": {"oral_aural": 0.85, "reading_literature": 0.10, "writing_register": 0.05}}
    val_bp, _conf_bp, _probs_bp, esc_bp = triage.evaluate_certainty_and_gate(
        choice_raw, choice_policy, iso_lang="en", companion_noul_prob=0.10
    )
    assert val_bp == "non_outcome_boilerplate"
    assert esc_bp is False

    # Uncertain Companion Noul still flags boilerplate AND escalates to System-2.
    val_unc, _conf_unc, _probs_unc, esc_unc = triage.evaluate_certainty_and_gate(
        choice_raw, choice_policy, iso_lang="en", companion_noul_prob=0.45
    )
    assert val_unc == "non_outcome_boilerplate"
    assert esc_unc is True


def test_symlink_zone_b_isolation_and_celtic_temperature_scaling(tmp_path: Path) -> None:
    vault_dir = tmp_path / "stedding" / "cheiltis_context"
    vault_dir.mkdir(parents=True)
    vault_file = vault_dir / "duchas_note.md"
    vault_file.write_text("Nóta príobháideach.", encoding="utf-8")

    symlink_dir = tmp_path / "context"
    symlink_dir.symlink_to(vault_dir)

    triage = System1DecisionTriage()
    assert triage.is_zone_b_private(symlink_dir / "duchas_note.md") is True
    assert triage.resolve_backend(source_path=symlink_dir / "duchas_note.md") in {
        "local_systemone_zone_b",
        "local_gemma4",
        "offline_heuristic",
    }

    # Per-language T_lang tempering: gv/kw temps > 1.0 soften overconfident logits vs en.
    assert DEFAULT_LANG_TEMPERATURES["gv"] > DEFAULT_LANG_TEMPERATURES["en"]
    assert DEFAULT_LANG_TEMPERATURES["kw"] > DEFAULT_LANG_TEMPERATURES["en"]
    noul_policy = QuestionThresholdPolicy(kind="noul")
    _v_en, _c_en, probs_en, _e_en = triage.evaluate_certainty_and_gate(
        {"noul": 0.90}, noul_policy, iso_lang="en"
    )
    _v_gv, _c_gv, probs_gv, _e_gv = triage.evaluate_certainty_and_gate(
        {"noul": 0.90}, noul_policy, iso_lang="gv"
    )
    _v_kw, _c_kw, probs_kw, _e_kw = triage.evaluate_certainty_and_gate(
        {"noul": 0.90}, noul_policy, iso_lang="kw"
    )
    assert probs_kw["true"] < probs_en["true"]
    assert probs_gv["true"] < probs_en["true"]
