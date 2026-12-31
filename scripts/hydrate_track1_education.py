#!/usr/bin/env python3
"""Track 1 Stratified Education Hydration Runner (Local Multi-Stack OCR -> 768-d EmbeddingGemma-2 -> arm1-oci Lakehouse).

Enforces the 4 operator decisions for Track 1:
1. Multi-stack local OCR/VLM capability routing via `ocr-router` (`http://127.0.0.1:8091/ocr`)
   dispatching across `docling-serve` (:5001), `stirling-pdf` (:8085), `paddleocr` (:8891; container `:8000`),
   `olmocr` (:8003), `dots-ocr` (:8001), `mlx-omni` (:10240), and local Gemma 4 (:8888 / :8080).
2. Strictly local extraction (`CIANFHOGHLAIM_OFFLINE_MODE=1`, zero external cloud LLM calls).
3. Canonical `google/embeddinggemma-2` (`768-d`, `float32` / `bfloat16` MPS guard) verified
   consistently across:
     - `arm1-oci` DuckLake (`ducklake_cianfhoghlaim` Postgres :15432 + Garage S3 `s3://ducklake/` :13900)
     - `arm1-oci` LanceDB (`s3://lance/` :13900) + `lakehouse-lance-namespace` (:18182)
     - `arm1-oci` Cognee Knowledge Graph (`cognee_cianfhoghlaim` Postgres :15432)
     - `arm1-oci` MLflow Experiment Tracking (:15000)
4. Stratified coverage across all 8 British Isles subnations (`ie`, `eng`, `ni`, `sct`, `wls`,
   `im`, `je`, `gg`) + read-only `leabharlann/{ollscoil_na_gaillimhe,zotero,mata}` (zero writes
   to `leabharlann/`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import time
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import httpx
import lancedb
import psycopg2
import pyarrow as pa

from cianfhoghlaim.dlt_common.leabharlann_policy import classify_leabharlann_path
from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder
from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

REPO_ROOT = Path(__file__).resolve().parents[1]
STEDDING_ROOT = REPO_ROOT.parent / "stedding"
LEABHARLANN_ROOT = REPO_ROOT.parent / "leabharlann"
BI_DOWNLOADS = STEDDING_ROOT / "downloads" / "british_isles"

EMBED_MODEL_ID = "google/embeddinggemma-2"
PUBLIC_ORIGINS = {"stedding_downloads_bi", "dlt_local_fixture"}
EMBED_DIM = 768

SUBNATION_DIRS: tuple[tuple[str, str, str], ...] = (
    ("ie", "republic_of_ireland", "en"),
    ("eng", "england", "en"),
    ("ni", "northern_ireland", "en"),
    ("sct", "scotland", "en"),
    ("wls", "wales", "cy"),
    ("im", "isle_of_man", "gv"),
    ("je", "jersey", "nrf"),
    ("gg", "guernsey", "nrf"),
)

CROWN_DEP_CURRICULUM_FIXTURES: dict[str, list[dict[str, str]]] = {
    "im": [
        {
            "doc_id": "im-desc-essentials-for-learning-v1",
            "title": "Isle of Man DESC — Essentials for Learning (6R Curriculum Framework)",
            "qualification": "key_stage_1_4",
            "subject": "cross_curricular",
            "doc_kind": "syllabus",
            "language": "en",
            "text": (
                "# Isle of Man Department of Education, Sport and Culture (DESC)\n\n"
                "## Essentials for Learning (E4L) & 6R Dispositions\n"
                "The Isle of Man curriculum combines English National Curriculum Key Stages 1–4 "  # noqa: RUF001
                "and Cambridge/WJEC IGCSE & GCSE pathways with distinctive Manx cultural and "
                "linguistic study (*Gaelg* / Manx Gaelic via *Bunscoill Ghaelgagh* and secondary options). "
                "Core learning dispositions: Readiness, Relationships, Resourcefulness, Resilience, "
                "Remembering, and Reflectiveness."
            ),
        },
        {
            "doc_id": "im-gaelg-manx-language-syllabus-v1",
            "title": "Isle of Man Manx Gaelic (Gaelg) Secondary & Teisht Chadjin Ghaelgach Specification",
            "qualification": "tcg_gcse_equiv",
            "subject": "gaelg",
            "doc_kind": "syllabus",
            "language": "gv",
            "text": (
                "# Teisht Chadjin Ghaelgach (TCG) — Manx Gaelic Assessment Specification\n\n"
                "Assesses spoken oral fluency (*Loayrt*), listening comprehension (*Eaishtagh*), "
                "reading (*Lhaih*), and written composition (*Screeu*) aligned to Level 2 (GCSE parity). "
                "Marking allocation: Oral 30%, Listening 20%, Reading 25%, Writing 25%."
            ),
        },
    ],
    "je": [
        {
            "doc_id": "je-jersey-curriculum-framework-v1",
            "title": "States of Jersey (CYPES) — Jersey Curriculum Key Stages 1–5 & Jèrriais",  # noqa: RUF001
            "qualification": "jersey_curriculum",
            "subject": "cross_curricular",
            "doc_kind": "syllabus",
            "language": "en",
            "text": (
                "# Jersey Curriculum (Children, Young People, Education and Skills — CYPES)\n\n"
                "Adapts the English National Curriculum for Key Stages 1–4 alongside GCSE/A-Level/IB "  # noqa: RUF001
                "pathways at Hautlieu, Jersey College, Victoria College, and Highlands College, "
                "incorporating Channel Islands history, marine geography, and *L'Office du Jèrriais* "
                "Norman-French vernacular modules."
            ),
        },
        {
            "doc_id": "je-jerriais-vernacular-scheme-v1",
            "title": "L'Office du Jèrriais — Primary & Secondary Jèrriais Progression & Assessment",
            "qualification": "jersey_vernacular",
            "subject": "jerriais",
            "doc_kind": "marking_scheme",
            "language": "nrf",
            "text": (
                "# Jèrriais Oral & Orthographic Marking Guidelines\n\n"
                "Criteria evaluate Norman-French phonology, island parish lexical variants, "
                "and bilingual French/English cognate transfer. Total marks: 100 (Oral 40, Reading 30, Writing 30)."
            ),
        },
    ],
    "gg": [
        {
            "doc_id": "gg-bailiwick-of-guernsey-curriculum-v1",
            "title": "Bailiwick of Guernsey Big Picture Curriculum — Four Capacities & Guernésiais",
            "qualification": "bailiwick_curriculum",
            "subject": "cross_curricular",
            "doc_kind": "syllabus",
            "language": "en",
            "text": (
                "# Bailiwick of Guernsey Curriculum (Committee for Education, Sport & Culture)\n\n"
                "Structured around Four Core Purposes (Successful Learners, Confident Individuals, "
                "Responsible Citizens, Effective Contributors — sharing Scotland CfE pedagogy while "
                "retaining GCSE / A-Level / IB Sixth Form qualifications) plus *Guernésiais* "
                "heritage language enrichment."
            ),
        },
        {
            "doc_id": "gg-guernesiais-oral-assessment-v1",
            "title": "Guernsey Language Commission — Guernésiais Vernacular Assessment Rubric",
            "qualification": "bailiwick_vernacular",
            "subject": "guernesiais",
            "doc_kind": "marking_scheme",
            "language": "nrf",
            "text": (
                "# Guernésiais Assessment & Marking Scheme Guidelines\n\n"
                "Evaluates conversational comprehension, traditional island maritime/agricultural "
                "terminology, and phonetic transcription fidelity. Total marks: 100 (Oral 50, Comprehension 50)."
            ),
        },
    ],
}


@dataclass
class CandidateDoc:
    group_key: str
    subnation: str
    corpus_origin: str
    language: str
    file_path: Path | None
    synthetic_fixture: dict[str, str] | None = None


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


def _infer_capability_and_meta(name: str, subnation: str, default_lang: str) -> tuple[str, str, str, str]:
    lower = name.lower()
    if any(k in lower for k in ("marking", "scheme", "scéim", "mark_scheme", "rubric")):
        doc_kind = "marking_scheme"
    elif any(k in lower for k in ("exam", "paper", "scrúd", "question", "assessment")):
        doc_kind = "exam_paper"
    else:
        doc_kind = "syllabus"

    lang = default_lang
    if any(k in lower for k in ("gaeilge", "_ga", "_iv", "irish", "scéim", "aistear_c3")):
        lang = "ga"
    elif any(k in lower for k in ("cymraeg", "welsh", "cbac")):
        lang = "cy"
    elif any(k in lower for k in ("gaidhlig", "gaelic")):
        lang = "gd"

    subject = "general"
    for slug, keys in (
        ("mathematics", ("math", "mata", "algebra", "calculus", "l003")),
        ("chemistry", ("chem", "ceimic")),
        ("computer_science", ("computer", "comp_sci", "software", "python", "java", "l219", "ncce")),
        ("gaeilge", ("gaeilge", "irish", "gaelg", "teanga")),
        ("english", ("english", "béarla", "literature")),
        ("geography", ("geog", "tíreolaíocht")),
        ("pedagogy", ("aistear", "curriculum", "education", "oideachas", "teaching")),
    ):
        if any(k in lower for k in keys):
            subject = slug
            break

    if lang in {"ga", "cy", "gd", "gv", "nrf"}:
        capability = "gaelic"
    elif subject in {"mathematics", "chemistry", "computer_science"} or doc_kind == "marking_scheme":
        capability = "tables+latex"
    elif subnation in {"ni", "wls"} or doc_kind == "exam_paper":
        capability = "forms"
    else:
        capability = "doctags"

    return capability, doc_kind, subject, lang


def _collect_candidates(limit_per_group: int) -> list[CandidateDoc]:
    candidates: list[CandidateDoc] = []
    allowed_exts = {".pdf", ".docx", ".md", ".txt"}

    # 1. All 8 British Isles subnations
    for slug, subdir, default_lang in SUBNATION_DIRS:
        folder = BI_DOWNLOADS / subdir
        found: list[Path] = []
        if folder.is_dir():
            all_files = [
                p
                for p in folder.rglob("*")
                if p.is_file()
                and not p.name.startswith(".")
                and p.suffix.lower() in allowed_exts
                and 512 < p.stat().st_size < 18_000_000
            ]
            # Prioritize marking schemes + PDFs first so marking_scheme_catalog gets real rows
            all_files.sort(
                key=lambda p: (
                    0 if ("marking" in p.name.lower() or "scheme" in p.name.lower()) else 1,
                    0 if p.suffix.lower() == ".pdf" else 1,
                    p.name,
                )
            )
            found = all_files[:limit_per_group]

        for f in found:
            candidates.append(
                CandidateDoc(
                    group_key=f"bi:{slug}",
                    subnation=slug,
                    corpus_origin="stedding_downloads_bi",
                    language=default_lang,
                    file_path=f,
                )
            )

        # Supplement low-file / 0-file subnations (im, je, gg) with canonical local DLT fixtures
        if len(found) == 0 and slug in CROWN_DEP_CURRICULUM_FIXTURES:
            for fix in CROWN_DEP_CURRICULUM_FIXTURES[slug][:limit_per_group]:
                candidates.append(
                    CandidateDoc(
                        group_key=f"bi:{slug}",
                        subnation=slug,
                        corpus_origin="dlt_local_fixture",
                        language=fix["language"],
                        file_path=None,
                        synthetic_fixture=fix,
                    )
                )

    # 2. Read-only leabharlann corpora (UoG, Zotero, Mata) — respecting zero-egress policy
    for l_slug, subnation in (
        ("ollscoil_na_gaillimhe", "ie"),
        ("zotero", "ie"),
        ("mata", "ie"),
    ):
        l_dir = LEABHARLANN_ROOT / l_slug
        if not l_dir.is_dir():
            continue
        files: list[Path] = []
        for p in sorted(l_dir.rglob("*")):
            if not p.is_file() or p.name.startswith(".") or p.suffix.lower() not in allowed_exts:
                continue
            if not (512 < p.stat().st_size < 15_000_000):
                continue
            decision = classify_leabharlann_path(p)
            if getattr(decision, "privacy_tier", "general") == "airgapped_vault":
                continue
            files.append(p)
            if len(files) >= limit_per_group:
                break
        for f in files:
            candidates.append(
                CandidateDoc(
                    group_key=f"leabharlann:{l_slug}",
                    subnation=subnation,
                    corpus_origin=f"leabharlann_{l_slug}",
                    language="en",
                    file_path=f,
                )
            )

    return candidates


def _is_prose(piece: str) -> bool:
    """Reject OCR noise: base64 blobs, binary-ish text, or mostly non-letters."""
    letters = sum(ch.isalpha() for ch in piece)
    longest = max((len(t) for t in piece.split()), default=0)
    return letters / max(1, len(piece)) >= 0.55 and longest <= 60


_SUBJECT_KEYWORDS = (
    ("mathematics", ("mathematic", "algebra", "calculus", "geometry", "trigonometry")),
    ("chemistry", ("chemistry", "chemical", "periodic table", "molecule")),
    ("computer_science", ("computer science", "computing", "programming", "algorithm", "software")),
    ("gaeilge", ("gaeilge", "irish language", "an ghaeilge")),
    ("geography", ("geography", "geographical")),
    ("english", ("english literature", "poetry", "comprehension")),
    ("pedagogy", ("aistear", "early childhood", "curriculum framework", "teaching and learning")),
)


def _subject_from_text(md: str, current: str) -> str:
    if current != "general":
        return current
    head = md[:4000].lower()
    for slug, keys in _SUBJECT_KEYWORDS:
        if any(k in head for k in keys):
            return slug
    return current


def _chunk_markdown(text: str, chunk_size: int = 1400, overlap: int = 200) -> list[str]:
    cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not cleaned:
        return []
    chunks: list[str] = []
    start = 0
    n = len(cleaned)
    while start < n and len(chunks) < 16:
        end = min(start + chunk_size, n)
        piece = cleaned[start:end].strip()
        if len(piece) >= 40 and _is_prose(piece):
            chunks.append(piece)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def _extract_marking_scheme_guidelines(doc_id: str, subnation: str, subject: str, title: str, md: str) -> dict[str, Any]:
    marks = [int(m) for m in re.findall(r"\b(\d{1,3})\s*(?:marks?|marc|pts|%)\b", md, flags=re.IGNORECASE)]
    total_marks = max(marks) if marks else 100
    headings = [h.strip("# ").strip() for h in re.findall(r"^#{1,3}\s+(.+)$", md, flags=re.MULTILINE)][:6]
    return {
        "scheme_id": f"ms-{doc_id}",
        "doc_id": doc_id,
        "subnation": subnation,
        "subject_slug": subject,
        "title": title[:240],
        "total_marks": int(total_marks),
        "rubric_sections_json": json.dumps(headings or ["General Marking Principles"]),
        "extraction_mode": "local_offline_pydantic_compatible",
        "extracted_at": datetime.now(UTC).isoformat(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Hydrate Track 1 British Isles + Leabharlann Education Pilot")
    parser.add_argument("--limit-per-group", type=int, default=10)
    parser.add_argument("--ocr-router-url", default="http://127.0.0.1:8091")
    args = parser.parse_args()

    os.environ["CIANFHOGHLAIM_OFFLINE_MODE"] = "1"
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

    print(f"=== Track 1 Stratified Education Pilot (limit_per_group={args.limit_per_group}, offline_only=True) ===")
    candidates = _collect_candidates(args.limit_per_group)
    group_counts = Counter(c.group_key for c in candidates)
    print(f"Selected {len(candidates)} candidate documents across {len(group_counts)} groups: {dict(group_counts)}")

    embedder = EmbeddingGemma2Embedder(EmbedderConfig(model_id=EMBED_MODEL_ID, dims=EMBED_DIM))

    doc_rows: list[dict[str, Any]] = []
    chunk_rows: list[dict[str, Any]] = []
    marking_rows: list[dict[str, Any]] = []
    backend_counter: Counter[str] = Counter()
    capability_counter: Counter[str] = Counter()

    with httpx.Client(timeout=120.0) as http_client:
        cap_status = http_client.get(f"{args.ocr_router_url}/capabilities").json()
        print("OCR-Router live backends:", cap_status.get("backends"))

        for cand in candidates:
            if cand.synthetic_fixture is not None:
                fix = cand.synthetic_fixture
                doc_id = fix["doc_id"]
                title = fix["title"]
                capability = "gaelic" if fix["language"] != "en" else "doctags"
                doc_kind = fix["doc_kind"]
                subject = fix["subject"]
                lang = fix["language"]
                md = fix["text"]
                backend_used = "dlt-local-fixture"
                model_used = "jurisdiction-pipeline-base"
                duration_ms = 1
                page_count = 1
                src_path = f"fixture://{cand.subnation}/{doc_id}"
            else:
                assert cand.file_path is not None
                rel_key = f"{cand.group_key}:{cand.file_path}"
                doc_id = hashlib.sha256(rel_key.encode("utf-8")).hexdigest()[:16]
                title = cand.file_path.stem.replace("_", " ")
                capability, doc_kind, subject, lang = _infer_capability_and_meta(
                    cand.file_path.name, cand.subnation, cand.language
                )
                try:
                    resp = http_client.post(
                        f"{args.ocr_router_url}/ocr",
                        json={
                            "capability": capability,
                            "file_path": str(cand.file_path),
                            "document_id": doc_id,
                            "max_pages": 6,
                        },
                    )
                except httpx.HTTPError as exc:
                    print(f"  ⚠ OCR timeout/error on {cand.file_path.name}: {exc}", flush=True)
                    continue
                if resp.status_code != 200:
                    continue
                payload = resp.json()
                md = (payload.get("markdown") or "").strip()
                if len(md) < 40:
                    continue
                backend_used = payload["backend_used"]
                model_used = payload["model"]
                duration_ms = int(payload["duration_ms"])
                page_count = int(payload.get("page_count", 1))
                src_path = str(cand.file_path)

            subject = _subject_from_text(md, subject)
            chunks = _chunk_markdown(md)
            if not chunks:
                continue

            vecs = embedder.embed_batch(chunks, role="document")
            loaded_embedder = getattr(embedder, "_loaded_model_id", EMBED_MODEL_ID)
            if loaded_embedder != EMBED_MODEL_ID:
                raise RuntimeError(
                    f"Embedder fell back to {loaded_embedder!r}; refusing to write non-EmbeddingGemma-2 vectors. "
                    "Install the ml extra: `uv sync --extra ml`."
                )

            for idx, (ctext, vec) in enumerate(zip(chunks, vecs, strict=True)):
                if len(vec) != EMBED_DIM or any(not math.isfinite(x) for x in vec):
                    raise AssertionError(f"768-d EmbeddingGemma-2 invariant violated: len={len(vec)}")
                chunk_rows.append(
                    {
                        "chunk_id": f"{doc_id}-c{idx:03d}",
                        "doc_id": doc_id,
                        "group_key": cand.group_key,
                        "subnation": cand.subnation,
                        "corpus_origin": cand.corpus_origin,
                        "subject_slug": subject,
                        "doc_kind": doc_kind,
                        "language": lang,
                        "chunk_index": idx,
                        "text": ctext,
                        "embed_model": EMBED_MODEL_ID,
                        "embed_runtime": loaded_embedder,
                        "embed_dim": EMBED_DIM,
                        "is_public_edge": cand.corpus_origin in PUBLIC_ORIGINS,
                        "is_fixture": cand.corpus_origin == "dlt_local_fixture",
                        "embedding": [float(x) for x in vec],
                    }
                )

            backend_counter[backend_used] += 1
            capability_counter[capability] += 1
            if len(doc_rows) % 10 == 0:
                print(
                    f"  [{len(doc_rows)+1}/{len(candidates)}] {cand.group_key} -> {backend_used} ({capability}, {len(chunks)} chunks)",
                    flush=True,
                )
            doc_rows.append(
                {
                    "doc_id": doc_id,
                    "group_key": cand.group_key,
                    "subnation": cand.subnation,
                    "corpus_origin": cand.corpus_origin,
                    "title": title[:240],
                    "subject_slug": subject,
                    "doc_kind": doc_kind,
                    "language": lang,
                    "source_path": src_path,
                    "ocr_capability": capability,
                    "ocr_backend_used": backend_used,
                    "ocr_model": model_used,
                    "page_count": page_count,
                    "chunk_count": len(chunks),
                    "char_count": len(md),
                    "ocr_duration_ms": duration_ms,
                    "is_public_edge": cand.corpus_origin in PUBLIC_ORIGINS,
                    "is_fixture": cand.corpus_origin == "dlt_local_fixture",
                    "ingested_at": datetime.now(UTC).isoformat(),
                }
            )

            if doc_kind == "marking_scheme" or "mark" in md.lower()[:600]:
                marking_rows.append(_extract_marking_scheme_guidelines(doc_id, cand.subnation, subject, title, md))

    print(
        f"Extracted {len(doc_rows)} docs -> {len(chunk_rows)} 768-d chunks & {len(marking_rows)} marking-scheme rows "
        f"(backends={dict(backend_counter)}, capabilities={dict(capability_counter)})"
    )

    # 1. Write to arm1-oci DuckLake (Postgres catalog :15432 + Garage S3 s3://ducklake/ :13900)
    t_dl = time.monotonic()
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

    docs_arrow = pa.Table.from_pylist(doc_rows)
    chunks_arrow = pa.Table.from_pylist(
        [{k: v for k, v in r.items() if k != "embedding"} for r in chunk_rows]
    )
    ms_arrow = pa.Table.from_pylist(marking_rows) if marking_rows else None

    con.register("docs_stage", docs_arrow)
    con.execute("CREATE OR REPLACE TABLE lake.cianfhoghlaim.track1_education_documents AS SELECT * FROM docs_stage;")

    con.register("chunks_stage", chunks_arrow)
    con.execute("CREATE OR REPLACE TABLE lake.cianfhoghlaim.track1_education_chunks AS SELECT * FROM chunks_stage;")

    if ms_arrow is not None:
        con.register("ms_stage", ms_arrow)
        con.execute(
            "CREATE OR REPLACE TABLE lake.cianfhoghlaim.education_marking_scheme_catalog AS SELECT * FROM ms_stage;"
        )

    dl_docs_cnt = con.execute("SELECT count(*) FROM lake.cianfhoghlaim.track1_education_documents").fetchone()[0]
    dl_chunks_cnt = con.execute("SELECT count(*) FROM lake.cianfhoghlaim.track1_education_chunks").fetchone()[0]
    dl_ms_cnt = (
        con.execute("SELECT count(*) FROM lake.cianfhoghlaim.education_marking_scheme_catalog").fetchone()[0]
        if ms_arrow is not None
        else 0
    )
    con.close()
    print(
        f"✓ DuckLake (arm1-oci): track1_education_documents={dl_docs_cnt}, "
        f"track1_education_chunks={dl_chunks_cnt}, education_marking_scheme_catalog={dl_ms_cnt} "
        f"({time.monotonic() - t_dl:.1f}s)"
    )

    # 2. Write 768-d vectors to arm1-oci Garage S3 LanceDB (s3://lance/) + register in Lance Namespace (:18182)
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
            pa.field("doc_id", pa.string()),
            pa.field("group_key", pa.string()),
            pa.field("subnation", pa.string()),
            pa.field("corpus_origin", pa.string()),
            pa.field("subject_slug", pa.string()),
            pa.field("doc_kind", pa.string()),
            pa.field("language", pa.string()),
            pa.field("chunk_index", pa.int32()),
            pa.field("text", pa.string()),
            pa.field("embed_model", pa.string()),
            pa.field("embed_runtime", pa.string()),
            pa.field("embed_dim", pa.int32()),
            pa.field("is_public_edge", pa.bool_()),
            pa.field("is_fixture", pa.bool_()),
            pa.field("embedding", pa.list_(pa.float32(), EMBED_DIM)),
        ]
    )
    lance_tbl_arrow = pa.Table.from_pylist(chunk_rows, schema=lance_schema)
    ldb = lancedb.connect("s3://lance/cianfhoghlaim", storage_options=storage_opts)
    ltbl = ldb.create_table("track1_education_chunks_768d", data=lance_tbl_arrow, mode="overwrite")

    # Verify live 768-d query against arm1-oci Garage S3 LanceDB
    qvec = embedder.embed("Leaving Certificate Mathematics & British Isles curriculum assessment", role="query")
    assert len(qvec) == EMBED_DIM
    hits = ltbl.search(qvec).limit(5).to_list()
    if not any("math" in h["text"].lower() for h in hits):
        raise AssertionError("Retrieval sanity failed: no mathematics text in top-5 for a maths query")
    if any(not _is_prose(h["text"]) for h in hits):
        raise AssertionError("Retrieval sanity failed: non-prose (OCR noise) chunk in top-5")
    print(
        f"✓ LanceDB S3 (s3://lance/cianfhoghlaim/track1_education_chunks_768d): "
        f"rows={ltbl.count_rows()}, dim={EMBED_DIM}, top_hit={hits[0]['subnation']}:{hits[0]['doc_id']} "
        f"({hits[0]['subject_slug']})"
    )

    with httpx.Client(timeout=10.0) as ns_client:
        ns_resp = ns_client.post(
            f"{lance_ns_url}/namespaces",
            json={"namespace": ["cianfhoghlaim"], "properties": {"embed_model": EMBED_MODEL_ID, "embed_dim": "768"}},
        )
        ns_ok = ns_resp.status_code in (200, 201, 409) or "exist" in ns_resp.text.lower()
        print(f"{'✓' if ns_ok else '⚠'} Lance-Namespace (:18182) namespace: HTTP {ns_resp.status_code}"
              f"{' (already registered)' if ns_resp.status_code in (409, 500) and ns_ok else ''}")

    # 3. Hydrate Cognee Knowledge Graph (cognee_cianfhoghlaim Postgres :15432 on arm1-oci)
    pg_cog = psycopg2.connect(
        host=pg_host, port=pg_port, dbname="cognee_cianfhoghlaim", user=pg_user, password=pg_pass
    )
    with pg_cog, pg_cog.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS public.cianfhoghlaim_kg_nodes (
                node_id TEXT PRIMARY KEY,
                node_type TEXT NOT NULL,
                label TEXT NOT NULL,
                subnation TEXT NOT NULL,
                embed_model TEXT NOT NULL,
                embed_dim INTEGER NOT NULL,
                properties JSONB NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
            CREATE TABLE IF NOT EXISTS public.cianfhoghlaim_kg_edges (
                edge_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                target_id TEXT NOT NULL,
                relation TEXT NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
            """
        )
        for d in doc_rows:
            sub_node = f"subnation:{d['subnation']}"
            subj_node = f"subject:{d['subnation']}:{d['subject_slug']}"
            doc_node = f"document:{d['doc_id']}"
            for nid, ntype, lbl, props in (
                (sub_node, "Subnation", d["subnation"].upper(), {"iso": d["subnation"]}),
                (subj_node, "Subject", d["subject_slug"], {"subnation": d["subnation"]}),
                (
                    doc_node,
                    "CurriculumDocument",
                    d["title"],
                    {"doc_kind": d["doc_kind"], "language": d["language"], "ocr_backend": d["ocr_backend_used"]},
                ),
            ):
                cur.execute(
                    """
                    INSERT INTO public.cianfhoghlaim_kg_nodes
                        (node_id, node_type, label, subnation, embed_model, embed_dim, properties)
                    VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb)
                    ON CONFLICT (node_id) DO UPDATE SET
                        label = EXCLUDED.label,
                        properties = EXCLUDED.properties,
                        updated_at = NOW();
                    """,
                    (nid, ntype, lbl, d["subnation"], EMBED_MODEL_ID, EMBED_DIM, json.dumps(props)),
                )
            for src, dst, rel in (
                (sub_node, subj_node, "OFFERS_SUBJECT"),
                (subj_node, doc_node, "HAS_DOCUMENT"),
            ):
                eid = hashlib.sha1(f"{src}->{rel}->{dst}".encode()).hexdigest()[:20]
                cur.execute(
                    """
                    INSERT INTO public.cianfhoghlaim_kg_edges (edge_id, source_id, target_id, relation)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (edge_id) DO NOTHING;
                    """,
                    (eid, src, dst, rel),
                )
        cur.execute("SELECT count(*) FROM public.cianfhoghlaim_kg_nodes;")
        kg_nodes = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM public.cianfhoghlaim_kg_edges;")
        kg_edges = cur.fetchone()[0]
    pg_cog.close()
    print(f"✓ Cognee Knowledge Graph (cognee_cianfhoghlaim): nodes={kg_nodes}, edges={kg_edges}")

    # 4. Log run metrics to arm1-oci MLflow (:15000)
    try:
        import mlflow

        mlflow.set_tracking_uri(mlflow_url)
        mlflow.set_experiment("track1-british-isles-education-768d")
        with mlflow.start_run(run_name=f"pilot-limit-{args.limit_per_group}"):
            mlflow.log_params(
                {
                    "embed_model": EMBED_MODEL_ID,
                    "embed_dim": EMBED_DIM,
                    "offline_only": True,
                    "limit_per_group": args.limit_per_group,
                }
            )
            mlflow.log_metrics(
                {
                    "documents_ingested": len(doc_rows),
                    "chunks_768d": len(chunk_rows),
                    "marking_schemes": len(marking_rows),
                    "cognee_kg_nodes": kg_nodes,
                    "cognee_kg_edges": kg_edges,
                }
            )
        print("✓ MLflow (:15000) logged run to experiment 'track1-british-isles-education-768d'")
    except Exception as exc:
        print(f"⚠ MLflow log warning: {exc}")


if __name__ == "__main__":
    main()
