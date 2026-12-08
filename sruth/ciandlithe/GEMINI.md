# `sruth/ciandlithe` — British Isles Law Intelligence Graph (BLIG v1) Flow

## Scope & Intent
- Civil litigation, medical malpractice, housing, and disability rights OSINT and statutory/case-law graph platform across the British Isles (BLIG v1).
- Links statutory accountability entities to BIPP v2 schemas via shared root BAML types (`baml_src/sruth/ciandlithe/` & `baml_src/sruth/_shared_sruth_types.baml`) and ingests curated legal/medical corpora from standalone `/Users/cianmacandeisigh/dev/leabharlann` (read-only corpus boundary).
- Private litigation vaults reside in `../../stedding/dlithe_vault` (gitignored).

## Boundaries & Contracts
- **No cross-`sruth` imports**: Do not import directly from `sruth/{cianchosaint,ciancheiltis,tuatha,gemini_hackathon}`.
- **Evaluation & Models**: Legal retrieval evaluations use RAGAS (`ragas>=0.3.0`) and MLflow 3 routed through the canonical 3-tier Gemini → Vertex AI → Unsloth Gemma 4 chain.
