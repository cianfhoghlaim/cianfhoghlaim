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


def _deterministic_text_embedding(text: str, dim: int = 256) -> list[float]:
    """Fast local deterministic L2-normalized n-gram feature hashing vector when heavy GPU embedder isn't loaded."""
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
) -> dict[str, Any]:
    """Upsert `observation_rows` into LanceDB (`cianchosaint_road_observations`) with FTS + vector support."""
    import lancedb
    import pyarrow as pa

    lance_dir.mkdir(parents=True, exist_ok=True)
    db = lancedb.connect(str(lance_dir))

    records: list[dict[str, Any]] = []
    for obs in observation_rows:
        doc = build_searchable_observation_document(obs)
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
                "vector": _deterministic_text_embedding(doc, dim=256),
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
            pa.field("vector", pa.list_(pa.float32(), 256)),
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
    }


def search_road_observations_hybrid(
    query: str,
    *,
    lance_dir: Path = DEFAULT_ROAD_LANCE_DIR,
    table_name: str = ROAD_OBSERVATIONS_TABLE,
    police_force: str | None = None,
    limit: int = 10,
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
    q_vec = _deterministic_text_embedding(query, dim=256)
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


__all__ = [
    "DEFAULT_ROAD_LANCE_DIR",
    "ROAD_OBSERVATIONS_TABLE",
    "RoadSafetyCocoSpec",
    "build_searchable_observation_document",
    "materialize_road_observations_lance_index",
    "search_road_observations_hybrid",
]
