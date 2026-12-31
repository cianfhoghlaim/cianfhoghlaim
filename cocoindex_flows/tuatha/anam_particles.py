"""ANAM particle cross-source joiner — CocoIndex 1.4 App.

Reads rows from the 3 source tables (`hades.boons`, `comic.particles`, `gba.magic`)
via DuckDB `lance_scan()` or DuckLake fallback, runs Pydantic v2 `MapToAnamParticle`,
and writes description-only ANAM particle rows (`shippable=false`) to
`cianfhoghlaim.tuatha.anam_particles` with vector + FTS indices.
"""

from __future__ import annotations

import os

import json
from dataclasses import dataclass
from typing import Annotated, Any

import cocoindex as coco
from cocoindex.connectors import lancedb
from numpy.typing import NDArray

from .._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan
from .._shared.ducklake_source import read_ducklake_rows

TABLE_NAME = "cianfhoghlaim.tuatha.anam_particles"

SOURCE_TABLES = [
    "cianfhoghlaim.tuatha.hades.boons",
    "cianfhoghlaim.tuatha.comic.particles",
    "cianfhoghlaim.tuatha.gba.magic",
]


@dataclass
class AnamParticleRow:
    __coco_memo_type_id__ = "cianfhoghlaim.media.tuatha.AnamParticleRow/v1"

    anam_id: str
    source: str
    source_id: str
    celtic_deity: str
    anam_color_hex: str
    anam_motion: str
    description_en: str
    description_ga: str | None
    bias_mode: str
    run_id: str
    generated_at: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


async def _structured_map_to_anam(
    source: str,
    source_payload: dict[str, Any],
    bias_mode: str,
) -> dict[str, Any]:
    from schemas_src import extractors as b  # type: ignore[import-not-found]

    result = b.MapToAnamParticle(
        source=source,
        source_payload=json.dumps(source_payload, default=str),
        bias_mode=bias_mode,
    )
    desc_ga = result.description_ga if hasattr(result, "description_ga") else None
    return {
        "anam_id": result.anam_id,
        "source": (
            result.source.value if hasattr(result.source, "value") else str(result.source)
        ),
        "source_id": result.source_id,
        "celtic_deity": (
            result.celtic_deity.value
            if hasattr(result.celtic_deity, "value")
            else str(result.celtic_deity)
        ),
        "anam_color_hex": result.anam_color_hex,
        "anam_motion": result.anam_motion,
        "description_en": result.description_en,
        "description_ga": desc_ga,
        "bias_mode": bias_mode,
        "run_id": result.run_id,
        "generated_at": result.generated_at,
    }


async def _cross_linguistic_anam(anam_en: str, target_lang: str) -> str | None:
    from schemas_src import extractors as b  # type: ignore[import-not-found]

    if target_lang not in {"ga", "irish", "Gaeilge"}:
        return None
    return b.ExtractCrossLinguisticAnamDescription(
        anam_en=anam_en,
        target_lang="Gaeilge",
    )


@coco.fn(memo=True)
async def process_source_row(
    source: str,
    row: dict[str, Any],
    bias_mode: str,
    table: lancedb.TableTarget[AnamParticleRow],
) -> None:
    """Per source row: Pydantic v2 MapToAnamParticle -> bilingual ANAM row."""
    anam = await _structured_map_to_anam(source=source, source_payload=row, bias_mode=bias_mode)
    desc_ga = anam["description_ga"] or await _cross_linguistic_anam(anam["description_en"], "ga")
    combined = (
        f"{anam['celtic_deity']}: {anam['anam_motion']} | {anam['description_en']}"
        + (f" | {desc_ga}" if desc_ga else "")
    )
    vec = await coco.use_context(EMBEDDER).embed(combined, prompt_name="Document")
    table.declare_row(
        row=AnamParticleRow(
            anam_id=anam["anam_id"],
            source=anam["source"],
            source_id=anam["source_id"],
            celtic_deity=anam["celtic_deity"],
            anam_color_hex=anam["anam_color_hex"],
            anam_motion=anam["anam_motion"],
            description_en=anam["description_en"],
            description_ga=desc_ga,
            bias_mode=bias_mode,
            run_id=anam["run_id"],
            generated_at=anam["generated_at"],
            embedding=vec,
        )
    )


def _load_federated_sources() -> list[dict[str, Any]]:
    source_summaries: list[dict[str, Any]] = []
    try:
        import duckdb

        con = duckdb.connect()
        try:
            con.execute("INSTALL lance; LOAD lance;")
            for src in SOURCE_TABLES:
                short = ".".join(src.split(".")[-2:])
                view_name = f"src_{src.split('.')[-2]}_{src.split('.')[-1]}"
                lance_bucket = (os.getenv("GARAGE_LANCE_BUCKET") or "s3://garage/lance").rstrip("/")
                con.execute(
                    f"CREATE OR REPLACE VIEW {view_name} "
                    f"AS SELECT * FROM lance_scan('{lance_bucket}/{src}')"
                )
                rows = con.execute(f"SELECT * FROM {view_name} LIMIT 1000").fetchall()
                cols = [d[0] for d in (con.description or [])]
                for raw in rows:
                    item = dict(zip(cols, raw, strict=False))
                    item["__source_table"] = short
                    source_summaries.append(item)
        finally:
            con.close()
    except Exception:
        for src in SOURCE_TABLES:
            short = ".".join(src.split(".")[-2:])
            for item in read_ducklake_rows(src, limit=1000):
                item["__source_table"] = short
                source_summaries.append(item)
    return source_summaries


@coco.fn
async def app_main() -> None:
    table = await lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await lancedb.TableSchema.from_class(
            AnamParticleRow,
            primary_key=["anam_id"],
        ),
    )
    table.declare_vector_index(column="embedding")
    table.declare_fts_index(column="description_en", language="English", with_position=True)

    source_summaries = _load_federated_sources()
    bias_by_source = {
        "hades.boons": "balanced",
        "comic.particles": "description_heavy",
        "gba.magic": "color_heavy",
    }
    for src_short, bias in bias_by_source.items():
        matching = [
            s for s in source_summaries if str(s.get("__source_table", "")).endswith(src_short)
        ]
        for row in matching:
            await process_source_row(
                source=src_short.split(".")[0],
                row=row,
                bias_mode=bias,
                table=table,
            )


anam_particles_app = coco.App(
    coco.AppConfig(name="tuatha_anam_particles"),
    app_main,
)
app = anam_particles_app

__all__ = [
    "SOURCE_TABLES",
    "TABLE_NAME",
    "AnamParticleRow",
    "anam_particles_app",
    "app",
    "process_source_row",
    "shared_lifespan",
]


if __name__ == "__main__":
    import asyncio

    asyncio.run(anam_particles_app.update())
