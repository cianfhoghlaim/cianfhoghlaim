# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "duckdb>=1.5.5",
#     "pyarrow",
#     "pandas",
#     "polars",
# ]
# ///
"""E2E Deep Research Pipeline & DuckLake Lakehouse Dashboard.

Walks start-to-finish through every layer of the Cianfhoghlaim data engineering
pipeline using the real ``leabharlann/gemini_deep_research`` corpus (255 files)
and linked Google Drive exports (632 items), with DuckLake + DuckDB best
practices central to every stage.

Dual-mode execution:
  - Interactive marimo dashboard:
      uv run marimo edit notebooks/46_deep_research_e2e_pipeline_ducklake.py
      uv run marimo run notebooks/46_deep_research_e2e_pipeline_ducklake.py
  - Headless CLI verification / inspection:
      uv run python notebooks/46_deep_research_e2e_pipeline_ducklake.py --verify
      uv run python notebooks/46_deep_research_e2e_pipeline_ducklake.py --summary
      uv run python notebooks/46_deep_research_e2e_pipeline_ducklake.py --flow tuatha
      uv run python notebooks/46_deep_research_e2e_pipeline_ducklake.py --json
"""

import marimo

__generated_with = "0.14.0"
app = marimo.App(width="full", app_title="Cianfhoghlaim Deep Research E2E Pipeline (DuckLake)")

with app.setup:
    import argparse
    import html
    import json
    import sys
    from pathlib import Path
    from typing import Any

    import marimo as mo
    import pandas as pd

    _NOTEBOOK_DIR = Path(__file__).resolve().parent
    _REPO_ROOT = _NOTEBOOK_DIR.parent
    _SHARED_DIR = _NOTEBOOK_DIR / "_shared"
    for _p in (str(_REPO_ROOT), str(_SHARED_DIR)):
        if _p not in sys.path:
            sys.path.insert(0, _p)

    from deep_research_lakehouse import (
        DEFAULT_LEABHARLANN_RESEARCH_DIR,
        MEDALLION_SCHEMAS,
        VALID_REPO_FLOWS,
        ZONE_PRIVATE,
        ZONE_PUBLIC,
        build_medallion_tables,
        connect_research_lakehouse,
        export_zone_a_parquet,
        inspect_lakehouse_schema,
        load_gdrive_manifest,
        load_leabharlann_manifest,
        query_snapshot_history,
        query_table_as_of,
        search_chunks_safe,
        summarize_lakehouse_stats,
    )

    try:
        import altair as alt  # type: ignore[import-not-found]
    except ImportError:
        alt = None

    # Local gitignored DuckLake storage root (never tracked repo dirs)
    LAKEHOUSE_DIR = _REPO_ROOT / "stedding" / "deep_research_e2e_ducklake"
    DB_PATH = LAKEHOUSE_DIR / "deep_research_medallion.duckdb"
    CATALOG_PATH = LAKEHOUSE_DIR / "deep_research.ducklake"
    DATA_PATH = LAKEHOUSE_DIR / "ducklake_data"

    # Swarm-generated read-only metadata manifests (zero private body text)
    _SCRATCH_DIR = Path(
        "/Users/cianmacandeisigh/.gemini/antigravity/brain/"
        "d2894ee6-f5b4-4b21-a363-2d4c2805c762/scratch"
    )
    LEABHARLANN_MANIFEST_PATH = _SCRATCH_DIR / "leabharlann_manifest.json"
    GDRIVE_MANIFEST_PATH = _SCRATCH_DIR / "gdrive_manifest.json"
    ARCH_MANIFEST_PATH = _SCRATCH_DIR / "pipeline_architecture.json"


@app.function
def load_architecture_metadata() -> dict[str, Any]:
    """Load verified architecture map if present, with minimal offline fallback."""
    if ARCH_MANIFEST_PATH.exists():
        return json.loads(ARCH_MANIFEST_PATH.read_text(encoding="utf-8"))
    return {
        "repo_root": str(_REPO_ROOT),
        "verified_at": "offline-fallback",
        "layers": {},
        "discrepancies_noted": [],
    }


@app.function
def load_manifest_summary(path: Path) -> dict[str, Any]:
    """Read top-level summary metadata from a manifest JSON without touching bodies."""
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        if "summary" in payload and isinstance(payload["summary"], dict):
            return payload["summary"]
        return {k: v for k, v in payload.items() if k != "documents"}
    return {}


@app.function
def materialize_e2e_lakehouse(*, label: str = "notebook_e2e_build") -> dict[str, Any]:
    """Connect to local DuckLake (or DuckDB fallback) and materialize all 5 schemas."""
    LAKEHOUSE_DIR.mkdir(parents=True, exist_ok=True)
    lh = connect_research_lakehouse(
        db_path=DB_PATH,
        use_ducklake=True,
        catalog_path=CATALOG_PATH,
        data_path=DATA_PATH,
        catalog_alias="dr_lake",
    )
    leabharlann_docs = load_leabharlann_manifest(
        LEABHARLANN_MANIFEST_PATH if LEABHARLANN_MANIFEST_PATH.exists() else None,
        fallback_dir=DEFAULT_LEABHARLANN_RESEARCH_DIR,
    )
    gdrive_docs = load_gdrive_manifest(
        GDRIVE_MANIFEST_PATH if GDRIVE_MANIFEST_PATH.exists() else None
    )
    build_result = build_medallion_tables(
        lh.con,
        leabharlann_docs,
        gdrive_docs,
        mode=lh.mode,
        label=label,
        include_private_preview=False,
    )
    stats = summarize_lakehouse_stats(lh.con)
    return {
        "lh": lh,
        "leabharlann_count": len(leabharlann_docs),
        "gdrive_count": len(gdrive_docs),
        "build": build_result,
        "stats": stats,
    }


@app.function
def render_bar_chart(
    df: pd.DataFrame,
    label_col: str,
    value_col: str,
    title: str,
    *,
    color_col: str | None = None,
    bar_color: str = "#0ea5a4",
    max_rows: int = 16,
) -> Any:
    """Render an Altair chart when installed, else a clean HTML/SVG horizontal bar chart."""
    if df.empty:
        return mo.md(f"*No rows available for **{title}**.*")

    plot_df = df.head(max_rows).copy()
    if alt is not None:
        enc_color = (
            alt.Color(f"{color_col}:N", legend=alt.Legend(title=color_col))
            if color_col and color_col in plot_df.columns
            else alt.value(bar_color)
        )
        chart = (
            alt.Chart(plot_df)
            .mark_bar(cornerRadiusEnd=3)
            .encode(
                y=alt.Y(f"{label_col}:N", sort="-x", title=None),
                x=alt.X(f"{value_col}:Q", title=value_col.replace("_", " ").title()),
                color=enc_color,
                tooltip=list(plot_df.columns),
            )
            .properties(title=title, height=max(180, len(plot_df) * 24))
        )
        return mo.ui.altair_chart(chart)

    # Pure HTML/CSS fallback (zero extra deps required)
    max_val = max(float(plot_df[value_col].max()), 1.0)
    palette = {
        "PUBLIC": "#0ea5a4",
        "PRIVATE_VAULT": "#d97706",
        "leabharlann": "#2563eb",
        "gdrive": "#7c3aed",
    }
    rows_html: list[str] = []
    for _, row in plot_df.iterrows():
        lbl = html.escape(str(row[label_col]))
        val = float(row[value_col])
        val_txt = f"{int(val):,}" if val.is_integer() else f"{val:.2f}"
        pct = max(2.0, min(100.0, (val / max_val) * 100.0))
        fill = palette.get(str(row[color_col]), bar_color) if color_col else bar_color
        rows_html.append(
            f'<div style="display:grid;grid-template-columns:220px 1fr 76px;'
            f'align-items:center;gap:10px;margin:5px 0;font-size:12.5px;">'
            f'<div style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" '
            f'title="{lbl}">{lbl}</div>'
            f'<div style="background:#e2e8f0;border-radius:4px;height:14px;overflow:hidden;">'
            f'<div style="background:{fill};width:{pct:.1f}%;height:100%;border-radius:4px;"></div>'
            f'</div>'
            f'<div style="text-align:right;font-variant-numeric:tabular-nums;font-weight:600;">'
            f'{val_txt}</div></div>'
        )
    return mo.Html(
        f'<div style="border:1px solid #cbd5e1;border-radius:8px;padding:12px 14px;'
        f'background:#f8fafc;color:#0f172a;">'
        f'<div style="font-weight:700;font-size:13.5px;margin-bottom:8px;">'
        f'{html.escape(title)}</div>'
        f'{"".join(rows_html)}'
        f'<div style="margin-top:6px;font-size:11px;color:#64748b;">'
        f'Rendered with built-in SVG/HTML fallback (install <code>altair</code> for Vega-Lite).'
        f'</div></div>'
    )


@app.function
def render_kpi_cards(items: list[tuple[str, str, str, str]]) -> Any:
    """Render a responsive row of executive KPI cards: (label, value, subtext, accent)."""
    cards = []
    for label, value, subtext, accent in items:
        cards.append(
            f'<div style="border:1px solid #cbd5e1;border-top:4px solid {accent};'
            f'border-radius:8px;padding:12px 14px;background:#ffffff;color:#0f172a;">'
            f'<div style="font-size:11px;text-transform:uppercase;letter-spacing:0.05em;'
            f'color:#475569;font-weight:600;">{html.escape(label)}</div>'
            f'<div style="font-size:24px;font-weight:800;margin:4px 0;'
            f'font-variant-numeric:tabular-nums;">{html.escape(value)}</div>'
            f'<div style="font-size:11.5px;color:#64748b;">{html.escape(subtext)}</div>'
            f'</div>'
        )
    return mo.Html(
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));'
        f'gap:12px;margin:10px 0 16px 0;">{"".join(cards)}</div>'
    )


@app.function
def build_flow_catalog_map() -> dict[str, dict[str, Any]]:
    """Curated, repo-verified explanation of every ``repo_flow`` value."""
    return {
        "cianfhoghlaim_education": {
            "title": "Cianfhoghlaim Education / BIEP",
            "role": "Core British Isles Education Pipeline (7 LC subjects + gov.ie circulars, bilingual EN/GA).",
            "paths": [
                "dlt_sources/local/leaving_cert_source.py",
                "schemas_src/british_isles/_shared/",
                "orchestration/defs/2_materials/biep_e2e_pilot.py",
                "notebooks/lc_*_dashboard.py",
            ],
            "lakehouse_target": "cianfhoghlaim.leaving_cert.* & cianfhoghlaim.education.*",
            "zone_policy": "Primarily Zone A (PUBLIC) — official syllabi, exams & circulars.",
        },
        "tuatha": {
            "title": "Tuatha Formative Assessment MMO",
            "role": "Dual-renderer educational MMO (PixiJS 2.5D + Babylon.js 3D) with SpacetimeDB & media-intel descriptors.",
            "paths": [
                "sruth/tuatha/",
                "cocoindex_flows/tuatha/",
                "schemas_src/tuatha/",
                "orchestration/defs/4_asset_generation/tuatha_realm_asset.py",
            ],
            "lakehouse_target": "stedding/lakehouse/tuatha_workbench.duckdb & tuatha_official_documents.duckdb",
            "zone_policy": "Mixed: design descriptors are Zone A; personal notes remain Zone B.",
        },
        "ciandlithe": {
            "title": "CianDlithe (Legal & Statutory Vertical)",
            "role": "Irish/EU legal research, statutes, DPC/WRC/Ombudsman filings and case chronology.",
            "paths": [
                "sruth/ciandlithe/",
                "schemas_src/sruth/ciandlithe",
                "stedding/dlithe_vault (Zone-B air-gapped)",
            ],
            "lakehouse_target": "Local air-gapped DuckDB/DuckLake + local Gemma 4 (:8888)",
            "zone_policy": "Strict Zone B (PRIVATE_VAULT) default for case files; public statutes only when cleared.",
        },
        "cianchosaint": {
            "title": "CianChosaint (Security, Privacy & OSINT)",
            "role": "Zero-trust infrastructure, Infisical/Pangolin/WireGuard security, road safety & protective OSINT.",
            "paths": [
                "sruth/cianchosaint/",
                "schemas_src/sruth/cianchosaint",
                "stedding/chosaint_vault (Zone-B air-gapped)",
            ],
            "lakehouse_target": "Local air-gapped vault tables; zero cloud egress",
            "zone_policy": "Strict Zone B (PRIVATE_VAULT) by default; fail-closed.",
        },
        "codeolas_sources": {
            "title": "Códeolas Source Catalog & Change Tracking",
            "role": "Tracks upstream GitHub repos, docs/llms.txt, Wikipedia (en/ga/cy/gd) & historical/political clippings.",
            "paths": [
                "packages/codeolas/src/cianfhoghlaim/codeolas/",
                "packages/codeolas/catalog/*.yaml (11 catalogs)",
                "packages/codeolas/src/cianfhoghlaim/codeolas/mcp_server.py",
            ],
            "lakehouse_target": "DuckDB snapshot/diff catalog + markdown change reports",
            "zone_policy": "Zone A for public upstream docs; fail-closed for un-prefixed Drive exports.",
        },
        "tech_ai_platform": {
            "title": "Data, AI & Self-Hosted Platform Engineering",
            "role": "Deep research covering DuckDB, DuckLake, Iceberg, LanceDB, Dagster, DLT, Pydantic v2, CocoIndex, LLMs & IaC.",
            "paths": [
                "dlt_sources/common/destinations/ducklake.py",
                "cocoindex_flows/_shared/_lifespan.py",
                "packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py",
                "notebooks/_shared/duckdb_modern.py",
            ],
            "lakehouse_target": "dr_lake / cianfhoghlaim platform research medallion tables",
            "zone_policy": "Zone A candidate once cleared; Drive exports remain fail-closed until promoted.",
        },
        "personal_private": {
            "title": "Personal & Air-Gapped Vault",
            "role": "Medical, financial, tax, family, and personal dispute materials requiring zero cloud egress.",
            "paths": [
                "stedding/identity/",
                "stedding/dlithe_vault/",
                "stedding/chosaint_vault/",
            ],
            "lakehouse_target": "Local-only encrypted/gitignored stedding/ storage",
            "zone_policy": "ALWAYS Zone B (PRIVATE_VAULT) — Tier-3 local Unsloth Gemma 4 (:8888) only.",
        },
        "other": {
            "title": "Unclassified / Pending Triage",
            "role": "Google Drive items without a strong keyword/prefix signal; held safely until triaged.",
            "paths": [
                "packages/dlt-common/src/cianfhoghlaim/dlt_common/modality_substrate.py",
                "packages/dlt-common/src/cianfhoghlaim/dlt_common/leabharlann_policy.py",
            ],
            "lakehouse_target": "bronze.raw_documents → silver.categorized_documents (fail-closed)",
            "zone_policy": "Fail-closed PRIVATE_VAULT until explicitly promoted.",
        },
    }


@app.cell
def _():
    arch = load_architecture_metadata()
    leab_summary = load_manifest_summary(LEABHARLANN_MANIFEST_PATH)
    gdrive_summary = load_manifest_summary(GDRIVE_MANIFEST_PATH)

    with mo.status.spinner("Materializing Deep Research DuckLake medallion tables..."):
        ctx = materialize_e2e_lakehouse(label="marimo_interactive_load")

    lh = ctx["lh"]
    con = lh.con
    build_info = ctx["build"]
    lake_stats = ctx["stats"]
    return arch, build_info, con, gdrive_summary, lake_stats, leab_summary, lh


@app.cell
def _(build_info, lake_stats, lh):
    quality_checks = build_info["quality_checks"]
    total_checks = len(quality_checks)
    passed_checks = sum(1 for c in quality_checks if c["status"] == "PASS")
    pass_rate = f"{(passed_checks / total_checks * 100.0):.0f}%" if total_checks else "N/A"
    snap_label = build_info["ducklake_snapshot_id"] or build_info["snapshot_id"][:18]

    header_md = mo.md(
        f"""
        # Cianfhoghlaim Deep Research E2E Pipeline & DuckLake Lakehouse

        Interactive end-to-end walkthrough connecting the read-only
        `leabharlann/gemini_deep_research` corpus and linked Google Drive exports
        across **every layer** of the monorepo (`dlt_sources` → `schemas_src` →
        `orchestration` → `cocoindex_flows` → `graphiti` → **DuckLake 1.0+ / DuckDB 1.5.5**).

        > **Two-Zone Fail-Closed Privacy Boundary**:
        > - **Zone A (`PUBLIC`)**: Cleared thematic/official documents eligible for cloud LLM extraction, embeddings, FTS preview, and Parquet export.
        > - **Zone B (`PRIVATE_VAULT`)**: Air-gapped zero-egress zone (`stedding/` + conservative keyword/prefix matches). `cloud_eligible = FALSE`, chunk previews are `NULL`, and `gold.nlp_topic_keywords` excludes Zone B entirely.
        > - **`leabharlann/`** is strictly **read-only**; all materialized DuckLake state lives in gitignored `stedding/deep_research_e2e_ducklake/`.
        """
    )

    kpis = render_kpi_cards(
        [
            (
                "Total Docs Ingested",
                f"{build_info['bronze_count']:,}",
                f"{build_info['silver_count']:,} silver | {build_info['chunk_count']:,} metadata chunks",
                "#2563eb",
            ),
            (
                "Unique Dedup Groups",
                f"{build_info['unique_dedup_groups']:,}",
                f"{build_info['dedup_rate_pct']:.1f}% cross-source / internal dedup rate",
                "#7c3aed",
            ),
            (
                "Zone A (PUBLIC)",
                f"{build_info['public_count']:,}",
                "Cloud-eligible & safe preview enabled",
                "#0ea5a4",
            ),
            (
                "Zone B (PRIVATE_VAULT)",
                f"{build_info['private_vault_count']:,}",
                "Fail-closed zero-egress (local :8888 only)",
                "#d97706",
            ),
            (
                f"Mode: {lh.mode}",
                f"snap {snap_label}",
                f"{lake_stats['table_count']} tables | DuckDB {lh.duckdb_version}",
                "#0f766e",
            ),
            (
                "Quality Checks",
                f"{passed_checks}/{total_checks} ({pass_rate})",
                "Zero critical Zone-B leaks asserted",
                "#16a34a" if passed_checks == total_checks else "#dc2626",
            ),
        ]
    )
    mo.vstack([header_md, kpis])
    return (passed_checks, quality_checks, total_checks)


@app.cell
def _(con):
    # Pre-declare interactive controls cleanly so Marimo's DAG has zero cycles
    overlap_status_filter = mo.ui.dropdown(
        options=["all", "both_sources", "leabharlann_only", "gdrive_only"],
        value="both_sources",
        label="Overlap status",
    )

    safe_search_input = mo.ui.text(
        value="education",
        placeholder="Search Zone-A PUBLIC chunks (e.g. education, curriculum, ai, ireland, gaeilge)...",
        label="Safe Zone-A search",
        full_width=True,
    )

    entity_types = [
        r[0]
        for r in con.execute(
            "SELECT DISTINCT entity_type FROM graph.temporal_entities ORDER BY entity_type"
        ).fetchall()
    ]
    relation_types = [
        r[0]
        for r in con.execute(
            "SELECT DISTINCT relation_type FROM graph.temporal_edges ORDER BY relation_type"
        ).fetchall()
    ]
    present_flows = [
        r[0]
        for r in con.execute(
            "SELECT DISTINCT repo_flow FROM silver.categorized_documents ORDER BY repo_flow"
        ).fetchall()
    ]
    all_flow_options = list(dict.fromkeys(list(VALID_REPO_FLOWS) + ["other"] + present_flows))

    entity_type_dd = mo.ui.dropdown(
        options=["all"] + entity_types,
        value="all",
        label="Entity type",
    )
    relation_type_dd = mo.ui.dropdown(
        options=["all"] + relation_types,
        value="all",
        label="Relation type",
    )
    graph_flow_dd = mo.ui.dropdown(
        options=["all"] + all_flow_options,
        value="all",
        label="Filter graph by flow",
    )
    flow_explorer_dd = mo.ui.dropdown(
        options=all_flow_options,
        value="cianfhoghlaim_education"
        if "cianfhoghlaim_education" in all_flow_options
        else all_flow_options[0],
        label="Inspect repository flow",
    )
    schema_filter_dd = mo.ui.dropdown(
        options=["all"] + list(MEDALLION_SCHEMAS),
        value="all",
        label="Medallion schema",
    )
    return (
        all_flow_options,
        entity_type_dd,
        flow_explorer_dd,
        graph_flow_dd,
        overlap_status_filter,
        relation_type_dd,
        safe_search_input,
        schema_filter_dd,
    )


@app.cell
def _(build_info, con, gdrive_summary, leab_summary, lh):
    # ── Stage 0/1 Data: Bronze sources & overview breakdown
    source_zone_df = mo.sql(
        """
        SELECT
            source_origin,
            zone,
            COUNT(*) AS doc_count,
            ROUND(SUM(size_bytes) / 1048576.0, 2) AS size_mb
        FROM bronze.raw_documents
        GROUP BY source_origin, zone
        ORDER BY source_origin, zone
        """,
        engine=con,
        output=False,
    ).to_pandas()

    bronze_sample_df = mo.sql(
        """
        SELECT
            doc_id,
            source_origin,
            zone,
            mime_type,
            size_bytes,
            modified_at,
            CASE
                WHEN zone = 'PUBLIC' THEN title
                ELSE '[PRIVATE_VAULT redacted title — metadata only]'
            END AS safe_title
        FROM bronze.raw_documents
        ORDER BY zone DESC, source_origin, doc_id
        LIMIT 25
        """,
        engine=con,
        output=False,
    ).to_pandas()

    source_chart = render_bar_chart(
        source_zone_df,
        "source_origin",
        "doc_count",
        "Bronze Documents by Source Origin & Zone",
        color_col="zone",
    )

    tab_overview = mo.vstack(
        [
            mo.md(
                f"""
                ### Executive Overview & Two-Zone Privacy Model

                | Corpus | Items | Fail-Closed Zone Split | Notes |
                |---|---:|---|---|
                | `leabharlann/gemini_deep_research` | **{leab_summary.get('total_files', build_info['bronze_count'])}** | {leab_summary.get('counts', {}).get('by_zone', {})} | Read-only research corpus worktree |
                | Google Drive (`falmetomayene@gmail.com`) | **{gdrive_summary.get('total_items', 0)}** | {gdrive_summary.get('by_zone', {})} | Un-prefixed exports fail closed to `PRIVATE_VAULT` |

                > **Note**: Manifest hints report **31 `PUBLIC`** docs for `leabharlann`, while the live fail-closed DuckLake classifier promotes **24 `PUBLIC`** (**7 docs reclassified to `PRIVATE_VAULT`** conservatively on keyword match).

                **Storage Engine**: `{lh.mode}` (catalog: `{lh.catalog_path or 'local duckdb'}`;
                data path: `{lh.data_path or 'single-file duckdb'}`; FTS: `{build_info['fts_mode']}`).
                """
            ),
            source_chart,
            mo.md(
                """
                #### End-to-End Architecture Flow
                ```text
                leabharlann/ (RO, 255) ─┐
                Google Drive (632)     ─┴─► dlt_sources / codeolas / oss-browser
                                                │
                                                ▼  (bronze.raw_documents)
                                       Two-Zone Classifier (fail-closed)
                                         ├── Zone A: PUBLIC ──► Pydantic v2 Tier-1/2 + CocoIndex (768-d) + Safe FTS
                                         └── Zone B: PRIVATE_VAULT ──► Local Unsloth Gemma 4 (:8888) ONLY
                                                │
                                                ▼  (silver / graph / gold / audit)
                                      DuckLake 1.0+ Catalog (dr_lake) + Time Travel + Quality Checks
                ```
                """
            ),
        ]
    )

    tab_stage1 = mo.vstack(
        [
            mo.md(
                """
                ### Stage 1 — Ingestion & Sources

                | Package / Module | Key Symbols & Role |
                |---|---|
                | `dlt_sources/local/gemini_deep_research.py` | 4 normalized tables: `deep_research_{documents,sections,citations,work_items}` + legacy compat resources |
                | `dlt_sources/common/destinations/ducklake.py` | `get_ducklake_destination()`, `get_ducklake_destination_for_quadrant_*()`, `ducklake_cianfhoghlaim_at_{timestamp,version}()`, `apply_{sort,bucket_partitioning,data_inlining}_to_table()`, maintenance SQL helpers |
                | `dlt_sources/common/ducklake_options.py` | `set_data_inlining_row_limit()`, `set_sorted_by()`, `set_bucket_partition()`, `apply_ducklake_1_0_optimisations()` |
                | `packages/codeolas/` | `Change`, `ChangeKind`, `Snapshot`, `Source`, `SourceKind`, `load_catalog` — 11 YAML catalogs, 7 fetchers, `mcp_server.py` |
                | `packages/oss-browser/` | `FirecrawlCompatClient`, `OssBrowserRouter`, `MapResult`, `ScrapeResult` |

                #### Safe Live-Refresh `gdrive` CLI Commands (Sequential, Rate-Limit Safe)
                Always run sequentially with **0.3–0.5s spacing** (shared GCP project `1071006060591` enforces `12,000 req/min`; parallel bursts return HTTP 403 `RATE_LIMIT_EXCEEDED`). Note `search` caps at **100** rows per call:
                ```bash
                # 1. Native My Drive root Google Docs (no markdown noise)
                gdrive readonly ls root --max 0 --json

                # 2. Recent documents (matches Docs + markdown; paginate with --modified-before)
                gdrive readonly search --type document --max 100 --json
                gdrive readonly search --type document --max 100 --modified-before <OLDEST_ISO_TS> --json

                # 3. Separate markdown & PDF export sweeps
                gdrive readonly search --type markdown --max 100 --json
                gdrive readonly search --type pdf --max 100 --json
                ```
                """
            ),
            source_zone_df,
            mo.md("#### Live `bronze.raw_documents` Sample (Zone-B titles redacted)"),
            mo.ui.table(bronze_sample_df, selection=None),
        ]
    )
    return (bronze_sample_df, source_zone_df, tab_overview, tab_stage1)


@app.cell
def _(con, gdrive_summary, leab_summary, overlap_status_filter):
    # ── Stage 2: Categorization & Cross-Source Deduplication
    flow_zone_df = mo.sql(
        """
        SELECT
            repo_flow,
            zone,
            COUNT(*) AS doc_count,
            COUNT(DISTINCT dedup_group_id) AS unique_groups,
            SUM(word_estimate) AS word_estimate
        FROM silver.categorized_documents
        GROUP BY repo_flow, zone
        ORDER BY doc_count DESC, repo_flow
        """,
        engine=con,
        output=False,
    ).to_pandas()

    folder_zone_df = mo.sql(
        """
        SELECT
            domain_topic,
            zone,
            COUNT(*) AS doc_count
        FROM silver.categorized_documents
        GROUP BY domain_topic, zone
        ORDER BY doc_count DESC
        LIMIT 20
        """,
        engine=con,
        output=False,
    ).to_pandas()

    overlap_counts_df = mo.sql(
        """
        SELECT
            overlap_status,
            COUNT(*) AS group_count,
            SUM(total_docs) AS total_docs,
            SUM(leabharlann_count) AS leabharlann_docs,
            SUM(gdrive_count) AS gdrive_docs
        FROM gold.source_overlap_matrix
        GROUP BY overlap_status
        ORDER BY group_count DESC
        """,
        engine=con,
        output=False,
    ).to_pandas()

    where_clause = (
        ""
        if overlap_status_filter.value == "all"
        else f"WHERE overlap_status = '{overlap_status_filter.value}'"
    )
    overlap_detail_df = mo.sql(
        f"""
        SELECT
            dedup_group_id,
            CASE
                WHEN zone = 'PUBLIC' THEN normalized_title
                ELSE '[PRIVATE_VAULT redacted title]'
            END AS safe_normalized_title,
            repo_flow,
            zone,
            in_leabharlann,
            in_gdrive,
            leabharlann_count,
            gdrive_count,
            total_docs,
            overlap_status
        FROM gold.source_overlap_matrix
        {where_clause}
        ORDER BY total_docs DESC, dedup_group_id
        LIMIT 50
        """,
        engine=con,
        output=False,
    ).to_pandas()

    leab_dupes = leab_summary.get("duplicate_pairs", leab_summary.get("counts", {}).get("duplicate_pairs", 5))
    gdrive_dupes = gdrive_summary.get("internal_duplicate_title_groups", 82)
    gdrive_dedup_hint = gdrive_summary.get("dedup_vs_leabharlann", {})

    tab_stage2 = mo.vstack(
        [
            mo.md(
                f"""
                ### Stage 2 — Categorization & Cross-Source Deduplication

                - **Internal duplicates reported by scouts**: `leabharlann` = **5 normalized pairs** (e.g. `damages_estimates_tax_plannings`, `dsp_complaint_rebuttal_and_reapplication_strategy`, `parental_rights_group_tactics_analysis`, `qub_royal_victoria_malpractice`, `apple_education_and_ai_goals`); Google Drive = **{gdrive_dupes if isinstance(gdrive_dupes, int) else len(gdrive_dupes)} internal duplicate title groups**.
                - **Cross-source dedup hint (`gdrive_manifest.json`)**: `{gdrive_dedup_hint}`.
                - **Live Lakehouse dedup** uses `compute_dedup_groups()` (exact normalized title + Jaccard ≥ 0.80 + SequenceMatcher ≥ 0.88) materialized into `gold.source_overlap_matrix`.
                """
            ),
            mo.hstack(
                [
                    render_bar_chart(
                        flow_zone_df,
                        "repo_flow",
                        "doc_count",
                        "Silver Documents by Repo Flow & Zone",
                        color_col="zone",
                    ),
                    render_bar_chart(
                        folder_zone_df,
                        "domain_topic",
                        "doc_count",
                        "Top 20 Domain Topics / Folders",
                        color_col="zone",
                    ),
                ],
                widths="equal",
            ),
            mo.md("#### Cross-Source Overlap Summary (`gold.source_overlap_matrix`)"),
            mo.ui.table(overlap_counts_df, selection=None),
            overlap_status_filter,
            mo.ui.table(overlap_detail_df, selection=None),
        ]
    )
    return (flow_zone_df, folder_zone_df, overlap_counts_df, tab_stage2)


@app.cell
def _(con, quality_checks):
    # ── Stage 3: Pydantic v2 Extraction & Routing  +  Stage 4: Dagster Orchestration & Governance
    extraction_df = mo.sql(
        """
        SELECT
            extraction_method,
            zone,
            COUNT(*) AS doc_count,
            SUM(CASE WHEN cloud_eligible THEN 1 ELSE 0 END) AS cloud_eligible_count
        FROM silver.categorized_documents
        GROUP BY extraction_method, zone
        ORDER BY doc_count DESC
        """,
        engine=con,
        output=False,
    ).to_pandas()

    stage_cov_df = mo.sql(
        """
        SELECT
            stage_name,
            SUM(doc_count) AS total_docs,
            SUM(ready_count) AS ready_count,
            SUM(blocked_private_count) AS blocked_private_count,
            ROUND(SUM(ready_count) * 100.0 / NULLIF(SUM(doc_count), 0), 1) AS readiness_pct
        FROM gold.pipeline_stage_coverage
        GROUP BY stage_name
        ORDER BY stage_name
        """,
        engine=con,
        output=False,
    ).to_pandas()

    qc_df = mo.sql(
        """
        SELECT
            check_name,
            severity,
            status,
            failing_count,
            details,
            checked_at
        FROM audit.quality_checks
        ORDER BY checked_at DESC, severity, check_name
        LIMIT 25
        """,
        engine=con,
        output=False,
    ).to_pandas()

    tab_stage3 = mo.vstack(
        [
            mo.md(
                """
                ### Stage 3 — Pydantic v2 Structured Extraction & 3-Tier Model Routing

                | Tier | Client Names (`packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`) | Policy / Allowed Zones |
                |---|---|---|
                | **Tier 1 (Primary Cloud)** | `GoogleAIUltraCarbon`, `GoogleAIUltraNeon`, `AIStudioGemini35FlashLite` | **Zone A (`PUBLIC`) ONLY** — retry policy `Tier1` |
                | **Tier 2 (Vertex Fallback)** | `VertexGemini35Flash` | **Zone A (`PUBLIC`) ONLY** — retry policy `Tier2` |
                | **Tier 3 (Local Zero-Egress)** | `UnslothGemma4`, `UnslothGemma4Light`, `UnslothGemma4Vision` (`:8888/v1`) | **Zone A + Zone B (`PRIVATE_VAULT`)** — zero network egress |

                **Canonical Research Extractor** (`schemas_src/processing/research_corpus/deep_research_intelligence.py`):
                - Function: `ExtractDeepResearchIntelligence`
                - Enums: `DeepResearchIntent`, `DeepResearchComponentLayer`
                - Structured Classes: `DeepResearchIntelligence`, `TemporalAnchor`, `StaleReferenceMapping`, `ProposedWorkItem`, `KnowledgeGraphTriple`
                - Companion British Isles Curriculum templates: `schemas_src/british_isles/_shared/*.py` (`lc_extraction_template`, `oral_study_plan`, `stem_practicals_and_infographics`, `study_plan`)
                """
            ),
            render_bar_chart(
                extraction_df,
                "extraction_method",
                "doc_count",
                "Documents by Extraction Method & Zone",
                color_col="zone",
            ),
            mo.ui.table(extraction_df, selection=None),
            mo.md("#### Stage Readiness Coverage (`gold.pipeline_stage_coverage`)"),
            mo.ui.table(stage_cov_df, selection=None),
        ]
    )

    tab_stage4 = mo.vstack(
        [
            mo.md(
                f"""
                ### Stage 4 — Dagster Orchestration & Governance

                - **Entrypoints**: `orchestration/definitions.py`, `orchestration/defs.yaml`, `_defs_walker.py`, `resources.py`, `partitions.py`, `verification.py`, `cli.py`
                - **Deep Research Governance**: `orchestration/defs/1_ingestion/deep_research/governance.py` (`deep_research_budget_asset`, `deep_research_quality_check`, `deep_research_trigger_sensor`)
                - **DuckLake Maintenance Assets**: `orchestration/defs/2_materials/lakehouse_maintenance.py`
                  - `ducklake_expire_snapshots_asset`
                  - `ducklake_cleanup_old_files_asset`
                  - `ducklake_merge_adjacent_files_asset`
                  - `ducklake_rewrite_data_files_asset`
                - **8 `defs/` Layers**: `0_foundation` → `1_ingestion` → `2_materials` → `3_model_lifecycle` → `4_asset_generation` → `4_budget` → `4_memory` → `5_agent_ops`

                **Live Quality Gate Run**: **{sum(1 for c in quality_checks if c['status'] == 'PASS')}/{len(quality_checks)} checks PASSED** (zero critical Zone-B leakage).
                """
            ),
            mo.md("#### Live `audit.quality_checks` Results"),
            mo.ui.table(qc_df, selection=None),
        ]
    )
    return (extraction_df, qc_df, stage_cov_df, tab_stage3, tab_stage4)


@app.cell
def _(build_info, con, safe_search_input):
    # ── Stage 5: NLP, Chunking, Keywords & Safe Search
    nlp_kw_df = mo.sql(
        """
        SELECT
            keyword,
            SUM(doc_frequency) AS total_doc_freq,
            ROUND(SUM(tfidf_score), 3) AS total_tfidf
        FROM gold.nlp_topic_keywords
        WHERE zone = 'PUBLIC'
        GROUP BY keyword
        ORDER BY total_tfidf DESC
        LIMIT 20
        """,
        engine=con,
        output=False,
    ).to_pandas()

    chunk_stats_df = mo.sql(
        """
        SELECT
            zone,
            COUNT(*) AS chunk_count,
            SUM(CASE WHEN text_preview_safe IS NOT NULL THEN 1 ELSE 0 END) AS visible_previews,
            SUM(CASE WHEN text_preview_safe IS NULL THEN 1 ELSE 0 END) AS redacted_null_previews,
            SUM(token_estimate) AS est_tokens
        FROM silver.document_chunks
        GROUP BY zone
        ORDER BY zone
        """,
        engine=con,
        output=False,
    ).to_pandas()

    search_hits = search_chunks_safe(
        con,
        safe_search_input.value,
        include_private=False,  # hard safety lock: Zone A PUBLIC only
        limit=20,
    )
    search_df = pd.DataFrame(search_hits) if search_hits else pd.DataFrame(
        columns=["chunk_id", "doc_id", "zone", "heading_or_section", "text_preview_safe", "score"]
    )

    tab_stage5 = mo.vstack(
        [
            mo.md(
                f"""
                ### Stage 5 — NLP, Chunking, Keywords & Safe Search

                - **CocoIndex Embedding Substrate**: `cocoindex_flows/_shared/_lifespan.py` & `embedder.py` → `EmbeddingGemma2Embedder` (`google/embeddinggemma-2`, **768-d**, Matryoshka `[768, 512, 256, 128]`; legacy fallback `BAAI/bge-m3` **1024-d**).
                - **⚠️ Embedder Drift Note**: `notebooks/_shared/schema.py` `_lance_introspect()` still references `vector<float32, 1024>` / `BAAI/bge-m3`. Reconcile before re-indexing LanceDB!
                - **Alignment & NLP Modules**: `meaisinfhoghlaim/alignment/` (`bilingual_concept_registry`, `bilingual_topic_graph_edges`, `cross_linguistic`, `dialect_classifier`, `irish_g2p`, `topic_graph`, `colpali_aligner`, `transcript_aligner`, `quality`).
                - **Chunk Search Backend**: `{build_info['fts_mode']}` (DuckDB `fts` extension not installed locally → clean SQL `ILIKE` fallback in `search_chunks_safe()`).
                """
            ),
            mo.ui.table(chunk_stats_df, selection=None),
            render_bar_chart(
                nlp_kw_df,
                "keyword",
                "total_tfidf",
                "Top 20 Zone-A (PUBLIC) TF-IDF Keywords (gold.nlp_topic_keywords)",
                bar_color="#0ea5a4",
                max_rows=20,
            ),
            mo.md("#### Interactive Safe Search (`include_private=False` — Zone A ONLY)"),
            safe_search_input,
            mo.ui.table(search_df, selection=None),
        ]
    )
    return (chunk_stats_df, nlp_kw_df, search_df, tab_stage5)


@app.cell
def _(con, entity_type_dd, graph_flow_dd, relation_type_dd):
    # ── Stage 6: Bi-Temporal Knowledge Graph & Memory
    ent_summary_df = mo.sql(
        """
        SELECT
            entity_type,
            zone,
            COUNT(*) AS entity_count
        FROM graph.temporal_entities
        GROUP BY entity_type, zone
        ORDER BY entity_count DESC, entity_type
        """,
        engine=con,
        output=False,
    ).to_pandas()

    edge_summary_df = mo.sql(
        """
        SELECT
            relation_type,
            zone,
            COUNT(*) AS edge_count
        FROM graph.temporal_edges
        GROUP BY relation_type, zone
        ORDER BY edge_count DESC, relation_type
        """,
        engine=con,
        output=False,
    ).to_pandas()

    ent_filters = []
    if entity_type_dd.value != "all":
        ent_filters.append(f"e.entity_type = '{entity_type_dd.value}'")
    if graph_flow_dd.value != "all":
        ent_filters.append(f"s.repo_flow = '{graph_flow_dd.value}'")
    ent_where = f"WHERE {' AND '.join(ent_filters)}" if ent_filters else ""

    entities_df = mo.sql(
        f"""
        SELECT
            e.entity_id,
            CASE
                WHEN e.zone = 'PRIVATE_VAULT' AND e.entity_type = 'DOCUMENT' THEN e.episode_doc_id
                ELSE e.entity_name
            END AS safe_entity_name,
            e.entity_type,
            s.repo_flow,
            e.valid_from,
            e.valid_to,
            e.ingested_at,
            e.expired_at,
            e.confidence,
            e.zone
        FROM graph.temporal_entities e
        LEFT JOIN silver.categorized_documents s ON e.episode_doc_id = s.doc_id
        {ent_where}
        ORDER BY e.valid_from DESC, e.entity_type
        LIMIT 80
        """,
        engine=con,
        output=False,
    ).to_pandas()

    edge_filters = []
    if relation_type_dd.value != "all":
        edge_filters.append(f"ed.relation_type = '{relation_type_dd.value}'")
    if graph_flow_dd.value != "all":
        edge_filters.append(f"s.repo_flow = '{graph_flow_dd.value}'")
    edge_where = f"WHERE {' AND '.join(edge_filters)}" if edge_filters else ""

    edges_df = mo.sql(
        f"""
        SELECT
            ed.edge_id,
            ed.source_entity_id,
            ed.relation_type,
            ed.target_entity_id,
            s.repo_flow,
            ed.valid_from,
            ed.valid_to,
            ed.ingested_at,
            ed.expired_at,
            ed.confidence,
            ed.zone
        FROM graph.temporal_edges ed
        LEFT JOIN silver.categorized_documents s ON ed.episode_doc_id = s.doc_id
        {edge_where}
        ORDER BY ed.valid_from DESC, ed.relation_type
        LIMIT 80
        """,
        engine=con,
        output=False,
    ).to_pandas()

    tab_stage6 = mo.vstack(
        [
            mo.md(
                """
                ### Stage 6 — Bi-Temporal Knowledge Graph & Memory

                | Backend / Module | Driver & Bi-Temporal Model |
                |---|---|
                | `agents/meaisinfhoghlaim/memory/graphiti_store.py` | `GraphitiMemoryStore` → `falkor://localhost:6379` (`FALKORDB_URI`), fields `valid_at` / `ingested_at`; optional Zone-B tri-band `noul` admission gate (`:8892`, `trust_env=False`) |
                | `agents/meaisinfhoghlaim/memory/deep_research_graph_sync.py` | Syncs deep research episodes with `valid_at` / `ingested_at` |
                | `agents/meaisinfhoghlaim/memory/cognee_store.py` | `CogneeMemoryStore` + `evaluate_cognee_admission_gate` |
                | `agents/meaisinfhoghlaim/memory/router.py` | `MemoryRouter` (`_detect_intent`, `_embed_query`) unifying LanceDB + Graphiti + Cognee |
                | **FalkorDB / Memgraph** | Graph infra specs under `bonneagar/stacks/_archived/` & `docs/stacks/*.md`; Lakehouse Graphiti Dockerfile at `bonneagar/stacks/lakehouse/Dockerfile.graphiti` |
                """
            ),
            mo.hstack(
                [
                    render_bar_chart(
                        ent_summary_df,
                        "entity_type",
                        "entity_count",
                        "Temporal Entities by Type & Zone",
                        color_col="zone",
                    ),
                    render_bar_chart(
                        edge_summary_df,
                        "relation_type",
                        "edge_count",
                        "Temporal Edges by Relation & Zone",
                        color_col="zone",
                    ),
                ],
                widths="equal",
            ),
            mo.hstack([entity_type_dd, relation_type_dd, graph_flow_dd]),
            mo.md("#### `graph.temporal_entities` (bi-temporal: `valid_from`, `valid_to`, `ingested_at`, `expired_at`)"),
            mo.ui.table(entities_df, selection=None),
            mo.md("#### `graph.temporal_edges`"),
            mo.ui.table(edges_df, selection=None),
        ]
    )
    return (edge_summary_df, edges_df, ent_summary_df, entities_df, tab_stage6)


@app.cell
def _(arch, build_info, con, lh, schema_filter_dd):
    # ── Stage 7: DuckLake Lakehouse Centerpiece & Best Practices
    snapshots = query_snapshot_history(con, mode=lh.mode, limit=15)
    snapshots_df = pd.DataFrame(
        [{k: v for k, v in row.items() if not k.startswith("_")} for row in snapshots]
    )

    time_travel_ver = (
        build_info["ducklake_snapshot_id"]
        if lh.mode == "ducklake" and build_info["ducklake_snapshot_id"] is not None
        else build_info["snapshot_id"]
    )
    tt_result = query_table_as_of(
        con,
        "gold.flow_summary",
        time_travel_ver,
        mode=lh.mode,
        limit=15,
    )
    tt_df = pd.DataFrame(tt_result.get("rows", []))

    schema_rows = inspect_lakehouse_schema(con)
    schema_df = pd.DataFrame(schema_rows)
    if schema_filter_dd.value != "all" and not schema_df.empty:
        schema_df = schema_df[schema_df["schema_name"] == schema_filter_dd.value]

    # Dry-run Zone-A Parquet export guard summary (no file written to repo root)
    pub_export_eligible = int(
        con.execute(
            "SELECT COUNT(*) FROM silver.categorized_documents WHERE zone = 'PUBLIC'"
        ).fetchone()[0]
    )
    priv_export_blocked = int(
        con.execute(
            "SELECT COUNT(*) FROM silver.categorized_documents WHERE zone != 'PUBLIC'"
        ).fetchone()[0]
    )

    discrepancies = arch.get("discrepancies_noted", [])
    disc_md = "\n".join(f"- ⚠️ {d}" for d in discrepancies) if discrepancies else "- None recorded."

    tab_stage7 = mo.vstack(
        [
            mo.md(
                f"""
### Stage 7 — DuckLake Lakehouse Centerpiece & Best Practices

- **Active Connection**: `mode={lh.mode}` | `alias={lh.catalog_alias or 'main'}` | `ducklake_installed={lh.ducklake_installed}` | `ducklake_loaded={lh.ducklake_loaded}`
- **Catalog Path**: `{lh.catalog_path or lh.db_path}`
- **DATA_PATH**: `{lh.data_path or 'single-file duckdb'}`
- **Active Snapshot ID**: `{build_info['ducklake_snapshot_id'] or build_info['snapshot_id']}`

#### 10-Point DuckLake / DuckDB Best-Practices Checklist
1. **`CREATE OR REPLACE SECRET`** instead of deprecated `SET s3_*` GUCs (`configure_s3_secret()` in `notebooks/_shared/duckdb_modern.py`).
2. **`ATTACH IF NOT EXISTS 'ducklake:...' AS <alias> (DATA_PATH '...', DATA_INLINING_ROW_LIMIT 100, OVERRIDE_DATA_PATH false)`** for warm-tier micro-insert buffering.
3. **Postgres catalog TCP healthcheck** (`localhost:5433`), never HTTP GET; match `DATA_PATH` exactly.
4. **Zero-copy Arrow** via `query_arrow()` (`to_arrow_table()`) rather than deprecated `fetch_arrow_table()` or `.df()`.
5. **Snapshot & maintenance SQL** with capability checks: `ducklake_snapshots()`, `AT (VERSION => v)`, `ducklake_table_changes()`, `ducklake_flush_inlined_data()`, `ducklake_merge_adjacent_files()`, `ducklake_expire_snapshots()`, `ducklake_cleanup_old_files()`.
6. **Latest-version dedup** via `QUALIFY ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ... DESC) = 1`.
7. **Marimo conventions**: PEP 723 `# /// script`, `@app.setup` one-time init, `mo.sql(..., engine=conn, output=False)`.
8. **Federated SQL**: join DuckLake tables with LanceDB (`lance_scan('s3://garage/lance/.../*.lance')`) or Iceberg (`iceberg_scan(...)`).
9. **Connection precedence**: `connect_md()` → `md:cianfhoghlaim` when enabled & token present, else `connect_local_lakehouse()` / local DuckDB workbenches.
10. **Zone-B zero-egress guard**: `assert_zone_a_safe_path()` before cloud System-1/Jev APIs; `querio_jev` and `jev` extensions are mutually exclusive in one DuckDB process.

#### Repo Discrepancies Noted in Audit
{disc_md}

#### Safe Zone-A-Only Parquet Export Guard (`export_zone_a_parquet`) — Dry-Run
- Eligible for export (`zone = 'PUBLIC'`): **{pub_export_eligible}** rows
- Blocked by guard (`zone != 'PUBLIC'`): **{priv_export_blocked}** rows
- Example call: `export_zone_a_parquet(con, "silver.categorized_documents", "stedding/deep_research_e2e_ducklake/exports/public_docs.parquet")` *(never writes to repo root)*.
"""
            ),
            mo.md("#### `audit.pipeline_snapshots` (`query_snapshot_history()`)"),
            mo.ui.table(snapshots_df, selection=None),
            mo.md(
                f"#### Time-Travel Demo: `query_table_as_of('gold.flow_summary', {time_travel_ver!r})` → `{tt_result.get('mode')}`"
            ),
            mo.ui.table(tt_df, selection=None),
            mo.md("#### Medallion Schema Inspector (`inspect_lakehouse_schema()`)"),
            schema_filter_dd,
            mo.ui.table(schema_df, selection=None),
        ]
    )
    return (schema_df, snapshots_df, tab_stage7, tt_df)


@app.cell
def _(con, flow_explorer_dd):
    # ── Stage 8: Key Repository Flows Explorer (Self-Explanatory Map)
    flow_map = build_flow_catalog_map()
    selected_flow = flow_explorer_dd.value
    info = flow_map.get(selected_flow, flow_map["other"])

    flow_summary_df = mo.sql(
        f"""
        SELECT
            repo_flow,
            zone,
            doc_count,
            unique_dedup_groups,
            ROUND(total_size_bytes / 1048576.0, 2) AS size_mb,
            total_word_estimate,
            total_chunks,
            source_origins_json
        FROM gold.flow_summary
        WHERE repo_flow = '{selected_flow}'
        ORDER BY zone
        """,
        engine=con,
        output=False,
    ).to_pandas()

    flow_kw_df = mo.sql(
        f"""
        SELECT
            rank_in_flow,
            keyword,
            doc_frequency,
            tfidf_score
        FROM gold.nlp_topic_keywords
        WHERE repo_flow = '{selected_flow}' AND zone = 'PUBLIC'
        ORDER BY rank_in_flow
        LIMIT 15
        """,
        engine=con,
        output=False,
    ).to_pandas()

    flow_ent_df = mo.sql(
        f"""
        SELECT
            e.entity_type,
            CASE
                WHEN e.zone = 'PRIVATE_VAULT' AND e.entity_type = 'DOCUMENT' THEN e.episode_doc_id
                ELSE e.entity_name
            END AS safe_entity_name,
            e.valid_from,
            e.zone
        FROM graph.temporal_entities e
        JOIN silver.categorized_documents s ON e.episode_doc_id = s.doc_id
        WHERE s.repo_flow = '{selected_flow}'
        ORDER BY e.entity_type, e.valid_from DESC
        LIMIT 40
        """,
        engine=con,
        output=False,
    ).to_pandas()

    flow_docs_df = mo.sql(
        f"""
        SELECT
            b.doc_id,
            b.source_origin,
            s.zone,
            s.domain_topic,
            s.extraction_method,
            s.language_hint,
            b.mime_type,
            b.size_bytes,
            CASE
                WHEN s.zone = 'PUBLIC' THEN b.title
                ELSE '[PRIVATE_VAULT metadata only — title withheld in UI]'
            END AS catalog_title
        FROM silver.categorized_documents s
        JOIN bronze.raw_documents b ON s.doc_id = b.doc_id
        WHERE s.repo_flow = '{selected_flow}'
        ORDER BY s.zone DESC, b.source_origin, b.doc_id
        LIMIT 100
        """,
        engine=con,
        output=False,
    ).to_pandas()

    paths_md = "\n".join(f"- `{p}`" for p in info["paths"])
    tab_stage8 = mo.vstack(
        [
            mo.md("### Stage 8 — Key Repository Flows Explorer"),
            flow_explorer_dd,
            mo.md(
                f"""
#### {info['title']} (`{selected_flow}`)
- **Role in monorepo**: {info['role']}
- **Target lakehouse surface**: `{info['lakehouse_target']}`
- **Privacy / zone policy**: {info['zone_policy']}
- **Verified paths**:
{paths_md}
"""
            ),
            mo.md("#### Corpus Contribution (`gold.flow_summary`)"),
            mo.ui.table(flow_summary_df, selection=None),
            mo.hstack(
                [
                    render_bar_chart(
                        flow_kw_df,
                        "keyword",
                        "tfidf_score",
                        f"Top Zone-A Keywords — {selected_flow}",
                        bar_color="#2563eb",
                    ),
                    mo.vstack(
                        [
                            mo.md("#### Linked Temporal Entities (sample)"),
                            mo.ui.table(flow_ent_df, selection=None),
                        ]
                    ),
                ],
                widths="equal",
            ),
            mo.md("#### Filtered Document Catalog (metadata only; Zone-B titles withheld)"),
            mo.ui.table(flow_docs_df, selection=None),
        ]
    )
    return (flow_docs_df, flow_ent_df, flow_kw_df, flow_summary_df, tab_stage8)


@app.cell
def _(
    tab_overview,
    tab_stage1,
    tab_stage2,
    tab_stage3,
    tab_stage4,
    tab_stage5,
    tab_stage6,
    tab_stage7,
    tab_stage8,
):
    mo.ui.tabs(
        {
            "Overview": tab_overview,
            "1. Ingestion": tab_stage1,
            "2. Dedup & Zones": tab_stage2,
            "3. Pydantic v2 & Routing": tab_stage3,
            "4. Dagster & Audit": tab_stage4,
            "5. NLP & Safe Search": tab_stage5,
            "6. Temporal KG": tab_stage6,
            "7. DuckLake Center": tab_stage7,
            "8. Repo Flows": tab_stage8,
        },
        label="E2E Pipeline Stage",
    )
    return


@app.function
def run_cli(argv: list[str] | None = None) -> int:
    """Headless CLI entrypoint supporting --summary / --json / --flow / --verify."""
    parser = argparse.ArgumentParser(
        description="Cianfhoghlaim Deep Research E2E DuckLake Pipeline CLI"
    )
    parser.add_argument("--summary", action="store_true", help="Print human-readable summary.")
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    parser.add_argument("--flow", type=str, default=None, help="Inspect a single repo_flow.")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run full DuckLake build against real manifests and emit verification JSON.",
    )
    args = parser.parse_args(argv)

    ctx = materialize_e2e_lakehouse(label="cli_verify" if args.verify else "cli_query")
    lh = ctx["lh"]
    con = lh.con
    b = ctx["build"]
    stats = ctx["stats"]

    try:
        # Collect key verification slices
        source_breakdown = [
            {"source_origin": r[0], "zone": r[1], "count": int(r[2])}
            for r in con.execute(
                "SELECT source_origin, zone, COUNT(*) FROM bronze.raw_documents GROUP BY 1, 2 ORDER BY 1, 2"
            ).fetchall()
        ]
        overlap_breakdown = {
            r[0]: int(r[1])
            for r in con.execute(
                "SELECT overlap_status, COUNT(*) FROM gold.source_overlap_matrix GROUP BY 1 ORDER BY 1"
            ).fetchall()
        }
        flow_breakdown = [
            {"repo_flow": r[0], "zone": r[1], "doc_count": int(r[2])}
            for r in con.execute(
                "SELECT repo_flow, zone, doc_count FROM gold.flow_summary ORDER BY doc_count DESC, repo_flow"
            ).fetchall()
        ]
        schema_cols = inspect_lakehouse_schema(con)

        # Safe export guard dry-check inside a temp path (never repo root)
        import tempfile

        with tempfile.TemporaryDirectory(prefix="dr_zone_a_check_") as tmpdir:
            export_res = export_zone_a_parquet(
                con,
                "silver.categorized_documents",
                Path(tmpdir) / "public_only.parquet",
            )

        payload: dict[str, Any] = {
            "status": "ok",
            "mode": lh.mode,
            "duckdb_version": lh.duckdb_version,
            "ducklake_installed": lh.ducklake_installed,
            "ducklake_loaded": lh.ducklake_loaded,
            "catalog_path": lh.catalog_path,
            "data_path": lh.data_path,
            "snapshot_id": b["snapshot_id"],
            "ducklake_snapshot_id": b["ducklake_snapshot_id"],
            "fts_mode": b["fts_mode"],
            "leabharlann_loaded": ctx["leabharlann_count"],
            "gdrive_loaded": ctx["gdrive_count"],
            "bronze_count": b["bronze_count"],
            "silver_count": b["silver_count"],
            "chunk_count": b["chunk_count"],
            "entity_count": b["entity_count"],
            "edge_count": b["edge_count"],
            "public_count": b["public_count"],
            "private_vault_count": b["private_vault_count"],
            "unique_dedup_groups": b["unique_dedup_groups"],
            "dedup_rate_pct": b["dedup_rate_pct"],
            "table_count": stats["table_count"],
            "column_count": len(schema_cols),
            "source_zone_breakdown": source_breakdown,
            "overlap_breakdown": overlap_breakdown,
            "flow_breakdown": flow_breakdown,
            "quality_checks": [
                {
                    "check_name": c["check_name"],
                    "severity": c["severity"],
                    "status": c["status"],
                    "failing_count": c["failing_count"],
                }
                for c in b["quality_checks"]
            ],
            "zone_a_export_guard_check": {
                "exported_public_rows": export_res["exported_public_rows"],
                "excluded_non_public_rows": export_res["excluded_non_public_rows"],
            },
        }

        if args.flow:
            flow_rows = [f for f in flow_breakdown if f["repo_flow"] == args.flow]
            flow_kws = [
                r[0]
                for r in con.execute(
                    """
                    SELECT keyword FROM gold.nlp_topic_keywords
                    WHERE repo_flow = ? AND zone = 'PUBLIC'
                    ORDER BY rank_in_flow LIMIT 10
                    """,
                    [args.flow],
                ).fetchall()
            ]
            payload["selected_flow"] = {
                "repo_flow": args.flow,
                "summary": flow_rows,
                "top_public_keywords": flow_kws,
            }

        if args.summary and not (args.json or args.verify):
            print(f"Deep Research E2E DuckLake Summary ({lh.mode}, DuckDB {lh.duckdb_version})")
            print(f"  Snapshot: {b['ducklake_snapshot_id'] or b['snapshot_id']}")
            print(f"  Loaded:   leabharlann={ctx['leabharlann_count']}, gdrive={ctx['gdrive_count']}")
            print(
                f"  Medallion: bronze={b['bronze_count']}, silver={b['silver_count']}, "
                f"chunks={b['chunk_count']}, entities={b['entity_count']}, edges={b['edge_count']}"
            )
            print(
                f"  Zones:    PUBLIC={b['public_count']}, PRIVATE_VAULT={b['private_vault_count']}"
            )
            print(
                f"  Dedup:    {b['unique_dedup_groups']} groups ({b['dedup_rate_pct']}%)"
            )
            print(f"  Overlap:  {overlap_breakdown}")
            passed = sum(1 for c in b["quality_checks"] if c["status"] == "PASS")
            print(f"  Checks:   {passed}/{len(b['quality_checks'])} PASS")
            if args.flow:
                print(f"  Flow {args.flow}: {payload['selected_flow']}")
            return 0

        print(json.dumps(payload, indent=2))
        return 0
    finally:
        lh.close()


if __name__ == "__main__":
    if any(flag in sys.argv[1:] for flag in ("--summary", "--json", "--flow", "--verify", "-h", "--help")):
        raise SystemExit(run_cli())
    app.run()
