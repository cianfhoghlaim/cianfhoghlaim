# /// script
# requires-python = ">=3.12"
# dependencies = ["marimo>=0.20.0", "duckdb>=1.2.0", "pandas"]
# ///

"""End-to-End Pipeline Debugger — Manual Investigation & Troubleshooting Workbench.

Traces all 7 funnel stages in one reactive Marimo screen:
  1. Local Disk (`../stedding/downloads/british_isles/`)
  2. Corpus Manifest DuckDB (`british_isles_corpus_manifest.duckdb`)
  3. Garage S3 (`:3900`)
  4. DuckLake Postgres (`:5433/ducklake_cianfhoghlaim`)
  5. Pydantic v2 Extracted Schemas & Tuatha Workbench (`tuatha_workbench.duckdb`)
  6. LanceDB Vector Chunks (`data/lancedb`)
  7. RAGAS Evaluations & HITL Approvals (`observability_lineage.duckdb` + `hitl_reviews.duckdb`)

Run with:
    uv run marimo edit --no-sandbox notebooks/00_e2e_pipeline_debugger.py
"""

import marimo

__generated_with = "0.23.13"
app = marimo.App(width="full", app_title="Cianfhoghlaim E2E Pipeline Debugger")


@app.cell
def imports():
    import sys
    from pathlib import Path

    import duckdb
    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parent.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from observability.hitl_ops_service import get_lakehouse_and_observability_snapshot
    from observability.storage_inventory_service import get_storage_and_lakehouse_map

    return (
        Path,
        duckdb,
        get_lakehouse_and_observability_snapshot,
        get_storage_and_lakehouse_map,
        mo,
        pd,
        repo_root,
    )


@app.cell
def funnel_overview(
    get_lakehouse_and_observability_snapshot,
    get_storage_and_lakehouse_map,
    mo,
    pd,
):
    smap = get_storage_and_lakehouse_map(include_live_docker=True)
    obs = get_lakehouse_and_observability_snapshot()

    sub_df = pd.DataFrame(
        [
            {
                "tier": s["tier"],
                "subnation": s["name"],
                "pdfs_on_disk": s["pdf_count"],
                "total_files": s["total_files"],
                "size_mb": s["size_mb"],
                "authorities": s["authorities"],
            }
            for s in smap["subnations"]
        ]
    )
    garage_df = pd.DataFrame(smap["garage_buckets"]) if smap["garage_buckets"] else pd.DataFrame([{"bucket": "(docker offline)", "objects": 0, "size_human": "0 B"}])

    mo.vstack(
        [
            mo.md(
                "# End-to-End Pipeline Debugger (Disk → Manifest → Garage S3 → DuckLake → Pydantic v2 → LanceDB → RAGAS)\n\n"
                f"**Sync Gap**: `{smap['sync_gap_note']}`  \n"
                f"**DuckLake Active Tables (`:5433`)**: `{len(smap['ducklake_tables'])}` | "
                f"**HITL Approvals**: `{obs.get('hitl_counts', {})}`"
            ),
            mo.md("## Stage 1–3: Sub-Nation Disk Inventory & Garage S3 Buckets"),
            mo.ui.table(sub_df, selection=None),
            mo.ui.table(garage_df, selection=None),
        ]
    )
    return


@app.cell
def manifest_inspector(Path, duckdb, mo, pd, repo_root):
    manifest_db = repo_root.parent / "stedding" / "lakehouse" / "british_isles_corpus_manifest.duckdb"
    if not manifest_db.exists():
        view = mo.md(
            "> `british_isles_corpus_manifest.duckdb` not found. Run: "
            "`uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --write-duckdb`"
        )
    else:
        _con = duckdb.connect(str(manifest_db), read_only=True)
        try:
            agg_df = _con.sql(
                """
                SELECT subnation, qualification, doc_kind, COUNT(*) AS pdfs,
                       ROUND(SUM(size_bytes) / 1048576.0, 2) AS size_mb
                FROM corpus_manifest.british_isles_pdfs
                GROUP BY 1, 2, 3
                ORDER BY pdfs DESC
                LIMIT 50
                """
            ).df()
        finally:
            _con.close()
        view = mo.vstack(
            [
                mo.md("## Stage 2: `british_isles_corpus_manifest.duckdb` Breakdown"),
                mo.ui.table(agg_df, selection=None),
            ]
        )
    view
    return


@app.cell
def lineage_and_politics_inspector(duckdb, mo, pd, repo_root):
    pol_db = repo_root.parent / "stedding" / "lakehouse" / "british_isles_politics.duckdb"
    pol_rows = []
    if pol_db.exists():
        _pol_con = duckdb.connect(str(pol_db), read_only=True)
        try:
            for tbl in (
                "official_jurisdiction_portals",
                "political_parties_master",
                "political_people_roles",
                "political_social_media_timeline",
            ):
                try:
                    cnt = _pol_con.execute(f"SELECT count(*) FROM cianchosaint_politics.{tbl}").fetchone()[0]
                    pol_rows.append({"table": f"cianchosaint_politics.{tbl}", "rows": int(cnt), "zone": "PUBLIC OSINT"})
                except Exception:
                    pass
        finally:
            _pol_con.close()

    mo.vstack(
        [
            mo.md("## Cianchosaint Zone A (`british_isles_politics.duckdb` — Public OSINT)"),
            mo.ui.table(pd.DataFrame(pol_rows), selection=None) if pol_rows else mo.md("_No public politics tables found._"),
        ]
    )
    return


if __name__ == "__main__":
    app.run()
