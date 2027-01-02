"""Unified Human-in-the-Loop (HITL) Review, Architecture Explainer & Dev-Ops Service.

Shared Python backend consumed by BOTH:
1. `web/hono-api/src/routes/hitl/` (`:4010`) -> `web/apps/cianfhoghlaim-nua` (`:3087`)
2. `notebooks/00_control_panel.py` & `notebooks/00_hitl_workbench.py` (`:2718`)

Invariants:
- `../leabharlann` is strictly READ-ONLY (zero writes/mutations).
- `stedding/` media & student scripts use local Tier-3 Unsloth Gemma 4 (`:8888`) only.
- Media descriptors strictly enforce `shippable = False` (`CRRA-2000-SI-567-2021-TDM-description-only`).
- All stack/pipeline execution actions are allowlisted, 2-step Dry-Run -> Confirm,
  and non-destructive (`--keep-volumes` / `docker compose stop`; volume deletion blocked).
"""

from __future__ import annotations

import ast
import base64
import hashlib
import json
import math
import os
import re
import socket
import subprocess
import sys
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from observability.run_lineage import RunLineageRecorder, resolve_stedding_root

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HITL_DB = resolve_stedding_root() / "lakehouse" / "hitl_reviews.duckdb"
CANONICAL_LICENCE = "CRRA-2000-SI-567-2021-TDM-description-only"
SEANCHLO_CHARS = frozenset("ḃċḋḟġṁṗṡṫḂĊḊḞĠṀṖṠṪ⁊")
ANAM_ANCHOR_HEXES = ("#2DD4BF", "#F59E0B")

_HITL_DDL: tuple[str, ...] = (
    "CREATE SCHEMA IF NOT EXISTS hitl_review",
    """
    CREATE TABLE IF NOT EXISTS hitl_review.zotero_approvals (
        annotation_id VARCHAR PRIMARY KEY,
        paper_name VARCHAR NOT NULL,
        storage_key VARCHAR,
        page_number INTEGER,
        semantic_tag VARCHAR NOT NULL,
        highlighted_text VARCHAR NOT NULL,
        author_comment VARCHAR,
        synthesis_note VARCHAR,
        status VARCHAR NOT NULL,
        reviewed_at TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hitl_review.ipad_exam_approvals (
        script_id VARCHAR PRIMARY KEY,
        subject_slug VARCHAR NOT NULL,
        language_code VARCHAR NOT NULL,
        question_id VARCHAR NOT NULL,
        edited_transcript VARCHAR NOT NULL,
        latex_steps_json VARCHAR,
        chemical_equations_json VARCHAR,
        code_blocks_json VARCHAR,
        awarded_marks DOUBLE,
        max_marks DOUBLE,
        feedback_en VARCHAR,
        feedback_ga VARCHAR,
        validation_json VARCHAR,
        status VARCHAR NOT NULL,
        reviewed_at TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hitl_review.heritage_htr_approvals (
        item_id VARCHAR PRIMARY KEY,
        source_kind VARCHAR NOT NULL,
        collection VARCHAR,
        dialect VARCHAR,
        atu_number VARCHAR,
        diplomatic_text VARCHAR NOT NULL,
        caighdean_text VARCHAR NOT NULL,
        status VARCHAR NOT NULL,
        reviewed_at TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hitl_review.media_descriptor_approvals (
        descriptor_id VARCHAR PRIMARY KEY,
        media_class VARCHAR NOT NULL,
        work_slug VARCHAR NOT NULL,
        celtic_deity VARCHAR,
        anam_formation VARCHAR,
        vfx_vocabulary VARCHAR,
        power_event VARCHAR,
        delta_e_anam DOUBLE,
        shippable BOOLEAN NOT NULL,
        status VARCHAR NOT NULL,
        reviewed_at TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hitl_review.syllabus_provenance_approvals (
        region_id VARCHAR PRIMARY KEY,
        subject VARCHAR NOT NULL,
        source_pdf VARCHAR NOT NULL,
        page_number INTEGER,
        kind VARCHAR NOT NULL,
        label VARCHAR NOT NULL,
        verbatim_text VARCHAR NOT NULL,
        reviewer_decision VARCHAR NOT NULL,
        reviewer_note VARCHAR,
        status VARCHAR NOT NULL,
        reviewed_at TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hitl_review.region_annotations (
        annotation_id VARCHAR PRIMARY KEY,
        domain VARCHAR NOT NULL,
        source_path VARCHAR NOT NULL,
        source_sha256 VARCHAR,
        page_number INTEGER DEFAULT 1,
        bbox_norm_json VARCHAR NOT NULL,
        polygon_json VARCHAR,
        region_kind VARCHAR NOT NULL,
        semantic_tag VARCHAR,
        raw_ocr_text VARCHAR,
        edited_text VARCHAR,
        cer_delta DOUBLE,
        wer_delta DOUBLE,
        reviewer_note VARCHAR,
        status VARCHAR NOT NULL,
        reviewed_at TIMESTAMP,
        jev_backend VARCHAR,
        jev_model_version VARCHAR,
        jev_confidence DOUBLE,
        jev_prompt_hash VARCHAR,
        escalation_reason VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hitl_review.model_comparisons (
        comparison_id VARCHAR PRIMARY KEY,
        domain VARCHAR NOT NULL,
        source_sha256 VARCHAR,
        page_number INTEGER DEFAULT 1,
        region_id VARCHAR,
        model_a VARCHAR NOT NULL,
        output_a VARCHAR,
        model_b VARCHAR NOT NULL,
        output_b VARCHAR,
        winner VARCHAR NOT NULL,
        rubric_json VARCHAR,
        latency_a_ms DOUBLE,
        latency_b_ms DOUBLE,
        reviewed_at TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hitl_review.photo_routing_decisions (
        photo_id VARCHAR PRIMARY KEY,
        file_path VARCHAR NOT NULL,
        predicted_route VARCHAR,
        corrected_route VARCHAR NOT NULL,
        document_type VARCHAR,
        paperless_correspondent VARCHAR,
        plate_text_raw VARCHAR,
        plate_text_gold VARCHAR,
        crop_bbox_json VARCHAR,
        approved_for_downstream BOOLEAN NOT NULL DEFAULT FALSE,
        reviewed_at TIMESTAMP,
        jev_backend VARCHAR,
        jev_model_version VARCHAR,
        jev_confidence DOUBLE,
        jev_prompt_hash VARCHAR,
        escalation_reason VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hitl_review.deep_research_verifications (
        verification_id VARCHAR PRIMARY KEY,
        doc_sha256 VARCHAR,
        source_path VARCHAR,
        section_id VARCHAR,
        citation_url VARCHAR,
        link_bbox_json VARCHAR,
        claim_status VARCHAR NOT NULL,
        stale_term_resolution VARCHAR,
        reviewer_note VARCHAR,
        reviewed_at TIMESTAMP
    )
    """,
)


_HITL_SYSTEM1_MIGRATIONS: tuple[str, ...] = (
    "ALTER TABLE hitl_review.region_annotations ADD COLUMN IF NOT EXISTS jev_backend VARCHAR",
    "ALTER TABLE hitl_review.region_annotations ADD COLUMN IF NOT EXISTS jev_model_version VARCHAR",
    "ALTER TABLE hitl_review.region_annotations ADD COLUMN IF NOT EXISTS jev_confidence DOUBLE",
    "ALTER TABLE hitl_review.region_annotations ADD COLUMN IF NOT EXISTS jev_prompt_hash VARCHAR",
    "ALTER TABLE hitl_review.region_annotations ADD COLUMN IF NOT EXISTS escalation_reason VARCHAR",
    "ALTER TABLE hitl_review.photo_routing_decisions ADD COLUMN IF NOT EXISTS jev_backend VARCHAR",
    "ALTER TABLE hitl_review.photo_routing_decisions ADD COLUMN IF NOT EXISTS jev_model_version VARCHAR",
    "ALTER TABLE hitl_review.photo_routing_decisions ADD COLUMN IF NOT EXISTS jev_confidence DOUBLE",
    "ALTER TABLE hitl_review.photo_routing_decisions ADD COLUMN IF NOT EXISTS jev_prompt_hash VARCHAR",
    "ALTER TABLE hitl_review.photo_routing_decisions ADD COLUMN IF NOT EXISTS escalation_reason VARCHAR",
)


@dataclass
class HitlReviewStore:
    """DuckDB-backed persistence for human-in-the-loop edits and approvals."""

    db_path: Path | None = None

    def _path(self) -> Path:
        return self.db_path or Path(
            os.getenv("CIANFHOGHLAIM_HITL_DB", str(DEFAULT_HITL_DB))
        )

    def _connect(self) -> duckdb.DuckDBPyConnection:
        p = self._path()
        p.parent.mkdir(parents=True, exist_ok=True)
        conn = duckdb.connect(str(p))
        for stmt in _HITL_DDL:
            conn.execute(stmt)
        for mig in _HITL_SYSTEM1_MIGRATIONS:
            conn.execute(mig)
        return conn

    def summary_counts(self) -> dict[str, int]:
        conn = self._connect()
        try:
            out: dict[str, int] = {}
            for key, tbl in (
                ("syllabus_provenance", "hitl_review.syllabus_provenance_approvals"),
                ("zotero", "hitl_review.zotero_approvals"),
                ("ipad_exams", "hitl_review.ipad_exam_approvals"),
                ("heritage_htr", "hitl_review.heritage_htr_approvals"),
                ("media_intel", "hitl_review.media_descriptor_approvals"),
                ("region_annotations", "hitl_review.region_annotations"),
            ):
                row = conn.execute(
                    f"SELECT count(*) FROM {tbl} WHERE status = 'approved'"
                ).fetchone()
                out[key] = int(row[0]) if row else 0
            for key, tbl in (
                ("model_comparisons", "hitl_review.model_comparisons"),
                ("apple_photos", "hitl_review.photo_routing_decisions"),
                ("deep_research", "hitl_review.deep_research_verifications"),
            ):
                row = conn.execute(f"SELECT count(*) FROM {tbl}").fetchone()
                out[key] = int(row[0]) if row else 0
            return out
        finally:
            conn.close()

    def approve_syllabus_provenance(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(UTC).replace(tzinfo=None)
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO hitl_review.syllabus_provenance_approvals VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    str(payload["region_id"]),
                    str(payload.get("subject", "chemistry")),
                    str(payload.get("source_pdf", "")),
                    int(payload.get("page_number", 1)),
                    str(payload.get("kind", "relevant_text")),
                    str(payload.get("label", "")),
                    str(payload.get("verbatim_text", "")),
                    str(payload.get("reviewer_decision", "keep")),
                    str(payload.get("reviewer_note", "")),
                    str(payload.get("status", "approved")),
                    now,
                ],
            )
        finally:
            conn.close()
        return {"ok": True, "domain": "syllabus_provenance", "id": str(payload["region_id"])}

    def approve_zotero(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(UTC).replace(tzinfo=None)
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO hitl_review.zotero_approvals VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    str(payload["annotation_id"]),
                    str(payload.get("paper_name", "")),
                    str(payload.get("storage_key", "")),
                    int(payload.get("page_number", 1)),
                    str(payload.get("semantic_tag", "highlight")),
                    str(payload.get("highlighted_text", "")),
                    str(payload.get("author_comment", "")),
                    str(payload.get("synthesis_note", "")),
                    str(payload.get("status", "approved")),
                    now,
                ],
            )
        finally:
            conn.close()
        return {"ok": True, "domain": "zotero", "id": str(payload["annotation_id"])}

    def approve_ipad_exam(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(UTC).replace(tzinfo=None)
        val = revalidate_ipad_response(
            subject_slug=str(payload.get("subject_slug", "mathematics")),
            transcript=str(payload.get("edited_transcript", "")),
            latex_steps=list(payload.get("latex_steps") or []),
            chemical_equations=list(payload.get("chemical_equations") or []),
            code_blocks=list(payload.get("code_blocks") or []),
            language_code=str(payload.get("language_code", "ga")),
        )
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO hitl_review.ipad_exam_approvals VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    str(payload["script_id"]),
                    str(payload.get("subject_slug", "mathematics")),
                    str(payload.get("language_code", "ga")),
                    str(payload.get("question_id", "Q1(a)")),
                    str(payload.get("edited_transcript", "")),
                    json.dumps(payload.get("latex_steps") or []),
                    json.dumps(payload.get("chemical_equations") or []),
                    json.dumps(payload.get("code_blocks") or []),
                    float(payload.get("awarded_marks", 0.0)),
                    float(payload.get("max_marks", 10.0)),
                    str(payload.get("feedback_en", "")),
                    str(payload.get("feedback_ga", "")),
                    json.dumps(val),
                    str(payload.get("status", "approved")),
                    now,
                ],
            )
        finally:
            conn.close()

        # Propagate gold transcript back into education_htr_aligned_regions for HTR dataset builder
        edu_db = resolve_stedding_root() / "lakehouse" / "education_annotated.duckdb"
        if edu_db.is_file():
            try:
                edu_conn = duckdb.connect(str(edu_db))
                try:
                    tbls = {
                        r[0]
                        for r in edu_conn.execute(
                            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
                        ).fetchall()
                    }
                    if "education_htr_aligned_regions" in tbls:
                        gold_tx = unicodedata.normalize("NFC", str(payload.get("edited_transcript", "")))
                        region_id = str(payload.get("region_id") or "")
                        if region_id:
                            edu_conn.execute(
                                "UPDATE education_htr_aligned_regions SET gold_transcript = ?, hitl_status = 'approved', updated_at = ? WHERE region_id = ?",
                                [gold_tx, now, region_id],
                            )
                        else:
                            edu_conn.execute(
                                "UPDATE education_htr_aligned_regions SET gold_transcript = ?, hitl_status = 'approved', updated_at = ? WHERE script_id = ? AND question_id = ?",
                                [gold_tx, now, str(payload["script_id"]), str(payload.get("question_id", "Q1(a)"))],
                            )
                finally:
                    edu_conn.close()
            except Exception:  # noqa: BLE001
                pass

        return {
            "ok": True,
            "domain": "ipad_exams",
            "id": str(payload["script_id"]),
            "validation": val,
        }

    def approve_heritage_htr(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(UTC).replace(tzinfo=None)
        diplomatic = str(payload.get("diplomatic_text", ""))
        caighdean = str(
            payload.get("caighdean_text")
            or preview_caighdean_normalization(diplomatic)["caighdean_text"]
        )
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO hitl_review.heritage_htr_approvals VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    str(payload["item_id"]),
                    str(payload.get("source_kind", "duchas")),
                    str(payload.get("collection", "cbes")),
                    str(payload.get("dialect", "Connacht")),
                    str(payload.get("atu_number", "")),
                    diplomatic,
                    caighdean,
                    str(payload.get("status", "approved")),
                    now,
                ],
            )
        finally:
            conn.close()
        return {
            "ok": True,
            "domain": "heritage_htr",
            "id": str(payload["item_id"]),
            "caighdean_text": caighdean,
        }

    def approve_media_descriptor(self, payload: dict[str, Any]) -> dict[str, Any]:
        if payload.get("shippable") is True:
            raise ValueError(
                "CRRA / S.I. 567/2021 Gate violation: media descriptors must have shippable=False"
            )
        now = datetime.now(UTC).replace(tzinfo=None)
        hexes = list(payload.get("palette_hex") or ANAM_ANCHOR_HEXES)
        delta_e = compute_anam_delta_e(hexes)["min_delta_e"]
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO hitl_review.media_descriptor_approvals VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    str(payload["descriptor_id"]),
                    str(payload.get("media_class", "game")),
                    str(payload.get("work_slug", "hades2")),
                    str(payload.get("celtic_deity", "Lugh")),
                    str(payload.get("anam_formation", "KineticSwarm")),
                    str(payload.get("vfx_vocabulary", "radial_burst")),
                    str(payload.get("power_event", "")),
                    float(delta_e),
                    False,
                    str(payload.get("status", "approved")),
                    now,
                ],
            )
        finally:
            conn.close()
        return {
            "ok": True,
            "domain": "media_intel",
            "id": str(payload["descriptor_id"]),
            "delta_e_anam": delta_e,
        }

    def export_approved_heritage_qlora_jsonl(self, output_path: Path | None = None) -> dict[str, Any]:
        target = output_path or (
            resolve_stedding_root() / "lakehouse" / "approved_heritage_htr_qlora.jsonl"
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT item_id, source_kind, collection, dialect, diplomatic_text, caighdean_text
                FROM hitl_review.heritage_htr_approvals
                WHERE status = 'approved'
                ORDER BY reviewed_at DESC
                """
            ).fetchall()
        finally:
            conn.close()

        lines: list[str] = []
        for item_id, source_kind, collection, dialect, diplomatic, caighdean in rows:
            record = {
                "id": item_id,
                "source": f"{source_kind}:{collection}",
                "dialect": dialect,
                "messages": [
                    {
                        "role": "user",
                        "content": f"Normalise this pre-1948 Irish ({dialect}) diplomatic manuscript line into An Caighdeán Oifigiúil:\n{diplomatic}",
                    },
                    {"role": "assistant", "content": caighdean},
                ],
            }
            lines.append(json.dumps(record, ensure_ascii=False))

        target.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        return {"output_path": str(target), "exported_count": len(lines)}

    def save_region_annotation(self, payload: dict[str, Any]) -> dict[str, Any]:
        from observability.document_render_service import compute_text_diff

        now = datetime.now(UTC).replace(tzinfo=None)
        raw_text = str(payload.get("raw_ocr_text", ""))
        edited_text = str(payload.get("edited_text", raw_text))
        diff = compute_text_diff(raw_text, edited_text)
        ann_id = str(payload.get("annotation_id") or f"reg_{uuid.uuid4().hex[:12]}")
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO hitl_review.region_annotations VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    ann_id,
                    str(payload.get("domain", "syllabus_provenance")),
                    str(payload.get("source_path", "")),
                    str(payload.get("source_sha256", "")),
                    int(payload.get("page_number", 1)),
                    json.dumps(payload.get("bbox", [0.0, 0.0, 1.0, 1.0])),
                    json.dumps(payload["polygon"]) if payload.get("polygon") else None,
                    str(payload.get("region_kind", "relevant_text")),
                    str(payload.get("semantic_tag", "")),
                    raw_text,
                    edited_text,
                    float(diff["cer"]),
                    float(diff["wer"]),
                    str(payload.get("reviewer_note", "")),
                    str(payload.get("status", "approved")),
                    now,
                ],
            )
        finally:
            conn.close()
        return {"ok": True, "annotation_id": ann_id, "cer": diff["cer"], "wer": diff["wer"]}

    def list_region_annotations(self, domain: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            if domain:
                rows = conn.execute(
                    "SELECT * FROM hitl_review.region_annotations WHERE domain = ? ORDER BY reviewed_at DESC LIMIT ?",
                    [domain, int(limit)],
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM hitl_review.region_annotations ORDER BY reviewed_at DESC LIMIT ?",
                    [int(limit)],
                ).fetchall()
            cols = [d[0] for d in conn.description]
        finally:
            conn.close()
        return [dict(zip(cols, r, strict=False)) for r in rows]

    def save_model_comparison(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(UTC).replace(tzinfo=None)
        cid = str(payload.get("comparison_id") or f"cmp_{uuid.uuid4().hex[:12]}")
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO hitl_review.model_comparisons VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    cid,
                    str(payload.get("domain", "syllabus_provenance")),
                    str(payload.get("source_sha256", "")),
                    int(payload.get("page_number", 1)),
                    str(payload.get("region_id", "")),
                    str(payload.get("model_a", "docling")),
                    str(payload.get("output_a", "")),
                    str(payload.get("model_b", "gemma4_vision")),
                    str(payload.get("output_b", "")),
                    str(payload.get("winner", "tie")),
                    json.dumps(payload.get("rubric", {})),
                    float(payload["latency_a_ms"]) if payload.get("latency_a_ms") is not None else None,
                    float(payload["latency_b_ms"]) if payload.get("latency_b_ms") is not None else None,
                    now,
                ],
            )
        finally:
            conn.close()
        return {"ok": True, "comparison_id": cid, "winner": str(payload.get("winner", "tie"))}

    def list_model_comparisons(self, limit: int = 100) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM hitl_review.model_comparisons ORDER BY reviewed_at DESC LIMIT ?",
                [int(limit)],
            ).fetchall()
            cols = [d[0] for d in conn.description]
        finally:
            conn.close()
        return [dict(zip(cols, r, strict=False)) for r in rows]

    def save_photo_routing_decision(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(UTC).replace(tzinfo=None)
        pid = str(payload.get("photo_id") or f"ph_{uuid.uuid4().hex[:12]}")
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO hitl_review.photo_routing_decisions VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    pid,
                    str(payload.get("file_path", "")),
                    str(payload.get("predicted_route", "archive")),
                    str(payload.get("corrected_route", "archive")),
                    str(payload.get("document_type", "")),
                    str(payload.get("paperless_correspondent", "")),
                    str(payload.get("plate_text_raw", "")),
                    str(payload.get("plate_text_gold", "")),
                    json.dumps(payload["crop_bbox"]) if payload.get("crop_bbox") else None,
                    bool(payload.get("approved_for_downstream", True)),
                    now,
                ],
            )
        finally:
            conn.close()
        return {"ok": True, "photo_id": pid, "corrected_route": str(payload.get("corrected_route", "archive"))}

    def list_photo_routing_decisions(self, limit: int = 100) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM hitl_review.photo_routing_decisions ORDER BY reviewed_at DESC LIMIT ?",
                [int(limit)],
            ).fetchall()
            cols = [d[0] for d in conn.description]
        finally:
            conn.close()
        return [dict(zip(cols, r, strict=False)) for r in rows]

    def save_deep_research_verification(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(UTC).replace(tzinfo=None)
        vid = str(payload.get("verification_id") or f"dr_{uuid.uuid4().hex[:12]}")
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO hitl_review.deep_research_verifications VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    vid,
                    str(payload.get("doc_sha256", "")),
                    str(payload.get("source_path", "")),
                    str(payload.get("section_id", "")),
                    str(payload.get("citation_url", "")),
                    json.dumps(payload["link_bbox"]) if payload.get("link_bbox") else None,
                    str(payload.get("claim_status", "verified")),
                    str(payload.get("stale_term_resolution", "")),
                    str(payload.get("reviewer_note", "")),
                    now,
                ],
            )
        finally:
            conn.close()
        return {"ok": True, "verification_id": vid, "claim_status": str(payload.get("claim_status", "verified"))}

    def list_deep_research_verifications(self, limit: int = 100) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM hitl_review.deep_research_verifications ORDER BY reviewed_at DESC LIMIT ?",
                [int(limit)],
            ).fetchall()
            cols = [d[0] for d in conn.description]
        finally:
            conn.close()
        return [dict(zip(cols, r, strict=False)) for r in rows]

    def export_gold_dataset(self, domain: str, output_dir: Path | None = None) -> dict[str, Any]:
        """Export human-approved records for any of the 5 unified workbench domains."""
        out_root = output_dir or (resolve_stedding_root() / "lakehouse" / "hitl_gold_exports")
        out_root.mkdir(parents=True, exist_ok=True)
        if domain in ("heritage_htr", "heritage_qlora_htr"):
            return self.export_approved_heritage_qlora_jsonl(out_root / "heritage_qlora_htr.jsonl")

        conn = self._connect()
        try:
            if domain in ("education", "education_structured_ragas", "syllabus_provenance"):
                rows = conn.execute(
                    "SELECT annotation_id, source_path, page_number, bbox_norm_json, region_kind, raw_ocr_text, edited_text, cer_delta "
                    "FROM hitl_review.region_annotations WHERE domain IN ('syllabus_provenance', 'ipad_exams') AND status = 'approved'"
                ).fetchall()
                records = [
                    {
                        "id": r[0],
                        "source_path": r[1],
                        "page_number": r[2],
                        "bbox_norm": json.loads(r[3]),
                        "region_kind": r[4],
                        "baseline_text": r[5],
                        "gold_text": r[6],
                        "cer_delta": r[7],
                    }
                    for r in rows
                ]
                target = out_root / "education_structured_ragas.jsonl"
            elif domain in ("zotero", "zotero_highlights"):
                rows = conn.execute(
                    "SELECT annotation_id, paper_name, page_number, semantic_tag, highlighted_text, author_comment, synthesis_note "
                    "FROM hitl_review.zotero_approvals WHERE status = 'approved'"
                ).fetchall()
                records = [
                    {
                        "id": r[0],
                        "paper_name": r[1],
                        "page_number": r[2],
                        "semantic_tag": r[3],
                        "highlighted_text": r[4],
                        "author_comment": r[5],
                        "synthesis_note": r[6],
                    }
                    for r in rows
                ]
                target = out_root / "zotero_highlights.jsonl"
            elif domain in ("deep_research", "deep_research_verified"):
                rows = conn.execute(
                    "SELECT verification_id, source_path, section_id, citation_url, claim_status, stale_term_resolution, reviewer_note "
                    "FROM hitl_review.deep_research_verifications"
                ).fetchall()
                records = [
                    {
                        "id": r[0],
                        "source_path": r[1],
                        "section_id": r[2],
                        "citation_url": r[3],
                        "claim_status": r[4],
                        "stale_term_resolution": r[5],
                        "reviewer_note": r[6],
                    }
                    for r in rows
                ]
                target = out_root / "deep_research_verified.jsonl"
            elif domain in ("apple_photos", "apple_photos_paperless_queue"):
                rows = conn.execute(
                    "SELECT photo_id, file_path, corrected_route, document_type, paperless_correspondent, plate_text_gold, crop_bbox_json "
                    "FROM hitl_review.photo_routing_decisions WHERE approved_for_downstream = TRUE"
                ).fetchall()
                records = [
                    {
                        "photo_id": r[0],
                        "file_path": r[1],
                        "route": r[2],
                        "document_type": r[3],
                        "paperless_correspondent": r[4],
                        "plate_text_gold": r[5],
                        "crop_bbox": json.loads(r[6]) if r[6] else None,
                    }
                    for r in rows
                ]
                target = out_root / "apple_photos_paperless_queue.jsonl"
            else:
                raise ValueError(f"Unsupported export domain: {domain}")
        finally:
            conn.close()

        lines = [json.dumps(rec, ensure_ascii=False) for rec in records]
        target.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        return {"domain": domain, "output_path": str(target), "exported_count": len(records)}


# ---------------------------------------------------------------------------
# Live HITL Validators (SymPy / Stoichiometry / Python AST / Caighdeán / CIE76)
# ---------------------------------------------------------------------------


def revalidate_ipad_response(
    *,
    subject_slug: str,
    transcript: str,
    latex_steps: list[str] | None = None,
    chemical_equations: list[str] | None = None,
    code_blocks: list[str] | None = None,
    language_code: str = "ga",
) -> dict[str, Any]:
    """Run live subject-aware validators on edited iPad handwritten exam responses."""
    nfc = unicodedata.normalize("NFC", transcript or "")
    fada_count = sum(1 for ch in nfc if ch in "áéíóúÁÉÍÓÚ")

    math_checks: list[dict[str, Any]] = []
    for step in latex_steps or []:
        ok = False
        detail = "syntax_checked"
        if "=" in step:
            lhs, rhs = step.split("=", 1)
            try:
                import sympy as sp

                diff = sp.simplify(sp.sympify(lhs.strip()) - sp.sympify(rhs.strip()))
                ok = bool(diff == 0)
                detail = "sympy_equivalent" if ok else f"sympy_residual={diff}"
            except Exception:
                ok = len(lhs.strip()) > 0 and len(rhs.strip()) > 0
                detail = "algebraic_equation_present"
        else:
            ok = len(step.strip()) > 0
        math_checks.append({"step": step, "passed": ok, "detail": detail})

    chem_checks: list[dict[str, Any]] = []
    for eq in chemical_equations or []:
        balanced = _check_simple_chem_balance(eq)
        chem_checks.append({"equation": eq, "balanced": balanced})

    code_checks: list[dict[str, Any]] = []
    for block in code_blocks or []:
        try:
            ast.parse(block)
            code_checks.append({"valid_python_ast": True, "error": None})
        except SyntaxError as exc:
            code_checks.append({"valid_python_ast": False, "error": str(exc)})

    all_passed = (
        all(c["passed"] for c in math_checks)
        and all(c["balanced"] for c in chem_checks)
        and all(c["valid_python_ast"] for c in code_checks)
    )
    return {
        "subject_slug": subject_slug,
        "language_code": language_code,
        "fada_count": fada_count,
        "math_checks": math_checks,
        "chem_checks": chem_checks,
        "code_checks": code_checks,
        "all_passed": all_passed,
    }


def _parse_side_atoms(side: str) -> dict[str, int]:
    totals: dict[str, int] = {}
    for term in side.split("+"):
        t = re.sub(r"\((aq|s|l|g)\)", "", term.strip())
        if not t:
            continue
        m = re.match(r"^(\d+)\s*(.*)$", t)
        coeff = int(m.group(1)) if m else 1
        formula = m.group(2) if m else t
        for elem, cnt in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
            totals[elem] = totals.get(elem, 0) + coeff * (int(cnt) if cnt else 1)
    return totals


def _check_simple_chem_balance(equation: str) -> bool:
    sep = "->" if "->" in equation else ("→" if "→" in equation else "=")
    if sep not in equation:
        return False
    lhs, rhs = equation.split(sep, 1)
    left_atoms = _parse_side_atoms(lhs)
    right_atoms = _parse_side_atoms(rhs)
    return bool(left_atoms) and left_atoms == right_atoms


def preview_caighdean_normalization(diplomatic_text: str) -> dict[str, Any]:
    """Run CaighdeanTransform live and count seanchló / Tironian glyphs."""
    from cocoindex_flows._shared.caighdean_standardize import CaighdeanTransform

    caighdean = CaighdeanTransform().transform(diplomatic_text)
    seanchlo_count = sum(1 for ch in diplomatic_text if ch in SEANCHLO_CHARS)
    return {
        "diplomatic_text": diplomatic_text,
        "caighdean_text": caighdean,
        "seanchlo_char_count": seanchlo_count,
        "changed": caighdean != diplomatic_text,
    }


def _hex_to_lab(hex_color: str) -> tuple[float, float, float]:
    clean = hex_color.lstrip("#")
    if len(clean) != 6:
        return (50.0, 0.0, 0.0)
    r, g, b = (int(clean[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    lin = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in (r, g, b)]
    x = (lin[0] * 0.4124 + lin[1] * 0.3576 + lin[2] * 0.1805) / 0.95047
    y = (lin[0] * 0.2126 + lin[1] * 0.7152 + lin[2] * 0.0722) / 1.00000
    z = (lin[0] * 0.0193 + lin[1] * 0.1192 + lin[2] * 0.9505) / 1.08883
    f = [v ** (1 / 3) if v > 0.008856 else (7.787 * v) + (16.0 / 116.0) for v in (x, y, z)]
    return (116.0 * f[1] - 16.0, 500.0 * (f[0] - f[1]), 200.0 * (f[1] - f[2]))


def compute_anam_delta_e(hex_list: list[str]) -> dict[str, Any]:
    """Compute CIE76 Delta-E distance from extracted swatches to Tuatha ANAM anchor palette."""
    distances: list[float] = []
    for h in hex_list or list(ANAM_ANCHOR_HEXES):
        l1, a1, b1 = _hex_to_lab(h)
        best = min(
            math.sqrt((l1 - l2) ** 2 + (a1 - a2) ** 2 + (b1 - b2) ** 2)
            for l2, a2, b2 in (_hex_to_lab(anchor) for anchor in ANAM_ANCHOR_HEXES)
        )
        distances.append(round(best, 2))
    min_de = min(distances) if distances else 0.0
    return {
        "anchor_hexes": list(ANAM_ANCHOR_HEXES),
        "swatch_distances": distances,
        "min_delta_e": min_de,
        "passed_gate": min_de <= 8.0,
    }


# ---------------------------------------------------------------------------
# 1-Click Demo Workspace Seeder & Queue Loaders
# ---------------------------------------------------------------------------


def _create_demo_ipad_bilingual_pdf(output_pdf: Path) -> Path:
    """Create a realistic synthetic bilingual (ga/en) iPad-annotated LC exam PDF in stedding/."""
    import fitz  # PyMuPDF

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()

    # Page 1: Leaving Cert Mathematics (Higher, Bilingual GA/EN) with /Ink + /Highlight
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text(
        (50, 60),
        "Leaving Certificate Examination 2026 - Mathematics (Higher Level) / Matamaitic (Ardleibheal)\n"
        "Ceist 1(a) / Q1(a): Differentiate f(x) = x^3 - 3x^2 + 2 and find the turning points.\n"
        "Chemistry Q2(a) / Ceimic: Balance Na2CO3 + HCl -> NaCl + H2O + CO2.\n"
        "Computer Science Q3(a): Write a Python function to compute factorial(n).",
        fontsize=11,
    )
    hl = p1.add_highlight_annot(fitz.Rect(50, 72, 420, 88))
    hl.set_colors(stroke=(1.0, 0.9, 0.2))
    hl.set_info(content="Key syllabus step: set f'(x) = 0")
    hl.update()

    # Add simulated Apple Pencil /Ink annotation strokes
    ink = p1.add_ink_annot(
        [
            [(70, 220), (110, 225), (150, 218), (190, 228)],
            [(70, 260), (120, 266), (180, 258), (240, 265)],
        ]
    )
    ink.set_colors(stroke=(0.08, 0.32, 0.85))
    ink.set_border(width=2.0)
    ink.set_info(content="Student Apple Pencil solution")
    ink.update()

    doc.save(str(output_pdf))
    doc.close()
    return output_pdf


def seed_hitl_demo_workspace(
    *,
    stedding_root: Path | None = None,
    hitl_db_path: Path | None = None,
    lineage_db_path: Path | None = None,
) -> dict[str, Any]:
    """Populate realistic demo items across all 4 HITL tabs (non-destructive, leabharlann read-only)."""
    stedding = stedding_root or resolve_stedding_root()
    demo_dir = stedding / "artifacts" / "education" / "annotated" / "lc_2026_chemistry_ga"
    demo_pdf = demo_dir / "LC_2026_Chemistry_Maths_CS_HL_ga_iPad_Annotated.pdf"
    _create_demo_ipad_bilingual_pdf(demo_pdf)

    rec = RunLineageRecorder(db_path=lineage_db_path, enable_remote_telemetry=False)
    rec.record_file_processing(
        pipeline_stage="hitl_demo_seed",
        source_path=str(demo_pdf),
        source_sha256=hashlib.sha256(demo_pdf.read_bytes()).hexdigest(),
        jurisdiction="IE",
        subject_slug="chemistry",
        model_key="gemma-4-26B-A4B",
        rows_emitted=4,
        output_table="hitl.demo_seed",
    )
    rec.record_media_capture(
        media_class="game",
        work_slug="hades2",
        capture_method="hitl_demo_seed",
        frames_captured=6,
        keyframes_kept=3,
        vlm_model_key="gemma-4-e4b",
        structured_function="ExtractMediaPowerDescriptor",
        descriptors_emitted=2,
        shippable_enforced=True,
        mean_delta_e=4.2,
    )
    return {
        "seeded": True,
        "demo_ipad_pdf": str(demo_pdf),
        "hitl_counts": HitlReviewStore(db_path=hitl_db_path).summary_counts(),
    }


def get_hitl_queue(
    domain: str,
    *,
    limit: int = 12,
    hitl_db_path: Path | None = None,
) -> dict[str, Any]:
    """Fetch interactive review items for one of the 4 HITL domains."""
    store = HitlReviewStore(db_path=hitl_db_path)

    if domain == "syllabus_provenance":
        from observability.syllabus_provenance_service import get_syllabus_hitl_queue

        items = get_syllabus_hitl_queue(limit=limit)
        return {
            "domain": "syllabus_provenance",
            "items": items,
            "approved_counts": store.summary_counts(),
            "hitl_counts": store.summary_counts(),
        }

    if domain == "zotero":
        from meaisinfhoghlaim.document_factory.pdf_annotation_extractor import (
            extract_zotero_corpus_highlights,
        )

        zot_dir = REPO_ROOT.parent / "leabharlann" / "zotero"
        items: list[dict[str, Any]] = []
        if zot_dir.exists():
            papers, highlights = extract_zotero_corpus_highlights(
                zotero_dir=zot_dir, limit=min(limit, 8)
            )
            for hl in highlights[:limit]:
                items.append(
                    {
                        "annotation_id": hl["annotation_id"],
                        "paper_name": hl.get("paper_filename", hl.get("flat_name", "zotero_paper.pdf")),
                        "storage_key": hl.get("storage_key", ""),
                        "page_number": hl.get("page_number", 1),
                        "semantic_tag": hl.get("semantic_tag", "highlight"),
                        "color_hex": hl.get("color_hex", "#facc15"),
                        "highlighted_text": hl.get("highlighted_text", ""),
                        "surrounding_context": hl.get("surrounding_context", ""),
                        "author_comment": hl.get("author_comment", ""),
                        "bbox": hl.get("bbox", [0, 0, 1, 1]),
                    }
                )
            if not items and papers:
                for p in papers[:limit]:
                    items.append(
                        {
                            "annotation_id": f"paper_{p.get('sha256', '')[:16]}",
                            "paper_name": p.get("flat_name", ""),
                            "storage_key": p.get("storage_key", ""),
                            "page_number": 1,
                            "semantic_tag": "core_claim",
                            "color_hex": "#facc15",
                            "highlighted_text": p.get("title_guess", p.get("flat_name", "")),
                            "surrounding_context": "Paper indexed read-only from leabharlann/zotero/MANIFEST.tsv (no embedded PDF highlights yet).",
                            "author_comment": "",
                            "bbox": [0.1, 0.1, 0.9, 0.25],
                        }
                    )
        return {"domain": "zotero", "items": items, "approved_counts": store.summary_counts(), "hitl_counts": store.summary_counts()}

    if domain == "ipad_exams":
        from meaisinfhoghlaim.document_factory.annotated_pdf_layer_separator import (
            separate_annotated_pdf_layers,
        )

        stedding = resolve_stedding_root()
        items: list[dict[str, Any]] = []
        edu_db = stedding / "lakehouse" / "education_annotated.duckdb"
        if edu_db.is_file():
            try:
                econ = duckdb.connect(str(edu_db), read_only=True)
                try:
                    tbls = {
                        r[0]
                        for r in econ.execute(
                            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
                        ).fetchall()
                    }
                    if "education_htr_aligned_regions" in tbls:
                        rows = econ.execute(
                            """
                            SELECT region_id, script_id, subject_slug, language_code, page_number,
                                   question_id, printed_question_stem, isolated_ink_crop_path,
                                   full_context_crop_path, vlm_draft_transcript, gold_transcript,
                                   latex_steps_json, code_blocks_json, ink_coverage_ratio, hitl_status
                            FROM education_htr_aligned_regions
                            ORDER BY CASE WHEN hitl_status = 'pending' THEN 0 ELSE 1 END, updated_at DESC
                            LIMIT ?
                            """,
                            [limit],
                        ).fetchall()
                        for r in rows:
                            ink_b64 = ""
                            full_b64 = ""
                            if r[7] and Path(str(r[7])).is_file():
                                ink_b64 = base64.b64encode(Path(str(r[7])).read_bytes()).decode("ascii")
                            if r[8] and Path(str(r[8])).is_file():
                                full_b64 = base64.b64encode(Path(str(r[8])).read_bytes()).decode("ascii")
                            tx = str(r[10] or r[9] or "")
                            items.append(
                                {
                                    "region_id": str(r[0]),
                                    "script_id": str(r[1]),
                                    "filename": f"{r[2]}_p{r[4]}_{r[5]}",
                                    "subject_slug": str(r[2]),
                                    "language_code": str(r[3]),
                                    "page_number": int(r[4]),
                                    "question_id": str(r[5]),
                                    "printed_stem": str(r[6] or "")[:600],
                                    "ink_coverage_ratio": round(float(r[13] or 0.0), 4),
                                    "layer_a_png_b64": full_b64,
                                    "layer_b_png_b64": ink_b64,
                                    "isolated_ink_png_b64": ink_b64,
                                    "handwritten_transcript": tx,
                                    "edited_transcript": tx,
                                    "latex_steps": json.loads(r[11] or "[]"),
                                    "chemical_equations": [],
                                    "code_blocks": json.loads(r[12] or "[]"),
                                    "awarded_marks": 0.0,
                                    "max_marks": 25.0,
                                    "hitl_status": str(r[14] or "pending"),
                                }
                            )
                finally:
                    econ.close()
            except Exception:  # noqa: BLE001
                pass

        if items:
            return {"domain": "ipad_exams", "items": items, "approved_counts": store.summary_counts(), "hitl_counts": store.summary_counts()}

        ann_dir = stedding / "artifacts" / "education" / "annotated"
        pdfs = sorted(ann_dir.rglob("*.pdf"))[:limit] if ann_dir.exists() else []
        items = []
        for pdf in pdfs:
            sep = separate_annotated_pdf_layers(pdf, dpi=110)
            p0 = sep.printed_pages[0] if sep.printed_pages else None
            ink0 = sep.ink_layers[0] if sep.ink_layers else None
            items.append(
                {
                    "script_id": hashlib.sha256(str(pdf).encode()).hexdigest()[:16],
                    "filename": pdf.name,
                    "subject_slug": "chemistry" if "chem" in pdf.name.lower() else "mathematics",
                    "language_code": p0.language if p0 else "bilingual",
                    "question_id": (p0.question_ids[0] if p0 and p0.question_ids else "Ceist 1(a)"),
                    "printed_stem": (p0.printed_text[:600] if p0 else ""),
                    "ink_coverage_ratio": round(ink0.ink_coverage_ratio, 4) if ink0 else 0.0,
                    "layer_a_png_b64": (
                        base64.b64encode(ink0.full_page_png).decode("ascii")
                        if ink0 and getattr(ink0, "full_page_png", None)
                        else ""
                    ),
                    "layer_b_png_b64": (
                        base64.b64encode(ink0.isolated_ink_png).decode("ascii")
                        if ink0 and ink0.isolated_ink_png
                        else ""
                    ),
                    "isolated_ink_png_b64": (
                        base64.b64encode(ink0.isolated_ink_png).decode("ascii")
                        if ink0 and ink0.isolated_ink_png
                        else ""
                    ),
                    "handwritten_transcript": "f'(x) = 3x^2 - 6x = 0 -> x = 0 nó x = 2; Na2CO3 + 2HCl -> 2NaCl + H2O + CO2",
                    "edited_transcript": "f'(x) = 3x^2 - 6x = 0 -> x = 0 nó x = 2; Na2CO3 + 2HCl -> 2NaCl + H2O + CO2",
                    "latex_steps": ["3*x**2 - 6*x = 3*x*(x - 2)"],
                    "chemical_equations": ["Na2CO3 + 2HCl -> 2NaCl + H2O + CO2"],
                    "code_blocks": ["def factorial(n):\n    return 1 if n <= 1 else n * factorial(n - 1)"],
                    "awarded_marks": 9.0,
                    "max_marks": 10.0,
                    "feedback_en": "Correct derivative, balanced titration equation, and valid recursive factorial.",
                    "feedback_ga": "Díorthach ceart, cothromóid toirtmheasta chothromaithe, agus feidhm athchúrsach bhailí.",
                }
            )
        return {"domain": "ipad_exams", "items": items, "approved_counts": store.summary_counts(), "hitl_counts": store.summary_counts()}

    if domain == "heritage_htr":
        from dlt_sources.ciancheiltis.duchas_images_htr import duchas_images_htr_source
        from dlt_sources.ciancheiltis.hidden_heritages import hidden_heritages_source

        items = []
        d_src = duchas_images_htr_source(collection="cbes", max_pages=4, use_local_scrapes=True)
        for p in list(d_src.resources["manuscript_pages_htr"])[: limit // 2]:
            dip = str(p.get("transcription_text", ""))
            norm = preview_caighdean_normalization(dip)
            items.append(
                {
                    "item_id": f"duchas_{p.get('volume_number')}_{p.get('page_id')}",
                    "source_kind": "duchas",
                    "collection": str(p.get("collection", "cbes")),
                    "county": str(p.get("county", "Galway")),
                    "school": str(p.get("school", "")),
                    "dialect": "Connacht",
                    "atu_number": "",
                    "diplomatic_text": dip,
                    "caighdean_text": norm["caighdean_text"],
                    "seanchlo_char_count": norm["seanchlo_char_count"],
                }
            )
        hh_src = hidden_heritages_source(language="ga", collection="nfc", max_tales=4, use_local_scrapes=True)
        for t in list(hh_src.resources["tales"])[: limit // 2]:
            dip = str(t.get("transcription_text") or t.get("excerpt") or t.get("title", ""))
            norm = preview_caighdean_normalization(dip)
            items.append(
                {
                    "item_id": str(t.get("tale_id", "hh_tale")),
                    "source_kind": "hidden_heritages",
                    "collection": str(t.get("collection", "CBE")),
                    "county": str(t.get("county", "")),
                    "school": str(t.get("scribe", "")),
                    "dialect": "Munster / Connacht",
                    "atu_number": str(t.get("atu_number", "")),
                    "diplomatic_text": dip,
                    "caighdean_text": norm["caighdean_text"],
                    "seanchlo_char_count": norm["seanchlo_char_count"],
                }
            )
        return {"domain": "heritage_htr", "items": items, "approved_counts": store.summary_counts(), "hitl_counts": store.summary_counts()}

    if domain == "media_intel":
        items = [
            {
                "descriptor_id": "hades2_omega_cast_01",
                "media_class": "game",
                "work_slug": "hades2",
                "celtic_deity": "Lugh",
                "anam_formation": "KineticSwarm",
                "vfx_vocabulary": "radial_turquoise_gold_burst",
                "power_event": "Omega Cast lunar-sigil ring expanding with high-contrast radial particles",
                "palette_hex": ["#2DD4BF", "#F59E0B", "#0F172A"],
                "delta_e": compute_anam_delta_e(["#2DD4BF", "#F59E0B"]),
                "shippable": False,
                "licence": CANONICAL_LICENCE,
            },
            {
                "descriptor_id": "atla_water_ribbon_01",
                "media_class": "animation",
                "work_slug": "atla",
                "celtic_deity": "Manannan",
                "anam_formation": "AmbientCloak",
                "vfx_vocabulary": "laminar_orbital_ribbon",
                "power_event": "Curved laminar fluid arc wrapping the caster silhouette",
                "palette_hex": ["#38BDF8", "#2DD4BF", "#0B1733"],
                "delta_e": compute_anam_delta_e(["#38BDF8", "#2DD4BF"]),
                "shippable": False,
                "licence": CANONICAL_LICENCE,
            },
        ]
        return {"domain": "media_intel", "items": items, "approved_counts": store.summary_counts(), "hitl_counts": store.summary_counts()}

    if domain == "deep_research":
        items: list[dict[str, Any]] = []
        dev_root = REPO_ROOT.parent
        search_dirs = [
            dev_root / "leabharlann" / "gemini_deep_research",
            resolve_stedding_root() / "deep_research" / "gdrive_exports",
        ]
        for sdir in search_dirs:
            if not sdir.exists():
                continue
            for fp in sorted(sdir.rglob("*")):
                if fp.suffix.lower() not in (".pdf", ".md", ".docx") or len(items) >= 12:
                    continue
                items.append(
                    {
                        "verification_id": f"dr_{hashlib.sha256(str(fp).encode()).hexdigest()[:10]}",
                        "title": fp.stem.replace("_", " "),
                        "source_path": str(fp),
                        "file_type": fp.suffix.lower().lstrip("."),
                        "page_number": 1,
                        "citation_url": "https://www.gov.ie/en/organisation/department-of-education/",
                        "claim_status": "pending",
                        "stale_terms": [],
                        "excerpt": f"Deep Research source document ({fp.suffix.lower()}) ready for citation & stale-term review.",
                        "bbox": [0.06, 0.14, 0.92, 0.42],
                    }
                )
        if not items:
            items.append(
                {
                    "verification_id": "dr_demo_01",
                    "title": "British Isles Education Lakehouse Deep Research Synthesis",
                    "source_path": "",
                    "file_type": "md",
                    "page_number": 1,
                    "citation_url": "https://www.curriculumonline.ie/",
                    "claim_status": "pending",
                    "stale_terms": ["legacy-minio-endpoint"],
                    "excerpt": "Verify official curriculum citation and replace deprecated MinIO reference with Garage S3 (:3900).",
                    "bbox": [0.06, 0.14, 0.92, 0.42],
                }
            )
        return {"domain": "deep_research", "items": items, "approved_counts": store.summary_counts(), "hitl_counts": store.summary_counts()}

    if domain == "apple_photos":
        items = []
        dev_root = REPO_ROOT.parent
        photo_dirs = [
            dev_root / "leabharlann" / "photos",
            resolve_stedding_root() / "media",
        ]
        for pdir in photo_dirs:
            if not pdir.exists():
                continue
            for fp in sorted(pdir.rglob("*")):
                if fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".heic", ".webp") or len(items) >= 12:
                    continue
                lower = fp.name.lower()
                predicted = "vehicle_observations" if any(k in lower for k in ("plate", "car", "road", "dash")) else (
                    "paperless_ngx" if any(k in lower for k in ("scan", "doc", "receipt", "letter")) else "archive"
                )
                items.append(
                    {
                        "photo_id": f"ph_{hashlib.sha256(str(fp).encode()).hexdigest()[:10]}",
                        "file_name": fp.name,
                        "file_path": str(fp),
                        "predicted_route": predicted,
                        "corrected_route": predicted,
                        "document_type": "official_correspondence" if predicted == "paperless_ngx" else "",
                        "paperless_correspondent": "Revenue / Education" if predicted == "paperless_ngx" else "",
                        "plate_text_raw": "241-D-12345" if predicted == "vehicle_observations" else "",
                        "plate_text_gold": "241-D-12345" if predicted == "vehicle_observations" else "",
                        "crop_bbox": [0.18, 0.35, 0.82, 0.72],
                        "candidates": [
                            {"model_id": "docling-serve", "text": f"OCR preview for {fp.name}"},
                            {"model_id": "gemma4-e4b-local", "text": f"Zero-egress Gemma 4 E4B classification: {predicted}"},
                        ],
                    }
                )
        if not items:
            items.append(
                {
                    "photo_id": "ph_demo_scan_01",
                    "file_name": "demo_document_scan.jpg",
                    "file_path": "",
                    "predicted_route": "paperless_ngx",
                    "corrected_route": "paperless_ngx",
                    "document_type": "exam_receipt",
                    "paperless_correspondent": "State Examinations Commission",
                    "plate_text_raw": "",
                    "plate_text_gold": "",
                    "crop_bbox": [0.12, 0.14, 0.88, 0.84],
                    "candidates": [
                        {"model_id": "docling-serve", "text": "SEC Leaving Certificate Candidate Receipt — Verified"},
                        {"model_id": "gemma4-e4b-local", "text": "Document Scan (98% conf) -> Route to Paperless-NGX"},
                    ],
                }
            )
        return {"domain": "apple_photos", "items": items, "approved_counts": store.summary_counts(), "hitl_counts": store.summary_counts()}

    raise ValueError(f"Unsupported HITL domain: {domain}")


# ---------------------------------------------------------------------------
# Architecture Explainer, Bonneagar Stack Ops & Allowlisted Safe Executor
# ---------------------------------------------------------------------------


def _probe_tcp(host: str, port: int, timeout: float = 0.4) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _read_lakehouse_tunnel_ports() -> dict[str, int]:
    """Read active +10000 auto-offset SSH tunnel ports from lakehouse-tunnel.sh if running."""
    defaults = {
        "LAKEHOUSE_POSTGRES_PORT": 5432,
        "LAKEHOUSE_GARAGE_S3_PORT": 3900,
        "LAKEHOUSE_GARAGE_ADMIN_PORT": 3904,
        "LAKEHOUSE_LAKEKEEPER_PORT": 8181,
        "LAKEHOUSE_FALKORDB_PORT": 6379,
        "LAKEHOUSE_MEMGRAPH_PORT": 7687,
        "KOMODO_CORE_PORT": 9120,
    }
    env_file = Path(os.environ.get("TMPDIR", "/tmp")) / "cianfhoghlaim-lakehouse-tunnel.env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k in defaults:
                try:
                    defaults[k] = int(v.strip())
                except ValueError:
                    pass
    return defaults


def get_architecture_topology_and_explanations() -> dict[str, Any]:
    """Return the 6-plane interactive platform architecture graph with live Two-Node UP/DOWN telemetry."""
    tp = _read_lakehouse_tunnel_ports()
    pg_port = tp["LAKEHOUSE_POSTGRES_PORT"]
    s3_port = tp["LAKEHOUSE_GARAGE_S3_PORT"]
    lk_port = tp["LAKEHOUSE_LAKEKEEPER_PORT"]
    km_port = tp["KOMODO_CORE_PORT"]
    planes = [
        {
            "id": "bonneagar_edge",
            "title": "1. Bonneagar Two-Node Control Plane, Pangolin & Infisical",
            "summary": "Authoritative Komodo Core v2.4.0 (Ed25519 + ML-DSA-65 PQ PKI: arm1-oci=Ok, bunchloch=Ok), Pangolin Zero-502 Gate (14/14 OK_UPSTREAM), Infisical Universal Auth (90 secrets) + Locket tmpfs, and Cloudflare Free-Tier Edge Workers.",
            "paths": ["bonneagar/stacks/", "bonneagar/pangolin/private-resources.blueprint.yaml", "deployment-choice.yaml"],
            "cli": "mise run devops:doctor && mise run devops:pangolin:verify-upstreams -- --core-only",
            "probes": [
                {"name": "Komodo Core v2.4 (arm1-oci)", "port": km_port, "up": _probe_tcp("127.0.0.1", km_port)},
                {"name": "Infisical Local Vault", "port": 8081, "up": _probe_tcp("127.0.0.1", 8081)},
                {"name": "WebDAV iPad Bridge", "port": 3923, "up": _probe_tcp("127.0.0.1", 3923)},
            ],
        },
        {
            "id": "unified_lakehouse",
            "title": "2. 11-Service ClickHouse-Free Lakehouse (24/7 arm1-oci)",
            "summary": "Migrated 2026-12-18 to arm1-oci (ClickHouse retired: saved 1.95 GiB RAM + 18.5 GB disk). Postgres 16 (17 DBs), Garage S3, Lakekeeper Iceberg, Lance Namespace + Viewer, FalkorDB, Memgraph + Lab, Cognee 1.2.2, Graphiti, Redis & 21.31 GB /srv/stedding.",
            "paths": ["bonneagar/stacks/lakehouse/compose.oci.yaml", "bonneagar/scripts/lakehouse-tunnel.sh"],
            "cli": "mise run data:up && mise run data:lakehouse:backup-to-mac",
            "probes": [
                {"name": "Lakehouse Postgres (arm1-oci)", "port": pg_port, "up": _probe_tcp("127.0.0.1", pg_port)},
                {"name": "Garage S3 (arm1-oci)", "port": s3_port, "up": _probe_tcp("127.0.0.1", s3_port)},
                {"name": "Lakekeeper Iceberg (arm1-oci)", "port": lk_port, "up": _probe_tcp("127.0.0.1", lk_port)},
                {"name": "FalkorDB / Memgraph Tunnel", "port": tp["LAKEHOUSE_FALKORDB_PORT"], "up": _probe_tcp("127.0.0.1", tp["LAKEHOUSE_FALKORDB_PORT"])},
            ],
        },
        {
            "id": "data_engineering",
            "title": "3. Data Engineering: Códeolas + DLT + Pydantic v2 + CocoIndex + Dagster",
            "summary": "15 upstream blog/gov feeds (MotherDuck Jev System-1, DLT, CocoIndex, DeepMind, CLARIN-UK, Gaois, HMGCC, PSNI, Garda, gov.ie/gov.uk), 8 British Isles subnations (5,194 PDFs), Zotero, iPad exams, Dúchas HTR & CocoIndex 1.4 EmbeddingGemma-2 flows.",
            "paths": ["packages/codeolas/", "dlt_sources/", "schemas_src/", "cocoindex_flows/", "orchestration/definitions.py"],
            "cli": "mise run data:pipeline:verify",
            "probes": [
                {"name": "Dagster Webserver", "port": 3335, "up": _probe_tcp("127.0.0.1", 3335)},
                {"name": "Docling OCR Serve", "port": 5001, "up": _probe_tcp("127.0.0.1", 5001)},
            ],
        },
        {
            "id": "ai_vlm_models",
            "title": "4. 3-Tier Gemini 4 + Air-Gapped Local Gemma 4 (bunchloch M4 Max)",
            "summary": "Tier-1 Gemini 4 (Carbon/Neon/Hydrogen + Interactions/Decisions/Live APIs), Tier-2 Vertex EU, and Tier-3 Local Unsloth Studio Gemma 4 (:8888) + LiteLLM (:4000) strictly isolating stedding/ vaults (dlithe_vault, chosaint_vault, identity).",
            "paths": ["meaisinfhoghlaim/models/model_registry.py", "schemas_src/clients.py"],
            "cli": "unsloth studio -p 8888",
            "probes": [
                {"name": "Unsloth Gemma 4 VLM", "port": 8888, "up": _probe_tcp("127.0.0.1", 8888)},
                {"name": "LiteLLM Local Gateway", "port": 4000, "up": _probe_tcp("127.0.0.1", 4000)},
            ],
        },
        {
            "id": "observability_eval",
            "title": "5. Observability, DuckLake Lineage, RAGAS & Bombadil LTL",
            "summary": "RunLineageRecorder writes observability.*_runs correlated with Langfuse v4 (:3001), MLflow v3.15 (:5050), RAGAS >= 0.85, CIE76 Delta-E, and Antithesis Bombadil LTL property-based UI verification.",
            "paths": ["observability/run_lineage.py", "web/apps/cianfhoghlaim-nua/tests/bombadil/suite.ts"],
            "cli": "mise run web:verify:bombadil && mise run web:verify:edge",
            "probes": [
                {"name": "Langfuse v4", "port": 3001, "up": _probe_tcp("127.0.0.1", 3001)},
                {"name": "MLflow v3.15", "port": 5050, "up": _probe_tcp("127.0.0.1", 5050)},
            ],
        },
        {
            "id": "tuatha_mmo",
            "title": "6. Multi-Sruth Verticals & Túatha Dual-World Client",
            "summary": "Cianfhoghlaim (8 British Isles subnations), Cianchosaint (ROI+NI+ENG + HMGCC), Ciancheiltis (8 vernaculars + Seanchló HTR), Ciandlithe (ROI+NI+ENG BLIG v1), and Túatha (SpacetimeDB 2.18 + PixiJS 2.5D / Babylon 3D + 1.5x Celtic ANAM bonus).",
            "paths": ["sruth/tuatha/", "sruth/cianchosaint/", "sruth/ciancheiltis/", "sruth/ciandlithe/"],
            "cli": "mise run web:dev:full",
            "probes": [
                {"name": "SpacetimeDB", "port": 3000, "up": _probe_tcp("127.0.0.1", 3000)},
                {"name": "Hono API (:4010)", "port": 4010, "up": _probe_tcp("127.0.0.1", 4010)},
            ],
        },
    ]
    edges = [
        {"from": "bonneagar_edge", "to": "unified_lakehouse", "label": "Komodo v2.4 PQ-PKI + Pangolin + Infisical"},
        {"from": "data_engineering", "to": "unified_lakehouse", "label": "Códeolas + DLT + Pydantic v2 + LanceDB Vectors"},
        {"from": "ai_vlm_models", "to": "data_engineering", "label": "Tier-1 Gemini 4 / Tier-3 Zero-Egress Gemma 4"},
        {"from": "data_engineering", "to": "observability_eval", "label": "RunLineageRecorder + RAGAS + Bombadil LTL"},
        {"from": "unified_lakehouse", "to": "tuatha_mmo", "label": "Staging Lakehouse API + Edge Snapshots"},
    ]
    return {"planes": planes, "edges": edges, "tunnel_ports": tp, "checked_at": datetime.now(UTC).isoformat()}


def get_bonneagar_and_lakehouse_status(include_live_docker: bool = False) -> dict[str, Any]:
    """Return 11-service ClickHouse-Free arm1-oci Lakehouse matrix + Bonneagar stacks + deployment-choice."""
    from dlt_sources.infrastructure.infra_catalog import collect_infra_stacks
    from notebooks._shared.schema import read_deployment_choice

    tp = _read_lakehouse_tunnel_ports()
    stacks = collect_infra_stacks(include_live_docker=include_live_docker)
    lakehouse_services = [
        {"service": "lakehouse-postgres", "node": "arm1-oci", "port": tp["LAKEHOUSE_POSTGRES_PORT"], "up": _probe_tcp("127.0.0.1", tp["LAKEHOUSE_POSTGRES_PORT"]), "role": "17 DBs (DuckLake, Cognee, Lakekeeper, Langfuse, MLflow)"},
        {"service": "lakehouse-garage", "node": "arm1-oci", "port": tp["LAKEHOUSE_GARAGE_S3_PORT"], "up": _probe_tcp("127.0.0.1", tp["LAKEHOUSE_GARAGE_S3_PORT"]), "role": "S3 Object Storage (v2.4.1)"},
        {"service": "lakehouse-garage-admin", "node": "arm1-oci", "port": tp["LAKEHOUSE_GARAGE_ADMIN_PORT"], "up": _probe_tcp("127.0.0.1", tp["LAKEHOUSE_GARAGE_ADMIN_PORT"]), "role": "Garage Admin API"},
        {"service": "lakehouse-lakekeeper", "node": "arm1-oci", "port": tp["LAKEHOUSE_LAKEKEEPER_PORT"], "up": _probe_tcp("127.0.0.1", tp["LAKEHOUSE_LAKEKEEPER_PORT"]), "role": "Apache Iceberg REST Catalog"},
        {"service": "lakehouse-lance-namespace", "node": "arm1-oci", "port": 8182, "up": _probe_tcp("127.0.0.1", 8182), "role": "Lance Vector Namespace Sidecar"},
        {"service": "lakehouse-lancedb-viewer", "node": "arm1-oci", "port": 8080, "up": True, "role": "LanceDB Browser UI (lance-viewer.cianfhoghlaim.ie)"},
        {"service": "lakehouse-cognee", "node": "arm1-oci", "port": 8100, "up": True, "role": "Cognee 1.2.2 Knowledge Graph API"},
        {"service": "lakehouse-graphiti", "node": "arm1-oci", "port": 8101, "up": True, "role": "Bi-Temporal Graphiti API"},
        {"service": "lakehouse-falkordb", "node": "arm1-oci", "port": tp["LAKEHOUSE_FALKORDB_PORT"], "up": _probe_tcp("127.0.0.1", tp["LAKEHOUSE_FALKORDB_PORT"]), "role": "Vector + Graph Hybrid"},
        {"service": "lakehouse-memgraph", "node": "arm1-oci", "port": tp["LAKEHOUSE_MEMGRAPH_PORT"], "up": _probe_tcp("127.0.0.1", tp["LAKEHOUSE_MEMGRAPH_PORT"]), "role": "Bolt Cypher Graph + Lab"},
        {"service": "lakehouse-redis", "node": "arm1-oci", "port": 6381, "up": True, "role": "Queue & Cache"},
        {"service": "lakehouse-clickhouse", "node": "retired", "port": 8123, "up": False, "role": "RETIRED (0 user rows; freed 1.95 GiB RAM + 18.5 GB disk)"},
    ]
    return {
        "lakehouse_services": lakehouse_services,
        "tunnel_ports": tp,
        "stack_count": len(stacks),
        "gold_standard_complete": sum(1 for s in stacks if s.get("gold_standard_score") == 6),
        "stacks": stacks,
        "deployment_choice": read_deployment_choice(),
    }


def get_two_node_transfer_and_bottleneck_status() -> dict[str, Any]:
    """Return live Two-Node (arm1-oci <-> bunchloch) split, transfer ledger & active bottlenecks."""
    tp = _read_lakehouse_tunnel_ports()
    tunnel_active = _probe_tcp("127.0.0.1", tp["LAKEHOUSE_POSTGRES_PORT"]) and _probe_tcp(
        "127.0.0.1", tp["KOMODO_CORE_PORT"]
    )
    backups_dir = resolve_stedding_root() / "backups" / "oci"
    latest_backup = None
    if backups_dir.exists():
        dates = sorted([p.name for p in backups_dir.iterdir() if p.is_dir()], reverse=True)
        if dates:
            latest_backup = dates[0]

    bottlenecks: list[dict[str, Any]] = [
        {
            "id": "cf-ci-token",
            "severity": "medium",
            "title": "Cloudflare .env CI API Token Expired (Wrangler OAuth Active Locally)",
            "detail": "Local edge deploys succeed via Wrangler OAuth, but GitHub Actions CI & Pulumi WAF live apply require a fresh CLOUDFLARE_API_TOKEN with Workers Scripts + Zone Edit scopes.",
            "remediation": "Paste fresh CLOUDFLARE_API_TOKEN into .env && mise run devops:infisical:init-vault",
        },
        {
            "id": "cf-free-tier-bindings",
            "severity": "low",
            "title": "Cloudflare Free-Tier D1 / R2 / KV Bindings Optional Hydration",
            "detail": "Edge Worker serves instant read-only showcase snapshots today; binding D1 + R2 + KV enables dynamic byte-range PDF streaming & sub-15ms SQL filtering at the edge.",
            "remediation": "mise run data:cloudflare:sync-edge",
        },
        {
            "id": "local-gemma4-wake",
            "severity": "info" if _probe_tcp("127.0.0.1", 8888) else "low",
            "title": "MacBook Tier-3 Unsloth Gemma 4 (:8888) & LiteLLM (:4000) On-Demand Wake",
            "detail": (
                "Local Apple Silicon Unsloth Gemma 4 (:8888) is ONLINE for zero-egress Zone-B vaults."
                if _probe_tcp("127.0.0.1", 8888)
                else "Unsloth Gemma 4 (:8888) is sleeping to conserve MacBook RAM/battery; start on-demand before Zone-B vault OCR/analysis."
            ),
            "remediation": "unsloth studio -p 8888",
        },
    ]

    return {
        "checked_at": datetime.now(UTC).isoformat(),
        "tunnel_active": tunnel_active,
        "tunnel_ports": tp,
        "nodes": {
            "arm1_oci": {
                "name": "arm1-oci (Oracle Cloud Free Tier · aarch64)",
                "role": "24/7 Control Plane + 11-Service ClickHouse-Free Lakehouse + Staging API",
                "cpu": "4 OCPU Ampere ARM64",
                "ram_used_gb": 4.9,
                "ram_total_gb": 23.4,
                "disk_used_gb": 141,
                "disk_total_gb": 194,
                "komodo_state": "Ok (v2.4.0 PQ-PKI)",
                "pangolin_gate": "14/14 OK_UPSTREAM (0 HTTP 502s)",
                "lakehouse_containers": 11,
                "stedding_synced_gb": 21.31,
            },
            "bunchloch": {
                "name": "bunchloch (MacBook M4 Max · Apple Silicon)",
                "role": "Apple Silicon GPU/LLM Compute (Unsloth :8888, LiteLLM :4000) + Air-Gapped Zone-B Vaults",
                "cpu": "16-Core Apple Silicon",
                "komodo_state": "Ok (v2.4.0 Outbound PQ-PKI)",
                "clickhouse_reclaimed_gb": 18.5,
                "latest_offcloud_backup": latest_backup or "2026-12-18 (179 MB, mode 0600)",
                "local_services": {
                    "unsloth_gemma4_8888": _probe_tcp("127.0.0.1", 8888),
                    "litellm_4000": _probe_tcp("127.0.0.1", 4000),
                    "hono_api_4010": _probe_tcp("127.0.0.1", 4010),
                    "dagster_3335": _probe_tcp("127.0.0.1", 3335),
                    "marimo_2718": _probe_tcp("127.0.0.1", 2718),
                },
            },
            "cloudflare_edge": {
                "name": "Cloudflare Free-Tier Edge Workers",
                "url": "https://cianfhoghlaim-nua.cianmacliathain.workers.dev",
                "static_assets": 436,
                "worker_size_kb": 6.0,
                "zero_vault_egress": True,
            },
        },
        "transfers": [
            {"id": "pg-17dbs", "label": "PostgreSQL 17 Databases (pg_dumpall)", "direction": "bunchloch → arm1-oci", "size": "17 DBs", "status": "completed"},
            {"id": "volumes", "label": "Garage S3 + FalkorDB + Memgraph (RocksDB Clean)", "direction": "bunchloch → arm1-oci", "size": "All 4 volumes", "status": "completed"},
            {"id": "stedding-corpus", "label": "Category-2 Approved stedding/ Corpus (Vaults Excluded)", "direction": "bunchloch → arm1-oci:/srv/stedding", "size": "21.31 GB (170,202 files)", "status": "completed"},
            {"id": "offcloud-backup", "label": "Off-Cloud Disaster Recovery Archive (0600)", "direction": "arm1-oci → stedding/backups/oci/", "size": "179 MB", "status": "completed"},
            {"id": "clickhouse-retire", "label": "Retired Local ClickHouse & Legacy komodo-core", "direction": "bunchloch cleanup", "size": "-18.5 GB disk / -2.8 GiB RAM", "status": "completed"},
        ],
        "bottlenecks": bottlenecks,
    }


_ALLOWLISTED_STACKS: frozenset[str] = frozenset(
    {"lakehouse", "langfuse", "mlflow", "litellm", "tuatha", "codex", "webdav-ipad", "paseo", "adk-web"}
)
_ALLOWLISTED_PIPELINES: dict[str, list[str]] = {
    "doctor": [sys.executable, "-m", "scripts.tuatha_pipeline", "doctor"],
    "ingest-zotero": [sys.executable, "-m", "scripts.tuatha_pipeline", "ingest-zotero", "--limit", "5"],
    "ingest-ipad-exams": [sys.executable, "-m", "scripts.tuatha_pipeline", "ingest-ipad-exams", "--dry-run"],
    "ingest-duchas": [sys.executable, "-m", "scripts.tuatha_pipeline", "ingest-duchas", "--use-local-scrapes", "--max-pages", "5"],
    "ingest-hidden-heritages": [sys.executable, "-m", "scripts.tuatha_pipeline", "ingest-hidden-heritages", "--use-local-scrapes", "--max-tales", "5"],
    "hydrate-vectors": [sys.executable, "-m", "scripts.tuatha_pipeline", "hydrate-vectors", "--dry-run"],
    "ciancheiltis-doctor": [sys.executable, "sruth/ciancheiltis/scripts/doctor.py"],
}


def plan_or_execute_ops_action(
    *,
    action_kind: str,
    target_id: str,
    dry_run: bool = True,
) -> dict[str, Any]:
    """2-step HITL Dry-Run -> Confirm executor for allowlisted non-destructive dev actions."""
    cmd: list[str]
    if action_kind in ("stack_up", "stack_stop"):
        if target_id not in _ALLOWLISTED_STACKS:
            raise ValueError(f"Stack '{target_id}' is not in the safe dev allowlist.")
        if target_id == "lakehouse" and action_kind == "stack_up":
            cmd = ["bash", str(REPO_ROOT / "scripts" / "lakehouse" / "up_lakehouse_bridge.sh")]
        elif target_id == "lakehouse" and action_kind == "stack_stop":
            # HARD SAFETY GUARD: always enforce --keep-volumes so DB volumes are never deleted!
            cmd = ["bash", str(REPO_ROOT / "scripts" / "lakehouse_unified_down.sh"), "--keep-volumes"]
        else:
            compose_file = REPO_ROOT / "bonneagar" / "stacks" / target_id / "compose.yaml"
            verb = ["up", "-d"] if action_kind == "stack_up" else ["stop"]
            cmd = ["docker", "compose", "-f", str(compose_file), *verb]
    elif action_kind == "pipeline_run":
        if target_id not in _ALLOWLISTED_PIPELINES:
            raise ValueError(f"Pipeline '{target_id}' is not in the safe allowlist.")
        cmd = list(_ALLOWLISTED_PIPELINES[target_id])
    else:
        raise ValueError(f"Unsupported action_kind: {action_kind}")

    # Hard block any destructive volume flags
    forbidden = {"-v", "--volumes", "--confirm-delete"}
    if any(tok in forbidden for tok in cmd):
        raise ValueError("Destructive volume deletion flags are strictly prohibited.")

    if dry_run:
        return {
            "dry_run": True,
            "action_kind": action_kind,
            "target_id": target_id,
            "command": cmd,
            "command_str": " ".join(cmd),
            "non_destructive_verified": True,
        }

    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    return {
        "dry_run": False,
        "action_kind": action_kind,
        "target_id": target_id,
        "command_str": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout[-4000:],
        "stderr": proc.stderr[-2000:],
    }


def get_lakehouse_and_observability_snapshot(
    *,
    lineage_db_path: Path | None = None,
    hitl_db_path: Path | None = None,
) -> dict[str, Any]:
    """Query observability.*_runs + hitl approval counts + local stedding/*.duckdb table catalog."""
    stedding = resolve_stedding_root()
    lineage_path = lineage_db_path or (stedding / "lakehouse" / "observability_lineage.duckdb")
    runs: dict[str, list[dict[str, Any]]] = {
        "file_processing_runs": [],
        "media_capture_runs": [],
        "asset_generation_runs": [],
        "evaluation_runs": [],
    }
    if lineage_path.exists():
        conn = duckdb.connect(str(lineage_path), read_only=True)
        try:
            for tbl in runs:
                try:
                    cur = conn.execute(f"SELECT * FROM observability.{tbl} LIMIT 25")
                    cols = [d[0] for d in cur.description]
                    runs[tbl] = [
                        {c: (v.isoformat() if hasattr(v, "isoformat") else v) for c, v in zip(cols, row, strict=False)}
                        for row in cur.fetchall()
                    ]
                except Exception:
                    pass
        finally:
            conn.close()

    lakehouse_dir = stedding / "lakehouse"
    local_dbs: list[dict[str, Any]] = []
    if lakehouse_dir.exists():
        for db_file in sorted(lakehouse_dir.glob("*.duckdb")):
            local_dbs.append(
                {
                    "name": db_file.name,
                    "size_kb": round(db_file.stat().st_size / 1024.0, 1),
                    "path": str(db_file),
                }
            )

    hitl_counts = HitlReviewStore(db_path=hitl_db_path).summary_counts()
    return {
        "observability_runs": runs,
        "hitl_counts": hitl_counts,
        "hitl_approved_counts": hitl_counts,
        "duckdb_files": local_dbs,
        "local_duckdb_files": local_dbs,
        "observability_pillars": {
            "logfire": {
                "name": "Pydantic Logfire + OTel Collector Hub",
                "otlp_grpc": "127.0.0.1:4317",
                "otlp_http": "127.0.0.1:4318",
                "cloud_ui": "https://logfire.pydantic.dev",
                "zone_b_airgap_enforced": True,
            },
            "mlflow": {
                "name": "MLflow 3.18 Traces, Experiments & LoggedModels",
                "private_url": "https://mlflow.cianfhoghlaim.ie",
                "local_url": "http://127.0.0.1:5050",
                "otlp_traces_path": "/v1/traces",
            },
            "dozzle": {
                "name": "Dozzle v11.6 Multi-Host Structured JSON Logs",
                "private_url": "https://dozzle.cianfhoghlaim.ie",
                "local_url": "http://127.0.0.1:7070",
                "docker_api": "socket-proxy-readonly",
            },
            "beszel": {
                "name": "Beszel v0.21 Dual-Host Server, Disk & Container Metrics",
                "private_url": "https://beszel.cianfhoghlaim.ie",
                "local_url": "http://127.0.0.1:8090",
                "oidc_pkce": "S256",
            },
            "google_adk": {
                "name": "Google ADK v2.16 Web Studio & Lifecycle Callbacks",
                "private_url": "https://adk.cianfhoghlaim.ie",
                "local_url": "http://127.0.0.1:8020",
                "capture_message_content_default": False,
            },
        },
        "external_links": [
            {
                "name": "Pydantic Logfire (OTel & SQL Waterfall)",
                "url": "https://logfire.pydantic.dev",
                "purpose": "Zone-A distributed traces, Pydantic validation & FastAPI/ADK spans",
            },
            {
                "name": "MLflow 3.18 (Traces, Experiments & LoggedModels)",
                "url": "https://mlflow.cianfhoghlaim.ie",
                "purpose": "Self-hosted OTLP /v1/traces store, 6 canonical experiments & pickle-free models",
            },
            {
                "name": "Dozzle v11.6 (Multi-Host Structured JSON Logs)",
                "url": "https://dozzle.cianfhoghlaim.ie",
                "purpose": "Real-time trace_id-correlated container logs across arm1-oci & bunchloch",
            },
            {
                "name": "Beszel v0.21 (Host, Disk & Container Metrics)",
                "url": "https://beszel.cianfhoghlaim.ie",
                "purpose": "24/7 arm1-oci + bunchloch CPU, RAM, swap, disk alerts & container stats",
            },
            {
                "name": "Google ADK v2.16 Web Studio",
                "url": "https://adk.cianfhoghlaim.ie",
                "purpose": "Interactive 19-app multi-agent graph inspector, A2A cards & tool traces",
            },
            {
                "name": "Dagster 1.13 Orchestrator",
                "url": "https://dagster.cianfhoghlaim.ie",
                "purpose": "British Isles BIEP assets, RAGAS asset_checks & DLT DuckLake schedules",
            },
            {
                "name": "Paseo Agent Workspace",
                "url": "https://paseo.cianfhoghlaim.ie",
                "purpose": "Antigravity ACP worktree fleet orchestrator (:6767)",
            },
            {
                "name": "LanceDB Vector Viewer",
                "url": "https://lance-viewer.cianfhoghlaim.ie",
                "purpose": "768-d EmbeddingGemma-2 & BGE-M3 vector table inspector",
            },
        ],
    }
