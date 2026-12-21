# Legacy Alias Notice — `cocoindex_flows/uk_ncce/`

The UK NCCE Learning Graph CocoIndex 1.4 App now lives canonically at [`../curriculum/england/ncce_learning_graphs.py`](../curriculum/england/ncce_learning_graphs.py), mounting `uk_ncce_learning_graph_chunks` with `EmbeddingGemma2Embedder` (`768`-d) vector + BM25 FTS indices while preserving the standalone `run()` CLI helper and Docling row x column grid detection ([`../_shared/_docling_grid_segmenter.py`](../_shared/_docling_grid_segmenter.py)).

[`learning_graphs_app.py`](learning_graphs_app.py) remains a backwards-compatible re-export shim. See [`../AGENTS.md`](../AGENTS.md) and [`../LEGACY_ALIASES.md`](../LEGACY_ALIASES.md).
