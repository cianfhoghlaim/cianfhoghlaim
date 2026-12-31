"""ANAM particle cross-source joiner — CocoIndex v1 App.

Reads rows from the 3 source tables (hades_boons, comic_particles,
gba_magic) via DuckDB federation (per the lance_scan() pattern in the
lancedb skill), runs the Pydantic v2 MapToAnamParticle function on each, and
writes the canonical ANAM particle row to cianfhoghlaim.tuatha.anam_particles.

This is the dataset that feeds the 2D TanStack Start client + the Celtic
deity mapping in tuatha/subjects/character.py.

shippable=false invariant: description-only rows. ANAM color/motion
must be derivable from the description fields alone.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Annotated, Any

from cocoindex.connectors import lancedb
from numpy.typing import NDArray

import cocoindex as coco

from ._shared import EMBEDDER, LANCE_DB, shared_lifespan

TABLE_NAME = "cianfhoghlaim.tuatha.anam_particles"


def _lance_uri() -> str:
    """The Lance namespace root, from the environment.

    The lance_scan() calls below used to hardcode
    ``s3://garage/lance``, so the join ignored TUATHA_LANCE_URI and
    could not run against a local namespace.
    """
    return os.environ.get("TUATHA_LANCE_URI", "s3://lance")

# The 3 source tables to join from. Update on schema change.
SOURCE_TABLES = [
    "cianfhoghlaim.tuatha.hades.boons",
    "cianfhoghlaim.tuatha.comic.particles",
    "cianfhoghlaim.tuatha.gba.magic",
    "cianfhoghlaim.tuatha.xmen.scenes",
]


@dataclass
class AnamParticleRow:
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
    embedding: Annotated[NDArray, EMBEDDER]


async def _structured_map_to_anam(
    source: str, source_payload: dict[str, Any], bias_mode: str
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
        "source": result.source.value
        if hasattr(result.source, "value")
        else str(result.source),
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


async def _cross_linguistic_anam(
    anam_en: str, target_lang: str
) -> str | None:
    """Optional translation pass — currently only Irish is targeted."""
    from schemas_src import extractors as b  # type: ignore[import-not-found]

    if target_lang not in {"ga", "irish", "Gaeilge"}:
        return None
    return b.ExtractCrossLinguisticAnamDescription(
        anam_en=anam_en, target_lang="Gaeilge"
    )


async def _structured_translate_ga(anam_en: str) -> str | None:
    return await _cross_linguistic_anam(anam_en, "ga")


@coco.fn(memo=True)
async def process_source_row(
    source: str,
    row: dict[str, Any],
    bias_mode: str,
    table: lancedb.TableTarget,
) -> None:
    """Per source row: Pydantic v2 MapToAnamParticle → anam row.

    `source` is one of "hades" | "comic" | "gba" | "manual".
    """
    anam = await _structured_map_to_anam(source=source, source_payload=row, bias_mode=bias_mode)
    desc_ga = await _structured_translate_ga(anam["description_en"])
    combined = (
        f"{anam['celtic_deity']}: {anam['anam_motion']} | "
        f"{anam['description_en']}"
        + (f" | {desc_ga}" if desc_ga else "")
    )
    vec = await coco.use_context(EMBEDDER).embed(combined)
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


@coco.fn
async def app_main() -> None:
    table = await lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await lancedb.TableSchema.from_class(
            AnamParticleRow, primary_key=["anam_id"]
        ),
    )
    table.declare_vector_index(column="embedding")
    table.declare_fts_index(
        column="description_en", language="English", with_position=True
    )

    # Federate the 3 source tables via DuckDB + lance_scan() — see the
    # lancedb skill "Ibis + DuckDB lance_scan()" for the canonical pattern.
    import duckdb

    con = duckdb.connect()
    con.execute("INSTALL lance; LOAD lance;")
    source_summaries: list[dict[str, Any]] = []
    for src in SOURCE_TABLES:
        con.execute(
            f"CREATE OR REPLACE VIEW src_{src.split('.')[-2]}_{src.split('.')[-1]} "
            f"AS SELECT * FROM lance_scan('{_lance_uri()}/{src}')"
        )
        rows = con.execute(
            f"SELECT * FROM src_{src.split('.')[-2]}_{src.split('.')[-1]} "
            f"LIMIT 1000"
        ).fetchall()
        cols = [d[0] for d in con.description]
        for r in rows:
            row_dict = dict(zip(cols, r, strict=True))
            row_dict.setdefault("__source_table", src)
            source_summaries.append(row_dict)

    # Bias mode is per source — see comic/source.yaml for the legal_notes
    # bias that description_heavy is used for comics.
    # Per the 2026-08-27 change: xmen.scenes uses balanced (the
    # X-Men animation frames are similar density to Hades boons —
    # small character focus area + dense VFX + overlaid text).
    bias_by_source = {
        "hades.boons": "balanced",
        "comic.particles": "description_heavy",
        "gba.magic": "color_heavy",
        "xmen.scenes": "balanced",
    }

    for src_short, bias in bias_by_source.items():
        matching = [
            s for s in source_summaries if s.get("__source_table", "").endswith(src_short)
        ]
        for row in matching:
            row["__source_table"] = src_short
            await coco.use_context(EMBEDDER)  # warm the embedder
            await process_source_row(
                source=src_short.split(".")[0],
                row=row,
                bias_mode=bias,
                table=table,
            )


anam_particles_app = coco.App(
    coco.AppConfig(name="tuatha_anam_particles"),
    app_main,
    lifespan=shared_lifespan,
)


if __name__ == "__main__":
    import cocoindex as _ci

    _ci.init()
    anam_particles_app.update()
