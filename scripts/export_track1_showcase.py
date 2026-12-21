#!/usr/bin/env python3
"""Export a SANITIZED Track 1 showcase bundle for the public edge demo.

Public-edge rule (plan-approved): text excerpts only from official public documents
(`is_public_edge` rows: stedding_downloads_bi + labelled fixtures). Private academic
corpora (leabharlann/*) contribute aggregate counts only -- no titles, filenames, excerpts.

Output: stedding/public_oci_export/track1_showcase.json
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
os.environ["CIANFHOGHLAIM_STRICT_EMBEDDER"] = "1"

import duckdb  # noqa: E402
import lancedb  # noqa: E402
import numpy as np  # noqa: E402
import psycopg2  # noqa: E402

from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder  # noqa: E402
from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env  # noqa: E402

MODEL = "google/embeddinggemma-2"
OUT = REPO_ROOT.parent / "stedding" / "public_oci_export" / "track1_showcase.json"
BI_DOWNLOADS = REPO_ROOT.parent / "stedding" / "downloads" / "british_isles"
SUBNATION_DIRS = {
    "ie": "republic_of_ireland", "eng": "england", "ni": "northern_ireland", "sct": "scotland",
    "wls": "wales", "im": "isle_of_man", "je": "jersey", "gg": "guernsey",
}
CANNED_QUERIES = [
    ("marking-scheme", "How are marks allocated in a marking scheme?"),
    ("maths-lc", "Leaving Certificate Mathematics assessment"),
    ("gaeilge-oral", "Irish language oral assessment"),
    ("early-years", "Early childhood learning framework"),
    ("computing-ks3", "Computing and programming at key stage 3"),
    ("welsh-medium", "Welsh-medium curriculum and assessment"),
    ("chemistry", "Chemistry practical and syllabus content"),
    ("vernacular", "Manx, Jèrriais or Guernésiais heritage language"),
]


_SUBJECT_RULES = (
    ("history", ("history",)),
    ("biology", ("biology", "bitheolaíocht")),
    ("chemistry", ("chemistry", "ceimic")),
    ("physics", ("physics", "fisic")),
    ("science", ("science",)),
    ("geography", ("geography", "tíreolaíocht")),
    ("mathematics", ("mathematic", "numeration", "algebra", "geometry")),
    ("computing", ("python", "computing", "programming", "computer science")),
    ("early_years", ("aistear", "early childhood", "early years")),
    ("english", ("english literature", "english language")),
    ("irish", ("gaeilge", "irish language", "gaelic", "gaelg", "jèrriais", "guernésiais", "welsh", "cymraeg")),
)


def display_subject(title: str, text: str, fallback: str) -> str:
    """Content-based subject label (the pipeline's filename heuristic is unreliable)."""
    head = f"{title} {text[:500]}".lower()
    for slug, keys in _SUBJECT_RULES:
        if any(k in head for k in keys):
            return slug
    return "general" if fallback in {"", "general"} else fallback


def clean_title(raw: str) -> str:
    t = re.sub(r"%[0-9A-Fa-f]{2}", " ", raw)
    t = re.sub(r"\b(20|28|29|2C)\b", " ", t)
    t = re.sub(r"\s+\d\s*$", "", t)
    t = re.sub(r"\b[0-9a-f]{8}\b", "", t)
    t = re.sub(r"\s+", " ", t).strip(" _-")
    toks = t.split()
    unreadable = (not toks) or max(len(x) for x in toks) > 24 or (toks[0].islower() and len(toks[0]) <= 4)
    return "Official curriculum document" if unreadable else t[:120]


def excerpt(text: str, n: int = 240) -> str:
    t = re.sub(r"[#*_`>|]+", " ", text)
    t = re.sub(r"\s+", " ", t).strip()
    return (t[:n].rsplit(" ", 1)[0] + "…") if len(t) > n else t


def main() -> None:
    ports = load_lakehouse_tunnel_env()
    if not ports:
        raise SystemExit("Tunnel inactive: run `mise run data:lakehouse:connect start`")
    raw = subprocess.check_output(["ssh", "-o", "ConnectTimeout=8", "arm1-oci", "cat /etc/komodo/lakehouse.env"], text=True)
    c = dict(line.split("=", 1) for line in raw.splitlines() if "=" in line and not line.startswith("#"))
    opts = {
        "aws_access_key_id": c["AWS_ACCESS_KEY_ID"], "aws_secret_access_key": c["AWS_SECRET_ACCESS_KEY"],
        "aws_endpoint": f"http://127.0.0.1:{ports['LAKEHOUSE_GARAGE_S3_PORT']}", "aws_region": "garage", "allow_http": "true",
    }
    db = lancedb.connect("s3://lance/cianfhoghlaim", storage_options=opts)
    tbl = db.open_table("track1_education_chunks_768d")
    df = tbl.to_pandas()

    runtimes = df["embed_runtime"].value_counts().to_dict()
    if set(runtimes) != {MODEL}:
        raise SystemExit(f"ABORT: vectors are not all {MODEL}: {runtimes}. Run scripts/track1_reembed.py first.")

    df["subject_slug"] = [display_subject("", t, sl) for t, sl in zip(df["text"], df["subject_slug"], strict=False)]
    pub = df[df["is_public_edge"]].copy()
    priv = df[~df["is_public_edge"]]

    # DuckLake documents + marking schemes
    con = duckdb.connect()
    con.execute("INSTALL ducklake; LOAD ducklake; INSTALL httpfs; LOAD httpfs; INSTALL postgres; LOAD postgres;")
    con.execute(
        f"CREATE SECRET g (TYPE S3, KEY_ID '{c['AWS_ACCESS_KEY_ID']}', SECRET '{c['AWS_SECRET_ACCESS_KEY']}', "
        f"REGION 'garage', ENDPOINT '127.0.0.1:{ports['LAKEHOUSE_GARAGE_S3_PORT']}', URL_STYLE 'path', USE_SSL false);"
    )
    con.execute(
        f"ATTACH 'ducklake:postgres:dbname=ducklake_cianfhoghlaim host=127.0.0.1 port={ports['LAKEHOUSE_POSTGRES_PORT']} "
        f"user={c.get('POSTGRES_USER', 'lakekeeper')} password={c['POSTGRES_PASSWORD']}' AS lake "
        f"(DATA_PATH 's3://ducklake/', OVERRIDE_DATA_PATH true);"
    )
    docs = con.execute("SELECT * FROM lake.cianfhoghlaim.track1_education_documents").fetchdf()
    ms = con.execute("SELECT * FROM lake.cianfhoghlaim.education_marking_scheme_catalog").fetchdf()
    pub_docs = docs[docs["is_public_edge"]]
    pub_doc_ids = set(pub_docs["doc_id"])

    pg = psycopg2.connect(host="127.0.0.1", port=int(ports["LAKEHOUSE_POSTGRES_PORT"]), dbname="cognee_cianfhoghlaim",
                          user=c.get("POSTGRES_USER", "lakekeeper"), password=c["POSTGRES_PASSWORD"])
    with pg, pg.cursor() as cur:
        cur.execute("select count(*) from public.cianfhoghlaim_kg_nodes")
        kg_nodes = cur.fetchone()[0]
        cur.execute("select count(*) from public.cianfhoghlaim_kg_edges")
        kg_edges = cur.fetchone()[0]
    pg.close()

    # Coverage matrix
    coverage = []
    for slug, d in SUBNATION_DIRS.items():
        folder = BI_DOWNLOADS / d
        avail = sum(1 for p in folder.rglob("*.pdf")) if folder.is_dir() else 0
        sub = docs[(docs["subnation"] == slug) & (docs["corpus_origin"] != "leabharlann_x")]
        sub = sub[sub["group_key"] == f"bi:{slug}"]
        real = int((~sub["corpus_origin"].eq("dlt_local_fixture")).sum())
        fix = int(sub["corpus_origin"].eq("dlt_local_fixture").sum())
        status = "real_extraction" if real else ("illustrative_fixture" if fix else "not_yet_scraped")
        coverage.append({"subnation": slug, "pdfs_available_locally": avail, "docs_extracted": real,
                         "fixture_docs": fix, "status": status})

    # Sample cards: one per (subnation, subject), real public docs only
    samples = []
    real_pub = pub[~pub["is_fixture"]]
    title_by_doc = dict(zip(pub_docs["doc_id"], pub_docs["title"], strict=False))
    seen = set()
    for _, r in real_pub.sort_values(["subnation", "subject_slug", "chunk_index"]).iterrows():
        key = (r["subnation"], r["subject_slug"])
        if key in seen or r["chunk_index"] != 0:
            continue
        seen.add(key)
        drow = pub_docs[pub_docs["doc_id"] == r["doc_id"]].iloc[0]
        samples.append({
            "subnation": r["subnation"], "subject": r["subject_slug"], "doc_kind": r["doc_kind"],
            "language": r["language"], "title": clean_title(str(title_by_doc.get(r["doc_id"], ""))),
            "excerpt": excerpt(r["text"]), "ocr_backend": drow["ocr_backend_used"],
            "capability": drow["ocr_capability"], "source": "official_public",
        })
        if len(samples) >= 12:
            break

    # Canned semantic searches (public rows only)
    emb = EmbeddingGemma2Embedder(EmbedderConfig(model_id=MODEL, dims=768))
    if not emb._ensure_loaded() or getattr(emb, "_loaded_model_id", "") != MODEL:
        raise SystemExit("ABORT: real embedder not loaded")
    searches = []
    for qid, q in CANNED_QUERIES:
        hits = tbl.search(emb.embed(q, role="query")).where("is_public_edge = true").limit(5).to_list()
        searches.append({"id": qid, "query": q, "hits": [{
            "subnation": h["subnation"], "subject": h["subject_slug"], "doc_kind": h["doc_kind"],
            "title": clean_title(str(title_by_doc.get(h["doc_id"], ""))), "excerpt": excerpt(h["text"], 200),
            "score": round(1.0 - float(h["_distance"]), 4) if "_distance" in h else None,
            "is_fixture": bool(h["is_fixture"]),
        } for h in hits]})

    # PCA-2D map over public vectors
    X = np.array(pub["embedding"].tolist(), dtype=np.float32)
    Xc = X - X.mean(axis=0, keepdims=True)
    _, _, vt = np.linalg.svd(Xc, full_matrices=False)
    P = Xc @ vt[:2].T
    P = P / (np.abs(P).max() or 1.0)
    points = [{"x": round(float(p[0]), 3), "y": round(float(p[1]), 3), "s": r.subnation, "k": r.subject_slug,
               "f": bool(r.is_fixture)} for p, r in zip(P, pub.itertuples(), strict=False)]

    bundle = {
        "schema_version": "track1.v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "pilot": {"limit_per_group": 10, "note": "Pilot sample: up to 10 documents per group, not the full corpus."},
        "model": {"name": MODEL, "dim": 768, "runtime_verified": runtimes, "offline_only": True},
        "counts": {
            "documents": len(docs), "chunks": len(df),
            "public_documents": len(pub_docs), "public_chunks": len(pub),
            "fixture_documents": int(docs["corpus_origin"].eq("dlt_local_fixture").sum()),
            "private_academic_documents": int((~docs["is_public_edge"]).sum()),
            "private_academic_chunks": len(priv),
            "marking_schemes": len(ms),
            "marking_schemes_extraction_mode": sorted(set(ms["extraction_mode"].tolist())),
            "kg_nodes": int(kg_nodes), "kg_edges": int(kg_edges),
            "corpus_indexed_pdfs": 5194,
        },
        "mix": {
            "ocr_backends": dict(Counter(pub_docs["ocr_backend_used"])),
            "capabilities": dict(Counter(pub_docs["ocr_capability"])),
            "by_subnation": dict(Counter(pub_docs["subnation"])),
            "by_subject": dict(Counter(pub_docs["subject_slug"])),
        },
        "coverage": coverage,
        "samples": samples,
        "searches": searches,
        "map": {"method": "PCA-2D over public-origin 768-d vectors", "points": points,
                "private_aggregate_points": len(priv)},
        "marking_schemes_public": [
            {"subnation": r.subnation, "subject": r.subject_slug, "total_marks": int(r.total_marks),
             "extraction_mode": r.extraction_mode}
            for r in ms.itertuples() if r.doc_id in pub_doc_ids
        ][:10],
        "mlflow_experiment": "track1-british-isles-education-768d",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ Wrote {OUT} ({OUT.stat().st_size/1024:.1f} KB): public_docs={len(pub_docs)} samples={len(samples)} "
          f"searches={len(searches)} map_points={len(points)}")


if __name__ == "__main__":
    main()
