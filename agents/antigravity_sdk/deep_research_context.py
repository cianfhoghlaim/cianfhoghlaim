"""Google Antigravity SDK & `google-genai` 3.x Grounded Deep Research Context Bridge.

Connects hydrated Google Docs Deep Research records in the local lakehouse
(`stedding/lakehouse/cianfhoghlaim_research.duckdb` + `stedding/lakehouse/lancedb`)
directly into :class:`agents.antigravity_sdk.AntigravityBridge` (`google.antigravity`
or `agy` CLI) so coding sessions can reason over verified research outputs with
full provenance (`gdrive_doc_id`, `gdrive_url`, citations, and compiled plans).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from agents.antigravity_sdk.sdk_bridge import (
    AntigravityAgentResult,
    AntigravityBridge,
)
from scripts.deep_research.gdrive_sync import extract_doc_id_from_url

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RESEARCH_DUCKDB = REPO_ROOT / "stedding" / "lakehouse" / "cianfhoghlaim_research.duckdb"
DEFAULT_LANCEDB_DIR = REPO_ROOT / "stedding" / "lakehouse" / "lancedb"
DEFAULT_COMPILED_PLANS_DIR = REPO_ROOT / "stedding" / "deep_research" / "compiled_plans"


@dataclass(frozen=True)
class DeepResearchContextPacket:
    """Grounded research context bundle extracted from DuckDB + LanceDB."""

    doc_id: str
    slug: str
    title: str
    file_name: str
    gdrive_url: str
    primary_quadrant: str
    research_intent: str
    reconciled_epic_id: str
    requires_code_change: bool
    compiled_plan_path: str | None = None
    work_items: list[dict[str, Any]] = field(default_factory=list)
    top_citations: list[dict[str, Any]] = field(default_factory=list)
    top_chunks: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_deep_research_context(
    doc_url_or_id: str,
    *,
    query: str | None = None,
    limit: int = 5,
    duckdb_path: Path = DEFAULT_RESEARCH_DUCKDB,
    lancedb_dir: Path = DEFAULT_LANCEDB_DIR,
    compiled_plans_dir: Path = DEFAULT_COMPILED_PLANS_DIR,
    dataset_name: str = "deep_research",
) -> DeepResearchContextPacket:
    """Load hydrated DuckDB metadata, work items, citations, and LanceDB snippets for a Google Doc URL/ID or local slug."""
    import duckdb

    raw_ref = doc_url_or_id.strip()
    is_slug_lookup = False
    try:
        doc_id = extract_doc_id_from_url(raw_ref)
        short_id = doc_id[:10]
        gdrive_url = f"https://docs.google.com/document/d/{doc_id}/edit"
    except ValueError:
        doc_id = raw_ref
        short_id = raw_ref
        gdrive_url = ""
        is_slug_lookup = True

    slug = raw_ref if is_slug_lookup else ""
    title = doc_id
    file_name = ""
    primary_quadrant = "unknown"
    research_intent = "unknown"
    reconciled_epic_id = ""
    requires_code_change = False
    work_items: list[dict[str, Any]] = []
    top_citations: list[dict[str, Any]] = []

    if duckdb_path.is_file():
        with duckdb.connect(str(duckdb_path), read_only=True) as con:
            cols = {
                r[0]
                for r in con.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema = ? AND table_name = 'deep_research_documents'",
                    [dataset_name],
                ).fetchall()
            }
            has_gdrive_col = "gdrive_doc_id" in cols
            if has_gdrive_col:
                row = con.execute(
                    f"""
                    SELECT document_id, slug, file_name, title, primary_quadrant,
                           research_intent, reconciled_epic_id, requires_code_change,
                           gdrive_url
                    FROM {dataset_name}.deep_research_documents
                    WHERE gdrive_doc_id = ? OR slug = ? OR file_name LIKE ?
                    ORDER BY document_id DESC
                    LIMIT 1
                    """,
                    [doc_id, raw_ref, f"%{short_id}%"],
                ).fetchone()
            else:
                row = con.execute(
                    f"""
                    SELECT document_id, slug, file_name, title, primary_quadrant,
                           research_intent, reconciled_epic_id, requires_code_change,
                           '' AS gdrive_url
                    FROM {dataset_name}.deep_research_documents
                    WHERE slug = ? OR file_name LIKE ?
                    ORDER BY document_id DESC
                    LIMIT 1
                    """,
                    [raw_ref, f"%{short_id}%"],
                ).fetchone()

            if row is not None:
                (
                    internal_doc_id,
                    slug,
                    file_name,
                    title,
                    primary_quadrant,
                    research_intent,
                    reconciled_epic_id,
                    requires_code_change,
                    db_gdrive_url,
                ) = row
                if db_gdrive_url:
                    gdrive_url = str(db_gdrive_url)

                wi_rows = con.execute(
                    f"""
                    SELECT title, component_layer, requires_code_change, rationale
                    FROM {dataset_name}.deep_research_work_items
                    WHERE document_id = ?
                    LIMIT 8
                    """,
                    [internal_doc_id],
                ).fetchall()
                work_items = [
                    {
                        "title": r[0],
                        "component_layer": r[1],
                        "requires_code_change": bool(r[2]),
                        "rationale": r[3],
                    }
                    for r in wi_rows
                ]

                cite_rows = con.execute(
                    f"""
                    SELECT url, domain_host, is_official_gov_or_statute
                    FROM {dataset_name}.deep_research_citations
                    WHERE document_id = ?
                    LIMIT 12
                    """,
                    [internal_doc_id],
                ).fetchall()
                top_citations = [
                    {
                        "url": r[0],
                        "domain": r[1],
                        "is_official_source": bool(r[2]),
                    }
                    for r in cite_rows
                ]

    top_chunks: list[dict[str, Any]] = []
    if lancedb_dir.exists():
        try:
            import lancedb

            db = lancedb.connect(str(lancedb_dir))
            if "deep_research_chunks" in db.table_names():
                tbl = db.open_table("deep_research_chunks")
                search_text = query or title
                hits = tbl.search(search_text, query_type="fts").limit(max(limit * 3, 15)).to_list()
                filtered = [
                    h
                    for h in hits
                    if (h.get("gdrive_doc_id") == doc_id)
                    or (file_name and h.get("file_name") == file_name)
                    or (short_id in str(h.get("file_name") or ""))
                ]
                for h in (filtered or hits)[:limit]:
                    top_chunks.append(
                        {
                            "file_name": h.get("file_name"),
                            "heading_path": h.get("heading_path", ""),
                            "snippet": (h.get("text") or "")[:450],
                        }
                    )
        except Exception:
            pass

    compiled_plan_path: str | None = None
    if slug:
        for candidate in (
            compiled_plans_dir / slug / "plan.md",
            compiled_plans_dir / slug / "context_brief.md",
        ):
            if candidate.is_file():
                compiled_plan_path = str(candidate)
                break

    return DeepResearchContextPacket(
        doc_id=doc_id,
        slug=slug,
        title=title,
        file_name=file_name,
        gdrive_url=gdrive_url,
        primary_quadrant=primary_quadrant,
        research_intent=research_intent,
        reconciled_epic_id=reconciled_epic_id,
        requires_code_change=bool(requires_code_change),
        compiled_plan_path=compiled_plan_path,
        work_items=work_items,
        top_citations=top_citations,
        top_chunks=top_chunks,
    )


def build_grounded_antigravity_prompt(
    packet: DeepResearchContextPacket,
    task_prompt: str,
) -> str:
    """Format a citation-anchored prompt for Gemini 4 / Antigravity SDK runs."""
    lines = [
        "# Grounded Deep Research Context",
        f"- **Title**: {packet.title}",
        f"- **Google Doc ID**: `{packet.doc_id}` ({packet.gdrive_url})",
        f"- **Quadrant / Epic**: `{packet.primary_quadrant}` / `{packet.reconciled_epic_id}` ({packet.research_intent})",
    ]
    if packet.compiled_plan_path:
        lines.append(f"- **Compiled Plan**: `{packet.compiled_plan_path}`")
    if packet.work_items:
        lines.append("\n## Extracted Work Items")
        for wi in packet.work_items[:6]:
            lines.append(f"- [{wi['component_layer']}] {wi['title']}")
    if packet.top_chunks:
        lines.append("\n## Hydrated Lakehouse Excerpts")
        for idx, ch in enumerate(packet.top_chunks[:5], start=1):
            heading = ch.get("heading_path") or f"Excerpt {idx}"
            lines.append(f"### {heading}\n{ch['snippet']}")
    if packet.top_citations:
        lines.append("\n## Key Citations")
        for c in packet.top_citations[:8]:
            lines.append(f"- {c['url']}")
    lines.append(f"\n# Task\n{task_prompt}")
    return "\n".join(lines)


async def run_grounded_antigravity_task(
    doc_url_or_id: str,
    task_prompt: str,
    *,
    role: str = "default",
    query: str | None = None,
    dry_run: bool = False,
    duckdb_path: Path = DEFAULT_RESEARCH_DUCKDB,
    lancedb_dir: Path = DEFAULT_LANCEDB_DIR,
) -> AntigravityAgentResult:
    """Run an AntigravityBridge task grounded in a hydrated Google Docs Deep Research packet."""
    packet = load_deep_research_context(
        doc_url_or_id,
        query=query,
        duckdb_path=duckdb_path,
        lancedb_dir=lancedb_dir,
    )
    grounded_prompt = build_grounded_antigravity_prompt(packet, task_prompt)
    bridge = AntigravityBridge.from_registry(role=role, workspace_root=REPO_ROOT)

    if dry_run:
        return AntigravityAgentResult(
            agent_name=bridge.name,
            model=bridge.config.resolved_model,
            output=grounded_prompt,
            backend="dry-run",
            raw={"context_packet": packet.to_dict()},
        )

    return await bridge.run(grounded_prompt)


__all__ = [
    "DeepResearchContextPacket",
    "build_grounded_antigravity_prompt",
    "load_deep_research_context",
    "run_grounded_antigravity_task",
]
