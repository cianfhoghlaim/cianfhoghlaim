"""PDF handler — OCR + Pydantic v2 extraction for PDFs.

Pipeline: pdf → OCR → Pydantic v2 → embeddings
"""
from typing import TYPE_CHECKING

import dagster as dg
from dagster import (
    AssetsDefinition,
)

if TYPE_CHECKING:
    from orchestration.components.pipeline_kind_handlers.base_handler import (
        PipelineContext,
    )


class PdfHandler:
    """Handler for OCR + Pydantic v2 extraction of PDFs."""

    def __init__(self, ctx: "PipelineContext") -> None:
        self.ctx = ctx

    @staticmethod
    def kind() -> str:
        return "pdf"

    def process_pipeline(self) -> list[AssetsDefinition]:
        source_name = self.ctx.source_name or "pdf"

        @dg.asset(
            name=f"{source_name}_ocr",
            group_name=f"pdf_{source_name}",
            compute_kind="ocr",
            description=f"OCR extraction of {source_name} PDF documents.",
        )
        def ocr(context) -> dg.MaterializeResult:
            return dg.MaterializeResult(metadata={"source": source_name, "kind": "ocr"})

        @dg.asset(
            name=f"{source_name}_structured_extraction",
            group_name=f"pdf_{source_name}",
            compute_kind="structured",
            description=f"Pydantic v2 structured extraction from {source_name} OCR output.",
        )
        def structured_extraction(context) -> dg.MaterializeResult:
            return dg.MaterializeResult(metadata={"source": source_name, "kind": "structured"})

        return [ocr, structured_extraction]
