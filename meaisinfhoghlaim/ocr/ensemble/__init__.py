"""OCR/VLM ensemble pipeline (BIEP v2).

Per the 2026-07-22-biep-v2-ocr-vlm-pipeline-convergence-v1 change.

The 4-path ensemble:
  Path 1 (Pydantic v2):          Docling-serve -> text -> b.Extract<Jurisdiction>Document()
  Path 2 (Unstract):      Docling-serve -> Unstract workflow -> JSON
  Path 3 (gemma4_vision): gemma-4-26B-A4B-vision (LiteLLM / Unsloth Studio) page-level image -> JSON
  Path 4 (gemma4):        gemma-4-e4b (Unsloth Studio / llama-swap) page-level image -> JSON

Per-path DuckLake landing:
  cianfhoghlaim.education.british_isles.<jurisdiction>.<scope>.<subject>.{structured,unstract,gemma4_vision,gemma4}
  cianfhoghlaim.education.british_isles.<jurisdiction>.<scope>.<subject>.voted_canonical

RAGAS vote: `biep_extraction_consensus` ranks the 4 outputs by 3 sub-metrics
(faithfulness, answer_relevance, context_precision) and returns the highest-scoring
output as the canonical Pydantic v2 object.
"""

__all__: list[str] = ["ensembled_extractor"]
