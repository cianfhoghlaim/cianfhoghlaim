#!/usr/bin/env python3
"""Consolidate cluttered `docs/{research,examples,stacks}/` Markdown corpora into
6 scannable, UPPER-KEBAB root `docs/*.md` handbooks.

Strictly non-destructive:
  - Never deletes, moves, or modifies any existing file under `docs/*/`.
  - Strictly skips `clones/`, `google_examples/`, `ui-inspiration/`, and non-`.md` files.
  - Redacts absolute `/Users/...` paths and personal handle `whistlingmilk`.
  - Pure Python stdlib (3.12+).

Usage:
  uv run python scripts/consolidate_docs_subdirs.py --dry-run
  uv run python scripts/consolidate_docs_subdirs.py --write
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
RESEARCH_DIR = DOCS_DIR / "research"
EXAMPLES_DIR = DOCS_DIR / "examples"
STACKS_DIR = DOCS_DIR / "stacks"

SKIP_DIR_NAMES: frozenset[str] = frozenset(
    {"clones", "google_examples", "ui-inspiration", "__pycache__", "node_modules", ".git"}
)

_USERS_PATH_RE = re.compile(r"/Users/[^\s`'\")\]>]+")
_PERSONAL_HANDLE_RE = re.compile(r"whistlingmilk", re.IGNORECASE)
_H1_RE = re.compile(r"^#\s+(.+?)\s*$")
_SUBHEAD_RE = re.compile(r"^#{2,3}\s+(.+?)\s*$")

MAX_HANDBOOK_ENTRIES = 160
MAX_EXCERPT_CHARS = 180


@dataclass(frozen=True)
class SourceSummary:
    rel_to_docs: str
    title: str
    size_kb: float
    headings: tuple[str, ...]
    excerpt: str


def _redact(text: str) -> str:
    text = _USERS_PATH_RE.sub("[local-path]", text)
    return _PERSONAL_HANDLE_RE.sub("[redacted-handle]", text)


def _humanize_stem(stem: str) -> str:
    return re.sub(r"[-_]+", " ", stem).strip().title()


def _summarize_markdown(path: Path) -> SourceSummary:
    raw = path.read_text(encoding="utf-8", errors="replace")
    clean = _redact(raw)
    size_kb = round(path.stat().st_size / 1024, 1)

    title = _humanize_stem(path.stem)
    headings: list[str] = []
    excerpt = ""
    in_code = False
    in_frontmatter = False

    lines = clean.splitlines()
    for idx, raw_line in enumerate(lines):
        line = raw_line.strip()
        if idx == 0 and line == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if line == "---":
                in_frontmatter = False
            continue
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line:
            continue

        h1 = _H1_RE.match(line)
        if h1 and title == _humanize_stem(path.stem):
            title = h1.group(1).strip()[:100]
            continue

        sub = _SUBHEAD_RE.match(line)
        if sub:
            h_text = sub.group(1).strip()[:70]
            if h_text and len(headings) < 5:
                headings.append(h_text)
            continue

        if not excerpt and not line.startswith(("|", ">", "![", "<!--", "---", "***")):
            candidate = re.sub(r"[`*_]+", "", line)
            candidate = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", candidate).strip()
            if len(candidate) >= 24:
                excerpt = candidate[:MAX_EXCERPT_CHARS]
                if len(candidate) > MAX_EXCERPT_CHARS:
                    excerpt = excerpt.rsplit(" ", 1)[0] + "…"

    rel_to_docs = path.relative_to(DOCS_DIR).as_posix()
    return SourceSummary(
        rel_to_docs=rel_to_docs,
        title=title.replace("|", "/"),
        size_kb=size_kb,
        headings=tuple(h.replace("|", "/") for h in headings),
        excerpt=excerpt.replace("|", "/"),
    )


def _walk_md(base: Path, *, max_files: int | None = None) -> list[Path]:
    if not base.exists():
        return []
    found: list[Path] = []
    for path in sorted(base.rglob("*.md")):
        if any(part in SKIP_DIR_NAMES for part in path.relative_to(DOCS_DIR).parts):
            continue
        found.append(path)
        if max_files is not None and len(found) >= max_files:
            break
    return found


def _loose_research_files(keywords: tuple[str, ...]) -> list[Path]:
    if not RESEARCH_DIR.exists():
        return []
    out: list[Path] = []
    for path in sorted(RESEARCH_DIR.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        lower = path.name.lower()
        if any(kw in lower for kw in keywords):
            out.append(path)
    return out


def _dedupe_paths(paths: list[Path]) -> list[Path]:
    seen: set[Path] = set()
    out: list[Path] = []
    for p in paths:
        r = p.resolve()
        if r not in seen and p.is_file():
            seen.add(r)
            out.append(p)
    return sorted(out, key=lambda p: p.relative_to(DOCS_DIR).as_posix())


def _render_handbook(
    *,
    title: str,
    subtitle: str,
    related_readmes: list[str],
    related_skills: list[str],
    groups: list[tuple[str, list[Path], str]],
    extra_notes: list[str] | None = None,
) -> tuple[str, int]:
    lines: list[str] = [
        f"# {title}",
        "",
        f"> {subtitle}",
        ">",
        "> Generated by `scripts/consolidate_docs_subdirs.py` — non-destructive index over existing `docs/` sources.",
        "",
        "## Cross-Links",
        "",
        "- **Subdirectory READMEs:** " + " · ".join(f"[`{r}`](../{r})" for r in related_readmes),
        "- **Relevant Skills (`.agents/skills/`):** " + " · ".join(f"`{s}`" for s in related_skills),
        "- **Docs Hub:** [`docs/README.md`](README.md)",
        "",
        "## Contents",
        "",
    ]

    total_sources = 0
    prepared: list[tuple[str, list[SourceSummary], int, str]] = []
    for heading, raw_paths, note in groups:
        unique = _dedupe_paths(raw_paths)
        total_sources += len(unique)
        capped = unique[:MAX_HANDBOOK_ENTRIES]
        summaries = [_summarize_markdown(p) for p in capped]
        anchor = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")
        lines.append(f"- [{heading}](#{anchor}) ({len(unique)} files)")
        prepared.append((heading, summaries, len(unique) - len(capped), note))

    if extra_notes:
        lines.extend(["", "## Scope & Preservation Notes", ""])
        for n in extra_notes:
            lines.append(f"- {n}")

    for heading, summaries, omitted, note in prepared:
        lines.extend(["", f"## {heading}", ""])
        if note:
            lines.extend([note, ""])
        if not summaries:
            lines.append("_No matching Markdown sources found._")
            continue
        lines.extend(
            [
                "| Source | Title | Size | Key Headings / Summary |",
                "|:--|:--|--:|:--|",
            ]
        )
        for s in summaries:
            details_parts: list[str] = []
            if s.headings:
                details_parts.append(" · ".join(s.headings[:4]))
            if s.excerpt:
                details_parts.append(s.excerpt)
            detail = " — ".join(details_parts) if details_parts else "—"
            lines.append(
                f"| [`{s.rel_to_docs}`]({s.rel_to_docs}) | {s.title} | {s.size_kb:.1f} KB | {detail} |"
            )
        if omitted > 0:
            lines.append(
                f"\n> _{omitted} additional Markdown file(s) omitted from this table to keep the handbook scannable._"
            )

    lines.append("")
    content = _redact("\n".join(lines))
    return content, total_sources


def _stack_category(name: str) -> str:
    lower = name.lower()
    if any(k in lower for k in ("pangolin", "traefik", "newt", "gerbil", "caddy", "cloudflared", "tailscale", "wireguard", "nginx")):
        return "Edge, Tunnel & Networking"
    if any(k in lower for k in ("postgres", "duck", "lakehouse", "garage", "minio", "lance", "iceberg", "falkor", "memgraph", "neo4j", "redis", "risingwave", "qdrant", "clickhouse", "motherduck", "supabase", "convex")):
        return "Databases, Storage & Lakehouse"
    if any(k in lower for k in ("infisical", "locket", "pocket", "tinyauth", "authentik", "keycloak", "authelia", "vault", "auth", "sso", "oauth")):
        return "Auth, Identity & Secrets"
    if any(k in lower for k in ("dagster", "komodo", "prefect", "temporal", "airflow", "n8n", "windmill", "dokploy", "coolify", "portainer", "watchtower")):
        return "Orchestration & GitOps"
    if any(k in lower for k in ("langfuse", "mlflow", "grafana", "prometheus", "loki", "tempo", "otel", "beszel", "uptime", "sentry", "glitchtip", "dozzle", "netdata", "signoz", "jaeger")):
        return "Observability & Monitoring"
    if any(k in lower for k in ("litellm", "ollama", "vllm", "unsloth", "adk", "paseo", "cognee", "graphiti", "letta", "crawl4ai", "firecrawl", "docling", "ocr", "whisper", "comfy", "invoke", "structured", "marimo", "jupyter", "browser", "playwright", "skyvern")):
        return "AI, Agents, OCR & Notebooks"
    return "Platform Apps & Utilities"


def build_all_handbooks() -> list[tuple[Path, str, int]]:
    results: list[tuple[Path, str, int]] = []

    # 1. RESEARCH-LAKEHOUSE-AND-STORAGE.md
    text, count = _render_handbook(
        title="Research Handbook: Lakehouse & Storage",
        subtitle="Consolidated index of DuckDB, DuckLake, MotherDuck, Iceberg, LakeFS, LanceDB, OLake, RisingWave, Ibis, and Feast research.",
        related_readmes=["motherduck/README.md", "dlt_sources/README.md", "bonneagar/README.md"],
        related_skills=["duckdb", "ducklake", "lancedb", "ibis", "iceberg-lakekeeper", "risingwave", "garage"],
        groups=[
            (
                "Loose Lakehouse & Storage Notes",
                _loose_research_files(
                    ("duckdb", "ducklake", "motherduck", "iceberg", "olake", "risingwave", "ibis", "feast", "postgres", "planetscale", "sqlmesh", "lance", "lakefs")
                ),
                "Top-level Markdown research notes in `docs/research/` covering analytical engines, lakehouses, and streaming storage.",
            ),
            ("LakeFS (`docs/research/lakefs/`)", _walk_md(RESEARCH_DIR / "lakefs"), "Mirrored LakeFS docs and versioning references."),
            ("LanceDB (`docs/research/lance/`)", _walk_md(RESEARCH_DIR / "lance"), "Vector storage, hybrid FTS, and Lance format notes."),
            (
                "DuckLake (`docs/research/ducklake/`)",
                _walk_md(RESEARCH_DIR / "ducklake"),
                "Markdown notes only (`config.yaml` is preserved in place because `scripts/validate_repo_configs.py` references it).",
            ),
        ],
        extra_notes=[
            "Binary/PDF files and `docs/research/clones/` (vendored upstream repos) are excluded.",
            "All original files under `docs/research/` remain untouched.",
        ],
    )
    results.append((DOCS_DIR / "RESEARCH-LAKEHOUSE-AND-STORAGE.md", text, count))

    # 2. RESEARCH-AGENTS-AND-EXTRACTION.md
    text, count = _render_handbook(
        title="Research Handbook: Agents, Extraction & Pipelines",
        subtitle="Consolidated index of Pydantic v2, Crawl4AI, CocoIndex, DLT, Dagster, Pydantic AI, Cognee, Graphiti, Memgraph, and agentic workflow research.",
        related_readmes=["agents/README.md", "schemas_src/README.md", "cocoindex_flows/README.md", "orchestration/README.md"],
        related_skills=["google-adk", "structured", "crawl4ai", "cocoindex", "dlt", "dagster", "cognee", "graphiti", "memgraph", "pydantic"],
        groups=[
            (
                "Loose Agent, Graph & Extraction Notes",
                _loose_research_files(
                    ("pydantic", "graphiti", "cognee", "memgraph", "crawl4ai", "firecrawl", "agent", "structured", "cocoindex", "dlt", "dagster", "adk", "mcp")
                ),
                "Top-level Markdown research notes in `docs/research/` covering agent memory, graphs, and extraction.",
            ),
            ("Agents & All-Things-Agentic", _walk_md(RESEARCH_DIR / "agents") + _walk_md(RESEARCH_DIR / "all-things-agentic"), "Agentic architecture guides (kept in place for CI exclusions in `skill-refs-check.yaml`)."),
            ("Pydantic v2 (`docs/research/structured/`)", _walk_md(RESEARCH_DIR / "structured"), "Typed LLM extraction schema research."),
            ("Crawl4AI (`docs/research/crawl4ai/`)", _walk_md(RESEARCH_DIR / "crawl4ai"), "Self-hosted crawling and browser extraction notes."),
            ("CocoIndex (`docs/research/cocoindex/`)", _walk_md(RESEARCH_DIR / "cocoindex", max_files=80), "Incremental indexing and embedding flow research (capped to top 80 sorted Markdown files)."),
            ("DLT (`docs/research/dlt/`)", _walk_md(RESEARCH_DIR / "dlt"), "Data load tool ingestion research."),
            ("Dagster (`docs/research/dagster/`)", _walk_md(RESEARCH_DIR / "dagster"), "Orchestration and asset-graph design patterns."),
        ],
    )
    results.append((DOCS_DIR / "RESEARCH-AGENTS-AND-EXTRACTION.md", text, count))

    # 3. RESEARCH-WEB-AND-GAME.md
    text, count = _render_handbook(
        title="Research Handbook: Web, Marimo & Game Design",
        subtitle="Consolidated index of frontend frameworks, marimo reactive notebooks, Gradio/Evidence, TanStack, and Túatha game/media research.",
        related_readmes=["web/README.md", "notebooks/README.md", "sruth/tuatha/README.md"],
        related_skills=["marimo", "marimo-embed", "tanstack-start", "tuatha", "media-intel", "copilotkit", "ag-ui"],
        groups=[
            (
                "Loose Web, UI & Notebook Notes",
                _loose_research_files(
                    ("gradio", "evidence", "tanstack", "rust", "marimo", "web", "ui", "frontend", "react", "copilot", "hono", "cloudflare", "game", "pixi")
                ),
                "Top-level Markdown research notes in `docs/research/` covering web/UI and visualization tools.",
            ),
            ("Game & MMO (`docs/research/game/`)", _walk_md(RESEARCH_DIR / "game"), "Formative-assessment MMO and media-pattern research."),
            ("Marimo (`docs/research/marimo/`)", _walk_md(RESEARCH_DIR / "marimo"), "Reactive notebook patterns and WASM export notes."),
            ("Web (`docs/research/web/`, excl. `ui-inspiration/`)", _walk_md(RESEARCH_DIR / "web"), "Web/UI research notes (`ui-inspiration/` binary assets skipped)."),
        ],
    )
    results.append((DOCS_DIR / "RESEARCH-WEB-AND-GAME.md", text, count))

    # 4. RESEARCH-CELTIC-AND-EDUCATION.md
    text, count = _render_handbook(
        title="Research Handbook: Celtic, Education & Policy",
        subtitle="Consolidated index of ML/LLM, British Isles education, Celtic language, geospatial, infrastructure, and leabharlann brief research.",
        related_readmes=["sruth/ciancheiltis/README.md", "sruth/ciandlithe/README.md", "sruth/cianchosaint/README.md"],
        related_skills=["per-jurisdiction-education-pdf-ingestion", "cianfhoghlaim-nua-v6-era", "unsloth", "huggingface"],
        groups=[
            ("Machine Learning & Domain Corpus (`docs/research/machine_learning/`)", _walk_md(RESEARCH_DIR / "machine_learning", max_files=100), "Broad ML/LLM, British Isles, and Celtic research notes (capped to 100 sorted Markdown files)."),
            ("Infrastructure & Policy (`docs/research/infrastructure/`)", _walk_md(RESEARCH_DIR / "infrastructure", max_files=100), "Infrastructure, education, and policy notes (capped to 100 sorted Markdown files)."),
            ("Geospatial (`docs/research/geospatial/`)", _walk_md(RESEARCH_DIR / "geospatial"), "Geospatial boundaries and H3 analysis notes."),
            ("Leabharlann Briefs (`docs/research/leabharlann_briefs/`)", _walk_md(RESEARCH_DIR / "leabharlann_briefs"), "Generated briefs referenced by `mise.toml`."),
        ],
    )
    results.append((DOCS_DIR / "RESEARCH-CELTIC-AND-EDUCATION.md", text, count))

    # 5. EXAMPLES-AND-WORKFLOWS.md
    text, count = _render_handbook(
        title="Examples & Workflows Index",
        subtitle="Consolidated index of runnable Antigravity prompts/workflows and CocoIndex agent instructions.",
        related_readmes=["docs/examples/README.md", "docs/examples/antigravity/README.md", "scripts/verify/README.md"],
        related_skills=["antigravity-workflows", "antigravity-sdk", "run-workflow", "cocoindex"],
        groups=[
            ("Antigravity Prompts & Workflows (`docs/examples/antigravity/`)", _walk_md(EXAMPLES_DIR / "antigravity"), "CI-referenced prompts and workflow examples (preserved in place)."),
            ("CocoIndex Example (`docs/examples/cocoindex/`)", _walk_md(EXAMPLES_DIR / "cocoindex"), "CocoIndex upstream reference `AGENTS.md`."),
        ],
        extra_notes=[
            "`docs/examples/google_examples/adk-examples/` is a vendored upstream mirror (3,971 files / ~452 MB) and is intentionally excluded from indexing and kept untouched pending explicit user pruning decision.",
        ],
    )
    results.append((DOCS_DIR / "EXAMPLES-AND-WORKFLOWS.md", text, count))

    # 6. STACKS-CATALOG.md
    stack_files = [
        p
        for p in sorted(STACKS_DIR.glob("*.md"))
        if p.name.lower() not in {"readme.md", "index.md"}
    ]
    buckets: dict[str, list[Path]] = {}
    for sf in stack_files:
        cat = _stack_category(sf.stem)
        buckets.setdefault(cat, []).append(sf)

    ordered_cats = [
        "Edge, Tunnel & Networking",
        "Auth, Identity & Secrets",
        "Databases, Storage & Lakehouse",
        "Orchestration & GitOps",
        "Observability & Monitoring",
        "AI, Agents, OCR & Notebooks",
        "Platform Apps & Utilities",
    ]
    groups = [
        (cat, buckets.get(cat, []), f"Generated per-stack docs under `docs/stacks/` ({cat.lower()}).")
        for cat in ordered_cats
        if buckets.get(cat)
    ]
    text, count = _render_handbook(
        title="Bonneagar Stacks Catalog",
        subtitle="Thematic index of generated Docker Compose stack documentation under `docs/stacks/`.",
        related_readmes=["bonneagar/README.md", "docs/stacks/README.md"],
        related_skills=["stacks-sync", "pangolin", "komodo", "secrets-management"],
        groups=groups,
        extra_notes=[
            "Per-stack docs in `docs/stacks/*.md` are generated by `scripts/generate-stack-docs.ts` and `scripts/generate-stack-docs.sh`.",
        ],
    )
    results.append((DOCS_DIR / "STACKS-CATALOG.md", text, count))

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Report planned handbooks without writing.")
    mode.add_argument("--write", action="store_true", help="Write consolidated handbooks to docs/*.md.")
    args = parser.parse_args()

    handbooks = build_all_handbooks()
    for out_path, content, source_count in handbooks:
        size_kb = round(len(content.encode("utf-8")) / 1024, 1)
        rel = out_path.relative_to(REPO_ROOT).as_posix()
        # Sanity assert zero leaks
        if "/Users/" in content or "whistlingmilk" in content.lower():
            raise RuntimeError(f"Redaction check failed for {rel}")
        if args.write:
            out_path.write_text(content, encoding="utf-8")
            action = "WROTE"
        else:
            action = "WOULD WRITE"
        print(f"{action}: {rel} ({size_kb:.1f} KB, {source_count} sources)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
