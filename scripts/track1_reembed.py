#!/usr/bin/env python3
"""Re-embed Track 1 chunks with the REAL google/embeddinggemma-2 (768-d) and rewrite sinks.

Reads existing chunk text + metadata from the arm1-oci LanceDB table, re-embeds with a
STRICT embedder (aborts if the SentenceTransformer model did not actually load -- never
falls back to the deterministic hash), then rewrites:
  - s3://lance/cianfhoghlaim/track1_education_chunks_768d   (vectors + embed_runtime)
  - lake.cianfhoghlaim.track1_education_chunks              (+ is_public_edge / is_fixture)
  - lake.cianfhoghlaim.track1_education_documents           (+ is_public_edge / is_fixture)
Then runs a retrieval sanity check.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
os.environ["CIANFHOGHLAIM_STRICT_EMBEDDER"] = "1"

import duckdb  # noqa: E402
import lancedb  # noqa: E402
import pyarrow as pa  # noqa: E402

from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder  # noqa: E402
from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env  # noqa: E402

MODEL = "google/embeddinggemma-2"
DIM = 768
PUBLIC_ORIGINS = {"stedding_downloads_bi", "dlt_local_fixture"}


def main() -> None:
    ports = load_lakehouse_tunnel_env()
    if not ports:
        raise SystemExit("Tunnel inactive: run `mise run data:lakehouse:connect start`")
    raw = subprocess.check_output(["ssh", "-o", "ConnectTimeout=8", "arm1-oci", "cat /etc/komodo/lakehouse.env"], text=True)
    c = dict(line.split("=", 1) for line in raw.splitlines() if "=" in line and not line.startswith("#"))
    s3 = f"http://127.0.0.1:{ports['LAKEHOUSE_GARAGE_S3_PORT']}"
    opts = {
        "aws_access_key_id": c["AWS_ACCESS_KEY_ID"],
        "aws_secret_access_key": c["AWS_SECRET_ACCESS_KEY"],
        "aws_endpoint": s3,
        "aws_region": "garage",
        "allow_http": "true",
    }

    emb = EmbeddingGemma2Embedder(EmbedderConfig(model_id=MODEL, dims=DIM))
    if not emb._ensure_loaded():
        raise SystemExit("ABORT: google/embeddinggemma-2 failed to load (would fall back to hash).")
    loaded = getattr(emb, "_loaded_model_id", None)
    if loaded != MODEL:
        raise SystemExit(f"ABORT: loaded {loaded!r} instead of {MODEL!r}")
    print(f"✓ Real embedder loaded: {loaded}")

    db = lancedb.connect("s3://lance/cianfhoghlaim", storage_options=opts)
    df = db.open_table("track1_education_chunks_768d").to_pandas()
    texts = df["text"].tolist()
    vecs: list[list[float]] = []
    for i in range(0, len(texts), 32):
        vecs.extend(emb.embed_batch(texts[i : i + 32], role="document"))
        print(f"  embedded {min(i + 32, len(texts))}/{len(texts)}", flush=True)
    assert all(len(v) == DIM for v in vecs)

    df["embedding"] = [[float(x) for x in v] for v in vecs]
    df["embed_runtime"] = loaded
    df["is_public_edge"] = df["corpus_origin"].isin(PUBLIC_ORIGINS)
    df["is_fixture"] = df["corpus_origin"].eq("dlt_local_fixture")

    schema = pa.schema(
        [
            pa.field("chunk_id", pa.string()), pa.field("doc_id", pa.string()),
            pa.field("group_key", pa.string()), pa.field("subnation", pa.string()),
            pa.field("corpus_origin", pa.string()), pa.field("subject_slug", pa.string()),
            pa.field("doc_kind", pa.string()), pa.field("language", pa.string()),
            pa.field("chunk_index", pa.int32()), pa.field("text", pa.string()),
            pa.field("embed_model", pa.string()), pa.field("embed_runtime", pa.string()),
            pa.field("embed_dim", pa.int32()),
            pa.field("embedding", pa.list_(pa.float32(), DIM)),
            pa.field("is_public_edge", pa.bool_()), pa.field("is_fixture", pa.bool_()),
        ]
    )
    tbl = pa.Table.from_pandas(df[[f.name for f in schema]], schema=schema, preserve_index=False)
    lt = db.create_table("track1_education_chunks_768d", data=tbl, mode="overwrite")
    print(f"✓ LanceDB rewritten: rows={lt.count_rows()}")

    # Sanity retrieval: must surface mathematics for a maths query
    q = emb.embed("Leaving Certificate Mathematics marking scheme", role="query")
    hits = lt.search(q).limit(5).to_list()
    if not any("math" in h["text"].lower() for h in hits):
        raise SystemExit("SANITY FAIL: no mathematics text in top-5 for a maths query")

    # DuckLake: rewrite chunk/doc tables with provenance flags
    pg_port = ports["LAKEHOUSE_POSTGRES_PORT"]
    con = duckdb.connect()
    con.execute("INSTALL ducklake; LOAD ducklake; INSTALL httpfs; LOAD httpfs; INSTALL postgres; LOAD postgres;")
    con.execute(
        f"CREATE SECRET g (TYPE S3, KEY_ID '{c['AWS_ACCESS_KEY_ID']}', SECRET '{c['AWS_SECRET_ACCESS_KEY']}', "
        f"REGION 'garage', ENDPOINT '127.0.0.1:{ports['LAKEHOUSE_GARAGE_S3_PORT']}', URL_STYLE 'path', USE_SSL false);"
    )
    con.execute(
        f"ATTACH 'ducklake:postgres:dbname=ducklake_cianfhoghlaim host=127.0.0.1 port={pg_port} "
        f"user={c.get('POSTGRES_USER', 'lakekeeper')} password={c['POSTGRES_PASSWORD']}' AS lake "
        f"(DATA_PATH 's3://ducklake/', OVERRIDE_DATA_PATH true);"
    )
    meta = df.drop(columns=["embedding"])
    con.register("chunks_stage", pa.Table.from_pandas(meta, preserve_index=False))
    con.execute("CREATE OR REPLACE TABLE lake.cianfhoghlaim.track1_education_chunks AS SELECT * FROM chunks_stage;")
    con.execute(
        """
        CREATE OR REPLACE TABLE lake.cianfhoghlaim.track1_education_documents AS
        SELECT d.*,
               (d.corpus_origin IN ('stedding_downloads_bi','dlt_local_fixture')) AS is_public_edge,
               (d.corpus_origin = 'dlt_local_fixture') AS is_fixture
        FROM lake.cianfhoghlaim.track1_education_documents d;
        """
    )
    n = con.execute("SELECT embed_runtime, count(*) FROM lake.cianfhoghlaim.track1_education_chunks GROUP BY 1").fetchall()
    print("✓ DuckLake embed_runtime tally:", n)


if __name__ == "__main__":
    main()
