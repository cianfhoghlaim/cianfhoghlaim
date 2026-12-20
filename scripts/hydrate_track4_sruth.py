#!/usr/bin/env python3
"""Track 4 Multi-Sruth Hydration Runner (`cianchosaint`, `tuatha`, `deep_research`).

Hydrates structured tables + real `google/embeddinggemma-2` (768-d) semantic chunks from:
  - `stedding/lakehouse/british_isles_politics.duckdb` (`cianchosaint_politics`)
  - `stedding/lakehouse/tuatha_historical_atlas.duckdb` (`tuatha_atlas`)
  - `stedding/lakehouse/cianfhoghlaim_research.duckdb` (`deep_research`, `google_ai_docs`)

Strict boundaries:
  - Never touches `stedding/dlithe_vault/` or `stedding/chosaint_vault/`.
  - Strictly excludes `*_staging` and `_dlt_*` tables.
  - Only embeds non-private metadata / public-research text (`embed_runtime == "google/embeddinggemma-2"` guard).
  - Writes to `arm1-oci` DuckLake (`ducklake_cianfhoghlaim` + `s3://ducklake/`),
    Garage S3 LanceDB (`s3://lance/cianfhoghlaim/track4_sruth_chunks_768d`),
    Lance-Namespace (`:18182`), and MLflow (`:15000`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import httpx
import lancedb
import pyarrow as pa

from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder
from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

REPO_ROOT = Path(__file__).resolve().parents[1]
STEDDING_ROOT = REPO_ROOT.parent / "stedding"
LAKEHOUSE_DIR = STEDDING_ROOT / "lakehouse"

EMBED_MODEL_ID = "google/embeddinggemma-2"
EMBED_DIM = 768

SYNC_PLAN: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "british_isles_politics.duckdb",
        "cianchosaint_politics",
        (
            "electoral_atlas_units",
            "official_jurisdiction_portals",
            "political_parties_master",
            "political_people_roles",
            "statistical_unit_crosswalk",
        ),
    ),
    (
        "tuatha_historical_atlas.duckdb",
        "tuatha_atlas",
        (
            "historical_polities",
            "historical_polity_sources",
            "modern_syllabus_realms",
        ),
    ),
    (
        "cianfhoghlaim_research.duckdb",
        "deep_research",
        (
            "deep_research_documents",
            "deep_research_sections",
            "deep_research_citations",
            "deep_research_work_items",
            "deep_research_graph_edges",
        ),
    ),
    (
        "cianfhoghlaim_research.duckdb",
        "google_ai_docs",
        (
            "google_ai_ecosystem_docs",
        ),
    ),
)


def _fetch_oci_lakehouse_creds() -> dict[str, str]:
    raw = subprocess.check_output(
        ["ssh", "-o", "ConnectTimeout=8", "arm1-oci", "cat /etc/komodo/lakehouse.env"],
        text=True,
    )
    creds: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            creds[k.strip()] = v.strip()
    return creds


def _build_chunks_from_local(max_sections: int) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []

    # 1. cianchosaint_politics
    pol_db = LAKEHOUSE_DIR / "british_isles_politics.duckdb"
    if pol_db.is_file():
        con = duckdb.connect(str(pol_db), read_only=True)
        for pid, pname, sub, jur, web in con.execute(
            "SELECT party_id, party_name, subnation, jurisdiction, official_website FROM cianchosaint_politics.political_parties_master"
        ).fetchall():
            txt = f"Political Party ({sub}/{jur}): {pname}. Website: {web or 'n/a'}."
            chunks.append(
                {
                    "chunk_id": f"pol:party:{pid}",
                    "sruth": "cianchosaint",
                    "source_table": "cianchosaint_politics.political_parties_master",
                    "subnation": str(sub or ""),
                    "text": txt,
                }
            )
        for pid, sub, jur, kind, name, url in con.execute(
            "SELECT portal_id, subnation, jurisdiction, portal_kind, name, official_url FROM cianchosaint_politics.official_jurisdiction_portals"
        ).fetchall():
            txt = f"Official Portal ({sub}/{jur}, {kind}): {name}. URL: {url or 'n/a'}."
            chunks.append(
                {
                    "chunk_id": f"pol:portal:{pid}",
                    "sruth": "cianchosaint",
                    "source_table": "cianchosaint_politics.official_jurisdiction_portals",
                    "subnation": str(sub or ""),
                    "text": txt,
                }
            )
        con.close()

    # 2. tuatha_atlas
    tu_db = LAKEHOUSE_DIR / "tuatha_historical_atlas.duckdb"
    if tu_db.is_file():
        con = duckdb.connect(str(tu_db), read_only=True)
        for pid, era, name, ga_name, kindred, seat in con.execute(
            "SELECT polity_id, era_id, name, irish_name, ruling_kindred, capital_seat FROM tuatha_atlas.historical_polities"
        ).fetchall():
            txt = f"Historical Polity ({era}): {name} / {ga_name or ''}. Kindred: {kindred or ''}. Seat: {seat or ''}."
            chunks.append(
                {
                    "chunk_id": f"tuatha:polity:{pid}",
                    "sruth": "tuatha",
                    "source_table": "tuatha_atlas.historical_polities",
                    "subnation": "ie",
                    "text": txt,
                }
            )
        for cid, title, summary in con.execute(
            "SELECT codeolas_id, wikipedia_title, summary_text FROM tuatha_atlas.historical_polity_sources"
        ).fetchall():
            txt = f"Historical Source: {title}. {str(summary or '')[:550]}".strip()
            chunks.append(
                {
                    "chunk_id": f"tuatha:src:{cid}",
                    "sruth": "tuatha",
                    "source_table": "tuatha_atlas.historical_polity_sources",
                    "subnation": "ie",
                    "text": txt,
                }
            )
        for rid, sub, name, board, lang in con.execute(
            "SELECT realm_id, subnation, name, exam_board, vernacular_lang FROM tuatha_atlas.modern_syllabus_realms"
        ).fetchall():
            txt = f"Tuatha Syllabus Realm ({sub}): {name}. Exam Board: {board}. Vernacular: {lang}."
            chunks.append(
                {
                    "chunk_id": f"tuatha:realm:{rid}",
                    "sruth": "tuatha",
                    "source_table": "tuatha_atlas.modern_syllabus_realms",
                    "subnation": str(sub or ""),
                    "text": txt,
                }
            )
        con.close()

    # 3. deep_research + google_ai_docs
    res_db = LAKEHOUSE_DIR / "cianfhoghlaim_research.duckdb"
    if res_db.is_file():
        con = duckdb.connect(str(res_db), read_only=True)
        for sid, doc_id, title, body in con.execute(
            f"SELECT section_id, document_id, section_title, markdown_body FROM deep_research.deep_research_sections LIMIT {int(max_sections)}"
        ).fetchall():
            txt = f"Research Section ({title}): {str(body or '')[:600]}".strip()
            if len(txt) < 40:
                continue
            chunks.append(
                {
                    "chunk_id": f"res:sec:{sid}",
                    "sruth": "cianfhoghlaim_research",
                    "source_table": "deep_research.deep_research_sections",
                    "subnation": "ie",
                    "text": txt,
                }
            )
        for did, surf, title, url in con.execute(
            "SELECT doc_id, surface, title, url FROM google_ai_docs.google_ai_ecosystem_docs"
        ).fetchall():
            txt = f"Google AI Doc ({surf}): {title}. URL: {url or 'n/a'}."
            chunks.append(
                {
                    "chunk_id": f"gai:doc:{did}",
                    "sruth": "cianfhoghlaim_research",
                    "source_table": "google_ai_docs.google_ai_ecosystem_docs",
                    "subnation": "global",
                    "text": txt,
                }
            )
        con.close()

    return chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="Hydrate Track 4 multi-sruth DuckLake + 768-d LanceDB")
    parser.add_argument("--max-research-sections", type=int, default=40)
    args = parser.parse_args()

    os.environ["CIANFHOGHLAIM_OFFLINE_MODE"] = "1"
    os.environ["CIANFHOGHLAIM_STRICT_EMBEDDER"] = "1"
    os.environ["CIANFHOGHLAIM_EMBED_MODEL"] = EMBED_MODEL_ID
    os.environ["CIANFHOGHLAIM_EMBED_DIM"] = str(EMBED_DIM)

    tunnel_ports = load_lakehouse_tunnel_env()
    if not tunnel_ports:
        raise RuntimeError("arm1-oci Lakehouse SSH tunnel inactive. Run `mise run data:lakehouse:connect start`.")

    creds = _fetch_oci_lakehouse_creds()
    pg_host = "127.0.0.1"
    pg_port = int(tunnel_ports["LAKEHOUSE_POSTGRES_PORT"])
    s3_endpoint = f"http://127.0.0.1:{tunnel_ports['LAKEHOUSE_GARAGE_S3_PORT']}"
    lance_ns_url = f"http://127.0.0.1:{tunnel_ports['LAKEHOUSE_LANCE_NAMESPACE_PORT']}"
    mlflow_url = f"http://127.0.0.1:{tunnel_ports['LAKEHOUSE_MLFLOW_PORT']}"

    pg_user = creds.get("POSTGRES_USER", "lakekeeper")
    pg_pass = creds["POSTGRES_PASSWORD"]
    s3_key = creds["AWS_ACCESS_KEY_ID"]
    s3_sec = creds["AWS_SECRET_ACCESS_KEY"]

    print("=== Track 4 Multi-Sruth Hydration (cianchosaint + tuatha + research) ===")

    # 1. Sync structured tables into arm1-oci DuckLake
    con = duckdb.connect()
    con.execute("INSTALL ducklake; LOAD ducklake; INSTALL httpfs; LOAD httpfs; INSTALL postgres; LOAD postgres;")
    con.execute(
        f"""
        CREATE SECRET garage_s3 (
            TYPE S3,
            KEY_ID '{s3_key}',
            SECRET '{s3_sec}',
            REGION 'garage',
            ENDPOINT '127.0.0.1:{tunnel_ports["LAKEHOUSE_GARAGE_S3_PORT"]}',
            URL_STYLE 'path',
            USE_SSL false
        );
        """
    )
    pg_conn_str = f"dbname=ducklake_cianfhoghlaim host={pg_host} port={pg_port} user={pg_user} password={pg_pass}"
    con.execute(
        f"ATTACH 'ducklake:postgres:{pg_conn_str}' AS lake (DATA_PATH 's3://ducklake/', OVERRIDE_DATA_PATH true);"
    )

    synced_counts: dict[str, int] = {}
    for db_name, schema_name, tables in SYNC_PLAN:
        db_path = LAKEHOUSE_DIR / db_name
        if not db_path.is_file():
            print(f"  ⚠ skip missing DB: {db_name}")
            continue
        con.execute(f"CREATE SCHEMA IF NOT EXISTS lake.{schema_name};")
        src_con = duckdb.connect(str(db_path), read_only=True)
        for tbl in tables:
            arrow_tbl = src_con.execute(f'SELECT * FROM "{schema_name}"."{tbl}"').arrow().read_all()
            stage_name = f"stage_{hashlib.sha1(f'{schema_name}.{tbl}'.encode()).hexdigest()[:10]}"
            con.register(stage_name, arrow_tbl)
            con.execute(f"CREATE OR REPLACE TABLE lake.{schema_name}.{tbl} AS SELECT * FROM {stage_name};")
            cnt = con.execute(f"SELECT count(*) FROM lake.{schema_name}.{tbl}").fetchone()[0]
            synced_counts[f"{schema_name}.{tbl}"] = int(cnt)
        src_con.close()
    con.close()
    print(f"✓ DuckLake (arm1-oci): synced {len(synced_counts)} tables, {sum(synced_counts.values())} total rows")

    # 2. Build & embed semantic chunks with REAL google/embeddinggemma-2 (768-d)
    raw_chunks = _build_chunks_from_local(args.max_research_sections)
    embedder = EmbeddingGemma2Embedder(EmbedderConfig(model_id=EMBED_MODEL_ID, dims=EMBED_DIM))
    embedded_rows: list[dict[str, Any]] = []
    loaded_runtime: str | None = None
    for row in raw_chunks:
        vec = embedder.embed(row["text"], role="document")
        rt = getattr(embedder, "_loaded_model_id", "") or ""
        if loaded_runtime is None:
            loaded_runtime = rt
            if loaded_runtime != EMBED_MODEL_ID:
                raise RuntimeError(
                    f"Strict embedder guard triggered: expected {EMBED_MODEL_ID}, got {loaded_runtime!r}"
                )
        if len(vec) != EMBED_DIM:
            raise RuntimeError(f"Expected {EMBED_DIM}-d vector, got {len(vec)}")
        embedded_rows.append(
            {
                **row,
                "embed_model": EMBED_MODEL_ID,
                "embed_runtime": loaded_runtime,
                "embed_dim": EMBED_DIM,
                "embedding": [float(x) for x in vec],
            }
        )
    by_sruth = Counter(r["sruth"] for r in embedded_rows)
    print(f"✓ Embedded {len(embedded_rows)} chunks ({dict(by_sruth)}) with verified runtime={loaded_runtime}")

    # 3. Write 768-d vectors to Garage S3 LanceDB + register namespaces
    storage_opts = {
        "aws_access_key_id": s3_key,
        "aws_secret_access_key": s3_sec,
        "aws_endpoint": s3_endpoint,
        "aws_region": "garage",
        "allow_http": "true",
    }
    lance_schema = pa.schema(
        [
            pa.field("chunk_id", pa.string()),
            pa.field("sruth", pa.string()),
            pa.field("source_table", pa.string()),
            pa.field("subnation", pa.string()),
            pa.field("text", pa.string()),
            pa.field("embed_model", pa.string()),
            pa.field("embed_runtime", pa.string()),
            pa.field("embed_dim", pa.int32()),
            pa.field("embedding", pa.list_(pa.float32(), EMBED_DIM)),
        ]
    )
    ldb = lancedb.connect("s3://lance/cianfhoghlaim", storage_options=storage_opts)
    ltbl = ldb.create_table(
        "track4_sruth_chunks_768d",
        data=pa.Table.from_pylist(embedded_rows, schema=lance_schema),
        mode="overwrite",
    )
    qvec = embedder.embed("historical Irish polity kindred Munster", role="query")
    hits = ltbl.search(qvec).limit(3).to_list()
    print(
        f"✓ LanceDB S3 (s3://lance/cianfhoghlaim/track4_sruth_chunks_768d): "
        f"rows={ltbl.count_rows()}, top_hit={hits[0]['sruth']}:{hits[0]['chunk_id']}"
    )

    with httpx.Client(timeout=10.0) as ns_client:
        for ns in ("cianchosaint", "tuatha"):
            resp = ns_client.post(
                f"{lance_ns_url}/namespaces",
                json={"namespace": [ns], "properties": {"embed_model": EMBED_MODEL_ID, "embed_dim": "768"}},
            )
            print(f"  Lance-Namespace (:18182) {ns}: HTTP {resp.status_code}")

    # 4. Log real run telemetry to arm1-oci MLflow (:15000)
    try:
        import mlflow

        mlflow.set_tracking_uri(mlflow_url)
        mlflow.set_experiment("track4-multi-sruth-768d")
        with mlflow.start_run(run_name="multi-sruth-sync") as run:
            mlflow.log_params(
                {
                    "embed_model": EMBED_MODEL_ID,
                    "embed_runtime": loaded_runtime,
                    "embed_dim": EMBED_DIM,
                    "max_research_sections": args.max_research_sections,
                }
            )
            mlflow.log_metrics(
                {
                    "ducklake_tables_synced": len(synced_counts),
                    "ducklake_rows_synced": sum(synced_counts.values()),
                    "chunks_768d": len(embedded_rows),
                    "chunks_cianchosaint": by_sruth.get("cianchosaint", 0),
                    "chunks_tuatha": by_sruth.get("tuatha", 0),
                    "chunks_research": by_sruth.get("cianfhoghlaim_research", 0),
                }
            )
            print(f"✓ MLflow (:15000) logged run={run.info.run_id} to 'track4-multi-sruth-768d'")
    except Exception as exc:
        print(f"⚠ MLflow log warning: {exc}")

    # 5. Write sanitized manifest under stedding/lakehouse/
    manifest = {
        "track": "track4_multi_sruth_hydration",
        "generated_at": datetime.now(UTC).isoformat(),
        "embed_model": EMBED_MODEL_ID,
        "embed_runtime": loaded_runtime,
        "embed_dim": EMBED_DIM,
        "ducklake_tables_synced": synced_counts,
        "ducklake_total_rows": sum(synced_counts.values()),
        "lancedb_table": "s3://lance/cianfhoghlaim/track4_sruth_chunks_768d",
        "chunks_by_sruth": dict(by_sruth),
        "vaults_untouched": ["dlithe_vault", "chosaint_vault"],
    }
    out = STEDDING_ROOT / "lakehouse" / "track4_manifest.json"
    out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"✓ Manifest written: {out}")


if __name__ == "__main__":
    main()
