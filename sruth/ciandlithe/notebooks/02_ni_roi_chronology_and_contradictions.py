# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "duckdb>=1.5.5", "pandas>=2.2.0", "altair>=5.0.0"]
# ///
"""CIANDLITHE NI/ROI Unified Chronology & Contradictions Audit (Zero-Egress).

Covers:
  1. Unified chronology viewer combining email turns and local LLM event dates.
  2. UK/IE ISO timestamp fill rate (`sent_at_iso` coverage vs 95.0% target).
  3. Deterministic `detect_date_contradictions()` integration from `vault_graphiti.py`.
  4. Track-isolation filter (`CIVIL_PRIMARY` / `CRIMINAL_HOLD` / `SHARED_FACT`).

DuckDB path is resolved from `CIANDLITHE_VAULT_DUCKDB_PATH` with graceful empty-state
fallback. No hardcoded PII and no cloud tokens.
"""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="full", app_title="CIANDLITHE — NI/ROI Chronology & Contradictions")


@app.cell
def _setup():
    import os
    import sys
    from dataclasses import asdict
    from pathlib import Path

    import altair as alt
    import duckdb
    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from sruth.ciandlithe.agents.memory.vault_graphiti import (
        TemporalEventFact,
        detect_date_contradictions,
    )

    db_env = os.environ.get("CIANDLITHE_VAULT_DUCKDB_PATH", "").strip()
    if db_env:
        db_path = Path(db_env).expanduser()
    else:
        _default_db = Path(__file__).resolve().parents[4] / "stedding" / "dlithe_vault" / "ciandlithe_private_cases.duckdb"
        db_path = _default_db if _default_db.is_file() else None
        db_env = str(_default_db) if db_path else ""
    db_available = bool(db_path and db_path.is_file())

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
        TemporalEventFact,
        alt,
        asdict,
        db_available,
        db_env,
        detect_date_contradictions,
        mo,
        pd,
        query_df,
    )


@app.cell
def _controls(db_available, db_env, mo):
    track_filter = mo.ui.dropdown(
        options=["ALL", "CIVIL_PRIMARY", "CRIMINAL_HOLD", "SHARED_FACT"],
        value="ALL",
        label="Track-Isolation Filter",
    )
    min_delta = mo.ui.number(
        start=1,
        stop=365,
        step=1,
        value=1,
        label="Min Contradiction Day Delta",
    )
    banner = mo.callout(
        mo.md(
            f"**Connected (read-only, zero-egress):** `{db_env}`"
            if db_available
            else "**Empty-state fallback active.** Set `CIANDLITHE_VAULT_DUCKDB_PATH` "
            "to load live `case_email_chronology` and `case_local_llm_analyses` rows."
        ),
        kind="success" if db_available else "warn",
    )
    mo.vstack(
        [
            mo.md("# CIANDLITHE — NI/ROI Unified Chronology & Contradictions"),
            banner,
            mo.hstack([track_filter, min_delta], gap=2),
        ]
    )
    return min_delta, track_filter


@app.cell
def _load_chronology(pd, query_df):
    emails_df = query_df(
        """
        SELECT
            e.turn_id,
            e.case_id,
            e.artifact_id,
            e.source_format,
            e.thread_subject_norm,
            e.sender_domain,
            e.sent_at_raw,
            e.sent_at_iso,
            e.full_body_chars,
            e.is_institutional,
            COALESCE(a.track_isolation, 'SHARED_FACT') AS track_isolation
        FROM ciandlithe_private.case_email_chronology e
        LEFT JOIN ciandlithe_private.case_local_llm_analyses a
          ON e.artifact_id = a.artifact_id
        """
    )
    analyses_df = query_df(
        """
        SELECT
            analysis_id,
            artifact_id,
            case_id,
            jurisdiction_scope,
            track_isolation,
            privilege_class,
            asserted_event_date_iso,
            status
        FROM ciandlithe_private.case_local_llm_analyses
        """
    )
    if emails_df.empty:
        emails_df = pd.DataFrame(
            columns=[
                "turn_id",
                "case_id",
                "artifact_id",
                "source_format",
                "thread_subject_norm",
                "sender_domain",
                "sent_at_raw",
                "sent_at_iso",
                "full_body_chars",
                "is_institutional",
                "track_isolation",
            ]
        )
    if analyses_df.empty:
        analyses_df = pd.DataFrame(
            columns=[
                "analysis_id",
                "artifact_id",
                "case_id",
                "jurisdiction_scope",
                "track_isolation",
                "privilege_class",
                "asserted_event_date_iso",
                "status",
            ]
        )
    return analyses_df, emails_df


@app.cell
def _iso_fill_and_timeline(alt, analyses_df, emails_df, mo, pd, track_filter):
    selected_track = track_filter.value
    if selected_track == "ALL":
        f_emails = emails_df.copy()
        f_analyses = analyses_df.copy()
    else:
        f_emails = emails_df[emails_df["track_isolation"] == selected_track].copy()
        f_analyses = analyses_df[analyses_df["track_isolation"] == selected_track].copy()

    total_turns = int(len(f_emails))
    iso_filled = int(f_emails["sent_at_iso"].fillna("").str.strip().ne("").sum()) if total_turns else 0
    fill_rate = (iso_filled / total_turns * 100.0) if total_turns else 0.0
    target_ok = fill_rate >= 95.0 if total_turns else False

    unified_rows = []
    if not f_emails.empty:
        for _, row in f_emails.iterrows():
            unified_rows.append(
                {
                    "event_date": str(row["sent_at_iso"] or "")[:10],
                    "record_type": "email_turn",
                    "case_id": str(row["case_id"]),
                    "artifact_id": str(row["artifact_id"]),
                    "track_isolation": str(row["track_isolation"]),
                    "summary": str(row["thread_subject_norm"] or row["source_format"]),
                    "source_ref": str(row["turn_id"]),
                }
            )
    if not f_analyses.empty:
        for _, row in f_analyses.iterrows():
            if str(row["asserted_event_date_iso"] or "").strip():
                unified_rows.append(
                    {
                        "event_date": str(row["asserted_event_date_iso"])[:10],
                        "record_type": "llm_event",
                        "case_id": str(row["case_id"]),
                        "artifact_id": str(row["artifact_id"]),
                        "track_isolation": str(row["track_isolation"]),
                        "summary": f"{row['jurisdiction_scope']} / {row['privilege_class']} ({row['status']})",
                        "source_ref": str(row["analysis_id"]),
                    }
                )

    unified_df = pd.DataFrame(unified_rows)
    if not unified_df.empty:
        unified_df = unified_df.sort_values(["event_date", "record_type"], na_position="last")

    chart_df = (
        unified_df[unified_df["event_date"].str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)]
        .assign(month=lambda d: d["event_date"].str[:7])
        .groupby(["month", "track_isolation"], as_index=False)
        .size()
        if not unified_df.empty
        else pd.DataFrame(columns=["month", "track_isolation", "size"])
    )
    timeline_chart = (
        alt.Chart(chart_df)
        .mark_bar()
        .encode(
            x=alt.X("month:N", title="Month (ISO)"),
            y=alt.Y("size:Q", title="Chronology Events"),
            color=alt.Color("track_isolation:N", title="Track"),
            tooltip=["month", "track_isolation", "size"],
        )
        .properties(width=620, height=230, title="Unified Chronology Density by Track")
    )

    mo.vstack(
        [
            mo.md("## 1. UK/IE ISO Timestamp Coverage & Unified Chronology"),
            mo.hstack(
                [
                    mo.stat(label="Filtered Email Turns", value=f"{total_turns:,}"),
                    mo.stat(label="ISO Timestamp Filled", value=f"{iso_filled:,}"),
                    mo.stat(
                        label="sent_at_iso Fill Rate (Target ≥ 95%)",
                        value=f"{fill_rate:.1f}%",
                        caption="PASS" if target_ok else ("EMPTY" if total_turns == 0 else "BELOW TARGET"),
                    ),
                    mo.stat(label="Unified Events", value=f"{len(unified_df):,}"),
                ],
                gap=1.5,
            ),
            mo.ui.altair_chart(timeline_chart) if not chart_df.empty else mo.md("_No dated chronology events loaded._"),
            mo.ui.table(unified_df, page_size=15) if not unified_df.empty else mo.md("_No chronology rows match the current filter._"),
        ]
    )
    return f_analyses, f_emails, fill_rate, iso_filled, total_turns, unified_df


@app.cell
def _contradictions(
    TemporalEventFact,
    asdict,
    detect_date_contradictions,
    f_analyses,
    min_delta,
    mo,
    pd,
    track_filter,
):
    facts = []
    if not f_analyses.empty:
        for _, row in f_analyses.iterrows():
            event_dt = str(row["asserted_event_date_iso"] or "").strip()
            if not event_dt:
                continue
            facts.append(
                TemporalEventFact(
                    event_id=str(row["analysis_id"]),
                    entity_name=str(row["case_id"]),
                    claim_key=str(row["jurisdiction_scope"] or "event_date"),
                    event_date=event_dt,
                    source_exhibit_id=str(row["artifact_id"]),
                    summary=f"track={row['track_isolation']} privilege={row['privilege_class']}",
                    track_tag=str(row["track_isolation"]),
                )
            )

    found = detect_date_contradictions(facts, min_day_delta=int(min_delta.value or 1))
    contradictions_df = pd.DataFrame([asdict(c) for c in found]) if found else pd.DataFrame(
        columns=[
            "entity_name",
            "claim_key",
            "date_a",
            "date_b",
            "day_delta",
            "severity",
            "source_a",
            "source_b",
            "explanation",
        ]
    )
    mo.vstack(
        [
            mo.md(f"## 2. Date Contradiction Detection (`track={track_filter.value}`)"),
            mo.callout(
                mo.md(
                    f"Detected **{len(found)}** deterministic date conflict(s) across "
                    f"**{len(facts)}** dated fact(s) (`min_day_delta={int(min_delta.value or 1)}`)."
                ),
                kind="warn" if found else "success",
            ),
            mo.ui.table(contradictions_df, page_size=12) if not contradictions_df.empty else mo.md("_No date contradictions detected._"),
        ]
    )
    return contradictions_df, facts, found


if __name__ == "__main__":
    app.run()
