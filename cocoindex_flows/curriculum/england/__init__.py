"""England EYFS, KS1-KS4, AQA/OCR/Edexcel & NCCE Computing CocoIndex 1.4 flows."""

from __future__ import annotations

from .aqa import AQA_LEVELS, AQA_SUBJECTS, AQAChunk, aqa_qualification_embedding_flow
from .edexcel import (
    EDEXCEL_LEVELS,
    EDEXCEL_SUBJECTS,
    EdexcelChunk,
    edexcel_qualification_embedding_flow,
)
from .ncce_computing import NCCEComputingChunk
from .ncce_learning_graphs import (
    MD_ROOT,
    PDF_ARTEFACTS,
    RAW_ROOT,
    NCCELearningGraphChunk,
    learning_graphs_app,
    run,
)
from .ocr import OCR_LEVELS, OCR_SUBJECTS, OCRChunk, ocr_qualification_embedding_flow

__all__ = [
    "AQA_LEVELS",
    "AQA_SUBJECTS",
    "EDEXCEL_LEVELS",
    "EDEXCEL_SUBJECTS",
    "MD_ROOT",
    "OCR_LEVELS",
    "OCR_SUBJECTS",
    "PDF_ARTEFACTS",
    "RAW_ROOT",
    "AQAChunk",
    "EdexcelChunk",
    "NCCEComputingChunk",
    "NCCELearningGraphChunk",
    "OCRChunk",
    "aqa_qualification_embedding_flow",
    "edexcel_qualification_embedding_flow",
    "learning_graphs_app",
    "ocr_qualification_embedding_flow",
    "run",
]
