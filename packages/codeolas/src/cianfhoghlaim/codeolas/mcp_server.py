"""Códeolas stdio MCP server for Antigravity, Paseo (`agy acp`), and Gemini agents.

Supports both ``mcp >= 2.0`` (``mcp.server.mcpserver.MCPServer``) and
``mcp 1.x`` (``mcp.server.fastmcp.FastMCP``). Launch via ``uv run codeolas mcp``.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from . import index as coco_index
from . import mirror, store
from .catalog import load_catalog, select
from .models import SourceKind
from .sync import run_sync


def codeolas_search(
    query: str,
    scope: str = "docs",
    domain: str | None = None,
    repo_id: str | None = None,
    mode: str = "hybrid",
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Hybrid (vector + FTS RRF) search over Códeolas mirrored docs or cloned upstream repos."""
    rows = coco_index.search(
        query, scope=scope, domain=domain, repo_id=repo_id, limit=limit, mode=mode
    )
    return [
        {
            "source_id": r.get("source_id") or r.get("repo_id"),
            "domain": r.get("domain") or r.get("repo_id"),
            "title": r.get("title") or r.get("path"),
            "url": r.get("url") or r.get("path"),
            "score": round(float(r.get("score", 0.0)), 4),
            "snippet": (r.get("chunk_text") or "")[:400],
        }
        for r in rows
    ]


def codeolas_whats_new(days: float = 7.0, domain: str | None = None) -> list[dict[str, Any]]:
    """Return upstream releases, commits, and doc changes recorded in the last N days."""
    since = datetime.now(UTC) - timedelta(days=days)
    rows = store.changes_since(since)
    if domain:
        rows = [r for r in rows if r.get("domain") == domain]
    return [
        {
            "source_id": r.get("source_id"),
            "domain": r.get("domain"),
            "kind": r.get("kind"),
            "headline": r.get("headline"),
            "detected_at": str(r.get("detected_at")),
        }
        for r in rows
    ]


def codeolas_clipping_freshness() -> list[dict[str, Any]]:
    """Return freshness status for all Wikipedia pages with saved lineage/history clippings."""
    latest = store.latest_snapshots()
    out: list[dict[str, Any]] = []
    for s in load_catalog():
        if s.kind != SourceKind.WIKIPEDIA_PAGE or s.clipping is None:
            continue
        summ = (latest.get(s.id) or {}).get("summary") or {}
        edits = summ.get("edits_since_clipped") or []
        out.append(
            {
                "source_id": s.id,
                "title": s.title,
                "clipping": str(s.clipping),
                "clipped_at": summ.get("clipped_at"),
                "latest_revid": summ.get("revid"),
                "latest_rev_timestamp": summ.get("rev_timestamp"),
                "edited_since_clipped": bool(summ.get("edited_since_clipped")),
                "edit_count": len(edits),
                "url": (latest.get(s.id) or {}).get("url"),
            }
        )
    return out


def codeolas_sync(
    domain: str | None = None,
    ids: list[str] | None = None,
    index: bool = True,
) -> dict[str, Any]:
    """Run an on-demand incremental sync and targeted CocoIndex 1.4 component_selector update."""
    catalog = load_catalog()
    selected = select(catalog, domain=domain, ids=ids)
    res = run_sync(selected)
    indexed = 0
    if index:
        pruned = mirror.prune_mirror(catalog)
        changed = sorted(set(res.mirror_changed) | set(pruned))
        if changed:
            coco_index.index_docs(changed)
            indexed = len(changed)
    return {
        "checked": res.checked,
        "changes": len(res.changes),
        "errors": res.errors,
        "mirror_docs_indexed": indexed,
        "cloned_repos_updated": res.cloned_repos,
    }


def leabharlann_search(
    query: str,
    corpus: str | None = None,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Search indexed passages from the read-only `/Users/cianmacandeisigh/dev/leabharlann/` 6-corpus library."""
    from scripts.leabharlann.context_engine import search_leabharlann

    return search_leabharlann(query, corpus=corpus, limit=limit)


def leabharlann_brief(corpus: str = "gemini_deep_research") -> str:
    """Read the compiled sanitized Repository Context Brief for a leabharlann corpus."""
    from .paths import repo_root

    mapping = {
        "gemini_deep_research": "gemini_deep_research_brief.md",
        "zotero": "zotero_methods_brief.md",
        "ollscoil_na_gaillimhe": "uog_curriculum_map_brief.md",
        "gaeilge": "gaeilge_corpus_brief.md",
        "aigne": "aigne_pedagogy_brief.md",
        "mata": "mata_engineering_canon_brief.md",
    }
    fname = mapping.get(corpus, f"{corpus}_brief.md")
    p = repo_root() / "docs" / "research" / "leabharlann_briefs" / fname
    if not p.is_file():
        return f"Brief not found for {corpus!r}; run `mise run leabharlann:briefs`."
    return p.read_text(encoding="utf-8")


def codeolas_recent_articles(
    source_id: str | None = None,
    domain: str | None = None,
    query: str | None = None,
    limit: int = 12,
) -> list[dict[str, Any]]:
    """Return recently scraped blog posts, research releases, policing bulletins, or gov publications."""
    rows = store.recent_articles(source_id=source_id, domain=domain, query=query, limit=limit)
    return [
        {
            "article_id": r.get("article_id"),
            "source_id": r.get("source_id"),
            "domain": r.get("domain"),
            "sruth_vertical": r.get("sruth_vertical"),
            "title": r.get("title"),
            "url": r.get("url"),
            "published_at": r.get("published_at"),
            "summary": (r.get("summary") or "")[:320],
        }
        for r in rows
    ]


def codeolas_context_brief(
    query: str,
    domain: str | None = None,
    limit: int = 6,
) -> str:
    """Compile a concise Markdown Context Engineering Brief from scraped articles & LanceDB chunks."""
    articles = store.recent_articles(domain=domain, query=query, limit=limit)
    hits = codeolas_search(query, scope="docs", domain=domain, limit=limit)
    lines = [f"# Códeolas Upstream Context Brief: {query}", ""]
    if articles:
        lines.append("## Matching Scraped Articles (`codeolas.articles`)")
        for a in articles:
            lines.append(
                f"- **[{a.get('source_id')}] {a.get('title')}** ({a.get('published_at') or 'undated'}) — {a.get('url')}"
            )
            if a.get("summary"):
                lines.append(f"  > {str(a['summary'])[:240]}")
        lines.append("")
    if hits:
        lines.append("## Semantic & FTS Chunks (`codeolas_chunks`)")
        for h in hits:
            lines.append(f"- **[{h.get('source_id')}] {h.get('title')}** (score={h.get('score')}): {h.get('snippet')}")
    if not articles and not hits:
        lines.append("No matching upstream articles or chunks indexed yet. Run `mise run codeolas:sync`.")
    return "\n".join(lines)


def deep_research_search(
    query: str,
    category: str | None = None,
    quadrant: str | None = None,
    zone: str = "PUBLIC",
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Search hydrated Deep Research chunks in LanceDB (fail-closed to zone='PUBLIC' by default)."""
    import lancedb

    from .paths import repo_root

    lance_dir = repo_root() / "stedding" / "lakehouse" / "lancedb"
    if not lance_dir.exists():
        return []
    db = lancedb.connect(str(lance_dir))
    if "deep_research_chunks" not in db.list_tables().tables if hasattr(db, "list_tables") else False:
        try:
            tbl = db.open_table("deep_research_chunks")
        except Exception:
            return []
    else:
        tbl = db.open_table("deep_research_chunks")

    hits = tbl.search(query, query_type="fts").limit(max(limit * 4, 24)).to_list()
    out: list[dict[str, Any]] = []
    for h in hits:
        h_zone = str(h.get("clearance_zone") or "PRIVATE_VAULT")
        if zone.upper() == "PUBLIC" and h_zone != "PUBLIC":
            continue
        if category and str(h.get("category") or "") != category:
            continue
        if quadrant and str(h.get("primary_quadrant") or "") != quadrant:
            continue
        out.append(
            {
                "file_name": h.get("file_name"),
                "gdrive_doc_id": h.get("gdrive_doc_id", ""),
                "category": h.get("category", ""),
                "primary_quadrant": h.get("primary_quadrant", ""),
                "clearance_zone": h_zone,
                "heading_path": h.get("heading_path", ""),
                "snippet": (h.get("text") or "")[:380],
            }
        )
        if len(out) >= limit:
            break
    return out


def deep_research_context_packet(
    doc_id_or_slug: str,
    task_prompt: str | None = None,
    query: str | None = None,
) -> dict[str, Any]:
    """Return a citation-anchored DeepResearchContextPacket (work items, citations, compiled /plan) by Doc ID or slug."""
    from agents.antigravity_sdk.deep_research_context import (
        build_grounded_antigravity_prompt,
        load_deep_research_context,
    )

    packet = load_deep_research_context(doc_id_or_slug, query=query)
    payload: dict[str, Any] = packet.to_dict()
    if task_prompt:
        payload["grounded_prompt"] = build_grounded_antigravity_prompt(packet, task_prompt)
    return payload


def deep_research_queue_status(ttl_days: int = 14) -> dict[str, Any]:
    """Return READY vs DEDUP_SKIP IaC Deep Research prompts and 24h/30d tier budget utilization."""
    from scripts.deep_research.dispatch_registry import (
        compute_budget_summary,
        open_registry_con,
        should_dispatch,
    )
    from scripts.deep_research.iac_queue import (
        DEFAULT_PROMPTS_DIR,
        iter_prompt_files,
        verify_prompt_file,
    )

    queue: list[dict[str, Any]] = []
    con = open_registry_con()
    try:
        for path in iter_prompt_files(DEFAULT_PROMPTS_DIR):
            info = verify_prompt_file(path)
            ready = should_dispatch(con, prompt_sha256=info["prompt_sha256"], ttl_days=ttl_days)
            queue.append(
                {
                    "prompt_id": info["prompt_id"],
                    "status": "READY" if ready else "DEDUP_SKIP",
                    "gap_kind": info["gap_kind"],
                    "target_surface": info["target_surface"],
                    "file": info["file"],
                }
            )
        budget = compute_budget_summary(con)
    finally:
        con.close()
    return {"queue": queue, "budget": budget}


def deep_research_propose_followup(
    target_surface: str,
    gap_summary: str,
    title: str | None = None,
    write_iac_file: bool = False,
) -> dict[str, Any]:
    """Generate an egress-verified, deduplicated PUBLIC_REPO_ONLY Deep Research follow-up prompt."""
    from scripts.deep_research.recursive_prompt_generator import propose_followup_prompt

    return propose_followup_prompt(
        target_surface=target_surface,
        gap_summary=gap_summary,
        title=title,
        write_file=write_iac_file,
    )


TOOLS = (
    codeolas_search,
    codeolas_whats_new,
    codeolas_recent_articles,
    codeolas_context_brief,
    codeolas_clipping_freshness,
    codeolas_sync,
    leabharlann_search,
    leabharlann_brief,
    deep_research_search,
    deep_research_context_packet,
    deep_research_queue_status,
    deep_research_propose_followup,
)


def list_tool_names() -> list[str]:
    return [fn.__name__ for fn in TOOLS]


def build_server() -> Any:
    try:
        from mcp.server.mcpserver import MCPServer as _Server  # mcp >= 2.0
    except ImportError:
        from mcp.server.fastmcp import FastMCP as _Server  # type: ignore[no-redef]

    server = _Server("codeolas")
    for fn in TOOLS:
        server.tool()(fn)
    return server


def run_stdio() -> int:
    server = build_server()
    server.run(transport="stdio")
    return 0


__all__ = [
    "TOOLS",
    "build_server",
    "codeolas_clipping_freshness",
    "codeolas_search",
    "codeolas_sync",
    "codeolas_whats_new",
    "deep_research_context_packet",
    "deep_research_propose_followup",
    "deep_research_queue_status",
    "deep_research_search",
    "list_tool_names",
    "run_stdio",
]
