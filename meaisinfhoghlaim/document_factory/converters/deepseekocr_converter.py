"""
Gemma 4 Vision / VLM OCR Converter (legacy key: `deepseekocr` / `DeepSeekOCRConverter`).

VLM-based OCR routed via `cianfhoghlaim.model_registry.MODEL_REGISTRY`
(Unsloth Studio `gemma-4-26b-a4b` / LiteLLM `local/ocr/gemma-4-26B-A4B-vision`).
Best for scanned documents with Irish text.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from cianfhoghlaim.model_registry import MODEL_REGISTRY

from ..base import ExtractionResult
from ..pdf_factory import PDFConverter

logger = logging.getLogger(__name__)


class DeepSeekOCRConverter(PDFConverter):
    """
    PDF converter using Gemma 4 Vision VLM (via MODEL_REGISTRY) for OCR.

    Retains the `DeepSeekOCRConverter` / `"deepseekocr"` class and converter key
    for backward compatibility while routing all VLM calls through `MODEL_REGISTRY`.
    """

    def __init__(
        self,
        model_name: str | None = None,
        api_base: str | None = None,
        api_key: str | None = None,
    ):
        """
        Initialize converter.

        Args:
            model_name: VLM model key (defaults to `MODEL_REGISTRY.resolve("ocr_vision", "default")`)
            api_base: API endpoint (defaults to `UNSLOTH_BASE_URL` or `LITELLM_BASE_URL`)
            api_key: API key (optional, for remote inference)
        """
        self._available: bool | None = None
        self.model_name = model_name or MODEL_REGISTRY.resolve("ocr_vision", "default")
        self.api_base = api_base or os.getenv(
            "UNSLOTH_BASE_URL",
            os.getenv("LITELLM_BASE_URL", "http://localhost:8888/v1"),
        )
        self.api_key = api_key or os.getenv("UNSLOTH_API_KEY", os.getenv("LITELLM_API_KEY", "local-unsloth"))

    @property
    def name(self) -> str:
        return "gemma4ocr"

    @property
    def available(self) -> bool:
        """Check if required libraries are installed."""
        if self._available is None:
            try:
                import pymupdf  # noqa: F401  # PyMuPDF for page rendering

                self._available = True
            except ImportError:
                self._available = False
        return self._available

    async def extract(self, file_path: Path) -> ExtractionResult:
        """Extract content from PDF using DeepSeek VLM."""
        import time

        start_time = time.time()

        if not self.available:
            return ExtractionResult(
                success=False,
                error_message="Required libraries not installed",
            )

        try:
            import base64

            import pymupdf as fitz

            # Open PDF and render pages
            doc = fitz.open(str(file_path))
            page_texts = []

            for page_num, page in enumerate(doc):
                # Render page to image
                pix = page.get_pixmap(dpi=150)
                img_bytes = pix.tobytes("png")
                img_b64 = base64.b64encode(img_bytes).decode()

                # Call VLM for OCR
                page_text = await self._ocr_page(img_b64, page_num + 1)
                page_texts.append(page_text)

            page_count = len(doc)
            doc.close()

            # Combine all pages
            full_text = "\n\n---\n\n".join(page_texts)

            duration_ms = (time.time() - start_time) * 1000

            return ExtractionResult(
                success=True,
                content_text=full_text,
                extraction_confidence=0.88,  # VLM-based, good for scans
                extractor_used=self.name,
                extraction_duration_ms=duration_ms,
                pages_extracted=page_count,
                metadata={
                    "model": self.model_name,
                    "method": "vlm_ocr",
                },
            )

        except Exception as e:
            logger.error(f"Gemma 4 VLM OCR extraction failed: {e}")
            return ExtractionResult(
                success=False,
                error_message=str(e),
                extractor_used=self.name,
                extraction_duration_ms=(time.time() - start_time) * 1000,
            )

    def _resolve_litellm_model(self) -> str:
        """Resolve the LiteLLM/OpenAI-compatible model string via MODEL_REGISTRY."""
        entry = MODEL_REGISTRY.get(self.model_name)
        if entry is not None and entry.available:
            if self.api_base and (":8888" in self.api_base or "unsloth" in self.api_base.lower()):
                return MODEL_REGISTRY.resolve("text_llm", "fallback")
            if entry.litellm_alias:
                return entry.litellm_alias
        return f"openai/{MODEL_REGISTRY.resolve('text_llm', 'fallback')}"

    async def _ocr_page(self, img_b64: str, page_num: int) -> str:
        """OCR a single page using Gemma 4 Vision via local Metal :8888 or LiteLLM."""
        import httpx

        base = (self.api_base or "http://127.0.0.1:8888/v1").rstrip("/")
        if not base.endswith("/v1"):
            base = f"{base}/v1"
        prompt = (
            "Extract all text, tables, and formulas from this document page into clean Markdown. "
            "Preserve headings, bullet hierarchy, and Irish/Celtic fadas (á, é, í, ó, ú) accurately."
        )
        model_id = os.getenv("UNSLOTH_VISION_MODEL", "unsloth/gemma-4-E4B-it-GGUF")
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{base}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key or 'local-unsloth'}"},
                    json={
                        "model": model_id,
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                                ],
                            }
                        ],
                        "temperature": 0.1,
                        "max_tokens": 2048,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                return str(data["choices"][0]["message"].get("content") or "")
        except Exception as e:
            logger.warning(f"VLM OCR failed for page {page_num}: {e}")
            return f"[OCR failed for page {page_num}]"

    async def convert_to_markdown(self, file_path: Path) -> str:
        """Convert PDF to Markdown."""
        result = await self.extract(file_path)
        return result.content_text

    async def convert_to_text(self, file_path: Path) -> str:
        """Convert PDF to plain text."""
        result = await self.extract(file_path)
        import re

        text = result.content_text
        text = re.sub(r"^#+\s+", "", text, flags=re.MULTILINE)
        text = re.sub(r"\*+([^*]+)\*+", r"\1", text)
        return text


Gemma4OCRConverter = DeepSeekOCRConverter
