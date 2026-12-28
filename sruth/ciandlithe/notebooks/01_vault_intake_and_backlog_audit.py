# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "duckdb>=1.5.5", "pandas>=2.2.0", "altair>=5.0.0"]
# ///
"""CIANDLITHE Vault Intake & Backlog Audit (Zero-Egress, Read-Only).

Covers:
  1. Content vs embedded `.venv` / `__pycache__` / `node_modules` noise summary.
  2. SHA-256 custody ledger chain verification (`ciandlithe_private.case_custody_ledger`).
  3. Unindexed, OCR/PDF, image VLM, and audio/video ASR backlog breakdown.

All queries resolve the DuckDB path solely from `CIANDLITHE_VAULT_DUCKDB_PATH`
and fall back gracefully to an empty-state view when unset or unavailable.
No PII is hardcoded and no cloud/external tokens are accessed.
"""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="full", app_title="CIANDLITHE — Vault Intake & Backlog Audit")


@app.cell
def _setup():
    import hashlib
    import os
    from pathlib import Path

    import altair as alt
    import duckdb
    import marimo as mo
    import pandas as pd

    NOISE_DIR_MARKERS = (".venv", "__pycache__", "node_modules", ".pytest_cache", ".mypy_cache")
    OCR_EXTS = (".pdf", ".heic", ".png", ".jpg", ".jpeg", ".webp", ".gif")
    ASR_EXTS = (".opus", ".mov", ".mp4", ".m4a", ".wav", ".mp3")

    db_env = os.environ.get("CIANDLITHE_VAULT_DUCKDB_PATH", "").strip()
    if db_env:
        db_path = Path(db_env).expanduser()
    else:
        _default_db = Path(__file__).resolve().parents[4] / "stedding" / "dlithe_vault" / "ciandlithe_private_cases.duckdb"
        db_path = _default_db if _default_db.is_file() else None
        db_env = str(_default_db) if db_path else ""
    db_available = bool(db_path and db_path.is_file())

    def compute_custody_entry_hash(
        *,
        prev_entry_hash: str,
        artifact_id: str,
        sha256: str,
        event_type: str,
        source_relpath: str,
        size_bytes: int,
        recorded_at_utc: str,
        actor_or_tool: str,
    ) -> str:
        payload = "|".join(
            [
                prev_entry_hash,
                artifact_id,
                sha256,
                event_type,
                source_relpath,
                str(int(size_bytes)),
                recorded_at_utc,
                actor_or_tool,
            ]
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def verify_custody_chain(rows: pd.DataFrame) -> dict[str, object]:
        if rows.empty:
            return {
                "status": "EMPTY",
                "entries_checked": 0,
                "broken_links": 0,
                "hash_mismatches": 0,
                "first_error": None,
            }
        expected_prev = "GENESIS"
        broken_links = 0
        hash_mismatches = 0
        first_error = None
        for idx, rec in rows.iterrows():
            actual_prev = str(rec["prev_entry_hash"])
            if actual_prev != expected_prev:
                broken_links += 1
                if first_error is None:
                    first_error = (
                        f"Row {idx} ({rec['custody_id']}): prev_entry_hash mismatch "
                        f"(expected {expected_prev[:12]}..., got {actual_prev[:12]}...)"
                    )
            recomputed = compute_custody_entry_hash(
                prev_entry_hash=actual_prev,
                artifact_id=str(rec["artifact_id"]),
                sha256=str(rec["sha256"]),
                event_type=str(rec["event_type"]),
                source_relpath=str(rec["source_relpath"]),
                size_bytes=int(rec["size_bytes"]),
                recorded_at_utc=str(rec["recorded_at_utc"]),
                actor_or_tool=str(rec["actor_or_tool"]),
            )
            recorded_hash = str(rec["entry_hash"])
            if recomputed != recorded_hash:
                hash_mismatches += 1
                if first_error is None:
                    first_error = (
                        f"Row {idx} ({rec['custody_id']}): entry_hash mismatch "
                        f"(expected {recomputed[:12]}..., got {recorded_hash[:12]}...)"
                    )
            expected_prev = recorded_hash
        ok = broken_links == 0 and hash_mismatches == 0
        return {
            "status": "VERIFIED" if ok else "BROKEN",
            "entries_checked": int(len(rows)),
            "broken_links": broken_links,
            "hash_mismatches": hash_mismatches,
            "first_error": first_error,
        }

    def query_df(sql: str) -> pd.DataFrame:
        if not db_available or db_path is None:
            return pd.DataFrame()
        con = duckdb.connect(str(db_path), read_only=True)
        try:
            return con.execute(sql).df()
        except Exception:
            return pd.DataFrame()
        finally:
            con.close()

    return (
        ASR_EXTS,
        NOISE_DIR_MARKERS,
        OCR_EXTS,
        alt,
        db_available,
        db_env,
        mo,
        pd,
        query_df,
        verify_custody_chain,
    )


@app.cell
def _header(db_available, db_env, mo):
    if db_available:
        status_banner = mo.callout(
            mo.md(f"**Connected (read-only, zero-egress):** `{db_env}`"),
            kind="success",
        )
    else:
        status_banner = mo.callout(
            mo.md(
                "**Empty-state fallback active.** Set `CIANDLITHE_VAULT_DUCKDB_PATH` "
                "to a local private DuckDB file to inspect live intake, custody, and backlog metrics."
            ),
            kind="warn",
        )
    mo.vstack(
        [
            mo.md("# CIANDLITHE — Vault Intake, Custody Chain & Backlog Audit"),
            mo.md(
                "Zero-egress local audit notebook (`UnslothVaultOnly` policy; no cloud tokens, "
                "no hardcoded PII, read-only DuckDB access)."
            ),
            status_banner,
        ]
    )
    return (status_banner,)


@app.cell
def _load_tables(pd, query_df):
    sightings_df = query_df(
        """
        SELECT
            sighting_id, artifact_id, sha256, case_id, sub_folder,
            source_path, file_size_bytes, is_live_on_disk, is_duplicate_content
        FROM ciandlithe_private.case_artifact_sightings
        """
    )
    artifacts_df = query_df(
        """
        SELECT
            artifact_id, case_id, sub_folder, sha256, modality, file_ext,
            file_size_bytes, page_count, indexed_at_utc
        FROM ciandlithe_private.case_evidence_artifacts
        """
    )
    custody_df = query_df(
        """
        SELECT
            custody_id, artifact_id, sha256, event_type, source_relpath,
            size_bytes, prev_entry_hash, entry_hash, recorded_at_utc, actor_or_tool
        FROM ciandlithe_private.case_custody_ledger
        ORDER BY recorded_at_utc ASC, rowid ASC
        """
    )
    spans_df = query_df(
        """
        SELECT
            artifact_id, modality, extraction_backend, is_ocr_required
        FROM ciandlithe_private.case_multimodal_spans
        """
    )
    analyses_df = query_df(
        """
        SELECT artifact_id, status, track_isolation
        FROM ciandlithe_private.case_local_llm_analyses
        """
    )
    if sightings_df.empty:
        sightings_df = pd.DataFrame(
            columns=[
                "sighting_id",
                "artifact_id",
                "sha256",
                "case_id",
                "sub_folder",
                "source_path",
                "file_size_bytes",
                "is_live_on_disk",
                "is_duplicate_content",
            ]
        )
    if artifacts_df.empty:
        artifacts_df = pd.DataFrame(
            columns=[
                "artifact_id",
                "case_id",
                "sub_folder",
                "sha256",
                "modality",
                "file_ext",
                "file_size_bytes",
                "page_count",
                "indexed_at_utc",
            ]
        )
    if spans_df.empty:
        spans_df = pd.DataFrame(
            columns=["artifact_id", "modality", "extraction_backend", "is_ocr_required"]
        )
    if analyses_df.empty:
        analyses_df = pd.DataFrame(columns=["artifact_id", "status", "track_isolation"])
    return analyses_df, artifacts_df, custody_df, sightings_df, spans_df


@app.cell
def _noise_summary(NOISE_DIR_MARKERS, alt, mo, pd, sightings_df):
    def classify_path(raw_path: str) -> str:
        norm = str(raw_path or "").replace("\\", "/")
        parts = norm.split("/")
        for marker in NOISE_DIR_MARKERS:
            if marker in parts:
                return f"noise:{marker}"
        return "content"

    if sightings_df.empty:
        noise_df = pd.DataFrame(
            columns=["classification", "sighting_count", "duplicate_count", "stale_count", "total_mb"]
        )
        content_count = 0
        noise_count = 0
        dup_count = 0
        stale_count = 0
    else:
        working = sightings_df.copy()
        working["classification"] = working["source_path"].map(classify_path)
        working["is_noise"] = working["classification"].str.startswith("noise:")
        noise_df = (
            working.groupby("classification", as_index=False)
            .agg(
                sighting_count=("sighting_id", "count"),
                duplicate_count=("is_duplicate_content", lambda s: int(s.fillna(False).sum())),
                stale_count=("is_live_on_disk", lambda s: int((~s.fillna(True)).sum())),
                total_bytes=("file_size_bytes", "sum"),
            )
            .assign(total_mb=lambda df: (df["total_bytes"] / (1024 * 1024)).round(2))
            .drop(columns=["total_bytes"])
            .sort_values("sighting_count", ascending=False)
        )
        content_count = int((~working["is_noise"]).sum())
        noise_count = int(working["is_noise"].sum())
        dup_count = int(working["is_duplicate_content"].fillna(False).sum())
        stale_count = int((~working["is_live_on_disk"].fillna(True)).sum())

    noise_chart = (
        alt.Chart(noise_df)
        .mark_bar()
        .encode(
            x=alt.X("classification:N", title="Path Class", sort="-y"),
            y=alt.Y("sighting_count:Q", title="Sightings"),
            color=alt.Color("classification:N", legend=None),
            tooltip=["classification", "sighting_count", "duplicate_count", "stale_count", "total_mb"],
        )
        .properties(width=520, height=240, title="Content vs Embedded Environment Noise")
    )

    mo.vstack(
        [
            mo.md("## 1. Content vs `.venv` / Noise Summary"),
            mo.hstack(
                [
                    mo.stat(label="Content Sightings", value=f"{content_count:,}"),
                    mo.stat(label="Noise Sightings (.venv / cache)", value=f"{noise_count:,}"),
                    mo.stat(label="Duplicate Content Rows", value=f"{dup_count:,}"),
                    mo.stat(label="Stale / Off-Disk Paths", value=f"{stale_count:,}"),
                ],
                gap=1.5,
            ),
            mo.ui.altair_chart(noise_chart) if not noise_df.empty else mo.md("_No sighting rows loaded._"),
            mo.ui.table(noise_df, page_size=10),
        ]
    )
    return content_count, dup_count, noise_chart, noise_count, noise_df, stale_count


@app.cell
def _custody_audit(custody_df, mo, verify_custody_chain):
    chain_result = verify_custody_chain(custody_df)
    kind = "success" if chain_result["status"] == "VERIFIED" else ("warn" if chain_result["status"] == "EMPTY" else "danger")
    detail = f"First error: `{chain_result['first_error']}`" if chain_result["first_error"] else "All prev_entry_hash and SHA-256 entry_hash links intact."
    mo.vstack(
        [
            mo.md("## 2. Custody Ledger Chain Verification"),
            mo.callout(
                mo.md(
                    f"**Status:** `{chain_result['status']}` | "
                    f"**Entries:** `{chain_result['entries_checked']}` | "
                    f"**Broken links:** `{chain_result['broken_links']}` | "
                    f"**Hash mismatches:** `{chain_result['hash_mismatches']}`\n\n{detail}"
                ),
                kind=kind,
            ),
            mo.ui.table(custody_df.tail(20), page_size=10) if not custody_df.empty else mo.md("_No custody ledger entries loaded._"),
        ]
    )
    return (chain_result,)


@app.cell
def _backlog_breakdown(ASR_EXTS, OCR_EXTS, alt, analyses_df, artifacts_df, mo, pd, spans_df):
    if artifacts_df.empty:
        backlog_df = pd.DataFrame(
            columns=["backlog_category", "artifact_count", "completed_count", "pending_count"]
        )
    else:
        ext_norm = artifacts_df["file_ext"].fillna("").str.lower()
        indexed_span_ids = set(spans_df["artifact_id"].dropna().astype(str))
        labeled_ids = set(
            analyses_df.loc[analyses_df["status"] == "labeled", "artifact_id"].dropna().astype(str)
        )
        all_ids = artifacts_df["artifact_id"].astype(str)

        is_ocr_target = ext_norm.isin(OCR_EXTS)
        is_asr_target = ext_norm.isin(ASR_EXTS)
        is_other_target = ~(is_ocr_target | is_asr_target)

        rows = [
            {
                "backlog_category": "OCR / PDF / Image Spans",
                "artifact_count": int(is_ocr_target.sum()),
                "completed_count": int((is_ocr_target & all_ids.isin(indexed_span_ids)).sum()),
            },
            {
                "backlog_category": "ASR / Audio / Video Transcripts",
                "artifact_count": int(is_asr_target.sum()),
                "completed_count": int((is_asr_target & all_ids.isin(indexed_span_ids)).sum()),
            },
            {
                "backlog_category": "Other Formats (Unindexed Check)",
                "artifact_count": int(is_other_target.sum()),
                "completed_count": int((is_other_target & all_ids.isin(indexed_span_ids)).sum()),
            },
            {
                "backlog_category": "Tier-3 Local LLM Labeling",
                "artifact_count": int(len(artifacts_df)),
                "completed_count": int(all_ids.isin(labeled_ids).sum()),
            },
        ]
        backlog_df = pd.DataFrame(rows)
        backlog_df["pending_count"] = backlog_df["artifact_count"] - backlog_df["completed_count"]

    backlog_chart = (
        alt.Chart(backlog_df.melt(id_vars="backlog_category", value_vars=["completed_count", "pending_count"]))
        .mark_bar()
        .encode(
            x=alt.X("backlog_category:N", title="Pipeline Stage"),
            y=alt.Y("value:Q", title="Artifacts"),
            color=alt.Color("variable:N", title="State"),
            tooltip=["backlog_category", "variable", "value"],
        )
        .properties(width=560, height=240, title="Unindexed / OCR / ASR / Labeling Backlog")
    )

    mo.vstack(
        [
            mo.md("## 3. Unindexed, OCR & ASR Backlog Breakdown"),
            mo.ui.altair_chart(backlog_chart) if not backlog_df.empty else mo.md("_No artifact rows loaded._"),
            mo.ui.table(backlog_df, page_size=10),
        ]
    )
    return backlog_chart, backlog_df


if __name__ == "__main__":
    app.run()
