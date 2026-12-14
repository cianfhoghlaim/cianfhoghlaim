# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.13.0",
# ]
# ///
"""Step 05 — Hybrid Vector + FTS Reciprocal Rank Fusion (RRF) & Leabharlann."""

import marimo

__generated_with_marimo__ = "0.13.0"
app = marimo.App(width="full")

TUTORIAL_STEP = {
    "step": 5,
    "slug": "hybrid_rrf_and_leabharlann",
    "title": "05 — Hybrid RRF & Leabharlann",
    "prev_notebook": "04_cocoindex_1_4_incremental_indexing.py",
    "next_notebook": "06_adk_agents_and_orpc_auto_mcp.py",
}


@app.cell
def _imports():
    import marimo as mo

    return (mo,)


@app.cell
def _header(mo):
    mo.md(
        """
        # Step 05: Hybrid Vector + FTS RRF & Read-Only Leabharlann Search

        Reciprocal Rank Fusion combines dense semantic rankings (`vector_rank`) with
        BM25 full-text rankings (`fts_rank`):

        $$\\text{RRF}(d) = \\frac{1}{k + r_{\\text{vec}}(d)} + \\frac{1}{k + r_{\\text{fts}}(d)}$$

        All queries against `leabharlann/` (e.g., `aigne` teacher-researcher pedagogy texts)
        are strictly **read-only**; clinical and `neurogenesis/` PDFs are air-gapped.
        """
    )
    return


@app.cell
def _rrf_controls(mo):
    k_slider = mo.ui.slider(start=10, stop=120, step=10, value=60, label="RRF smoothing constant k")
    k_slider
    return (k_slider,)


@app.cell
def _rrf_table(k_slider, mo):
    candidates = [
        {"doc": "aigne/Introduction to Critical Reflection and Action for Teacher Researchers.pdf", "vec_rank": 1, "fts_rank": 2},
        {"doc": "aigne/The Shallows - What the Internet Is Doing to Our Brains.pdf", "vec_rank": 2, "fts_rank": 1},
        {"doc": "aigne/Procrastination, Health, and Well-Being (Fuscia,2016).pdf", "vec_rank": 3, "fts_rank": 4},
        {"doc": "ncca/leaving_cert_computer_science_spec.pdf", "vec_rank": 4, "fts_rank": 3},
    ]
    k = k_slider.value
    scored = []
    for item in candidates:
        rrf = (1.0 / (k + item["vec_rank"])) + (1.0 / (k + item["fts_rank"]))
        scored.append(
            {
                "Document": item["doc"],
                "Vector Rank": item["vec_rank"],
                "FTS Rank": item["fts_rank"],
                "RRF Score": round(rrf, 5),
            }
        )
    scored.sort(key=lambda row: -row["RRF Score"])
    mo.ui.table(scored, label=f"Hybrid RRF ranking (k={k})")
    return (scored,)


@app.cell
def _nav_footer(mo):
    mo.md(
        """
        ---
        **Previous:** `04_cocoindex_1_4_incremental_indexing.py` | **Next:** `marimo edit notebooks/tutorial/06_adk_agents_and_orpc_auto_mcp.py`
        """
    )
    return


if __name__ == "__main__":
    app.run()
