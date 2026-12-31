#!/usr/bin/env python3
"""Read-only Leabharlann 6-Corpus Context Engine (DuckDB + LanceDB FTS + Context Briefs).

Strictly read-only on `/Users/cianmacandeisigh/dev/leabharlann/`.
Enforces `leabharlann_policy.py` so `airgapped_vault` (`law/`, `medical/`,
`aigne/neurogenesis/`) NEVER enters shared DuckDB/LanceDB or Git-tracked briefs.

Subcommands:
  ingest          Extract metadata + section chunks into `stedding/lakehouse/leabharlann.duckdb`
                  and BM25 FTS LanceDB table `leabharlann_chunks`
  compile-briefs  Generate sanitized Repository Context Briefs in `docs/research/leabharlann_briefs/`
  search          Fast BM25 FTS query over `leabharlann_chunks`
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cianfhoghlaim.dlt_common.leabharlann_policy import (  # noqa: E402
    assert_outside_leabharlann,
    classify_leabharlann_path,
    resolve_leabharlann_root,
)
from cocoindex_flows.local.leabharlann_corpora import (  # noqa: E402
    LEABHARLANN_CORPORA,
    discover_documents,
    extract_document_text,
)

DEFAULT_DUCKDB = REPO_ROOT / "stedding" / "lakehouse" / "leabharlann_index.duckdb"
DEFAULT_LANCEDB = REPO_ROOT / "stedding" / "lakehouse" / "lancedb"
DEFAULT_BRIEFS_DIR = REPO_ROOT / "docs" / "research" / "leabharlann_briefs"


def _chunk_text(text: str, size: int = 1200, overlap: int = 150) -> list[str]:
    clean = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not clean:
        return []
    out: list[str] = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + size)
        out.append(clean[start:end].strip())
        if end >= len(clean):
            break
        start = max(start + 1, end - overlap)
    return out


def _first_meaningful_summary(text: str, max_len: int = 240) -> str:
    for para in re.split(r"\n\s*\n", text):
        p = re.sub(r"\s+", " ", para).strip()
        if len(p) >= 40:
            return p[:max_len] + ("…" if len(p) > max_len else "")
    return re.sub(r"\s+", " ", text).strip()[:max_len]


def ingest_corpora(
    *,
    corpora: list[str] | None = None,
    duckdb_path: Path = DEFAULT_DUCKDB,
    lancedb_dir: Path = DEFAULT_LANCEDB,
    max_per_corpus: int | None = None,
    max_chars_per_doc: int = 24_000,
) -> dict[str, Any]:
    import duckdb
    import lancedb

    assert_outside_leabharlann(duckdb_path)
    assert_outside_leabharlann(lancedb_dir)
    root = resolve_leabharlann_root()
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    lancedb_dir.mkdir(parents=True, exist_ok=True)

    wanted = set(corpora) if corpora else {c.slug for c in LEABHARLANN_CORPORA}
    selected = [c for c in LEABHARLANN_CORPORA if c.slug in wanted]

    doc_rows: list[tuple[Any, ...]] = []
    chunk_rows: list[dict[str, Any]] = []
    skipped_airgapped = 0
    per_corpus_counts: dict[str, int] = {}

    for corpus in selected:
        all_files = discover_documents(corpus, root=root, include_airgapped=False)
        if max_per_corpus is not None:
            all_files = all_files[:max_per_corpus]
        per_corpus_counts[corpus.slug] = len(all_files)
        for p in all_files:
            cls = classify_leabharlann_path(p, root)
            if cls.tier == "airgapped_vault":
                skipped_airgapped += 1
                continue
            stat = p.stat()
            doc_id = hashlib.sha256(cls.rel_path.encode("utf-8")).hexdigest()[:24]
            text = extract_document_text(p, max_chars=max_chars_per_doc)
            excerpt = _first_meaningful_summary(text) if cls.tier == "public_context" else ""
            doc_rows.append(
                (
                    doc_id,
                    cls.corpus,
                    cls.rel_path,
                    p.name,
                    p.suffix.lower(),
                    stat.st_size,
                    cls.tier,
                    cls.allow_public_brief,
                    cls.target_quadrant,
                    len(text),
                    excerpt,
                    datetime.now(UTC).isoformat(),
                )
            )
            for idx, chunk in enumerate(_chunk_text(text)[:20]):
                chunk_rows.append(
                    {
                        "chunk_id": f"{doc_id}_{idx}",
                        "doc_id": doc_id,
                        "corpus_slug": cls.corpus,
                        "rel_path": cls.rel_path,
                        "filename": p.name,
                        "tier": cls.tier,
                        "target_quadrant": cls.target_quadrant,
                        "chunk_index": idx,
                        "text": chunk,
                    }
                )

    with duckdb.connect(str(duckdb_path)) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS leabharlann")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS leabharlann.documents (
                doc_id VARCHAR PRIMARY KEY,
                corpus_slug VARCHAR,
                rel_path VARCHAR,
                filename VARCHAR,
                ext VARCHAR,
                size_bytes BIGINT,
                tier VARCHAR,
                allow_public_brief BOOLEAN,
                target_quadrant VARCHAR,
                extracted_chars BIGINT,
                public_excerpt VARCHAR,
                ingested_at VARCHAR
            )
            """
        )
        if doc_rows:
            con.executemany(
                """
                INSERT OR REPLACE INTO leabharlann.documents VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                doc_rows,
            )

    if chunk_rows:
        db = lancedb.connect(str(lancedb_dir))
        tbl = db.create_table("leabharlann_chunks", data=chunk_rows, mode="overwrite")
        tbl.create_fts_index("text", replace=True)

    return {
        "leabharlann_root": str(root),
        "documents_ingested": len(doc_rows),
        "chunks_indexed": len(chunk_rows),
        "skipped_airgapped": skipped_airgapped,
        "per_corpus": per_corpus_counts,
        "duckdb_path": str(duckdb_path),
    }


def compile_briefs(
    *,
    duckdb_path: Path = DEFAULT_DUCKDB,
    output_dir: Path = DEFAULT_BRIEFS_DIR,
) -> list[str]:
    """Generate 6 sanitized Repository Context Briefs (zero copyrighted dumps, zero air-gapped vault data)."""
    import duckdb

    assert_outside_leabharlann(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if not duckdb_path.is_file():
        raise FileNotFoundError(f"Run `leabharlann:ingest` first; missing {duckdb_path}")

    with duckdb.connect(str(duckdb_path), read_only=True) as con:
        rows = con.execute(
            """
            SELECT corpus_slug, rel_path, filename, ext, size_bytes, tier,
                   target_quadrant, extracted_chars, public_excerpt
            FROM leabharlann.documents
            WHERE allow_public_brief = TRUE AND tier != 'airgapped_vault'
            ORDER BY corpus_slug, rel_path
            """
        ).fetchall()

    by_corpus: dict[str, list[tuple[Any, ...]]] = defaultdict(list)
    for r in rows:
        by_corpus[r[0]].append(r)

    brief_specs = {
        "gemini_deep_research": (
            "gemini_deep_research_brief.md",
            "Gemini Deep Research (Technology & Culture/Lineage)",
            "Informs BIEP exam-paper analysis, Códeolas/CocoIndex optimization, Túatha Goidelic-Brythonic lore, and Croilar lineage. (`law/`, `medical/`, and `politics/` are excluded by privacy policy.)",
        ),
        "zotero": (
            "zotero_methods_brief.md",
            "Zotero Academic Literature Index",
            "Informs Irish low-resource LLM fine-tuning (`sruth/ciancheiltis`), end-to-end HTR (`meaisinfhoghlaim`), and DuckLake/Deep Lake lakehouse design. Bibliographic inventory only (`shippable=false`).",
        ),
        "ollscoil_na_gaillimhe": (
            "uog_curriculum_map_brief.md",
            "Ollscoil na Gaillimhe Coursework & Module Map",
            "Informs Croilar Portfolio (Wave 2) and Epic-05 Tertiary Personal Archive Pipeline across Education, Mathematics, Software Development, and Irish C1.",
        ),
        "gaeilge": (
            "gaeilge_corpus_brief.md",
            "Gaeilge & Belfast Gaelic Heritage Index",
            "Informs `sruth/ciancheiltis` 7-vernacular NLP, Ulster/East Belfast Turas materials, phonology (*Fuaimeanna na Gaeilge*), and Túatha Gaeilge realm.",
        ),
        "aigne": (
            "aigne_pedagogy_brief.md",
            "Aigne — Teacher-Researcher & Cognitive Pedagogy Index",
            "Informs BIEP/NCCE Pedagogy Overlay (Wave 6). Clinical & `neurogenesis/` PDFs are air-gapped and excluded.",
        ),
        "mata": (
            "mata_engineering_canon_brief.md",
            "Mata — Mathematics & Data Engineering Canon",
            "Reference textbook canon behind DuckDB/DuckLake, DDIA, Fluent Python, Probabilistic ML, and Linear Algebra pipelines. Titles & taxonomy only (`shippable=false`).",
        ),
    }

    written: list[str] = []
    for slug, (fname, title, purpose) in brief_specs.items():
        items = by_corpus.get(slug, [])
        ext_counts = Counter(r[3] for r in items)
        subfolders = Counter(Path(r[1]).parts[1] if len(Path(r[1]).parts) > 2 else "(root)" for r in items)
        lines = [
            f"# {title}",
            "",
            f"> **Auto-compiled read-only Context Brief** (`{datetime.now(UTC):%Y-%m-%d}` UTC) from `/Users/cianmacandeisigh/dev/leabharlann/{slug}/`.",
            f"> {purpose}",
            "",
            f"- **Indexed safe documents:** {len(items)}",
            f"- **Formats:** {', '.join(f'`{k}` ({v})' for k, v in ext_counts.most_common(6)) or 'none'}",
            f"- **Subdirectories:** {', '.join(f'`{k}` ({v})' for k, v in subfolders.most_common(8)) or 'none'}",
            "- **Query locally via MCP / CLI:** `leabharlann_search(\"<query>\", corpus=\"" + slug + "\")`",
            "",
            "## Catalogue Highlights",
            "",
        ]
        for r in items[:40]:
            rel_path, filename, _ext, _sz, tier, quad, _chars, excerpt = r[1:]
            if tier == "public_context" and excerpt:
                lines.append(f"- **`{rel_path}`** (`{quad}`) — {excerpt}")
            else:
                lines.append(f"- `{rel_path}` (`{quad}`)")
        if len(items) > 40:
            lines.append(f"\n_… and {len(items) - 40} more indexed files queryable via `leabharlann_search`._")
        dest = output_dir / fname
        dest.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        written.append(str(dest.relative_to(REPO_ROOT)))
    return written


def search_leabharlann(
    query: str,
    *,
    corpus: str | None = None,
    limit: int = 8,
    lancedb_dir: Path = DEFAULT_LANCEDB,
) -> list[dict[str, Any]]:
    import lancedb

    if not (lancedb_dir / "leabharlann_chunks.lance").exists():
        return []
    db = lancedb.connect(str(lancedb_dir))
    tbl = db.open_table("leabharlann_chunks")
    s = tbl.search(query, query_type="fts")
    if corpus:
        s = s.where(f"corpus_slug = '{corpus}'")
    rows = s.limit(limit).to_list()
    return [
        {
            "corpus": r.get("corpus_slug"),
            "rel_path": r.get("rel_path"),
            "filename": r.get("filename"),
            "target_quadrant": r.get("target_quadrant"),
            "snippet": (r.get("text") or "").replace("\n", " ")[:320],
        }
        for r in rows
    ]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Read-only Leabharlann 6-corpus context engine")
    sub = p.add_subparsers(dest="cmd", required=True)

    ig = sub.add_parser("ingest", help="Ingest safe leabharlann corpora into local DuckDB + LanceDB FTS")
    ig.add_argument("--corpus", action="append", help="Limit to corpus slug(s)")
    ig.add_argument("--max-per-corpus", type=int, default=None)

    sub.add_parser("compile-briefs", help="Compile sanitized Repository Context Briefs in docs/research/leabharlann_briefs/")

    sr = sub.add_parser("search", help="BM25 FTS search over indexed leabharlann_chunks")
    sr.add_argument("query")
    sr.add_argument("--corpus")
    sr.add_argument("--limit", type=int, default=8)

    args = p.parse_args(argv)
    if args.cmd == "ingest":
        print(json.dumps(ingest_corpora(corpora=args.corpus, max_per_corpus=args.max_per_corpus), indent=2))
    elif args.cmd == "compile-briefs":
        print(json.dumps({"briefs": compile_briefs()}, indent=2))
    elif args.cmd == "search":
        print(json.dumps(search_leabharlann(args.query, corpus=args.corpus, limit=args.limit), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
