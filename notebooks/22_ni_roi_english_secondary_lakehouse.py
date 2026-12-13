import marimo

__generated_with = "0.14.10"
app = marimo.App(width="full")


@app.cell
def _():
    import os
    from pathlib import Path
    import duckdb
    import marimo as mo
    import pandas as pd

    return Path, duckdb, mo, os, pd


@app.cell
def _(Path, duckdb, mo, os, pd):
    pg_host = os.environ.get("POSTGRES_HOST", "lakehouse-postgres")
    pg_port = os.environ.get("POSTGRES_PORT", "5432")
    pg_user = os.environ.get("POSTGRES_USER", "lakekeeper")
    pg_pw = os.environ.get("POSTGRES_PASSWORD", "")
    duck_mirror = Path("/data/ni_roi_secondary_lakehouse.duckdb")
    if not duck_mirror.exists():
        duck_mirror = Path(__file__).resolve().parents[1] / "data" / "ni_roi_secondary_lakehouse.duckdb"

    con = duckdb.connect()
    source_label = "DuckDB Local Mirror"
    connected = False
    if pg_pw:
        try:
            con.execute("LOAD postgres;")
            dsn = f"host={pg_host} port={pg_port} dbname=ducklake_cianfhoghlaim user={pg_user} password={pg_pw}"
            con.execute(f"ATTACH '{dsn}' AS lh (TYPE POSTGRES, READ_ONLY);")
            con.execute("SELECT COUNT(*) FROM lh.cianfhoghlaim.subject_registry").fetchone()
            source_label = f"Live Lakehouse Postgres ({pg_host}:{pg_port}/ducklake_cianfhoghlaim)"
            connected = True
        except Exception:
            try:
                con.execute("INSTALL postgres; LOAD postgres;")
                dsn = f"host=127.0.0.1 port=5433 dbname=ducklake_cianfhoghlaim user={pg_user} password={pg_pw}"
                con.execute(f"ATTACH '{dsn}' AS lh (TYPE POSTGRES, READ_ONLY);")
                con.execute("SELECT COUNT(*) FROM lh.cianfhoghlaim.subject_registry").fetchone()
                source_label = "Live Lakehouse Postgres (127.0.0.1:5433/ducklake_cianfhoghlaim)"
                connected = True
            except Exception:
                connected = False

    if not connected and duck_mirror.exists():
        con.execute(f"ATTACH '{duck_mirror.as_posix()}' AS lh (READ_ONLY);")
        source_label = f"DuckDB Lakehouse Mirror ({duck_mirror.name})"
        connected = True

    cohorts_df = (
        con.execute("SELECT jurisdiction, stage, board, subject_slug, display_name, language FROM lh.cianfhoghlaim.subject_registry ORDER BY jurisdiction, stage, subject_slug").df()
        if connected
        else pd.DataFrame()
    )
    ni_docs_df = (
        con.execute("SELECT stage, subject, doc_kind, title, page_count, extractor_used, source_url FROM lh.cianfhoghlaim.ni_secondary_documents ORDER BY stage, subject").df()
        if connected
        else pd.DataFrame()
    )
    english_df = (
        con.execute("SELECT jurisdiction, stage, subject, level, doc_kind, title, page_count, char_count, highlights FROM lh.cianfhoghlaim.english_deep_dive ORDER BY jurisdiction, stage").df()
        if connected
        else pd.DataFrame()
    )
    equiv_df = (
        con.execute("SELECT jurisdiction_a, qualification_a, subject_a, jurisdiction_b, qualification_b, subject_b, equivalence_strength, notes FROM lh.cianfhoghlaim.cross_border_equivalency WHERE jurisdiction_a = 'northern_ireland' OR jurisdiction_b = 'northern_ireland' ORDER BY equivalence_strength DESC").df()
        if connected
        else pd.DataFrame()
    )
    chunks_df = (
        con.execute("SELECT chunk_id, jurisdiction, stage, subject, doc_kind, title, substr(content, 1, 360) AS excerpt FROM lh.cianfhoghlaim.document_chunks LIMIT 500").df()
        if connected
        else pd.DataFrame()
    )

    mo.md(
        f"""
        # Northern Ireland & Republic of Ireland — Secondary School English-Medium Lakehouse
        **Connected Data Plane**: `{source_label}`

        | Metric | Value |
        |---|---|
        | **Secondary Subject Cohorts (`language='en'`)** | **{len(cohorts_df)}** (NI CCEA KS3/GCSE/A-Level + ROI NCCA/SEC JC/TY/LC) |
        | **Live Downloaded NI CCEA PDFs & Docs** | **{len(ni_docs_df)}** |
        | **English Language & Literature Deep-Dive Specs/Papers** | **{len(english_df)}** |
        | **NI (CCEA) ↔ ROI (JC/TY/LC) Cross-Border Equivalencies** | **{len(equiv_df)}** |
        | **Indexed Curriculum & Exam Chunks (Sampled)** | **{len(chunks_df)}+** |
        """
    )
    return cohorts_df, chunks_df, english_df, equiv_df, ni_docs_df


@app.cell
def _(cohorts_df, chunks_df, english_df, equiv_df, mo, ni_docs_df):
    tabs = mo.ui.tabs(
        {
            "English Deep-Dive (NI & ROI)": mo.ui.table(english_df),
            "NI ↔ ROI Cross-Border Equivalency": mo.ui.table(equiv_df),
            "Live Downloaded NI CCEA Corpus": mo.ui.table(ni_docs_df),
            "All 126 NI & ROI Secondary Cohorts": mo.ui.table(cohorts_df),
            "Searchable Curriculum Chunks": mo.ui.table(chunks_df),
        }
    )
    tabs
    return (tabs,)


if __name__ == "__main__":
    app.run()
