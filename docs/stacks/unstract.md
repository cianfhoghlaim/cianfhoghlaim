# unstract

## Purpose for the Cianfhoghlaim project

Unstract is an open-source platform for building document processing pipelines powered by LLMs. It provides a visual workflow builder for document extraction, classification, and transformation — connecting document ingestion (S3, API, email) through LLM processing to structured output (databases, APIs, spreadsheets).

## Why it stays in komodo/pangolin/infisical GitOps

Runs on bunchloch as part of the personal/utility fleet. Reproducible via the IaC bootstrap; no cianfhoghlaim project dependencies.

## Cross-references

- **Ops**: `bonneagar/stacks/unstract/` (the 6-file GOLD_STANDARD)
- **Code**: `cianfhoghlaim/<code-path>` (if any — see the linked Dagster assets / Pydantic v2 schemas (`schemas_src/`) / DLT sources)
- **IaC**: registered in `bonneagar/iac/komodo/deploy-stacks.ts` with tags `host:bunchloch` + `tier:personal-utility`
- - **Pangolin**: `https://unstract.cianfhoghlaim.ie` (if exposed)

## Tags

- `host:bunchloch`
- `tier:personal-utility`
- `project:cianfhoghlaim` (if cianfhoghlaim-relevant)
