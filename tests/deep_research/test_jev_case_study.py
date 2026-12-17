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
    assert "gemini-decision-1" in prompt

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
