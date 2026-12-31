# paddleocr

## Purpose for the Cianfhoghlaim project

PaddleOCR is Baidu's open-source OCR toolkit supporting 80+ languages with built-in text detection, text recognition, table structure recognition, and layout analysis. It provides both a Python SDK and a serving API, and includes pre-trained models for document OCR, scene text, and handwriting.

## Why it stays in komodo/pangolin/infisical GitOps

Runs on bunchloch as part of the personal/utility fleet. Reproducible via the IaC bootstrap; no cianfhoghlaim project dependencies.

## Cross-references

- **Ops**: `bonneagar/stacks/paddleocr/` (the 6-file GOLD_STANDARD)
- **Code**: `cianfhoghlaim/<code-path>` (if any — see the linked Dagster assets / Pydantic v2 schemas (`schemas_src/`) / DLT sources)
- **IaC**: registered in `bonneagar/iac/komodo/deploy-stacks.ts` with tags `host:bunchloch` + `tier:personal-utility`
- - **Pangolin**: `https://paddleocr.cianfhoghlaim.ie` (if exposed)

## Tags

- `host:bunchloch`
- `tier:personal-utility`
- `project:cianfhoghlaim` (if cianfhoghlaim-relevant)
