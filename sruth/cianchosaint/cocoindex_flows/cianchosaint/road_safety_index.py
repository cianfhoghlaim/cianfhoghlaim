"""CocoIndex v1 & Lance Namespace Hybrid Vector + BM25 Index for CIANCHOSAINT Road-Safety Observations.

Materialises `cianchosaint_road_observations` into a local Lance Namespace directory
(`stedding/chosaint_vault/road_safety/lancedb`) with:
- Semantic vector column (`vector`, deterministic 768-d Matryoshka normalized vector or
  live `EMBEDDER` from `cocoindex_flows._shared._lifespan` when loaded)
- Full-Text Search BM25 index on `search_text` (`create_fts_index("search_text")`) so exact
  and partial license-plate strings (`AAZ 1234`, `241G`, `AB12`) fuse cleanly with semantic
  queries (`"daytime front fog lights constant brake lights receding"`) via DuckDB
  `ATTACH ... (TYPE LANCE)` or `lancedb.connect(...)`.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_ROAD_LANCE_DIR = Path(
    os.getenv(
        "CIANCHOSAINT_ROAD_LANCEDB_URI",
        "/Users/cianmacandeisigh/dev/stedding/chosaint_vault/road_safety/lancedb",
    )
)
ROAD_OBSERVATIONS_TABLE = "cianchosaint_road_observations"
HASH_FALLBACK_ENV = "CIANCHOSAINT_ALLOW_HASH_FALLBACK"
DEFAULT_EMBED_MODEL = os.getenv("CIANFHOGHLAIM_EMBED_MODEL", "google/embeddinggemma-2")
DEFAULT_EMBED_DIM = int(
    os.getenv(
        "CIANFHOGHLAIM_EMBED_DIM",
        "1024" if "bge-m3" in DEFAULT_EMBED_MODEL.lower() else "768",
    )
)


def _deterministic_text_embedding(text: str, dim: int = 256) -> list[float]:
    """Fast local deterministic L2-normalized n-gram feature hashing vector (CI-only fallback)."""
    vec = [0.0] * dim
    tokens = text.lower().split()
    grams = list(tokens) + [f"{tokens[i]}_{tokens[i + 1]}" for i in range(max(0, len(tokens) - 1))]
    for tok in grams or ["empty"]:
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def _hash_fallback_enabled(allow_hash_fallback: bool | None = None) -> bool:
    if allow_hash_fallback is not None:
        return bool(allow_hash_fallback)
    return os.getenv(HASH_FALLBACK_ENV, "").strip().lower() in {"1", "true", "yes"}


def _resolve_dense_embeddings(
    texts: list[str],
    *,
    role: str = "document",
    model_name: str | None = None,
    dims: int | None = None,
    allow_hash_fallback: bool | None = None,
    embedder: Any = None,
) -> tuple[list[list[float]], dict[str, Any]]:
    """Resolve dense embeddings via root `cocoindex_flows._shared._lifespan` / `EmbeddingGemma2Embedder`.

    Forbids silent 256-d blake2b fallback in production mode: callers must either provide
    a live dense embedder (`google/embeddinggemma-2` 768-d default or `BAAI/bge-m3` 1024-d
    override) or explicitly opt into CI-only hashing with `CIANCHOSAINT_ALLOW_HASH_FALLBACK=1`.
    """
    req_model = model_name or os.getenv("CIANFHOGHLAIM_EMBED_MODEL", DEFAULT_EMBED_MODEL)
    req_dims = int(
        dims
        or os.getenv(
            "CIANFHOGHLAIM_EMBED_DIM",
            "1024" if "bge-m3" in req_model.lower() else str(DEFAULT_EMBED_DIM),
        )
    )

    if not texts:
        return [], {
            "embedding_model": req_model,
            "embedding_dim": req_dims,
            "embedding_mode": "empty",
        }

    # 1. Explicit DI embedder (tests or CocoIndex lifespan injection)
    if embedder is not None:
        vecs = embedder.embed_batch(texts, role=role)
        out = [[float(x) for x in v] for v in vecs]
        actual_dim = len(out[0])
        return out, {
            "embedding_model": getattr(embedder, "_loaded_model_id", req_model),
            "embedding_dim": actual_dim,
            "embedding_mode": "live_injected",
        }

    # 2. Try canonical root CocoIndex 1.4 lifespan + EmbeddingGemma2Embedder
    try:
        from cocoindex_flows._shared import _lifespan as root_lifespan  # type: ignore[import-not-found]
        from cocoindex_flows._shared.embedder import (  # type: ignore[import-not-found]
            EmbedderConfig,
            EmbeddingGemma2Embedder,
        )

        effective_model = model_name or getattr(root_lifespan, "EMBED_MODEL", req_model)
        effective_dim = int(dims or getattr(root_lifespan, "EMBED_DIM", req_dims))
        if "bge-m3" in effective_model.lower():
            from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

            st_model = SentenceTransformer(effective_model)
            vecs = st_model.encode(texts, normalize_embeddings=True)
            out = [[float(x) for x in v] for v in vecs]
            return out, {
                "embedding_model": effective_model,
                "embedding_dim": len(out[0]),
                "embedding_mode": "live_sentence_transformers",
            }

        gemma = EmbeddingGemma2Embedder(EmbedderConfig(model_id=effective_model, dims=effective_dim))
        vecs = gemma.embed_batch(texts, role=role)
        out = [[float(x) for x in v] for v in vecs]
        return out, {
            "embedding_model": getattr(gemma, "_loaded_model_id", effective_model),
            "embedding_dim": len(out[0]),
            "embedding_mode": "live_embeddinggemma2",
        }
    except Exception as exc:
        if not _hash_fallback_enabled(allow_hash_fallback):
            raise RuntimeError(
                f"Live dense embedder unavailable for {req_model!r} ({exc}). "
                f"Silent 256-d blake2b fallback is disabled in production mode; "
                f"set {HASH_FALLBACK_ENV}=1 only for offline CI unit tests."
            ) from exc

    # 3. Explicit CI-only deterministic hash fallback
    return [_deterministic_text_embedding(t, dim=256) for t in texts], {
        "embedding_model": "blake2b-ngram-hash-ci",
        "embedding_dim": 256,
        "embedding_mode": "hash_fallback_ci",
    }


def build_searchable_observation_document(obs: dict[str, Any]) -> str:
    """Compose rich hybrid BM25 + semantic search document for one `road_vehicle_observations` row."""
    anomalies = " ".join(json.loads(obs.get("lighting_anomalies_json") or "[]"))
    obfuscations = " ".join(json.loads(obs.get("obfuscation_types_json") or "[]"))
    parts = [
        f"plate:{obs.get('plate_text_normalized') or 'UNREADABLE'}",
        f"raw_plate:{obs.get('plate_text_raw') or ''}",
        f"format:{obs.get('plate_format') or ''}",
        f"force:{obs.get('target_police_force') or ''}",
        f"jurisdiction:{obs.get('jurisdiction_code') or ''}",
        f"locality:{obs.get('locality_hint') or ''}",
        f"lighting_phase:{obs.get('lighting_phase') or ''}",
        f"solar_deg:{obs.get('solar_elevation_deg')}",
        f"vehicle:{obs.get('colour_primary') or ''} {obs.get('vehicle_make') or ''} {obs.get('vehicle_model') or ''} {obs.get('vehicle_class') or ''}",
        f"orientation:{obs.get('orientation') or ''}",
        f"anomalies:{anomalies}",
        f"obfuscation:{obfuscations}",
    ]
    return " | ".join(p.strip() for p in parts if p.strip())


def materialize_road_observations_lance_index(
    observation_rows: list[dict[str, Any]],
    *,
    lance_dir: Path = DEFAULT_ROAD_LANCE_DIR,
    table_name: str = ROAD_OBSERVATIONS_TABLE,
    embedder: Any = None,
    allow_hash_fallback: bool | None = None,
) -> dict[str, Any]:
    """Upsert `observation_rows` into LanceDB (`cianchosaint_road_observations`) with FTS + vector support."""
    import lancedb
    import pyarrow as pa

    lance_dir.mkdir(parents=True, exist_ok=True)
    db = lancedb.connect(str(lance_dir))

    docs = [build_searchable_observation_document(obs) for obs in observation_rows]
    vectors, embed_meta = _resolve_dense_embeddings(
        docs,
        role="document",
        embedder=embedder,
        allow_hash_fallback=allow_hash_fallback,
    )
    vec_dim = int(embed_meta["embedding_dim"])

    records: list[dict[str, Any]] = []
    for obs, doc, vec in zip(observation_rows, docs, vectors, strict=True):
        records.append(
            {
                "observation_id": str(obs["observation_id"]),
                "media_id": str(obs["media_id"]),
                "burst_id": str(obs["burst_id"]),
                "primary_filename": str(obs["primary_filename"]),
                "primary_uri": str(obs["primary_uri"]),
                "capture_timestamp_utc": str(obs["capture_timestamp_utc"]),
                "target_police_force": str(obs["target_police_force"]),
                "jurisdiction_code": str(obs["jurisdiction_code"]),
                "locality_hint": str(obs["locality_hint"]),
                "lighting_phase": str(obs["lighting_phase"]),
                "plate_text_normalized": str(obs.get("plate_text_normalized") or ""),
                "plate_format": str(obs.get("plate_format") or "NONE_VISIBLE"),
                "statutory_contravention_suspected": bool(
                    obs.get("statutory_contravention_suspected")
                ),
                "lighting_anomalies_json": str(obs.get("lighting_anomalies_json") or "[]"),
                "search_text": doc,
                "vector": vec,
            }
        )

    schema = pa.schema(
        [
            pa.field("observation_id", pa.string()),
            pa.field("media_id", pa.string()),
            pa.field("burst_id", pa.string()),
            pa.field("primary_filename", pa.string()),
            pa.field("primary_uri", pa.string()),
            pa.field("capture_timestamp_utc", pa.string()),
            pa.field("target_police_force", pa.string()),
            pa.field("jurisdiction_code", pa.string()),
            pa.field("locality_hint", pa.string()),
            pa.field("lighting_phase", pa.string()),
            pa.field("plate_text_normalized", pa.string()),
            pa.field("plate_format", pa.string()),
            pa.field("statutory_contravention_suspected", pa.bool_()),
            pa.field("lighting_anomalies_json", pa.string()),
            pa.field("search_text", pa.string()),
            pa.field("vector", pa.list_(pa.float32(), vec_dim)),
        ]
    )

    arrow_tbl = pa.Table.from_pylist(records, schema=schema)
    tbl = db.create_table(table_name, data=arrow_tbl, mode="overwrite")
    fts_created = False
    if records:
        try:
            tbl.create_fts_index("search_text", replace=True)
            fts_created = True
        except Exception:
            fts_created = False

    return {
        "lance_uri": str(lance_dir),
        "table_name": table_name,
        "indexed_rows": len(records),
        "fts_index_ready": fts_created,
        **embed_meta,
    }


def search_road_observations_hybrid(
    query: str,
    *,
    lance_dir: Path = DEFAULT_ROAD_LANCE_DIR,
    table_name: str = ROAD_OBSERVATIONS_TABLE,
    police_force: str | None = None,
    limit: int = 10,
    embedder: Any = None,
    allow_hash_fallback: bool | None = None,
) -> list[dict[str, Any]]:
    """Hybrid vector + keyword/plate filter search across `cianchosaint_road_observations`."""
    import lancedb

    if not lance_dir.exists():
        return []
    db = lancedb.connect(str(lance_dir))
    existing = (
        list(db.list_tables().tables)
        if hasattr(db, "list_tables") and hasattr(db.list_tables(), "tables")
        else list(db.list_tables())
        if hasattr(db, "list_tables")
        else db.table_names()
    )
    if table_name not in existing:
        return []

    tbl = db.open_table(table_name)
    q_vecs, _ = _resolve_dense_embeddings(
        [query],
        role="query",
        embedder=embedder,
        allow_hash_fallback=allow_hash_fallback,
    )
    q_vec = q_vecs[0]
    search_op = tbl.search(q_vec)
    if police_force:
        safe_force = police_force.replace("'", "")
        search_op = search_op.where(f"target_police_force = '{safe_force}'")
    hits = search_op.limit(limit * 2).to_list()

    # Boost exact/substring registration plate matches to top (RRF-style lexical boost)
    q_compact = "".join(ch for ch in query.upper() if ch.isalnum())
    scored: list[tuple[float, dict[str, Any]]] = []
    for idx, row in enumerate(hits):
        score = 1.0 / (10.0 + idx)
        plate = str(row.get("plate_text_normalized") or "")
        if q_compact and len(q_compact) >= 3 and plate and q_compact in plate:
            score += 2.0
        if query.lower() in str(row.get("search_text") or "").lower():
            score += 0.5
        clean = {k: v for k, v in row.items() if k not in {"vector", "_distance"}}
        scored.append((score, clean))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


@dataclass(frozen=True)
class RoadSafetyCocoSpec:
    """Declarative metadata linking `road_safety_index` into CocoIndex v1 conformance checks."""

    app_name: str = "cianchosaint_road_safety_index"
    table_name: str = ROAD_OBSERVATIONS_TABLE
    lance_uri: str = str(DEFAULT_ROAD_LANCE_DIR)
    lifespan_module: str = "cocoindex_flows._shared._lifespan"
    embed_model: str = DEFAULT_EMBED_MODEL
    embed_dim: int = DEFAULT_EMBED_DIM


__all__ = [
    "DEFAULT_EMBED_DIM",
    "DEFAULT_EMBED_MODEL",
    "DEFAULT_ROAD_LANCE_DIR",
    "HASH_FALLBACK_ENV",
    "ROAD_OBSERVATIONS_TABLE",
    "RoadSafetyCocoSpec",
    "_resolve_dense_embeddings",
    "build_searchable_observation_document",
    "materialize_road_observations_lance_index",
    "search_road_observations_hybrid",
]
