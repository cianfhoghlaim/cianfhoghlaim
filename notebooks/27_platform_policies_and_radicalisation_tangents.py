"""notebooks/27_platform_policies_and_radicalisation_tangents.py — Open-Backend Marimo Workbench.

Interactive reactive workbench demonstrating how anyone can use the open
`cianfhoghlaim` backend (`dlt` -> `DuckDB`/`DuckLake` -> `CocoIndex 1.4` /
`LanceDB` -> `meaisinfhoghlaim.nlp.radicalisation_case_studies`) to inspect
official policies across Discord, Meta (Facebook), Instagram, Telegram, Signal,
WhatsApp, and Apple iMessage, and run the 4 paid-researcher hypothetical
case-study tangents offline (`USE_LOCAL_SCRAPES=true`).
"""

from __future__ import annotations

import marimo

from notebooks._shared._pep723_template import CANONICAL_DEPENDENCIES  # noqa: F401

__generated_with = "0.14.10"
app = marimo.App(width="wide")


@app.cell
def _():
    import duckdb
    import marimo as mo

    from dlt_sources.platform_policies import (
        OFFICIAL_PLATFORM_POLICY_ENDPOINTS,
        SEVEN_PLATFORM_DISCLOSURE_MATRIX,
    )
    from meaisinfhoghlaim.nlp.radicalisation_case_studies import (
        analyze_coercive_parenting_router_and_funnel_case,
        analyze_manosphere_high_control_funnel,
        analyze_vigilante_false_accusation_block_case,
        detect_two_server_exit_liquidity_manipulation,
    )

    mo.md(
        r"""
        # 🔍 7-Platform Official Policy Explorer & Paid-Researcher Radicalisation Tangents

        **Open Repository Backend (`cianfhoghlaim`)** — Runs 100% offline (`USE_LOCAL_SCRAPES=true`) with **zero PII**.
        Queries official public Terms, Community Guidelines, Privacy Policies, E2EE / Cloud-Backup boundaries,
        and Law-Enforcement Guidelines across **Discord, Meta (Facebook), Instagram, Telegram, Signal, WhatsApp, and Apple iMessage**,
        paired with four reproducible paid-researcher case-study tangents.
        """
    )
    return (
        OFFICIAL_PLATFORM_POLICY_ENDPOINTS,
        SEVEN_PLATFORM_DISCLOSURE_MATRIX,
        analyze_coercive_parenting_router_and_funnel_case,
        analyze_manosphere_high_control_funnel,
        analyze_vigilante_false_accusation_block_case,
        detect_two_server_exit_liquidity_manipulation,
        duckdb,
        mo,
    )


@app.cell
def _(OFFICIAL_PLATFORM_POLICY_ENDPOINTS, SEVEN_PLATFORM_DISCLOSURE_MATRIX, duckdb):
    """Materialise an in-memory DuckDB mirror of the 7-platform DLT tables for instant SQL exploration."""
    con = duckdb.connect(":memory:")
    con.execute(
        """
        CREATE TABLE platform_disclosure_matrix (
            platform_id VARCHAR PRIMARY KEY,
            display_name VARCHAR,
            eu_controller VARCHAR,
            us_or_global_controller VARCHAR,
            immutable_uid_format VARCHAR,
            wire_e2ee_default BOOLEAN,
            server_can_produce_message_content BOOLEAN,
            cloud_backup_exception VARCHAR,
            retained_server_metadata VARCHAR,
            group_graph_visible_to_server BOOLEAN,
            notifies_user_by_default_absent_ndo BOOLEAN,
            preservation_days INTEGER,
            blocked_victim_reporting_path VARCHAR,
            dsa_osa_applicable BOOLEAN
        )
        """
    )
    for r in SEVEN_PLATFORM_DISCLOSURE_MATRIX:
        con.execute(
            "INSERT INTO platform_disclosure_matrix VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                r["platform_id"],
                r["display_name"],
                r["eu_controller"],
                r["us_or_global_controller"],
                r["immutable_uid_format"],
                r["wire_e2ee_default"],
                r["server_can_produce_message_content"],
                r["cloud_backup_exception"],
                r["retained_server_metadata"],
                r["group_graph_visible_to_server"],
                r["notifies_user_by_default_absent_ndo"],
                r["preservation_days"],
                r["blocked_victim_reporting_path"],
                r["dsa_osa_applicable"],
            ],
        )

    con.execute(
        """
        CREATE TABLE platform_policy_documents (
            doc_id VARCHAR PRIMARY KEY,
            platform_id VARCHAR,
            policy_category VARCHAR,
            title VARCHAR,
            url VARCHAR,
            summary VARCHAR
        )
        """
    )
    for ep in OFFICIAL_PLATFORM_POLICY_ENDPOINTS:
        con.execute(
            "INSERT INTO platform_policy_documents VALUES (?, ?, ?, ?, ?, ?)",
            [ep.doc_id, ep.platform_id, ep.policy_category, ep.title, ep.url, ep.baseline_summary],
        )
    return (con,)


@app.cell
def _(con, mo):
    matrix_rows = con.execute(
        """
        SELECT
            platform_id,
            display_name,
            eu_controller,
            wire_e2ee_default,
            server_can_produce_message_content,
            group_graph_visible_to_server,
            notifies_user_by_default_absent_ndo AS notifies_absent_ndo,
            preservation_days,
            cloud_backup_exception
        FROM platform_disclosure_matrix
        ORDER BY platform_id
        """
    ).df()
    mo.vstack(
        [
            mo.md("## 📋 7-Platform Public Policy, E2EE & Cloud-Backup Disclosure Matrix (DuckDB SQL)"),
            mo.ui.table(matrix_rows),
        ]
    )
    return (matrix_rows,)


@app.cell
def _(mo):
    jurisdiction_select = mo.ui.dropdown(
        options=["NI", "IE", "EN"],
        value="NI",
        label="Jurisdiction",
    )
    pre_pump_multiplier = mo.ui.slider(
        start=1.0,
        stop=8.0,
        step=0.5,
        value=5.0,
        label="Tangent 2: Inner-Server Pre-Signal Volume Spike Multiplier",
    )
    os_parental_only = mo.ui.checkbox(
        value=False,
        label="Tangent 1 Control: Transparent OS Parental Supervision Only (e.g. Apple Screen Time)",
    )
    mo.hstack([jurisdiction_select, pre_pump_multiplier, os_parental_only])
    return jurisdiction_select, os_parental_only, pre_pump_multiplier


@app.cell
def _(
    analyze_coercive_parenting_router_and_funnel_case,
    analyze_manosphere_high_control_funnel,
    analyze_vigilante_false_accusation_block_case,
    detect_two_server_exit_liquidity_manipulation,
    jurisdiction_select,
    mo,
    os_parental_only,
    pre_pump_multiplier,
):
    jur = jurisdiction_select.value
    mult = float(pre_pump_multiplier.value)
    benign_only = bool(os_parental_only.value)

    t1 = analyze_coercive_parenting_router_and_funnel_case(
        jurisdiction=jur,
        transparent_os_parental_controls_only=benign_only,
        covert_shared_router_dns_or_mitm_filter=not benign_only,
        conversion_therapy_or_identity_coercion_present=not benign_only,
    )
    t2 = detect_two_server_exit_liquidity_manipulation(
        pre_signal_window_volumes=[100.0 * mult, 110.0 * mult, 120.0 * mult],
    )
    t3 = analyze_manosphere_high_control_funnel()
    t4 = analyze_vigilante_false_accusation_block_case(jurisdiction=jur)

    mo.ui.tabs(
        {
            "1. Coercive Parenting & Shared-Router Filter": mo.json(t1),
            "2. Two-Server Crypto Exit-Liquidity & Propaganda": mo.json(t2),
            "3. Manosphere Tiered High-Control Funnel": mo.json(t3),
            "4. NI Vigilante False-Accusation & Block": mo.json(t4),
        }
    )
    return benign_only, jur, mult, t1, t2, t3, t4


if __name__ == "__main__":
    app.run()
