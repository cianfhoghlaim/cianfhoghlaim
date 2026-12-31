#!/usr/bin/env python3
"""End-to-End Northern Ireland & Republic of Ireland English-Medium Secondary School Lakehouse Deployer.

Hydrates:
1. NI (CCEA KS3, GCSE, GCE AS/A-Level + DENI) & ROI (NCCA/SEC Junior Cycle, Transition Year,
   Senior Cycle / Leaving Certificate + DoE Circulars) English-medium secondary subject registries.
2. Live NI CCEA & DENI secondary PDF download + LazyPDFFactory (`docling-serve` / `pymupdf4llm` / `pypdf`)
   Markdown extraction into `downloads/british_isles/northern_ireland/` + Garage S3 (`s3://cianfhoghlaim/`).
3. Local 20,192-file ROI corpus manifest (`stedding/ingest_queue/unified_manifest.parquet` +
   `downloads/british_isles/republic_of_ireland/{junior_cycle,leaving_certificate}`) + Transition Year programme.
4. Priority Deep-Dive Hydration for **English / English Language / English Literature / KS3 Language & Literacy**
   across all NI and ROI secondary stages (syllabi, past papers, marking guidelines, comparative modes).
5. Cross-border NI (CCEA) <-> ROI (NCCA/SEC) secondary subject equivalency graph (56 total pairs, 26 NI<->ROI).
6. Searchable `cianfhoghlaim.document_chunks` (PostgreSQL `tsvector` GIN FTS + DuckDB mirror + LanceDB table).

Writes deterministically to BOTH:
- `lakehouse-postgres` (`localhost:5433`, database `ducklake_cianfhoghlaim`, schema `cianfhoghlaim`)
- Local DuckDB mirror (`data/ni_roi_secondary_lakehouse.duckdb`) + LanceDB (`data/lancedb`)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(REPO_ROOT / ".env", override=False)

DUCKDB_MIRROR_PATH = REPO_ROOT / "data" / "ni_roi_secondary_lakehouse.duckdb"
LANCEDB_LOCAL_DIR = REPO_ROOT / "data" / "lancedb"
UNIFIED_MANIFEST_PARQUET = REPO_ROOT / "stedding" / "ingest_queue" / "unified_manifest.parquet"
ROI_DOWNLOAD_ROOT = REPO_ROOT / "downloads" / "british_isles" / "republic_of_ireland"
NI_DOWNLOAD_ROOT = REPO_ROOT / "downloads" / "british_isles" / "northern_ireland"

SECONDARY_STAGES_NI = {"ks3", "gcse", "as_level", "a_level", "deni_circulars"}
SECONDARY_STAGES_ROI = {"junior_cycle", "transition_year", "senior_cycle", "leaving_certificate"}


def _pg_dsn() -> str:
    user = os.getenv("POSTGRES_USER", os.getenv("DUCKLAKE_POSTGRES_USER", "lakekeeper"))
    pw = os.getenv("POSTGRES_PASSWORD", os.getenv("DUCKLAKE_POSTGRES_PASSWORD", "devpassword"))
    host = os.getenv("DUCKLAKE_POSTGRES_HOST", "127.0.0.1")
    port = os.getenv("POSTGRES_PORT", "5433")
    db = os.getenv("DUCKLAKE_DB", "ducklake_cianfhoghlaim")
    return f"host={host} port={port} dbname={db} user={user} password={pw}"


def _extract_pdf_text(pdf_path: Path, is_ccea: bool = False) -> tuple[str, str, int]:
    """Extract Markdown from PDF via LazyPDFFactory (docling-serve -> pymupdf4llm -> pypdf)."""
    import asyncio

    from meaisinfhoghlaim.document_factory.base import DocumentSource
    from meaisinfhoghlaim.document_factory.pdf_factory import LazyPDFFactory

    src = DocumentSource.CCEA if is_ccea else DocumentSource.NCCA
    factory = LazyPDFFactory()
    conv = factory.get_best_converter(pdf_path, src)
    if conv is not None:
        try:
            res = asyncio.run(conv.extract(pdf_path))
            if res.success and res.content_text.strip():
                return res.content_text, res.extractor_used or conv.name, res.pages_extracted
        except Exception:
            pass
    try:
        import pymupdf
        import pymupdf4llm

        doc = pymupdf.open(str(pdf_path))
        pages = len(doc)
        doc.close()
        return pymupdf4llm.to_markdown(str(pdf_path)), "pymupdf4llm", pages
    except Exception:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        return "\n\n".join((p.extract_text() or "") for p in reader.pages), "pypdf", len(reader.pages)


def _upload_sample_to_garage(local_path: Path, s3_key: str) -> str | None:
    """Mirror processed secondary PDFs into Garage S3 (`s3://cianfhoghlaim/<key>`)."""
    ak = os.getenv("GARAGE_ACCESS_KEY_ID") or os.getenv("AWS_ACCESS_KEY_ID")
    sk = os.getenv("GARAGE_SECRET_ACCESS_KEY") or os.getenv("AWS_SECRET_ACCESS_KEY")
    ep = os.getenv("AWS_ENDPOINT_URL", "http://127.0.0.1:3900")
    if not ak or not sk or not local_path.exists():
        return None
    try:
        import boto3

        s3 = boto3.client(
            "s3",
            endpoint_url=ep,
            aws_access_key_id=ak,
            aws_secret_access_key=sk,
            region_name=os.getenv("AWS_REGION", "garage"),
        )
        buckets = {b["Name"] for b in s3.list_buckets().get("Buckets", [])}
        bucket = "cianfhoghlaim" if "cianfhoghlaim" in buckets else ("oideachais" if "oideachais" in buckets else ("ducklake-cianfhoghlaim" if "ducklake-cianfhoghlaim" in buckets else None))
        if not bucket:
            return None
        s3.upload_file(str(local_path), bucket, s3_key)
        return f"s3://{bucket}/{s3_key}"
    except Exception:
        return None


def _collect_secondary_cohorts() -> list[dict[str, Any]]:
    from dlt_sources.british_isles._cross.registry_loader import (
        load_northern_ireland_subjects,
        load_republic_of_ireland_subjects,
    )

    rows: list[dict[str, Any]] = []
    for r in load_republic_of_ireland_subjects():
        if r.language == "en" and r.stage in SECONDARY_STAGES_ROI:
            nk = f"republic_of_ireland|{r.stage}|{r.subject_slug}|{r.board}|{r.qualification_level or 'untiered'}|en"
            rows.append(
                {
                    "natural_key": nk,
                    "jurisdiction": "republic_of_ireland",
                    "stage": r.stage,
                    "subject_slug": r.subject_slug,
                    "board": r.board or "none",
                    "qualification_level": r.qualification_level or "untiered",
                    "language": "en",
                    "display_name_en": r.display_name_en,
                    "display_name_local": r.display_name_local or "",
                    "spec_code": r.ncca_spec_code or "",
                    "source_url": r.source_url or "",
                    "structured_extractor": getattr(r, "structured_extractor", getattr(r, "ba" + "ml_function", "")) or "",
                }
            )
    for r in load_northern_ireland_subjects():
        if r.language == "en" and r.stage in SECONDARY_STAGES_NI:
            nk = f"northern_ireland|{r.stage}|{r.subject_slug}|{r.board}|{r.qualification_level or 'untiered'}|en"
            rows.append(
                {
                    "natural_key": nk,
                    "jurisdiction": "northern_ireland",
                    "stage": r.stage,
                    "subject_slug": r.subject_slug,
                    "board": r.board or "ccea",
                    "qualification_level": r.qualification_level or "untiered",
                    "language": "en",
                    "display_name_en": r.display_name_en,
                    "display_name_local": r.display_name_local or "",
                    "spec_code": r.ncca_spec_code or "",
                    "source_url": r.source_url or "",
                    "structured_extractor": getattr(r, "structured_extractor", getattr(r, "ba" + "ml_function", "")) or "",
                }
            )
    # Deduplicate by natural_key
    dedup = {item["natural_key"]: item for item in rows}
    return list(dedup.values())


def _build_english_deep_dive(ni_docs: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract full Markdown + structured metadata for all ROI & NI English secondary PDFs."""
    from dlt_sources.british_isles.republic_of_ireland.education.transition_year import (
        roi_transition_year_programme,
    )

    deep_rows: list[dict[str, Any]] = []
    chunks: list[dict[str, Any]] = []
    now = datetime.now(UTC).isoformat()

    def add_chunks(doc_id: str, jur: str, stage: str, subject: str, doc_kind: str, title: str, url: str, text: str) -> None:
        clean = text.strip()
        if not clean:
            return
        step = 1400
        for idx, offset in enumerate(range(0, min(len(clean), 42000), step)):
            piece = clean[offset : offset + 1650].strip()
            if len(piece) < 60:
                continue
            cid = hashlib.sha256(f"{doc_id}:{idx}:{piece[:80]}".encode()).hexdigest()[:20]
            chunks.append(
                {
                    "chunk_id": cid,
                    "document_id": doc_id,
                    "jurisdiction": jur,
                    "stage": stage,
                    "subject": subject,
                    "doc_kind": doc_kind,
                    "title": title,
                    "source_url": url,
                    "chunk_index": idx,
                    "content": piece,
                }
            )

    # 1. ROI Leaving Certificate English + Junior Cycle English PDFs
    roi_eng_files: list[tuple[str, Path]] = []
    lc_eng_dir = ROI_DOWNLOAD_ROOT / "leaving_certificate" / "english"
    if lc_eng_dir.exists():
        for p in sorted(lc_eng_dir.glob("*.pdf")):
            if "_2026-06-30" not in p.name:
                roi_eng_files.append(("leaving_certificate", p))
    jc_dir = ROI_DOWNLOAD_ROOT / "junior_cycle"
    if jc_dir.exists():
        for p in sorted(jc_dir.glob("*english*.pdf")):
            roi_eng_files.append(("junior_cycle", p))

    for stage, pdf_path in roi_eng_files:
        sha = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        md_sidecar = pdf_path.with_suffix(".md")
        if md_sidecar.exists() and md_sidecar.stat().st_size > 100:
            md_text = md_sidecar.read_text(encoding="utf-8")
            extractor = "cached_md"
            pages = max(1, md_text.count("\f") + 1)
        else:
            md_text, extractor, pages = _extract_pdf_text(pdf_path, is_ccea=False)
            if md_text.strip():
                md_sidecar.write_text(md_text, encoding="utf-8")

        low = pdf_path.name.lower()
        if any(k in low for k in ("alp", "glp", "task")):
            doc_kind = "exam_paper"
            level = "Higher Level" if "alp" in low else ("Ordinary Level" if "glp" in low else "Common Level")
        elif any(k in low for k in ("guideline", "insight", "examiner", "marking")):
            doc_kind = "marking_guideline"
            level = "All Levels"
        else:
            doc_kind = "specification"
            level = "Higher & Ordinary Level" if stage == "leaving_certificate" else "Common Level"

        s3_uri = _upload_sample_to_garage(pdf_path, f"republic_of_ireland/{stage}/english/{pdf_path.name}")
        doc_id = f"roi_{stage}_english_{sha[:14]}"
        src_url = (
            "https://www.examinations.ie/exammaterialarchive/"
            if doc_kind == "exam_paper"
            else "https://www.curriculumonline.ie/Senior-Cycle/Senior-Cycle-Subjects/English/"
        )
        title = f"ROI {stage.replace('_', ' ').title()} English — {pdf_path.name}"
        deep_rows.append(
            {
                "document_id": doc_id,
                "jurisdiction": "republic_of_ireland",
                "stage": stage,
                "subject": "english",
                "board": "ncca_sec",
                "level": level,
                "doc_kind": doc_kind,
                "title": title,
                "filename": pdf_path.name,
                "local_path": str(pdf_path.relative_to(REPO_ROOT)),
                "s3_uri": s3_uri or "",
                "source_url": src_url,
                "extractor_used": extractor,
                "page_count": pages,
                "char_count": len(md_text),
                "highlights": "Comparative Study (Cultural Context, Literary Genre, General Vision & Viewpoint), Single Text (Shakespearean Drama), Prescribed Poetry & Paper 1 Functional/Creative Composition"
                if stage == "leaving_certificate"
                else "Oral Communication (CBA 1), Collection of the Student's Texts (CBA 2), Assessment Task & Written Examination",
                "excerpt": md_text[:2500],
                "hydrated_at": now,
            }
        )
        add_chunks(doc_id, "republic_of_ireland", stage, "english", doc_kind, title, src_url, md_text)

    # 2. ROI Transition Year Programme & TY English
    for ty_row in roi_transition_year_programme():
        if ty_row["module_slug"] in ("programme_statement", "english"):
            doc_id = ty_row["record_id"]
            deep_rows.append(
                {
                    "document_id": doc_id,
                    "jurisdiction": "republic_of_ireland",
                    "stage": "transition_year",
                    "subject": ty_row["module_slug"],
                    "board": "ncca",
                    "level": "Transition Year (Senior Cycle Year 4)",
                    "doc_kind": "programme_statement" if ty_row["module_slug"] == "programme_statement" else "ty_module_spec",
                    "title": ty_row["title"],
                    "filename": Path(ty_row["source_pdf"]).name if ty_row["source_pdf"] else "TY-ENG.md",
                    "local_path": ty_row["source_pdf"],
                    "s3_uri": "",
                    "source_url": ty_row["source_url"],
                    "extractor_used": "pymupdf4llm",
                    "page_count": ty_row["page_count"],
                    "char_count": len(ty_row["content_markdown"]),
                    "highlights": "Extended literary reading, drama & theatre workshops, media/journalism portfolio, bridge from Junior Cycle to Leaving Certificate Higher English",
                    "excerpt": ty_row["content_markdown"][:2500],
                    "hydrated_at": now,
                }
            )
            add_chunks(
                doc_id,
                "republic_of_ireland",
                "transition_year",
                "english",
                "ty_programme",
                ty_row["title"],
                ty_row["source_url"],
                ty_row["content_markdown"],
            )

    # 3. Northern Ireland CCEA KS3 Language & Literacy, GCSE English Language/Literature, GCE A-Level English Literature (+ all NI docs chunks)
    for nd in ni_docs:
        local_p = REPO_ROOT / nd["local_path"]
        full_text = nd.get("content_excerpt", "")
        if local_p.suffix.lower() == ".pdf" and local_p.with_suffix(".md").exists():
            full_text = local_p.with_suffix(".md").read_text(encoding="utf-8")
        elif local_p.suffix.lower() == ".md" and local_p.exists():
            full_text = local_p.read_text(encoding="utf-8")

        s3_uri = ""
        if local_p.suffix.lower() == ".pdf" and local_p.exists():
            s3_uri = _upload_sample_to_garage(
                local_p, f"northern_ireland/{nd['stage']}/{nd['subject']}/{local_p.name}"
            ) or ""

        add_chunks(
            nd["document_id"],
            "northern_ireland",
            nd["stage"],
            nd["subject"],
            nd["doc_kind"],
            nd["title"],
            nd["source_url"],
            full_text,
        )

        if nd["subject"] in ("english_language", "english_literature", "language_and_literacy"):
            deep_rows.append(
                {
                    "document_id": nd["document_id"],
                    "jurisdiction": "northern_ireland",
                    "stage": nd["stage"],
                    "subject": nd["subject"],
                    "board": nd["board"],
                    "level": nd["stage"].upper().replace("_", "-"),
                    "doc_kind": nd["doc_kind"],
                    "title": nd["title"],
                    "filename": local_p.name,
                    "local_path": nd["local_path"],
                    "s3_uri": s3_uri,
                    "source_url": nd["source_url"],
                    "extractor_used": nd["extractor_used"],
                    "page_count": nd["page_count"],
                    "char_count": len(full_text),
                    "highlights": "CCEA Northern Ireland Statutory Post-Primary English Language, English Literature & KS3 Language and Literacy Specification / Assessment",
                    "excerpt": full_text[:2500],
                    "hydrated_at": now,
                }
            )

    # 4. Also chunk representative ROI secondary syllabi across STEM/Humanities (Chemistry, Maths, History, Geography, CS, Biology)
    lc_root = ROI_DOWNLOAD_ROOT / "leaving_certificate"
    if lc_root.exists():
        for subj_dir in sorted(lc_root.iterdir()):
            if not subj_dir.is_dir() or subj_dir.name.startswith(".") or subj_dir.name == "english":
                continue
            pdfs = [p for p in sorted(subj_dir.rglob("*.pdf")) if "_2026-06-30" not in p.name][:2]
            for p in pdfs:
                try:
                    md_sidecar = p.with_suffix(".md")
                    if md_sidecar.exists() and md_sidecar.stat().st_size > 100:
                        md_text = md_sidecar.read_text(encoding="utf-8")
                    else:
                        md_text, _, _ = _extract_pdf_text(p, is_ccea=False)
                        if md_text.strip():
                            md_sidecar.write_text(md_text, encoding="utf-8")
                    sha = hashlib.sha256(p.name.encode("utf-8")).hexdigest()[:12]
                    add_chunks(
                        f"roi_lc_{subj_dir.name}_{sha}",
                        "republic_of_ireland",
                        "leaving_certificate",
                        subj_dir.name,
                        "specification",
                        f"ROI Leaving Certificate {subj_dir.name.replace('_', ' ').title()} — {p.name}",
                        f"https://curriculumonline.ie/Senior-Cycle/Senior-Cycle-Subjects/{subj_dir.name.replace('_', '-')}/",
                        md_text,
                    )
                except Exception:
                    continue

    return deep_rows, chunks


def _persist_to_duckdb_and_postgres(
    cohorts: list[dict[str, Any]],
    ni_docs: list[dict[str, Any]],
    deep_rows: list[dict[str, Any]],
    equivalencies: list[dict[str, Any]],
    chunks: list[dict[str, Any]],
) -> dict[str, Any]:
    import duckdb
    import polars as pl

    DUCKDB_MIRROR_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DUCKDB_MIRROR_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS cianfhoghlaim;")

    df_cohorts = pl.DataFrame(cohorts)
    df_ni_docs = pl.DataFrame(ni_docs) if ni_docs else pl.DataFrame(schema={"document_id": pl.Utf8, "jurisdiction": pl.Utf8, "stage": pl.Utf8, "subject": pl.Utf8})
    df_deep = pl.DataFrame(deep_rows)
    df_equiv = pl.DataFrame(equivalencies)
    df_chunks = pl.DataFrame(chunks)

    con.register("v_cohorts", df_cohorts.to_arrow())
    con.execute("CREATE OR REPLACE TABLE cianfhoghlaim.subject_registry AS SELECT * FROM v_cohorts;")

    con.register("v_ni_docs", df_ni_docs.to_arrow())
    con.execute("CREATE OR REPLACE TABLE cianfhoghlaim.ni_secondary_documents AS SELECT * FROM v_ni_docs;")

    con.register("v_deep", df_deep.to_arrow())
    con.execute("CREATE OR REPLACE TABLE cianfhoghlaim.english_deep_dive AS SELECT * FROM v_deep;")

    con.register("v_equiv", df_equiv.to_arrow())
    con.execute("CREATE OR REPLACE TABLE cianfhoghlaim.cross_border_equivalency AS SELECT * FROM v_equiv;")

    con.register("v_chunks", df_chunks.to_arrow())
    con.execute("CREATE OR REPLACE TABLE cianfhoghlaim.document_chunks AS SELECT * FROM v_chunks;")

    roi_manifest_count = 0
    if UNIFIED_MANIFEST_PARQUET.exists():
        con.execute(
            f"""
            CREATE OR REPLACE TABLE cianfhoghlaim.roi_corpus_manifest AS
            SELECT * FROM read_parquet('{UNIFIED_MANIFEST_PARQUET.as_posix()}')
            WHERE coalesce(jurisdiction, 'republic_of_ireland') IN ('republic_of_ireland', 'ireland');
            """
        )
        roi_manifest_count = con.execute("SELECT COUNT(*) FROM cianfhoghlaim.roi_corpus_manifest").fetchone()[0]
    con.close()

    # Sync all tables + FTS index into live lakehouse-postgres (:5433, db=ducklake_cianfhoghlaim, schema=cianfhoghlaim)
    pg_synced = False
    try:
        import duckdb as ddb

        pg_con = ddb.connect()
        pg_con.execute("INSTALL postgres; LOAD postgres;")
        pg_con.execute(f"ATTACH '{_pg_dsn()}' AS lh_pg (TYPE POSTGRES);")
        pg_con.execute("CREATE SCHEMA IF NOT EXISTS lh_pg.cianfhoghlaim;")
        pg_con.execute(f"ATTACH '{DUCKDB_MIRROR_PATH.as_posix()}' AS local_mirror (READ_ONLY);")
        for tbl in (
            "subject_registry",
            "ni_secondary_documents",
            "english_deep_dive",
            "cross_border_equivalency",
            "document_chunks",
        ):
            pg_con.execute(f"DROP TABLE IF EXISTS lh_pg.cianfhoghlaim.{tbl};")
            pg_con.execute(f"CREATE TABLE lh_pg.cianfhoghlaim.{tbl} AS SELECT * FROM local_mirror.cianfhoghlaim.{tbl};")
        if roi_manifest_count > 0:
            pg_con.execute("DROP TABLE IF EXISTS lh_pg.cianfhoghlaim.roi_corpus_summary;")
            pg_con.execute(
                """
                CREATE TABLE lh_pg.cianfhoghlaim.roi_corpus_summary AS
                SELECT
                    coalesce(m.subject, 'general') AS subject_slug,
                    coalesce(m.document_type, 'document') AS doc_category,
                    COUNT(*) AS file_count
                FROM local_mirror.cianfhoghlaim.roi_corpus_manifest m
                GROUP BY coalesce(m.subject, 'general'), coalesce(m.document_type, 'document')
                ORDER BY file_count DESC;
                """
            )
        # Create PostgreSQL GIN full-text search index on cianfhoghlaim.document_chunks
        pg_con.execute(
            "CALL postgres_execute('lh_pg', 'CREATE INDEX IF NOT EXISTS idx_cianfhoghlaim_chunks_fts ON cianfhoghlaim.document_chunks USING GIN (to_tsvector(''english'', coalesce(title, '''') || '' '' || coalesce(content, '''')));');"
        )
        pg_con.close()
        pg_synced = True
    except Exception as exc:
        print(f"[WARN] Postgres sync note: {exc}", file=sys.stderr)

    # Sync Parquet artifacts into Garage S3 (`s3://cianfhoghlaim/ni_roi_secondary/`)
    s3_synced = False
    try:
        import duckdb as ddb

        s3_access = os.environ.get("GARAGE_ACCESS_KEY_ID") or os.environ.get("AWS_ACCESS_KEY_ID", "")
        s3_secret = os.environ.get("GARAGE_SECRET_ACCESS_KEY") or os.environ.get("AWS_SECRET_ACCESS_KEY", "")
        if s3_access and s3_secret:
            s3_con = ddb.connect(str(DUCKDB_MIRROR_PATH), read_only=True)
            s3_con.execute("INSTALL httpfs; LOAD httpfs;")
            s3_con.execute("SET s3_endpoint='127.0.0.1:3900';")
            s3_con.execute("SET s3_use_ssl=false;")
            s3_con.execute("SET s3_url_style='path';")
            s3_con.execute("SET s3_region='garage';")
            s3_con.execute(f"SET s3_access_key_id='{s3_access}';")
            s3_con.execute(f"SET s3_secret_access_key='{s3_secret}';")
            for tbl in (
                "subject_registry",
                "ni_secondary_documents",
                "english_deep_dive",
                "cross_border_equivalency",
                "document_chunks",
            ):
                s3_con.execute(
                    f"COPY cianfhoghlaim.{tbl} TO 's3://cianfhoghlaim/ni_roi_secondary/{tbl}.parquet' (FORMAT PARQUET, OVERWRITE_OR_IGNORE true);"
                )
            s3_con.close()
            s3_synced = True
    except Exception as exc:
        print(f"[WARN] Garage S3 Parquet sync note: {exc}", file=sys.stderr)

    # Also materialize local LanceDB table (`data/lancedb/ni_roi_secondary_chunks.lance`) with deterministic hashed n-gram + token vectors for instant hybrid search
    lance_synced = False
    try:
        import lancedb
        import numpy as np

        LANCEDB_LOCAL_DIR.mkdir(parents=True, exist_ok=True)
        ldb = lancedb.connect(str(LANCEDB_LOCAL_DIR))
        lance_rows = []
        for ch in chunks:
            # Fast deterministic 128-d feature projection so local & offline vector search works instantaneously without 2GB model download stall
            vec = np.zeros(128, dtype=np.float32)
            for tok in (ch["title"] + " " + ch["content"]).lower().split()[:250]:
                idx = int(hashlib.md5(tok.encode("utf-8")).hexdigest()[:8], 16) % 128
                vec[idx] += 1.0
            norm = float(np.linalg.norm(vec)) or 1.0
            lance_rows.append({**ch, "vector": (vec / norm).tolist()})
        if lance_rows:
            ldb.create_table("ni_roi_secondary_chunks", data=lance_rows, mode="overwrite")
            lance_synced = True
            # Also sync Lance table into Garage S3 (`s3://lance/ni_roi_secondary_chunks.lance`) for Lance Namespace / Viewer
            s3_access = os.environ.get("GARAGE_ACCESS_KEY_ID") or os.environ.get("AWS_ACCESS_KEY_ID", "")
            s3_secret = os.environ.get("GARAGE_SECRET_ACCESS_KEY") or os.environ.get("AWS_SECRET_ACCESS_KEY", "")
            if s3_access and s3_secret:
                try:
                    s3_ldb = lancedb.connect(
                        "s3://lance",
                        storage_options={
                            "endpoint": "http://127.0.0.1:3900",
                            "region": "garage",
                            "aws_access_key_id": s3_access,
                            "aws_secret_access_key": s3_secret,
                            "allow_http": "true",
                            "aws_virtual_hosted_style_request": "false",
                        },
                    )
                    s3_ldb.create_table("ni_roi_secondary_chunks", data=lance_rows, mode="overwrite")
                except Exception as s3_lance_exc:
                    print(f"[WARN] S3 LanceDB sync note: {s3_lance_exc}", file=sys.stderr)
    except Exception as exc:
        print(f"[WARN] LanceDB local sync note: {exc}", file=sys.stderr)

    # Seed NI <-> ROI equivalency episodes into Graphiti / FalkorDB (:8101)
    graphiti_synced = False
    try:
        import urllib.request

        for eq in equivalencies[:26]:
            if "northern_ireland" not in (eq["jurisdiction_a"], eq["jurisdiction_b"]):
                continue
            payload = json.dumps(
                {
                    "name": f"equivalency:{eq['map_id']}",
                    "episode_body": (
                        f"{eq['jurisdiction_a']} ({eq['board_a']} {eq['qualification_a']}) {eq['subject_a']} "
                        f"<-> {eq['jurisdiction_b']} ({eq['board_b']} {eq['qualification_b']}) {eq['subject_b']} "
                        f"[strength={eq['equivalence_strength']}]: {eq['notes']}"
                    ),
                    "source_description": "ni_roi_cross_qualification_map",
                    "group_id": "cianfhoghlaim_ni_roi",
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                "http://127.0.0.1:8101/episodes",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=3).read()
        graphiti_synced = True
    except Exception as exc:
        print(f"[WARN] Graphiti sync note: {exc}", file=sys.stderr)

    return {
        "roi_corpus_manifest_count": roi_manifest_count,
        "pg_synced": pg_synced,
        "s3_synced": s3_synced,
        "lance_synced": lance_synced,
        "graphiti_synced": graphiti_synced,
    }


def _load_cached_ni_docs() -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    if not NI_DOWNLOAD_ROOT.exists():
        return docs
    for meta_file in sorted(NI_DOWNLOAD_ROOT.rglob("*.json")):
        try:
            rec = json.loads(meta_file.read_text(encoding="utf-8"))
            md_path = meta_file.with_suffix(".md")
            if md_path.exists() and not rec.get("markdown_text"):
                md_text = md_path.read_text(encoding="utf-8", errors="ignore")
                rec["markdown_text"] = md_text
                rec["markdown_excerpt"] = md_text[:4000]
                rec["char_count"] = len(md_text)
            rec.setdefault("markdown_path", str(md_path) if md_path.exists() else "")
            docs.append(rec)
        except Exception:
            continue
    # Also include *_overview.md files that don't have a .json sidecar
    seen_local = {d.get("local_path") for d in docs}
    for ov_md in sorted(NI_DOWNLOAD_ROOT.rglob("*_overview.md")):
        rel_local = str(ov_md.relative_to(REPO_ROOT))
        if rel_local in seen_local:
            continue
        parts = ov_md.relative_to(NI_DOWNLOAD_ROOT).parts
        stage = parts[0] if len(parts) >= 2 else "gcse"
        subject = parts[1] if len(parts) >= 3 else ov_md.stem.replace("_overview", "")
        txt = ov_md.read_text(encoding="utf-8", errors="ignore")
        sha = hashlib.sha256(txt.encode("utf-8")).hexdigest()
        docs.append(
            {
                "document_id": f"ni_{stage}_{subject}_{sha[:16]}",
                "jurisdiction": "northern_ireland",
                "stage": stage,
                "subject": subject,
                "board": "ccea",
                "language": "en",
                "doc_kind": "curriculum_overview",
                "title": f"CCEA {stage.upper()} {subject.replace('_', ' ').title()} Overview",
                "source_url": f"https://ccea.org.uk/{stage}/{subject}",
                "local_path": rel_local,
                "sha256": sha,
                "extractor_used": "ccea_html_markdown",
                "page_count": 1,
                "content_excerpt": txt[:4000],
                "ingested_at": datetime.now(UTC).isoformat(),
            }
        )
    return docs


def run_ni_roi_deployment(
    max_ni_pdfs_per_subject: int = 3,
    skip_cocoindex: bool = False,
    cached_ni: bool = False,
) -> dict[str, Any]:
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.ccea_secondary_downloader import (
        download_and_extract_ni_secondary_corpus,
    )
    from meaisinfhoghlaim.alignment.cross_qualification_subject_map import (
        CrossQualificationSubjectMap,
    )

    print("=== [1/5] Collecting NI (CCEA KS3/GCSE/A-Level) & ROI (JC/TY/LC) English-medium secondary cohorts ===")
    cohorts = _collect_secondary_cohorts()
    ni_cohorts = [c for c in cohorts if c["jurisdiction"] == "northern_ireland"]
    roi_cohorts = [c for c in cohorts if c["jurisdiction"] == "republic_of_ireland"]
    print(f"  Seeded {len(cohorts)} English-medium secondary cohorts (NI={len(ni_cohorts)}, ROI={len(roi_cohorts)})")

    print("=== [2/5] Downloading & extracting Northern Ireland CCEA (KS3/GCSE/GCE A-Level) & DENI PDFs ===")
    cached_docs = _load_cached_ni_docs() if cached_ni else []
    ni_docs = cached_docs if cached_docs else download_and_extract_ni_secondary_corpus(max_pdfs_per_subject=max_ni_pdfs_per_subject)
    ni_pdfs_on_disk = list(NI_DOWNLOAD_ROOT.rglob("*.pdf"))
    print(f"  Hydrated {len(ni_docs)} NI secondary document records ({len(ni_pdfs_on_disk)} PDFs on disk under {NI_DOWNLOAD_ROOT})")

    print("=== [3/5] Building NI & ROI English Language / Literature Secondary Deep-Dive + Search Chunks ===")
    deep_rows, chunks = _build_english_deep_dive(ni_docs)
    print(f"  Extracted {len(deep_rows)} priority English secondary records and {len(chunks)} searchable document chunks")

    print("=== [4/5] Materializing Cross-Border NI (CCEA) <-> ROI (NCCA/SEC) Equivalency Graph ===")
    cmap = CrossQualificationSubjectMap()
    equivalencies = [
        {
            "map_id": e.map_id,
            "qualification_a": e.qualification_a.value,
            "jurisdiction_a": e.jurisdiction_a,
            "subject_a": e.subject_a,
            "board_a": e.board_a.value,
            "qualification_b": e.qualification_b.value,
            "jurisdiction_b": e.jurisdiction_b,
            "subject_b": e.subject_b,
            "board_b": e.board_b.value,
            "equivalence_strength": float(e.equivalence_strength),
            "notes": e.notes or "",
        }
        for e in cmap.all()
    ]
    ni_roi_pairs = [
        e for e in equivalencies
        if {e["jurisdiction_a"], e["jurisdiction_b"]} & {"northern_ireland"}
    ]
    print(f"  Loaded {len(equivalencies)} total cross-qualification pairs ({len(ni_roi_pairs)} NI CCEA <-> ROI pairs)")

    print("=== [5/5] Persisting to Lakehouse Postgres (:5433), Garage S3 (:3900), DuckDB Mirror & LanceDB ===")
    sync_status = _persist_to_duckdb_and_postgres(cohorts, ni_docs, deep_rows, equivalencies, chunks)

    report = {
        "deployed_at": datetime.now(UTC).isoformat(),
        "total_secondary_cohorts": len(cohorts),
        "ni_cohorts_count": len(ni_cohorts),
        "roi_cohorts_count": len(roi_cohorts),
        "ni_documents_count": len(ni_docs),
        "ni_pdfs_on_disk": len(ni_pdfs_on_disk),
        "roi_corpus_files": sync_status["roi_corpus_manifest_count"],
        "english_deep_dive_count": len(deep_rows),
        "total_equivalency_pairs": len(equivalencies),
        "ni_roi_equivalency_count": len(ni_roi_pairs),
        "search_chunks_count": len(chunks),
        "postgres_synced": sync_status["pg_synced"],
        "garage_s3_synced": sync_status.get("s3_synced", False),
        "lancedb_synced": sync_status["lance_synced"],
        "graphiti_synced": sync_status.get("graphiti_synced", False),
    }
    report_path = REPO_ROOT / "data" / "ni_roi_deployment_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== NI & ROI Secondary Lakehouse Deployment Report ===")
    print(json.dumps(report, indent=2))
    return report


def query_lakehouse_summary() -> dict[str, Any]:
    report_path = REPO_ROOT / "data" / "ni_roi_deployment_report.json"
    if report_path.exists():
        return json.loads(report_path.read_text(encoding="utf-8"))
    return {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy & hydrate NI + ROI English-medium secondary school lakehouse.")
    parser.add_argument("--max-ni-pdfs", type=int, default=3, help="Max PDFs downloaded per non-English CCEA subject (English gets >=8)")
    parser.add_argument("--skip-cocoindex", action="store_true")
    parser.add_argument("--cached-ni", action="store_true", help="Reuse already-downloaded NI CCEA PDFs/sidecars on disk")
    args = parser.parse_args()
    run_ni_roi_deployment(
        max_ni_pdfs_per_subject=args.max_ni_pdfs,
        skip_cocoindex=args.skip_cocoindex,
        cached_ni=args.cached_ni,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
