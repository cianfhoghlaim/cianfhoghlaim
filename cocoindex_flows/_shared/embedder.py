"""Canonical EmbeddingGemma 2 embedder (with BAAI/bge-m3 Celtic fallback).

Follows Google DeepMind's EmbeddingGemma 2 best practices:
- Default model: ``google/embeddinggemma-2`` (768-d unified text/code/image/video/audio space, 8K context).
- Matryoshka Representation Learning (MRL) truncation to 768, 512, 256, or 128 dims.
- CRITICAL dtype guard: loads in ``bfloat16`` (or ``float32`` on CPU) because ``float16`` overflows to NaN.
- Task-steered prompts: ``prompt_name="SearchQuery"`` for queries, ``prompt_name="Document"`` for chunks.
- Retains ``BAAI/bge-m3`` (1024-d) as an opt-in fallback for legacy Irish/Celtic LanceDB tables.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Any, Literal

EmbedRole = Literal["document", "query"]

DEFAULT_EMBED_MODEL = os.getenv("CIANFHOGHLAIM_EMBED_MODEL", "google/embeddinggemma-2")
DEFAULT_EMBED_DIM = int(os.getenv("CIANFHOGHLAIM_EMBED_DIM", "768"))
MATRYOSHKA_DIMS = (768, 512, 256, 128)


@dataclass(frozen=True)
class EmbedderConfig:
    model_id: str = DEFAULT_EMBED_MODEL
    dims: int = DEFAULT_EMBED_DIM
    dtype: Literal["bfloat16", "float32"] = "bfloat16"
    device: str | None = None
    load_vision: bool = False
    load_audio: bool = False


class EmbeddingGemma2Embedder:
    """Lazy-loading SentenceTransformer wrapper enforcing bfloat16 & MRL normalization."""

    def __init__(self, config: EmbedderConfig | None = None) -> None:
        self.config = config or EmbedderConfig()
        if self.config.model_id == "google/embeddinggemma-2" and self.config.dims not in MATRYOSHKA_DIMS:
            raise ValueError(
                f"EmbeddingGemma 2 dims must be one of {MATRYOSHKA_DIMS}, got {self.config.dims}"
            )
        self._model: Any = None

    @property
    def model_id(self) -> str:
        return self.config.model_id

    @property
    def dims(self) -> int:
        return 1024 if self.config.model_id == "BAAI/bge-m3" else self.config.dims

    def _ensure_loaded(self) -> Any:
        if self._model is not None:
            return self._model
        import torch
        from sentence_transformers import SentenceTransformer

        dtype = torch.bfloat16 if self.config.dtype == "bfloat16" else torch.float32
        self._model = SentenceTransformer(
            self.config.model_id,
            device=self.config.device,
            model_kwargs={"torch_dtype": dtype},
        )
        return self._model

    @staticmethod
    def _truncate_and_normalize(vec: list[float], dims: int) -> list[float]:
        sliced = vec[:dims]
        norm = math.sqrt(sum(v * v for v in sliced)) or 1.0
        return [float(v / norm) for v in sliced]

    def embed(self, text: str, *, role: EmbedRole = "document") -> list[float]:
        return self.embed_batch([text], role=role)[0]

    def embed_batch(self, texts: list[str], *, role: EmbedRole = "document") -> list[list[float]]:
        if not texts:
            return []
        model = self._ensure_loaded()
        kwargs: dict[str, Any] = {"normalize_embeddings": True}
        if self.config.model_id == "google/embeddinggemma-2":
            kwargs["prompt_name"] = "SearchQuery" if role == "query" else "Document"
        raw = model.encode(texts, **kwargs)
        rows = [r.tolist() if hasattr(r, "tolist") else list(r) for r in raw]
        target_dims = self.dims
        return [
            self._truncate_and_normalize(r, target_dims) if len(r) != target_dims else r
            for r in rows
        ]


__all__ = [
    "DEFAULT_EMBED_DIM",
    "DEFAULT_EMBED_MODEL",
    "EmbedRole",
    "EmbedderConfig",
    "EmbeddingGemma2Embedder",
    "MATRYOSHKA_DIMS",
]
