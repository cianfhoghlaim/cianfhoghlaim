# `ciancheiltis.meaisinfhoghlaim` — Celtic & Insular Vernacular ML Surface

Machine-learning dataset factory and model registry for the **Ciancheiltis** (`sruth/ciancheiltis/`) vertical (`BUSL-1.1 — CIANCHEILTIS Edition`).

## Components

1. **`hf_dataset_factory.py` (`CelticHFDatasetFactory`)**
   - Builds split Parquet files (`train`, `validation`, `test`) and MLCommons Croissant 1.0 JSON-LD metadata (`croissant.json`) across the Celtic & Insular vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `sco` / `uls`).
   - Preserves *An Caighdeán Oifigiúil* vs regional dialect tags (Ulster / East Belfast Turas, Connacht, Munster, Hebridean, Cymraeg Byw / Gogledd / De, Revived Manx, SWF Cornish, Peurunvan Breton, Ulster Scots).
   - Resolves `target_base_model` dynamically through Tier-1 `cianfhoghlaim.model_registry.MODEL_REGISTRY` and records dataset export runs via `observability.run_lineage.RunLineageRecorder` when available.

2. **`models/src/ciancheiltis/meaisinfhoghlaim/models/teanga_registry.py` (`TEANGA_MODEL_REGISTRY`)**
   - Domain-specialist registry aligning the 3-tier Google AI Ultra Gemini → Vertex AI → local Unsloth Studio Gemma 4 (`:8888`) stack with UDPipe-2 treebank parsers, fastText-176 language detection, and MMS-300M vernacular speech adapters.
