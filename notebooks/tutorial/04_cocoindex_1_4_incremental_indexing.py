# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.13.0",
# ]
# ///
"""Step 04 — CocoIndex 1.4 Incremental Indexing & LanceDB Targets."""

import marimo

__generated_with_marimo__ = "0.13.0"
app = marimo.App(width="full")

TUTORIAL_STEP = {
    "step": 4,
    "slug": "cocoindex_1_4_incremental_indexing",
    "title": "04 — CocoIndex 1.4 Incremental Indexing",
    "prev_notebook": "03_lazypdf_and_structured_extraction.py",
    "next_notebook": "05_hybrid_rrf_and_leabharlann.py",
}


@app.cell
def _imports():
    import hashlib

    import marimo as mo

    return hashlib, mo


@app.cell
def _header(mo):
    mo.md(
        """
        # Step 04: CocoIndex 1.4 Incremental Indexing

        CocoIndex 1.4 (`coco.App` + `@coco.fn` + `localfs.walk_dir(..., live=True, debounce=...)`)
        computes content hashes so unchanged syllabus chunks skip re-embedding.
        Cianfhoghlaim indexes chunks into LanceDB with both dense embeddings
        (`google/embeddinggemma-2` 768-d / `BAAI/bge-m3` 1024-d) and `declare_fts_index`.
        """
    )
    return


@app.cell
def _chunk_editor(mo):
    chunk_text = mo.ui.text_area(
        value="ALT3: Modelling and Simulation — build and test computational models.",
        label="Edit a curriculum chunk to observe incremental hash invalidation",
    )
    chunk_text
    return (chunk_text,)


@app.cell
def _incremental_diff(chunk_text, hashlib, mo):
    baseline = {
        "chunk_01": "ALT1: Interactive Information Systems — web and data persistence.",
        "chunk_02": "ALT2: Analytics — clean, visualize, and interpret datasets.",
        "chunk_03": "ALT3: Modelling and Simulation — build and test computational models.",
    }
    current = dict(baseline)
    current["chunk_03"] = chunk_text.value

    rows = []
    for key, text in current.items():
        old_hash = hashlib.sha256(baseline[key].encode("utf-8")).hexdigest()[:12]
        new_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
        status = "RE-EMBED (dirty)" if old_hash != new_hash else "SKIP (cached)"
        rows.append({"Chunk": key, "Old Hash": old_hash, "New Hash": new_hash, "CocoIndex Action": status})

    mo.ui.table(rows, label="CocoIndex 1.4 incremental memoization diff")
    return (rows,)


@app.cell
def _nav_footer(mo):
    mo.md(
        """
        ---
        **Previous:** `03_lazypdf_and_structured_extraction.py` | **Next:** `marimo edit notebooks/tutorial/05_hybrid_rrf_and_leabharlann.py`
        """
    )
    return


if __name__ == "__main__":
    app.run()
