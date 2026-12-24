# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "duckdb",
#     "polars",
# ]
# ///
"""Local zero-egress Plane A planner for multi-provider AI chat exports.

Reads ``stedding/lakehouse/ai_provider_vault.duckdb`` strictly in read-only
mode with zero cloud calls, zero MotherDuck connections, and zero LLM API
calls. Supports graceful empty-state inspection before exports are loaded.
"""

import marimo

__generated_with = "0.14.0"
app = marimo.App(width="full", app_title="AI Chat Temporal Planner (Plane A)")


@app.cell
def _():
    import os
    from pathlib import Path

    import duckdb
    import marimo as mo

    default_vault = os.environ.get(
        "AI_PROVIDER_VAULT_PATH",
        str(Path("stedding/lakehouse/ai_provider_vault.duckdb")),
    )
    return Path, default_vault, duckdb, mo


@app.cell
def _(mo):
    mo.md(
        """
        # AI Chat Temporal Planner — Plane A (Air-Gapped Local Vault)

        **Zero-Egress Guarantee:** This notebook operates strictly in **read-only** mode
        against local DuckDB state on `bunchloch`. No cloud APIs, MotherDuck databases,
        or external LLM endpoints are contacted.
        """
    )
    return


@app.cell
def _(default_vault, mo):
    vault_path_input = mo.ui.text(
        value=default_vault,
        label="Local Vault DuckDB Path",
        full_width=True,
    )
    domain_filter = mo.ui.dropdown(
        options=[
            "all",
            "cianfhoghlaim",
            "cianchosaint",
            "ciandlithe",
            "tuatha",
            "ciancheiltis",
            "infra",
            "personal",
        ],
        value="all",
        label="Domain",
    )
    provider_filter = mo.ui.dropdown(
        options=["all", "openai", "anthropic", "gemini"],
        value="all",
        label="Provider",
    )
    privacy_filter = mo.ui.dropdown(
        options=[
            "all",
            "zero_egress_stedding",
            "internal_sensitive",
            "cleared_planning",
            "public_edu",
        ],
        value="all",
        label="Privacy Tier (Plane A shows all locally)",
    )
    date_from = mo.ui.text(value="", label="From Date (YYYY-MM-DD)")
    date_to = mo.ui.text(value="", label="To Date (YYYY-MM-DD)")
    search_text = mo.ui.text(value="", label="Title / Query Search")

    controls = mo.vstack(
        [
            vault_path_input,
            mo.hstack(
                [domain_filter, provider_filter, privacy_filter],
                widths="equal",
                gap=1,
            ),
            mo.hstack(
                [date_from, date_to, search_text],
                widths="equal",
                gap=1,
            ),
        ],
        gap=0.75,
    )
    controls  # noqa: B018
    return (
        date_from,
        date_to,
        domain_filter,
        privacy_filter,
        provider_filter,
        search_text,
        vault_path_input,
    )


@app.cell
def _(Path, duckdb, vault_path_input):
    def _discover_tables(db_path: Path) -> tuple[bool, dict[str, str], str]:
        if not db_path.exists():
            return (
                False,
                {},
                f"Vault DuckDB not found at `{db_path}`. Drop exports into "
                "`stedding/ai_provider_exports/` and run the local DLT pipeline first.",
            )
        try:
            with duckdb.connect(str(db_path), read_only=True) as con:
                rows = con.execute(
                    """
                    SELECT table_catalog, table_schema, table_name
                    FROM information_schema.tables
                    WHERE table_schema NOT IN ('information_schema', 'pg_catalog')
                    ORDER BY table_schema, table_name
                    """
                ).fetchall()
        except Exception as exc:
            return False, {}, f"Unable to open `{db_path}` read-only: `{exc}`"

        table_map: dict[str, str] = {}
        for catalog, schema, name in rows:
            qualified = f'"{catalog}"."{schema}"."{name}"'
            table_map[name] = qualified
        return True, table_map, ""

    def _safe_query(db_path: Path, sql: str, params: list | None = None) -> list[dict]:
        with duckdb.connect(str(db_path), read_only=True) as con:
            cur = con.execute(sql, params or [])
            cols = [desc[0] for desc in cur.description] if cur.description else []
            return [dict(zip(cols, row, strict=False)) for row in cur.fetchall()]

    def _columns_of(db_path: Path, qualified_table: str) -> set[str]:
        with duckdb.connect(str(db_path), read_only=True) as con:
            rows = con.execute(f"DESCRIBE {qualified_table}").fetchall()
        return {str(r[0]) for r in rows}

    vault_path = Path(vault_path_input.value.strip() or "stedding/lakehouse/ai_provider_vault.duckdb")
    vault_exists, available_tables, vault_error = _discover_tables(vault_path)

    # Accept both canonical ai_chat_graph_* and short ai_chat_* names.
    episodes_table = available_tables.get("ai_chat_graph_episodes") or available_tables.get(
        "ai_chat_episodes"
    )
    edges_table = available_tables.get("ai_chat_graph_edges") or available_tables.get(
        "ai_chat_edges"
    )
    return (
        _columns_of,
        _safe_query,
        available_tables,
        edges_table,
        episodes_table,
        vault_error,
        vault_exists,
        vault_path,
    )


@app.cell
def _(
    available_tables,
    edges_table,
    episodes_table,
    mo,
    privacy_filter,
    vault_error,
    vault_exists,
):
    badge_tier = privacy_filter.value
    badge_color = (
        "red"
        if badge_tier in {"zero_egress_stedding", "internal_sensitive"}
        else ("green" if badge_tier in {"public_edu", "cleared_planning"} else "blue")
    )
    status_lines = [
        f"**Active privacy filter:** `{badge_tier}` ({badge_color})",
        f"**Detected optional tables:** "
        f"`conversations={'yes' if 'ai_conversations' in available_tables else 'no'}`, "
        f"`messages={'yes' if 'ai_messages' in available_tables else 'no'}`, "
        f"`events={'yes' if 'ai_message_events' in available_tables else 'no'}`, "
        f"`domain_tags={'yes' if 'ai_domain_tags' in available_tables else 'no'}`, "
        f"`episodes={'yes' if episodes_table else 'no'}`, "
        f"`edges={'yes' if edges_table else 'no'}`",
    ]
    status_callout = (
        mo.callout(mo.md(f"{vault_error}\n\n" + "\n\n".join(status_lines)), kind="warn")
        if not vault_exists
        else mo.callout(mo.md("\n\n".join(status_lines)), kind="info")
    )
    status_callout  # noqa: B018
    return


@app.cell
def _(
    _columns_of,
    _safe_query,
    available_tables,
    date_from,
    date_to,
    domain_filter,
    mo,
    privacy_filter,
    provider_filter,
    search_text,
    vault_exists,
    vault_path,
):
    def _build_timeline_tab():
        if not vault_exists or "ai_conversations" not in available_tables:
            return mo.md(
                "### Domain Timeline & Activity\n\n"
                "No `ai_conversations` table found yet. Ingest local exports via "
                "`dlt_sources/local/ai_provider_exports.py` to populate this view."
            )
        conv_tbl = available_tables["ai_conversations"]
        conv_cols = _columns_of(vault_path, conv_tbl)
        provider_col = "source_provider" if "source_provider" in conv_cols else "provider"
        date_col = "valid_at" if "valid_at" in conv_cols else "created_at"
        tier_col = "privacy_tier" if "privacy_tier" in conv_cols else None

        clauses: list[str] = []
        params: list[str] = []
        if provider_filter.value != "all":
            clauses.append(f"c.{provider_col} = ?")
            params.append(provider_filter.value)
        if privacy_filter.value != "all" and tier_col:
            clauses.append(f"COALESCE(c.{tier_col}, 'zero_egress_stedding') = ?")
            params.append(privacy_filter.value)
        if date_from.value.strip():
            clauses.append(f"SUBSTR(CAST(c.{date_col} AS VARCHAR), 1, 10) >= ?")
            params.append(date_from.value.strip())
        if date_to.value.strip():
            clauses.append(f"SUBSTR(CAST(c.{date_col} AS VARCHAR), 1, 10) <= ?")
            params.append(date_to.value.strip())
        if search_text.value.strip():
            clauses.append("LOWER(COALESCE(c.title, '')) LIKE ?")
            params.append(f"%{search_text.value.strip().lower()}%")

        join_sql = ""
        domain_expr = "'unclassified'"
        if "ai_domain_tags" in available_tables:
            tag_tbl = available_tables["ai_domain_tags"]
            tag_cols = _columns_of(vault_path, tag_tbl)
            tag_provider_col = "source_provider" if "source_provider" in tag_cols else "provider"
            join_sql = (
                f"LEFT JOIN {tag_tbl} t ON t.conversation_id = c.conversation_id "
                f"AND t.{tag_provider_col} = c.{provider_col}"
            )
            domain_expr = "COALESCE(t.tag_domain, 'unclassified')"
            if domain_filter.value != "all":
                clauses.append("t.tag_domain = ?")
                params.append(domain_filter.value)
        elif domain_filter.value != "all":
            return mo.md(
                "### Domain Timeline & Activity\n\n"
                "`ai_domain_tags` table is not present yet — switch Domain filter to `all` "
                "or run the offline classifier."
            )

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT
                COALESCE(SUBSTR(CAST(c.{date_col} AS VARCHAR), 1, 7), 'unknown') AS month,
                c.{provider_col} AS provider,
                {domain_expr} AS domain,
                COUNT(DISTINCT c.conversation_id) AS conversations
            FROM {conv_tbl} c
            {join_sql}
            {where_sql}
            GROUP BY 1, 2, 3
            ORDER BY 1 DESC, 4 DESC
            LIMIT 250
        """
        rows = _safe_query(vault_path, sql, params)
        if not rows:
            return mo.md("### Domain Timeline & Activity\n\nNo rows match the current filters.")
        return mo.vstack(
            [
                mo.md(f"### Domain Timeline & Activity ({len(rows)} grouped rows)"),
                mo.ui.table(rows),
            ]
        )

    timeline_tab = _build_timeline_tab()
    return (timeline_tab,)


@app.cell
def _(
    _safe_query,
    domain_filter,
    edges_table,
    episodes_table,
    mo,
    privacy_filter,
    provider_filter,
    vault_exists,
    vault_path,
):
    def _build_sagas_tab():
        if not vault_exists or (not episodes_table and not edges_table):
            return mo.md(
                "### Graphiti Sagas & Decisions\n\n"
                "No offline Graphiti tables (`ai_chat_graph_episodes` / `ai_chat_episodes` "
                "or `ai_chat_graph_edges` / `ai_chat_edges`) found yet.\n\n"
                "Run `agents.meaisinfhoghlaim.memory.ai_chat_graph_sync."
                "sync_ai_chats_offline_to_duckdb(...)` locally to populate them."
            )

        sections = [mo.md("### Graphiti Sagas & Decisions (Offline Bi-Temporal Index)")]
        if episodes_table:
            clauses: list[str] = []
            params: list[str] = []
            if provider_filter.value != "all":
                clauses.append("source_provider = ?")
                params.append(provider_filter.value)
            if privacy_filter.value != "all":
                clauses.append("privacy_tier = ?")
                params.append(privacy_filter.value)
            if domain_filter.value != "all":
                clauses.append("saga_id LIKE ?")
                params.append(f"saga:{domain_filter.value}:%")
            where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            saga_rows = _safe_query(
                vault_path,
                f"""
                SELECT
                    saga_id,
                    group_id,
                    source_provider,
                    privacy_tier,
                    COUNT(*) AS episode_count,
                    MIN(valid_at) AS first_valid_at,
                    MAX(valid_at) AS latest_valid_at
                FROM {episodes_table}
                {where_sql}
                GROUP BY 1, 2, 3, 4
                ORDER BY episode_count DESC, latest_valid_at DESC
                LIMIT 100
                """,
                params,
            )
            sections.append(mo.md(f"**Episodes by Saga ({len(saga_rows)} groups)**"))
            sections.append(
                mo.ui.table(saga_rows) if saga_rows else mo.md("No matching episodes.")
            )

        if edges_table:
            e_clauses: list[str] = []
            e_params: list[str] = []
            if provider_filter.value != "all":
                e_clauses.append("source_provider = ?")
                e_params.append(provider_filter.value)
            if privacy_filter.value != "all":
                e_clauses.append("privacy_tier = ?")
                e_params.append(privacy_filter.value)
            e_where = f"WHERE {' AND '.join(e_clauses)}" if e_clauses else ""
            edge_rows = _safe_query(
                vault_path,
                f"""
                SELECT
                    predicate,
                    group_id,
                    privacy_tier,
                    COUNT(*) AS edge_count
                FROM {edges_table}
                {e_where}
                GROUP BY 1, 2, 3
                ORDER BY edge_count DESC
                """,
                e_params,
            )
            sections.append(mo.md("**Offline Graph Edges by Predicate**"))
            sections.append(
                mo.ui.table(edge_rows) if edge_rows else mo.md("No matching edges.")
            )

        return mo.vstack(sections, gap=0.75)

    sagas_tab = _build_sagas_tab()
    return (sagas_tab,)


@app.cell
def _(
    _columns_of,
    _safe_query,
    available_tables,
    mo,
    provider_filter,
    vault_exists,
    vault_path,
):
    def _build_audit_tab():
        if not vault_exists:
            return mo.md(
                "### Duplicate & Branch Audit\n\n"
                "Open a populated local vault DuckDB to inspect branched OpenAI DAGs, "
                "inactive sibling messages, and `dedup_cluster_id` groups."
            )
        sections = [mo.md("### Duplicate & Branch Audit")]

        if "ai_conversations" in available_tables:
            conv_tbl = available_tables["ai_conversations"]
            conv_cols = _columns_of(vault_path, conv_tbl)
            p_col = "source_provider" if "source_provider" in conv_cols else "provider"
            p_where = f"AND {p_col} = ?" if provider_filter.value != "all" else ""
            p_params = [provider_filter.value] if provider_filter.value != "all" else []

            if "branch_count" in conv_cols:
                branched = _safe_query(
                    vault_path,
                    f"""
                    SELECT {p_col} AS provider, conversation_id, title, branch_count
                    FROM {conv_tbl}
                    WHERE COALESCE(branch_count, 1) > 1 {p_where}
                    ORDER BY branch_count DESC
                    LIMIT 50
                    """,
                    p_params,
                )
                sections.append(mo.md(f"**Branched Conversations (`branch_count > 1`): {len(branched)}**"))
                sections.append(mo.ui.table(branched) if branched else mo.md("None detected."))
            else:
                sections.append(mo.md("`branch_count` column not present in `ai_conversations` yet."))

            if "dedup_cluster_id" in conv_cols:
                dups = _safe_query(
                    vault_path,
                    f"""
                    SELECT dedup_cluster_id, COUNT(*) AS cluster_size
                    FROM {conv_tbl}
                    WHERE dedup_cluster_id IS NOT NULL AND dedup_cluster_id <> '' {p_where}
                    GROUP BY 1
                    HAVING COUNT(*) > 1
                    ORDER BY cluster_size DESC
                    LIMIT 50
                    """,
                    p_params,
                )
                sections.append(mo.md(f"**Cross-Account / Export Duplicate Clusters: {len(dups)}**"))
                sections.append(mo.ui.table(dups) if dups else mo.md("None detected."))
            else:
                sections.append(mo.md("`dedup_cluster_id` column not present in `ai_conversations` yet."))

        if "ai_messages" in available_tables:
            msg_tbl = available_tables["ai_messages"]
            msg_cols = _columns_of(vault_path, msg_tbl)
            if "is_active_branch" in msg_cols:
                inactive_rows = _safe_query(
                    vault_path,
                    f"""
                    SELECT COUNT(*) AS inactive_messages
                    FROM {msg_tbl}
                    WHERE is_active_branch = FALSE
                    """,
                )
                count_val = inactive_rows[0]["inactive_messages"] if inactive_rows else 0
                sections.append(mo.md(f"**Inactive DAG branch messages (`is_active_branch = FALSE`):** `{count_val}`"))
            else:
                sections.append(mo.md("`is_active_branch` column not present in `ai_messages` yet."))

        return mo.vstack(sections, gap=0.75)

    audit_tab = _build_audit_tab()
    return (audit_tab,)


@app.cell
def _(mo):
    retention_tab = mo.md(
        """
        ### Export & Retention Checklist (Local Plane A)

        - [ ] **Gemini Apps Activity auto-delete:** Disable or extend past the default **18-month** window in Google My Activity before requesting Takeout.
        - [ ] **Claude Code local log retention:** Confirm `"cleanupPeriodDays": 3650` in `~/.claude/settings.json` (default is 30 days).
        - [ ] **Codex CLI local sessions:** Back up `~/.codex/sessions/` and `~/.codex/history/history.jsonl` into `stedding/ai_provider_exports/codex/`.
        - [ ] **ChatGPT export drop location:** `stedding/ai_provider_exports/openai/<YYYY-MM-DD>/` (consumer `.zip`; links expire after 24 hours).
        - [ ] **Claude.ai export drop location:** `stedding/ai_provider_exports/anthropic/<YYYY-MM-DD>/` (consumer `.zip`; links expire after 24 hours).
        - [ ] **Google Takeout drop location:** `stedding/ai_provider_exports/gemini/<YYYY-MM-DD>/` (`MyActivity.json` + exported Docs/Drive items).
        - [ ] **Zero-egress rule:** Never copy `stedding/` exports, `dlithe_vault`, `chosaint_vault`, or `identity/` to cloud buckets or external APIs; use local Unsloth Studio Gemma 4 (`http://127.0.0.1:8888/v1`).
        """
    )
    return (retention_tab,)


@app.cell
def _(audit_tab, mo, retention_tab, sagas_tab, timeline_tab):
    tabs = mo.ui.tabs(
        {
            "Domain Timeline & Activity": timeline_tab,
            "Graphiti Sagas & Decisions": sagas_tab,
            "Duplicate & Branch Audit": audit_tab,
            "Export & Retention Status": retention_tab,
        }
    )
    tabs  # noqa: B018
    return


if __name__ == "__main__":
    app.run()
