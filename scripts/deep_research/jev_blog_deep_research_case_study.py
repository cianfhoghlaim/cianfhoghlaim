#!/usr/bin/env python3
"""End-to-End Case Study: MotherDuck `Jev` (`prompt_jev()`) Blog -> AI Ultra Deep Research -> Verified Lakehouse.

Executes the closed-loop Context Engineering workflow:
  1. Queries scraped MotherDuck blog articles (`codeolas.articles` / `blog.motherduck`)
     for **Jev** (`prompt_jev()`, TypeSafe AI System-1 decision model) & related
     MotherDuck data-intelligence posts.
  2. Synthesizes a high-precision **AI Ultra Gemini Deep Research Prompt** saved to
     `stedding/deep_research/prompts/motherduck_jev_system1_lakehouse_prompt.md`.
  3. Optionally triggers programmatic `InteractionsDeepResearchClient`
     (`deep-research-preview-04-2026`) via `--execute-api` OR verifies an existing
     exported Deep Research report (`--verify-file`).
  4. Runs deterministic **Ground-Truth & Citation Verification** (`verify_research_findings`)
     against `GEMINI.md` guardrails and `codeolas.articles`, then runs a live
     `System1DecisionTriage` pass over hydrated `codeolas.articles` rows and emits
     the verified Context Intelligence Brief + SQL pushdown blueprint.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cianfhoghlaim.dlt_common.project_taxonomy import detect_retired_references  # noqa: E402
from cianfhoghlaim.dlt_common.system1_decision_triage import (  # noqa: E402
    System1DecisionTriage,
    build_motherduck_prompt_jev_sql,
)

DEFAULT_OUTPUT_DIR = REPO_ROOT / "stedding" / "deep_research" / "case_studies" / "motherduck_jev"
DEFAULT_PROMPT_PATH = (
    REPO_ROOT / "stedding" / "deep_research" / "prompts" / "motherduck_jev_system1_lakehouse_prompt.md"
)

_URL_RE = re.compile(r"https?://[^\s\)\]>\"']+")


def extract_jev_blog_signals(articles: list[dict[str, Any]]) -> dict[str, Any]:
    """Extract Jev (`prompt_jev`) signals and matching MotherDuck articles."""
    jev_articles = [
        a
        for a in articles
        if any(
            kw in f"{a.get('title', '')} {a.get('summary', '')} {a.get('content', '')}".lower()
            for kw in ("jev", "prompt_jev", "typesafe", "system 1", "data intelligence")
        )
    ]
    selected = jev_articles or articles[:5]
    return {
        "total_motherduck_articles_scanned": len(articles),
        "jev_or_ai_matched_count": len(jev_articles),
        "matched_articles": [
            {
                "article_id": a.get("article_id"),
                "title": a.get("title"),
                "url": a.get("url"),
                "published_at": a.get("published_at"),
                "summary": (a.get("summary") or "")[:320],
            }
            for a in selected[:8]
        ],
        "canonical_primitives": {
            "sql_function": "prompt_jev(text_col, questions := { ... })  # multi-question single-pass billing",
            "colab_extension": "querio_jev (signed DuckDB 1.5.5 community extension; SET jev_model = 'jev-1.16.0'; persistent Drive TSV cache)",
            "vendor": "TypeSafe AI (jev-1.16.0 LTSafe, 24-mo guaranteed lifespan thru Dec 2028) & Google DeepMind (gemini-decision-2 v1beta)",
            "paradigm": "System-1 closed-set decision & calibrated probability scoring (tri-band noul <=0.30 / >=0.70, Companion Noul guard, choice/score)",
            "zone_b_local": "LOCAL_SYSTEM1_URL=http://127.0.0.1:8892/v1/systemone (Ollama pplx-decider-flash / MLX kev.serve -> local_gemma4 :8888)",
            "benchmark_profile": "~100k rows classified in 40-80s at ~1% of frontier generative LLM cost ($0.021/1M promo thru Dec 31 2026 -> $0.042/1M std)",
        },
    }


def synthesize_ai_ultra_deep_research_prompt(signals: dict[str, Any]) -> str:
    """Compile a structured Gemini AI Ultra Deep Research prompt grounded in MotherDuck Jev."""
    refs = "\n".join(
        f"- {a['title']} ({a.get('published_at') or 'recent'}): {a['url']}"
        for a in signals.get("matched_articles", [])
    ) or "- https://motherduck.com/blog/ (MotherDuck Jev / prompt_jev announcements)"

    return f"""# Gemini AI Ultra Deep Research Prompt — System-1 Decision Models (`prompt_jev`) for Multimodal DuckLake + LanceDB Lakehouses

## Context Grounded from Scraped MotherDuck Blog Posts
{refs}

## Core Research Mandate
Conduct an exhaustive, primary-source engineering investigation into **System-1 closed-set decision models inside SQL & multimodal lakehouses**, comparing:
1. **TypeSafe AI `jev-1.16.0` (LTSafe) via MotherDuck `prompt_jev()` & DuckDB `querio_jev`**: Exact multi-question `questions := {{...}}` single-pass SQL syntax (`noul`, `choice`, `score`, `box`), **Companion Noul** OOD guard, `querio_jev` persistent Google Drive TSV cache (`SET jev_model = 'jev-1.16.0'`), batch throughput (100k-row benchmarks), pricing model (`$0.021/1M` promo thru Dec 31 2026 UTC -> `$0.042/1M`), and DuckLake 1.0 materialization (`DATA_INLINING_ROW_LIMIT`, `ducklake_flush_inlined_data`).
2. **Google DeepMind `gemini-decision-2` (`POST /v1beta/decisions`, `GeminiDecisionsClassifier` / `google-genai` 3.2+)**: Native PDF/image/audio/video/text (262,144 ctx, up to 1,000 q/call, `$0.10/1M` input, zero output fees), `[0, 1]` `noul` bounds, spread-aware `score` confidence, and integration inside Google ADK 2.16+ and Antigravity SDK workflows.
3. **Sovereign Local Edge Tier (Zone-B `stedding/` Air-Gapped Vaults)**: Local `/v1/systemone` endpoint at `LOCAL_SYSTEM1_URL=http://127.0.0.1:8892/v1/systemone` (Apache-2.0 Ollama `pplx-decider-flash` 4B / MLX `kev.serve` / `laya-mlx` 322M multilingual) escalating solely to local Unsloth Studio Gemma 4 (`:8888/v1`), with symlink-resolved `is_zone_b_private()` zero-egress enforcement.
4. **System-1 → System-2 Escalation Architecture for `cianfhoghlaim`**:
   - Pre-filter 100k+ rows across DuckLake + LanceDB (`codeolas.articles`, BIEP curriculum chunks, `gov.ie`/PSNI/Garda bulletins, and 5,003+ ROI PDF pages) using **primitive-specific tri-band routing** (`noul`: `p <= 0.30` auto-NO, `p >= 0.70` auto-YES, `0.30 < p < 0.70` escalate; `choice`: spread confidence + `min_action_prob` + **Companion Noul**), plus per-language Celtic temperature scaling (`ga`, `gd`, `cy`, `br`, `gv`, `kw`).
   - Escalate only ambiguous rows to System-2 Pydantic v2 + Gemini 4 Carbon/Neon (Zone-A) or `local_gemma4 :8888` (Zone-B).
   - Produce a concrete DuckDB/MotherDuck SQL + Python `dlt` + CocoIndex 1.4 blueprint and identify any anti-patterns or licensing constraints.

## Required Deliverables
- Primary-source citations only (MotherDuck docs/blog, TypeSafe AI docs, `ai.google.dev`, DuckDB/DuckLake docs, LanceDB docs).
- Reproducible benchmark & cost comparison table (per 100k rows).
- Concrete escalation threshold tuning guidance (`noul` / `choice` / `score`).
"""


_STALE_SYSTEM1_MODELS: tuple[str, ...] = (
    "von-395m",
    "alibaba-decision-model-preview",
    "gemini-decision-1",
)


def verify_research_findings(
    markdown_text: str,
    *,
    known_source_urls: set[str] | None = None,
) -> dict[str, Any]:
    """Verify a Deep Research output against GEMINI.md guardrails, citations, and Jev/Google-first invariants."""
    urls = sorted(set(_URL_RE.findall(markdown_text)))
    retired = detect_retired_references(markdown_text)
    low = markdown_text.lower()
    stale_model_warnings = [m for m in _STALE_SYSTEM1_MODELS if m in low]

    required_concepts = {
        "prompt_jev": "prompt_jev" in low or "jev" in low,
        "system1_closed_set": any(k in low for k in ("noul", "choice", "score", "system 1", "system-1", "closed-set")),
        "ducklake_or_motherduck": "ducklake" in low or "motherduck" in low,
        "lancedb_or_multimodal": "lancedb" in low or "multimodal" in low,
        "google_first_gemini_or_gemma": any(k in low for k in ("gemini", "gemma", "adk", "antigravity")),
    }
    known_overlap = sorted(u for u in urls if known_source_urls and u in known_source_urls)
    passed = all(required_concepts.values()) and len(retired) == 0

    return {
        "verified_at": datetime.now(UTC).isoformat(),
        "passed": passed,
        "concept_coverage": required_concepts,
        "retired_reference_count": len(retired),
        "retired_references": [r.to_dict() for r in retired],
        "stale_model_warning_count": len(stale_model_warnings),
        "stale_model_warnings": stale_model_warnings,
        "citation_count": len(urls),
        "citations_matching_codeolas_mirror": len(known_overlap),
        "sample_citations": urls[:10],
    }


def run_jev_case_study(
    *,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    prompt_path: Path = DEFAULT_PROMPT_PATH,
    execute_api: bool = False,
    verify_file: Path | None = None,
) -> dict[str, Any]:
    """Run the full MotherDuck Jev -> Deep Research Prompt -> Verification -> System-1 Triage loop."""
    from cianfhoghlaim.codeolas import store as codeolas_store

    output_dir.mkdir(parents=True, exist_ok=True)
    prompt_path.parent.mkdir(parents=True, exist_ok=True)

    md_articles = codeolas_store.recent_articles(source_id="blog.motherduck", limit=25)
    all_articles = codeolas_store.recent_articles(limit=40)
    signals = extract_jev_blog_signals(md_articles)

    prompt_md = synthesize_ai_ultra_deep_research_prompt(signals)
    prompt_path.write_text(prompt_md, encoding="utf-8")

    # Programmatic Interactions API run (dry-run unless --execute-api is explicitly passed)
    api_result_dict: dict[str, Any] = {"mode": "prompt_only"}
    if execute_api:
        from cianfhoghlaim.model_registry.google_ai_primitives import (
            InteractionsDeepResearchClient,
        )

        client = InteractionsDeepResearchClient()
        res = client.run(
            prompt_md,
            output_path=output_dir / "deep_research_output.md",
            dry_run=False,
        )
        api_result_dict = res.__dict__

    # Verify either a user-supplied/API-generated Deep Research report or the synthesized brief
    text_to_verify = (
        verify_file.read_text(encoding="utf-8", errors="replace")
        if verify_file and verify_file.is_file()
        else prompt_md
    )
    known_urls = {str(a.get("url")) for a in all_articles if a.get("url")}
    verification = verify_research_findings(text_to_verify, known_source_urls=known_urls)
    (output_dir / "verification_report.json").write_text(
        json.dumps(verification, indent=2), encoding="utf-8"
    )

    # Demonstrate 3-tier System-1 Triage on hydrated codeolas.articles + emit MotherDuck prompt_jev SQL
    sample_rows = all_articles[:12] or [
        {
            "article_id": "synthetic_jev_demo",
            "title": "Introducing Jev (prompt_jev) in MotherDuck for 100k-row System-1 SQL Classification",
            "summary": "TypeSafe AI Jev supports noul, choice, and score inside DuckDB and DuckLake.",
        }
    ]
    triage = System1DecisionTriage()
    decisions = triage.triage_rows(sample_rows, dry_run=True)
    sql_blueprint = build_motherduck_prompt_jev_sql(
        table_name="md:cianfhoghlaim.codeolas.articles",
        id_column="article_id",
        text_column="concat(title, ' — ', coalesce(summary, ''))",
        prompt="Classify this upstream article for Cianfhoghlaim multimodal lakehouse engineering priority",
        mode="choice",
        choices=["high_priority_engineering", "domain_intelligence", "background"],
        limit=1000,
    )
    (output_dir / "motherduck_prompt_jev_triage.sql").write_text(sql_blueprint, encoding="utf-8")

    summary = {
        "signals": signals,
        "prompt_path": str(prompt_path),
        "api_run": api_result_dict,
        "verification": verification,
        "sql_blueprint_path": str(output_dir / "motherduck_prompt_jev_triage.sql"),
        "triage_sample_count": len(decisions),
        "triage_escalated_to_system2": sum(1 for d in decisions if d.escalate_to_system2),
        "triage_decisions": [d.to_dict() for d in decisions[:6]],
    }
    (output_dir / "case_study_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MotherDuck Jev -> AI Ultra Deep Research -> Verified Lakehouse Case Study")
    parser.add_argument("--execute-api", action="store_true", help="Invoke live InteractionsDeepResearchClient (requires GEMINI_API_KEY)")
    parser.add_argument("--verify-file", default=None, help="Optional exported Deep Research Markdown file to verify")
    args = parser.parse_args(argv)

    summary = run_jev_case_study(
        execute_api=args.execute_api,
        verify_file=Path(args.verify_file) if args.verify_file else None,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
