# CocoIndex v1 Corpus & Vault Embedding Flows

> **Zone-A Public vs Zone-B Air-Gapped Separation (`GEMINI.md §1`)**

- [`leabharlann_law_flow.py`](../../../cocoindex_flows/ciandlithe/corpus/leabharlann_law_flow.py) & [`ni_public_law_flow.py`](../../../cocoindex_flows/ciandlithe/corpus/ni_public_law_flow.py) — Read-only corpus chunking and BGE-M3 / EmbeddingGemma LanceDB indexing without mutating `/Users/cianmacandeisigh/dev/leabharlann/`.
- [`dlithe_vault_exhibits_flow.py`](../../../cocoindex_flows/ciandlithe/vault/dlithe_vault_exhibits_flow.py) — Strictly offline, gitignored local `stedding/dlithe_vault/` flow (`ZeroEgressFirewall` blocks all external cloud endpoints).
