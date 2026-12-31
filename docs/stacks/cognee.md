# cognee

## Purpose for the Cianfhoghlaim project

Cognee is an open-source AI memory and knowledge management framework that builds dynamic knowledge graphs from documents, conversations, and data pipelines. It supports multiple graph backends (Neo4j, Memgraph, FalkorDB), provides GraphRAG capabilities, and integrates with LLMs for semantic retrieval and reasoning over structured knowledge.

## Why it stays in komodo/pangolin/infisical GitOps

Runs on bunchloch as part of the lakehouse data plane (Dagster + DuckLake + Lance). State persists to Garage S3; embeddings to LanceDB; code lives in cianfhoghlaim/ as Python modules. Reproducible via the IaC bootstrap.

## Cross-references

- **Ops**: `bonneagar/stacks/cognee/` (the 6-file GOLD_STANDARD)
- **Code**: `cianfhoghlaim/<code-path>` (if any — see the linked Dagster assets / Pydantic v2 schemas (`schemas_src/`) / DLT sources)
- **IaC**: registered in `bonneagar/iac/komodo/deploy-stacks.ts` with tags `host:bunchloch` + `tier:data-engineering`
- - **Pangolin**: `https://cognee.cianfhoghlaim.ie` (if exposed)

## Tags

- `host:bunchloch`
- `tier:data-engineering`
- `project:cianfhoghlaim` (if cianfhoghlaim-relevant)
