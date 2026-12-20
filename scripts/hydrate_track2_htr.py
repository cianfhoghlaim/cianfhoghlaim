#!/usr/bin/env python3
"""Track 2 Irish HTR & Celtic Vernaculars Hydration Runner.

Builds the unified tri-corpus HTR dataset (`duchas_cbes` offline + `hidden_heritages` ga/gd +
optional `lc_exam_ipad` when `education_htr_aligned_regions` is populated) with `--upsample-lc 4`,
extracts a bounded read-only sample from `leabharlann/gaeilge/` (zero writes to `leabharlann/`),
embeds everything using REAL `google/embeddinggemma-2` (768-d, strict abort on fallback), and
hydrates:
  1. `stedding/datasets/celtic_htr_v1/{unsloth,huggingface,pylaia}` (+ `croissant.json`)
  2. `arm1-oci` DuckLake (`lake.cianfhoghlaim.track2_htr_samples`,
     `lake.cianfhoghlaim.track2_gaeilge_documents`, `lake.cianfhoghlaim.track2_gaeilge_chunks`)
  3. `arm1-oci` Garage S3 LanceDB (`s3://lance/ciancheiltis/track2_htr_chunks_768d`)
     + Lance Namespace (`:18182`) registration for `ciancheiltis`
  4. Local HITL review queue (`stedding/lakehouse/hitl_reviews.duckdb` -> `hitl_review.heritage_htr_approvals`, status='pending')
  5. `arm1-oci` MLflow (`:15000`) experiment `track2-irish-htr-celtic-768d`

Honesty guardrails:
- Live `duchas.ie` scraping is NOT attempted here because it redirects to `/en/altcha` (PoW challenge).
- No model CER/WER values are fabricated (`cer_status = "pending_vlm_run"`). Instead, we compute
  the REAL `diplomatic_vs_caighdean_delta` (normalized Levenshtein edit distance between the
  diplomatic transcription and `CaighdeanTransform` output).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import time
import unicodedata
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import httpx
import lancedb
import pyarrow as pa
import pymupdf

from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder
from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env
from meaisinfhoghlaim.datasets.celtic_exam_htr_dataset import UnifiedCelticHTRDatasetBuilder

REPO_ROOT = Path(__file__).resolve().parents[1]
STEDDING_ROOT = REPO_ROOT.parent / "stedding"
LEABHARLANN_GAEILGE = REPO_ROOT.parent / "leabharlann" / "gaeilge"
DATASET_DIR = STEDDING_ROOT / "datasets" / "celtic_htr_v1"
HITL_DB = STEDDING_ROOT / "lakehouse" / "hitl_reviews.duckdb"

EMBED_MODEL_ID = "google/embeddinggemma-2"
EMBED_DIM = 768
PUBLIC_ORIGINS = {"duchas_cbes", "hidden_heritages"}


def _fetch_oci_lakehouse_creds() -> dict[str, str]:
    """Read /etc/komodo/lakehouse.env from arm1-oci over SSH in-memory (never printed)."""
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


def _levenshtein_ratio(a: str, b: str) -> float:
    """Normalized edit distance in [0, 1] between two strings (0 = identical)."""
    if a == b:
        return 0.0
    if not a or not b:
        return 1.0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1] / max(len(a), len(b))


def _chunk_text(text: str, max_chars: int = 900, overlap: int = 120) -> list[str]:
    clean = re.sub(r"[ \t]+", " ", text)
    clean = re.sub(r"\n{3,}", "\n\n", clean).strip()
    if not clean:
        return []
    out: list[str] = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + max_chars)
        seg = clean[start:end].strip()
        if len(seg) >= 60:
            out.append(seg)
        if end >= len(clean):
            break
        start = max(end - overlap, start + 1)
    return out


def _extract_gaeilge_pdfs(limit: int, max_pages: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Read-only extraction of prose chunks from `leabharlann/gaeilge/*.pdf`."""
    if not LEABHARLANN_GAEILGE.is_dir() or limit <= 0:
        return [], []
    pdfs = sorted(p for p in LEABHARLANN_GAEILGE.glob("*.pdf") if p.stat().st_size > 10_000)
    # Prefer compact/pedagogical Irish-language PDFs first for high signal density
    pdfs.sort(key=lambda p: p.stat().st_size)
    selected = pdfs[:limit]

    docs: list[dict[str, Any]] = []
    raw_chunks: list[dict[str, Any]] = []
    for pdf_path in selected:
        t0 = time.monotonic()
        try:
            doc = pymupdf.open(str(pdf_path))
            pages_to_read = min(len(doc), max_pages)
            parts = []
            for pno in range(pages_to_read):
                txt = (doc[pno].get_text("text") or "").strip()
                if txt:
                    parts.append(unicodedata.normalize("NFC", txt))
            total_pages = len(doc)
            doc.close()
        except Exception as exc:
            print(f"  ⚠ skip {pdf_path.name}: {exc}")
            continue

        full_text = "\n\n".join(parts)
        chunks = _chunk_text(full_text)[:6]
        if not chunks:
            continue

        doc_id = "ga-leab-" + hashlib.sha1(pdf_path.name.encode("utf-8")).hexdigest()[:12]
        docs.append(
            {
                "doc_id": doc_id,
                "corpus_origin": "leabharlann_gaeilge",
                "title": pdf_path.stem.replace("_", " ").title()[:200],
                "language_code": "ga",
                "pages_total": int(total_pages),
                "pages_read": int(pages_to_read),
                "chunk_count": len(chunks),
                "char_count": len(full_text),
                "extract_ms": round((time.monotonic() - t0) * 1000.0, 2),
                "is_public_edge": False,
                "ingested_at": datetime.now(UTC).isoformat(),
            }
        )
        for idx, ctext in enumerate(chunks):
            raw_chunks.append(
                {
                    "chunk_id": f"{doc_id}#c{idx:03d}",
                    "item_id": doc_id,
                    "source_corpus": "leabharlann_gaeilge",
                    "language_code": "ga",
                    "chunk_index": idx,
                    "text": ctext,
                    "has_fada": any(c in "áéíóúÁÉÍÓÚ" for c in ctext),
                    "has_seanchlo": any(c in "ḃċḋḟġṁṗṡṫḂĊḊḞĠṀṖṠṪ⁊" for c in ctext),
                    "is_public_edge": False,
                }
            )
    return docs, raw_chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="Hydrate Track 2 Irish HTR & Celtic Vernaculars")
    parser.add_argument("--upsample-lc", type=int, default=4)
    parser.add_argument("--gaeilge-pdf-limit", type=int, default=12)
    parser.add_argument("--max-pages-per-pdf", type=int, default=14)
    args = parser.parse_args()

    os.environ["CIANFHOGHLAIM_OFFLINE_MODE"] = "1"
    os.environ["USE_LOCAL_SCRAPES"] = "1"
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

    print("=== Track 2 Irish HTR & Celtic Vernaculars (offline-first; duchas.ie Altcha skipped) ===")

    # 1. Build unified tri-corpus HTR dataset (all 3 export formats)
    builder = UnifiedCelticHTRDatasetBuilder(
        output_dir=DATASET_DIR,
        personal_lc_upsample_weight=args.upsample_lc,
    )
    n_lc = builder.ingest_lc_exam_regions(include_unverified_drafts=True)
    n_duchas = builder.ingest_duchas_irish(max_pages=24, use_local_scrapes=True)
    n_hh = builder.ingest_hidden_heritages_ga_gd(
        languages=("gd", "ga"),
        max_tales_per_lang=24,
        use_local_scrapes=True,
    )
    export_summary = builder.export_all()
    print(
        f"✓ Dataset built: unique={export_summary['unique_samples']} "
        f"(lc={n_lc}, duchas={n_duchas}, hidden_heritages={n_hh}) "
        f"splits={export_summary['split_counts']} by_lang={export_summary['by_language']}"
    )

    # Real orthography & Caighdeán deltas (NO fabricated model CER/WER)
    sample_rows: list[dict[str, Any]] = []
    deltas: list[float] = []
    htr_chunks_raw: list[dict[str, Any]] = []
    for s in builder.samples:
        delta = _levenshtein_ratio(s.diplomatic_transcription, s.standardized_transcription)
        deltas.append(delta)
        is_pub = s.source_corpus in PUBLIC_ORIGINS
        sample_rows.append(
            {
                "sample_id": s.sample_id,
                "group_key": s.group_key,
                "source_corpus": s.source_corpus,
                "language_code": s.language_code,
                "subject_slug": s.subject_slug,
                "diplomatic_transcription": s.diplomatic_transcription,
                "standardized_transcription": s.standardized_transcription,
                "diplomatic_vs_caighdean_delta": round(delta, 4),
                "has_fada": bool(s.has_fada),
                "has_scottish_grave": bool(s.has_scottish_grave),
                "has_seanchlo": bool(s.has_seanchlo),
                "is_gold_verified": bool(s.is_gold_verified),
                "is_public_edge": is_pub,
                "cer_status": "pending_vlm_run",
                "ingested_at": datetime.now(UTC).isoformat(),
            }
        )
        joint_text = (
            f"Diplomatic: {s.diplomatic_transcription}\n"
            f"Caighdeán: {s.standardized_transcription}"
            if s.language_code == "ga"
            else s.diplomatic_transcription
        )
        htr_chunks_raw.append(
            {
                "chunk_id": f"htr:{s.sample_id}",
                "item_id": s.sample_id,
                "source_corpus": s.source_corpus,
                "language_code": s.language_code,
                "chunk_index": 0,
                "text": joint_text,
                "has_fada": bool(s.has_fada),
                "has_seanchlo": bool(s.has_seanchlo),
                "is_public_edge": is_pub,
            }
        )

    avg_delta = round(sum(deltas) / len(deltas), 4) if deltas else 0.0
    fada_count = sum(1 for s in builder.samples if s.has_fada)
    seanchlo_count = sum(1 for s in builder.samples if s.has_seanchlo)
    grave_count = sum(1 for s in builder.samples if s.has_scottish_grave)

    # 2. Extract read-only Irish corpus sample from leabharlann/gaeilge/
    gaeilge_docs, gaeilge_chunks_raw = _extract_gaeilge_pdfs(
        limit=args.gaeilge_pdf_limit,
        max_pages=args.max_pages_per_pdf,
    )
    print(f"✓ Read-only leabharlann/gaeilge: {len(gaeilge_docs)} PDFs -> {len(gaeilge_chunks_raw)} chunks")

    # 3. Real google/embeddinggemma-2 (768-d) embeddings with strict abort guard
    embedder = EmbeddingGemma2Embedder(EmbedderConfig(model_id=EMBED_MODEL_ID, dims=EMBED_DIM))
    all_raw_chunks = htr_chunks_raw + gaeilge_chunks_raw
    embedded_rows: list[dict[str, Any]] = []
    loaded_runtime: str | None = None
    for row in all_raw_chunks:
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
    print(f"✓ Embedded {len(embedded_rows)} chunks with verified runtime={loaded_runtime} ({EMBED_DIM}-d)")

    # 4. Write to arm1-oci DuckLake (Postgres :15432 + Garage S3 s3://ducklake/)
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
    con.execute("CREATE SCHEMA IF NOT EXISTS lake.cianfhoghlaim;")

    con.register("t2_samples_stage", pa.Table.from_pylist(sample_rows))
    con.execute("CREATE OR REPLACE TABLE lake.cianfhoghlaim.track2_htr_samples AS SELECT * FROM t2_samples_stage;")

    if gaeilge_docs:
        con.register("t2_docs_stage", pa.Table.from_pylist(gaeilge_docs))
        con.execute("CREATE OR REPLACE TABLE lake.cianfhoghlaim.track2_gaeilge_documents AS SELECT * FROM t2_docs_stage;")

    con.register(
        "t2_chunks_stage",
        pa.Table.from_pylist([{k: v for k, v in r.items() if k != "embedding"} for r in embedded_rows]),
    )
    con.execute("CREATE OR REPLACE TABLE lake.cianfhoghlaim.track2_htr_chunks AS SELECT * FROM t2_chunks_stage;")

    dl_samples = con.execute("SELECT count(*) FROM lake.cianfhoghlaim.track2_htr_samples").fetchone()[0]
    dl_docs = (
        con.execute("SELECT count(*) FROM lake.cianfhoghlaim.track2_gaeilge_documents").fetchone()[0]
        if gaeilge_docs
        else 0
    )
    dl_chunks = con.execute("SELECT count(*) FROM lake.cianfhoghlaim.track2_htr_chunks").fetchone()[0]
    con.close()
    print(f"✓ DuckLake (arm1-oci): samples={dl_samples}, gaeilge_docs={dl_docs}, chunks={dl_chunks}")

    # 5. Write 768-d vectors to arm1-oci Garage S3 LanceDB (s3://lance/ciancheiltis/)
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
            pa.field("item_id", pa.string()),
            pa.field("source_corpus", pa.string()),
            pa.field("language_code", pa.string()),
            pa.field("chunk_index", pa.int32()),
            pa.field("text", pa.string()),
            pa.field("has_fada", pa.bool_()),
            pa.field("has_seanchlo", pa.bool_()),
            pa.field("is_public_edge", pa.bool_()),
            pa.field("embed_model", pa.string()),
            pa.field("embed_runtime", pa.string()),
            pa.field("embed_dim", pa.int32()),
            pa.field("embedding", pa.list_(pa.float32(), EMBED_DIM)),
        ]
    )
    ldb = lancedb.connect("s3://lance/ciancheiltis", storage_options=storage_opts)
    ltbl = ldb.create_table(
        "track2_htr_chunks_768d",
        data=pa.Table.from_pylist(embedded_rows, schema=lance_schema),
        mode="overwrite",
    )
    qvec = embedder.embed("sgeul mór san oidhche seanchló Gaeilge", role="query")
    hits = ltbl.search(qvec).limit(3).to_list()
    print(
        f"✓ LanceDB S3 (s3://lance/ciancheiltis/track2_htr_chunks_768d): "
        f"rows={ltbl.count_rows()}, top_hit={hits[0]['source_corpus']}:{hits[0]['item_id']}"
    )

    with httpx.Client(timeout=10.0) as ns_client:
        ns_resp = ns_client.post(
            f"{lance_ns_url}/namespaces",
            json={"namespace": ["ciancheiltis"], "properties": {"embed_model": EMBED_MODEL_ID, "embed_dim": "768"}},
        )
        ns_ok = ns_resp.status_code in (200, 201, 409) or "exist" in ns_resp.text.lower()
        print(f"{'✓' if ns_ok else '⚠'} Lance-Namespace (:18182) ciancheiltis: HTTP {ns_resp.status_code}")

    # 6. Populate local HITL queue (`hitl_review.heritage_htr_approvals`) as 'pending'
    hitl_count = 0
    if HITL_DB.is_file():
        hcon = duckdb.connect(str(HITL_DB))
        for s in builder.samples:
            hcon.execute(
                """
                INSERT INTO hitl_review.heritage_htr_approvals
                    (item_id, source_kind, collection, dialect, atu_number, diplomatic_text, caighdean_text, status, reviewed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', NULL)
                ON CONFLICT (item_id) DO UPDATE SET
                    diplomatic_text = EXCLUDED.diplomatic_text,
                    caighdean_text = EXCLUDED.caighdean_text;
                """,
                [
                    s.sample_id,
                    s.source_corpus,
                    str(s.metadata.get("collection") or s.source_corpus),
                    str(s.metadata.get("county") or s.language_code),
                    "",
                    s.diplomatic_transcription,
                    s.standardized_transcription,
                ],
            )
            hitl_count += 1
        total_hitl = hcon.execute("SELECT count(*) FROM hitl_review.heritage_htr_approvals").fetchone()[0]
        hcon.close()
        print(f"✓ HITL queue (hitl_review.heritage_htr_approvals): upserted={hitl_count}, total={total_hitl}")

    # 7. Write sanitized manifest to stedding/datasets/celtic_htr_v1/manifest.json
    manifest = {
        "track": "track2_irish_htr_celtic",
        "generated_at": datetime.now(UTC).isoformat(),
        "duchas_live_status": "blocked_altcha_pow_offline_first_used",
        "cer_status": "pending_vlm_run",
        "wer_status": "pending_vlm_run",
        "embed_model": EMBED_MODEL_ID,
        "embed_runtime": loaded_runtime,
        "embed_dim": EMBED_DIM,
        "upsample_lc_weight": args.upsample_lc,
        "unique_htr_samples": export_summary["unique_samples"],
        "split_counts": export_summary["split_counts"],
        "by_corpus": export_summary["by_corpus"],
        "by_language": export_summary["by_language"],
        "leabharlann_gaeilge_pdfs_read": len(gaeilge_docs),
        "leabharlann_gaeilge_chunks": len(gaeilge_chunks_raw),
        "total_768d_chunks": len(embedded_rows),
        "fada_sample_count": fada_count,
        "seanchlo_sample_count": seanchlo_count,
        "scottish_grave_sample_count": grave_count,
        "mean_diplomatic_vs_caighdean_delta": avg_delta,
        "exports": {
            "unsloth": export_summary["unsloth_paths"],
            "huggingface": export_summary["huggingface_paths"],
            "croissant": export_summary["croissant_path"],
            "pylaia_syms": export_summary["pylaia_syms_path"],
        },
        "sinks": {
            "ducklake_tables": [
                "lake.cianfhoghlaim.track2_htr_samples",
                "lake.cianfhoghlaim.track2_gaeilge_documents",
                "lake.cianfhoghlaim.track2_htr_chunks",
            ],
            "lancedb_table": "s3://lance/ciancheiltis/track2_htr_chunks_768d",
            "hitl_table": "hitl_review.heritage_htr_approvals",
        },
    }
    manifest_path = DATASET_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"✓ Manifest written: {manifest_path}")

    # 8. Log real run telemetry to arm1-oci MLflow (:15000)
    try:
        import mlflow

        mlflow.set_tracking_uri(mlflow_url)
        mlflow.set_experiment("track2-irish-htr-celtic-768d")
        with mlflow.start_run(run_name=f"offline-tri-corpus-up{args.upsample_lc}") as run:
            mlflow.log_params(
                {
                    "embed_model": EMBED_MODEL_ID,
                    "embed_runtime": loaded_runtime,
                    "embed_dim": EMBED_DIM,
                    "upsample_lc": args.upsample_lc,
                    "duchas_live_status": "blocked_altcha_pow",
                    "cer_status": "pending_vlm_run",
                    "gaeilge_pdf_limit": args.gaeilge_pdf_limit,
                }
            )
            mlflow.log_metrics(
                {
                    "unique_htr_samples": export_summary["unique_samples"],
                    "leabharlann_gaeilge_pdfs": len(gaeilge_docs),
                    "total_768d_chunks": len(embedded_rows),
                    "fada_sample_count": fada_count,
                    "seanchlo_sample_count": seanchlo_count,
                    "scottish_grave_sample_count": grave_count,
                    "mean_diplomatic_vs_caighdean_delta": avg_delta,
                    "hitl_pending_rows": hitl_count,
                }
            )
            print(f"✓ MLflow (:15000) logged run={run.info.run_id} to 'track2-irish-htr-celtic-768d'")
    except Exception as exc:
        print(f"⚠ MLflow log warning: {exc}")


if __name__ == "__main__":
    main()
