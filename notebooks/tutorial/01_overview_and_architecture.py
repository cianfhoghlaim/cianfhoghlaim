# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.13.0",
# ]
# ///
"""Step 01 — Overview & Cianfhoghlaim Architecture (LLM-Zoomcamp Reactive Tutorial)."""

import marimo

__generated_with_marimo__ = "0.13.0"
app = marimo.App(width="full")

TUTORIAL_STEP = {
    "step": 1,
    "slug": "overview_and_architecture",
    "title": "01 — Overview & Architecture",
    "prev_notebook": None,
    "next_notebook": "02_dlt_cache_first_ingestion.py",
}


@app.cell
def _imports():
    from pathlib import Path

    import marimo as mo

    return Path, mo


@app.cell
def _header(mo):
    mo.md(
        """
        # Step 01: Cianfhoghlaim Overview & End-to-End Architecture

        Welcome to the **8-Step Reactive LLM-Zoomcamp Tutorial** for Cianfhoghlaim.
        Every notebook in `notebooks/tutorial/` is PEP 723 self-contained, offline-safe,
        and chains forward from raw ingestion to zero-trust Hugging Face Spaces deployment.

        ```mermaid
        flowchart LR
          S1["01 Overview"] --> S2["02 DLT Cache-First"]
          S2 --> S3["03 LazyPDF + Pydantic v2"]
          S3 --> S4["04 CocoIndex 1.4"]
          S4 --> S5["05 Hybrid RRF + Leabharlann"]
          S5 --> S6["06 ADK + oRPC Auto-MCP"]
          S6 --> S7["07 A2UI + Soulbound x402"]
          S7 --> S8["08 Pangolin + HF Spaces"]
        ```
        """
    )
    return


@app.cell
def _workspace_selector(mo):
    layer_picker = mo.ui.dropdown(
        options={
            "Layer 1: Ingestion (dlt + DuckLake)": "ingestion",
            "Layer 2: Extraction (LazyPDF + Pydantic v2)": "extraction",
            "Layer 3: Indexing (CocoIndex 1.4 + LanceDB)": "indexing",
            "Layer 4: Agents (Google ADK + oRPC MCP)": "agents",
            "Layer 5: Delivery (A2UI + Pangolin + HF Spaces)": "delivery",
        },
        value="Layer 1: Ingestion (dlt + DuckLake)",
        label="Inspect platform layer",
    )
    layer_picker
    return (layer_picker,)


@app.cell
def _layer_details(Path, layer_picker, mo):
    repo_root = Path(__file__).resolve().parents[2]
    layer_map = {
        "ingestion": ("dlt_sources/", "Cache-first DLT pipelines writing into DuckDB/DuckLake."),
        "extraction": ("schemas_src/", "Type-safe Pydantic v2 schemas + LazyPDF layout chunking."),
        "indexing": ("cocoindex_flows/", "CocoIndex 1.4 incremental live flows + LanceDB FTS/vector."),
        "agents": ("agents/", "Google ADK specialist fleet + oRPC auto-MCP tools."),
        "delivery": (".github/workflows/spaces-sync.yml", "A2UI surfaces, Pangolin zero-trust, and HF Spaces CI/CD."),
    }
    rel_target, summary = layer_map[layer_picker.value]
    exists = (repo_root / rel_target).exists()
    boundary_rows = [
        {"Boundary": "cianfhoghlaim/", "Policy": "Primary monorepo (read/write)", "Present": str(repo_root.is_dir())},
        {"Boundary": "leabharlann/", "Policy": "Read-only research corpus (NEVER mutate)", "Present": str((repo_root.parent / "leabharlann").exists())},
        {"Boundary": "stedding/", "Policy": "Gitignored local vaults (NEVER upload/commit)", "Present": str((repo_root.parent / "stedding").exists())},
    ]
    mo.vstack(
        [
            mo.md(f"**Selected target:** `{rel_target}` (exists: `{exists}`) — {summary}"),
            mo.ui.table(boundary_rows, label="Workspace safety boundaries"),
        ]
    )
    return


@app.cell
def _nav_footer(mo):
    mo.md(
        """
        ---
        **Next step:** `marimo edit notebooks/tutorial/02_dlt_cache_first_ingestion.py`
        """
    )
    return


if __name__ == "__main__":
    app.run()
