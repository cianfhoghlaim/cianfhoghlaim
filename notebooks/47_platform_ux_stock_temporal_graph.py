"""notebooks/47_platform_ux_stock_temporal_graph.py — Bi-Temporal Stock, Update-Docs & Captive-UX Workbench.

Interactive reactive Marimo workbench operating 100% offline (`USE_LOCAL_SCRAPES=true`, zero PII)
over `dlt_sources.platform_ux_temporal_graph`, `agents.meaisinfhoghlaim.memory.platform_ux_temporal_graph_sync`,
and `meaisinfhoghlaim.nlp.dating_and_ephemeral_ux_audit`.

Allows researchers, educators, clinicians, regulators, and citizens to:
  1. Time-travel across the bi-temporal graph (`[valid_from, valid_until)`) from 2013 bounded utility
     to 2026 post-drawdown RPP paywall regimes (`NASDAQ:MTCH`, `NYSE:GRND`, `NYSE:SNAP`, `NASDAQ:BMBL`).
  2. Query stock drawdowns vs euphemistic software-update documentation vs functional UX degradation in DuckDB SQL.
  3. Simulate Grindr proximity-grid dilution, Tinder/Hinge top-affinity quarantine, and Snapchat synthetic streak obligation.
  4. Generate a trauma-informed (`WHO ICD-11 6B41` c-PTSD `DSO`), generational (Millennial vs Gen Z),
     and jurisdiction-specific (`IE`, `NI`, `UK`, `EU`) Habit De-Entrapment Plan.
"""

from __future__ import annotations

import marimo

from notebooks._shared._pep723_template import CANONICAL_DEPENDENCIES  # noqa: F401

__generated_with = "0.14.10"
app = marimo.App(width="wide")


@app.cell
def _():
    import marimo as mo

    from agents.meaisinfhoghlaim.memory.platform_ux_temporal_graph_sync import (
        build_in_memory_temporal_graph_duckdb,
        diff_temporal_graph_windows,
        query_temporal_graph_as_of,
    )
    from dlt_sources.gdpr_app_takeout_self_audit import (
        audit_local_gdpr_takeout_directory,
    )
    from meaisinfhoghlaim.nlp.dating_and_ephemeral_ux_audit import (
        analyze_temporal_stock_doc_ux_alignment,
        build_trauma_and_generational_de_entrapment_dossier,
        simulate_grindr_proximity_grid_dilution,
        simulate_snapchat_synthetic_friendship_and_ephemeral_risk,
        simulate_tinder_hinge_affinity_withholding,
    )

    mo.md(
        r"""
        # ⏳ Bi-Temporal Knowledge Graph: Stock Pressure, Software-Update Docs & Captive UX Dark Patterns

        **Open Repository Backend (`cianfhoghlaim`)** — Runs 100% offline (`USE_LOCAL_SCRAPES=true`) with **zero PII**.
        Cross-correlates public SEC `10-K`/`10-Q`/`S-4` equity & ARPU regimes (`MTCH`, `GRND`, `SNAP`, `BMBL`),
        euphemistic software-update / Help-Center documentation rewrites, captive UX dark patterns,
        `WHO ICD-11 6B41` Complex PTSD `DSO` & generational cohort impacts, and UK / ROI / EU statutory defences.
        """
    )
    return (
        analyze_temporal_stock_doc_ux_alignment,
        audit_local_gdpr_takeout_directory,
        build_in_memory_temporal_graph_duckdb,
        build_trauma_and_generational_de_entrapment_dossier,
        diff_temporal_graph_windows,
        mo,
        query_temporal_graph_as_of,
        simulate_grindr_proximity_grid_dilution,
        simulate_snapchat_synthetic_friendship_and_ephemeral_risk,
        simulate_tinder_hinge_affinity_withholding,
    )


@app.cell
def _(build_in_memory_temporal_graph_duckdb, mo):
    con = build_in_memory_temporal_graph_duckdb()
    edge_summary = con.execute(
        """
        SELECT
            e.predicate,
            COUNT(*) AS edge_count,
            ROUND(AVG(e.lead_lag_days), 1) AS avg_lead_lag_days,
            ROUND(MAX(e.doc_euphemism_divergence_score), 2) AS max_euphemism_divergence
        FROM temporal_graph_edges e
        GROUP BY e.predicate
        ORDER BY edge_count DESC, e.predicate
        """
    ).fetchall()
    mo.vstack(
        [
            mo.md("### 1. DuckDB Bi-Temporal Edge Topology Summary"),
            mo.ui.table(
                [
                    {
                        "predicate": r[0],
                        "edge_count": r[1],
                        "avg_lead_lag_days": r[2],
                        "max_euphemism_divergence": r[3],
                    }
                    for r in edge_summary
                ]
            ),
        ]
    )
    return (con,)


@app.cell
def _(mo):
    platform_select = mo.ui.dropdown(
        options=["grindr", "tinder", "hinge", "snapchat", "okcupid", "instagram"],
        value="grindr",
        label="Platform",
    )
    early_date_select = mo.ui.dropdown(
        options=["2013-06-01", "2016-06-01", "2018-06-01"],
        value="2013-06-01",
        label="Early Historical Anchor (valid_at)",
    )
    late_date_select = mo.ui.dropdown(
        options=["2020-12-01", "2023-06-01", "2026-06-01"],
        value="2026-06-01",
        label="Post-Monetisation Anchor (valid_at)",
    )
    cohort_select = mo.ui.dropdown(
        options=["millennial", "gen_z"],
        value="millennial",
        label="Generational Cohort",
    )
    jurisdiction_select = mo.ui.dropdown(
        options=["IE", "NI", "UK", "EU"],
        value="IE",
        label="Statutory & Safeguarding Jurisdiction",
    )
    mo.hstack(
        [
            platform_select,
            early_date_select,
            late_date_select,
            cohort_select,
            jurisdiction_select,
        ]
    )
    return (
        cohort_select,
        early_date_select,
        jurisdiction_select,
        late_date_select,
        platform_select,
    )


@app.cell
def _(
    analyze_temporal_stock_doc_ux_alignment,
    audit_local_gdpr_takeout_directory,
    build_trauma_and_generational_de_entrapment_dossier,
    cohort_select,
    diff_temporal_graph_windows,
    early_date_select,
    jurisdiction_select,
    late_date_select,
    mo,
    platform_select,
    query_temporal_graph_as_of,
    simulate_grindr_proximity_grid_dilution,
    simulate_snapchat_synthetic_friendship_and_ephemeral_risk,
    simulate_tinder_hinge_affinity_withholding,
):
    slug = platform_select.value
    early_anchor = early_date_select.value
    late_anchor = late_date_select.value

    early_slice = query_temporal_graph_as_of(early_anchor, platform_slug=slug)
    late_slice = query_temporal_graph_as_of(late_anchor, platform_slug=slug)
    window_diff = diff_temporal_graph_windows(early_anchor, late_anchor, platform_slug=slug)
    alignments = analyze_temporal_stock_doc_ux_alignment(platform_slug=slug)
    dossier = build_trauma_and_generational_de_entrapment_dossier(
        platform_slug=slug,
        cohort=cohort_select.value,
        jurisdiction=jurisdiction_select.value,
        cptsd_dso_considerations=True,
    )

    sim_bundle = {
        "grindr_grid_dilution": simulate_grindr_proximity_grid_dilution(),
        "tinder_hinge_affinity_quarantine": simulate_tinder_hinge_affinity_withholding(),
        "snapchat_streak_dilution": simulate_snapchat_synthetic_friendship_and_ephemeral_risk(),
    }

    mo.tabs(
        {
            "1. Bi-Temporal Era Diff": mo.vstack(
                [
                    mo.md(f"#### Era-to-Era Graph Diff for `{slug}` (`{early_anchor}` → `{late_anchor}`)"),
                    mo.json(window_diff),
                    mo.md("#### Active Graph Nodes at Early Anchor vs Post-Monetisation Anchor"),
                    mo.hstack([mo.json(early_slice["nodes"]), mo.json(late_slice["nodes"])]),
                ]
            ),
            "2. Stock vs Update Docs vs Captive UX": mo.ui.table(
                [
                    {
                        "platform": a["platform_slug"],
                        "ticker": a["issuer_ticker"],
                        "drawdown_pct": a["stock_drawdown_pct"],
                        "arpu_usd": a["arpu_or_rpp_usd"],
                        "lead_lag_days": a["stock_to_ux_lead_lag_days"],
                        "euphemism_divergence": a["doc_euphemism_divergence_score"],
                        "extraction_index": a["captive_extraction_index"],
                        "official_doc_claim": a["official_doc_euphemistic_claim"],
                        "actual_ux_mechanism": a["actual_captive_ux_mechanism"],
                    }
                    for a in analyze_temporal_stock_doc_ux_alignment()
                ]
            ),
            "3. Proximity, Affinity & Streak Simulators": mo.json(sim_bundle),
            "4. ICD-11 6B41 & Statutory De-Entrapment Plan": mo.vstack(
                [
                    mo.json(dossier),
                    mo.json(alignments),
                ]
            ),
            "5. Zero-Egress GDPR Art. 15/20 Takeout Self-Audit": mo.ui.table(
                audit_local_gdpr_takeout_directory()
            ),
        }
    )
    return (
        alignments,
        dossier,
        early_slice,
        late_slice,
        sim_bundle,
        slug,
        window_diff,
    )


if __name__ == "__main__":
    app.run()
