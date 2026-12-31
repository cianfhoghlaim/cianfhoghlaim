# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.13.0",
# ]
# ///
"""Step 06 — Google ADK Multi-Agent Fleet & oRPC Auto-MCP Tool Surface."""

import marimo

__generated_with_marimo__ = "0.13.0"
app = marimo.App(width="full")

TUTORIAL_STEP = {
    "step": 6,
    "slug": "adk_agents_and_orpc_auto_mcp",
    "title": "06 — ADK Agents & oRPC Auto-MCP",
    "prev_notebook": "05_hybrid_rrf_and_leabharlann.py",
    "next_notebook": "07_a2ui_portfolio_and_soulbound_x402.py",
}


@app.cell
def _imports():
    import marimo as mo

    return (mo,)


@app.cell
def _header(mo):
    mo.md(
        """
        # Step 06: Google ADK Agents & oRPC Auto-MCP

        Cianfhoghlaim routes curriculum, translation, and research intents across a
        3-tier model policy (Gemini 4 Carbon / Neon / Hydrogen + local Gemma 4 `:8888`)
        and exposes typed **oRPC** procedures automatically as **MCP** tools.
        """
    )
    return


@app.cell
def _intent_selector(mo):
    intent_picker = mo.ui.dropdown(
        options={
            "Architecture & Cross-Jurisdiction Mapping": "architecture",
            "Pydantic v2 Syllabus Extraction & OCR": "extraction",
            "High-Fan-Out Metadata Classification": "fanout",
            "Air-Gapped Stedding Vault Query": "vault",
        },
        value="Architecture & Cross-Jurisdiction Mapping",
        label="Select agent task tier",
    )
    intent_picker
    return (intent_picker,)


@app.cell
def _routing_preview(intent_picker, mo):
    routes = {
        "architecture": ("Gemini 4 Carbon (pro)", "curriculum_comparison_agent", "orpc.curriculum.equivalencyGraph"),
        "extraction": ("Gemini 4 Neon (flash)", "curriculum_specialist_agent", "orpc.py.extractSyllabus"),
        "fanout": ("Gemini 4 Hydrogen (flash_lite)", "corpus_classifier_agent", "orpc.corpus.batchTag"),
        "vault": ("Local Unsloth Gemma 4 (:8888)", "zero_egress_vault_agent", "local.mcp.vaultRecall"),
    }
    model_tier, adk_agent, mcp_tool = routes[intent_picker.value]
    rows = [
        {"Field": "Model Tier", "Value": model_tier},
        {"Field": "ADK Specialist", "Value": adk_agent},
        {"Field": "Auto-MCP Tool", "Value": mcp_tool},
    ]
    mo.ui.table(rows, label="Resolved ADK + oRPC Auto-MCP route")
    return (rows,)


@app.cell
def _nav_footer(mo):
    mo.md(
        """
        ---
        **Previous:** `05_hybrid_rrf_and_leabharlann.py` | **Next:** `marimo edit notebooks/tutorial/07_a2ui_portfolio_and_soulbound_x402.py`
        """
    )
    return


if __name__ == "__main__":
    app.run()
