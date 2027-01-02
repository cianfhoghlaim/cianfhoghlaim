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
        try:
            import torch
            from sentence_transformers import SentenceTransformer
        except ImportError:
            self._loaded_model_id = "http_or_hash_fallback"
            self._model = False
            return None

        has_accel = torch.cuda.is_available() or (
            hasattr(torch.backends, "mps") and torch.backends.mps.is_available()
        )
        # Guard: bfloat16 on CUDA/MPS; force float32 on pure CPU (never float16)
        dtype = torch.bfloat16 if (self.config.dtype == "bfloat16" and has_accel) else torch.float32
        try:
            self._model = SentenceTransformer(
                self.config.model_id,
                device=self.config.device,
                model_kwargs={"torch_dtype": dtype},
            )
            self._loaded_model_id = self.config.model_id
        except Exception:
            fallback_id = "BAAI/bge-m3"
            if self.config.model_id == fallback_id:
                self._loaded_model_id = "http_or_hash_fallback"
                self._model = False
                return None
            self._model = SentenceTransformer(
                fallback_id,
                device=self.config.device,
                model_kwargs={"torch_dtype": dtype},
            )
            self._loaded_model_id = fallback_id
        return self._model

    @staticmethod
    def _truncate_and_normalize(vec: list[float], dims: int) -> list[float]:
        sliced = vec[:dims]
        norm = math.sqrt(sum(v * v for v in sliced)) or 1.0
        return [float(v / norm) for v in sliced]

    @staticmethod
    def _hash_embed(text: str, dims: int) -> list[float]:
        """Deterministic Unicode/fada-preserving token+trigram projection for torch-free/offline dev."""
        import hashlib
        import re

        vec = [0.0] * dims
        tokens = re.findall(r"[\wáéíóúÁÉÍÓÚ'-]+", text.lower())
        features: list[str] = list(tokens)
        for tok in tokens:
            if len(tok) >= 3:
                for i in range(len(tok) - 2):
                    features.append(tok[i : i + 3])
        if not features:
            return vec
        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % dims
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [float(v / norm) for v in vec]

    def _try_http_embed(self, texts: list[str], target_dims: int) -> list[list[float]] | None:
        """Attempt OpenAI-compatible `/v1/embeddings` via LiteLLM (`:4000`) when torch is absent."""
        try:
            import httpx

            from observability.env_config import LITELLM_HOST_URL

            api_key = os.getenv("LITELLM_API_KEY") or os.getenv("GEMINI_API_KEY") or ""
            headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
            resp = httpx.post(
                f"{LITELLM_HOST_URL.rstrip('/')}/embeddings",
                json={"model": "gemini-embedding-001", "input": texts},
                headers=headers,
                timeout=8.0,
            )
            if resp.status_code == 200:
                data = resp.json().get("data", [])
                if len(data) == len(texts):
                    self._loaded_model_id = "litellm:gemini-embedding-001"
                    return [
                        self._truncate_and_normalize(item["embedding"], target_dims)
                        for item in data
                    ]
        except Exception:
            pass
        return None

    def embed(
        self,
        text: str,
        *,
        role: EmbedRole = "document",
        prompt_name: str | None = None,
    ) -> list[float]:
        effective_role: EmbedRole = (
            "query" if (prompt_name and "query" in prompt_name.lower()) else role
        )
        return self.embed_batch([text], role=effective_role)[0]

    def embed_batch(
        self,
        texts: list[str],
        *,
        role: EmbedRole = "document",
        prompt_name: str | None = None,
    ) -> list[list[float]]:
        if prompt_name and "query" in prompt_name.lower():
            role = "query"
        if not texts:
            return []
        target_dims = self.dims
        model = self._ensure_loaded()
        if not model:
            http_vecs = self._try_http_embed(texts, target_dims)
            if http_vecs is not None:
                return http_vecs
            self._loaded_model_id = f"deterministic-hash-{target_dims}d"
            return [self._hash_embed(t, target_dims) for t in texts]
        kwargs: dict[str, Any] = {"normalize_embeddings": True}
        loaded_id = getattr(self, "_loaded_model_id", self.config.model_id)
        if loaded_id == "google/embeddinggemma-2":
            kwargs["prompt_name"] = "SearchQuery" if role == "query" else "Document"
        raw = model.encode(texts, **kwargs)
        rows = [r.tolist() if hasattr(r, "tolist") else list(r) for r in raw]
        return [
            self._truncate_and_normalize(r, target_dims) if len(r) != target_dims else r
            for r in rows
        ]


__all__ = [
    "DEFAULT_EMBED_DIM",
    "DEFAULT_EMBED_MODEL",
    "MATRYOSHKA_DIMS",
    "EmbedRole",
    "EmbedderConfig",
    "EmbeddingGemma2Embedder",
]
