# CIANCHOSAINT — Durable local intranet SQLite WAL store for 5x5x5 NIM intelligence
# grading, officer shift handovers, and live offline Stroom structured event queries.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""SQLite WAL-backed durable store eliminating volatile in-memory state loss on shift handover."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

NIM_SOURCE_GRADES: frozenset[str] = frozenset({"A", "B", "C", "D", "E"})
NIM_INFO_GRADES: frozenset[str] = frozenset({"1", "2", "3", "4", "5"})
NIM_HANDLING_CODES: frozenset[str] = frozenset({"1", "2", "3", "4", "5"})


class DurableIntranetCaseStore:
    """Thread-safe SQLite WAL store for 5x5x5 NIM dossiers, shift handovers & Stroom events.

    Pass a filesystem path (e.g. `stedding/chosaint_vault/intranet_cases.sqlite3`) so state
    survives process restarts across 12-hour policing shifts on an air-gapped intranet.
    """

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._db_path = str(db_path)
        self._lock = threading.Lock()
        self._mem_conn: sqlite3.Connection | None = None
        if self._db_path != ":memory:":
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        if self._db_path == ":memory:":
            if self._mem_conn is None:
                self._mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
                self._mem_conn.row_factory = sqlite3.Row
            return self._mem_conn
        conn = sqlite3.connect(self._db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS nim_records (
                        record_id TEXT PRIMARY KEY,
                        case_ref TEXT NOT NULL,
                        agency TEXT NOT NULL,
                        jurisdiction TEXT NOT NULL,
                        clearance_scope TEXT NOT NULL,
                        source_reliability TEXT NOT NULL,
                        info_intelligence TEXT NOT NULL,
                        handling_code TEXT NOT NULL,
                        summary TEXT NOT NULL,
                        assigned_shift TEXT NOT NULL,
                        handover_notes TEXT NOT NULL DEFAULT '',
                        sha256_manifest TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_nim_case_ref ON nim_records(case_ref);
                    CREATE INDEX IF NOT EXISTS idx_nim_shift ON nim_records(assigned_shift);

                    CREATE TABLE IF NOT EXISTS stroom_events (
                        event_id TEXT PRIMARY KEY,
                        source_id TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        severity TEXT NOT NULL,
                        jurisdiction TEXT NOT NULL,
                        message TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        event_sha256 TEXT NOT NULL,
                        recorded_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_stroom_source ON stroom_events(source_id);
                    CREATE INDEX IF NOT EXISTS idx_stroom_type ON stroom_events(event_type);
                    """
                )
                conn.commit()
            finally:
                if self._db_path != ":memory:":
                    conn.close()

    def record_nim_entry(
        self,
        *,
        case_ref: str,
        agency: str,
        jurisdiction: str,
        source_reliability: str,
        info_intelligence: str,
        handling_code: str,
        summary: str,
        assigned_shift: str,
        clearance_scope: str = "INTERNAL",
        handover_notes: str = "",
        evidence_hashes: list[str] | None = None,
    ) -> dict[str, Any]:
        """Persist a 5x5x5 National Intelligence Model (NIM) / Garda handling entry."""
        src = source_reliability.strip().upper()
        info = str(info_intelligence).strip()
        hcode = str(handling_code).strip()
        if src not in NIM_SOURCE_GRADES:
            raise ValueError(f"Invalid source_reliability={src!r}; expected A..E")
        if info not in NIM_INFO_GRADES:
            raise ValueError(f"Invalid info_intelligence={info!r}; expected 1..5")
        if hcode not in NIM_HANDLING_CODES:
            raise ValueError(f"Invalid handling_code={hcode!r}; expected 1..5")

        now = datetime.now(UTC).isoformat()
        rec_id = f"nim_{uuid.uuid4().hex[:12]}"
        manifest_payload = json.dumps(
            {
                "case_ref": case_ref,
                "agency": agency,
                "jurisdiction": jurisdiction.upper(),
                "nim_grade": f"{src}{info}{hcode}",
                "evidence_hashes": sorted(evidence_hashes or []),
                "summary": summary,
            },
            sort_keys=True,
        )
        manifest_sha = hashlib.sha256(manifest_payload.encode("utf-8")).hexdigest()

        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO nim_records (
                        record_id, case_ref, agency, jurisdiction, clearance_scope,
                        source_reliability, info_intelligence, handling_code,
                        summary, assigned_shift, handover_notes, sha256_manifest,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rec_id,
                        case_ref,
                        agency.lower(),
                        jurisdiction.upper(),
                        clearance_scope.upper(),
                        src,
                        info,
                        hcode,
                        summary,
                        assigned_shift,
                        handover_notes,
                        manifest_sha,
                        now,
                        now,
                    ),
                )
                conn.commit()
            finally:
                if self._db_path != ":memory:":
                    conn.close()

        return {
            "record_id": rec_id,
            "case_ref": case_ref,
            "agency": agency.lower(),
            "jurisdiction": jurisdiction.upper(),
            "clearance_scope": clearance_scope.upper(),
            "nim_grade": f"{src}{info}{hcode}",
            "assigned_shift": assigned_shift,
            "handover_notes": handover_notes,
            "sha256_manifest": manifest_sha,
            "created_at": now,
        }

    def list_shift_handover(
        self,
        *,
        assigned_shift: str | None = None,
        case_ref: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Retrieve persisted NIM shift-handover entries using parameterized SQL."""
        clauses: list[str] = []
        params: list[Any] = []
        if assigned_shift:
            clauses.append("assigned_shift = ?")
            params.append(assigned_shift)
        if case_ref:
            clauses.append("case_ref = ?")
            params.append(case_ref)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(max(1, min(int(limit), 500)))

        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    f"SELECT * FROM nim_records {where} ORDER BY created_at DESC LIMIT ?",
                    params,
                ).fetchall()
            finally:
                if self._db_path != ":memory:":
                    conn.close()

        results: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["nim_grade"] = f"{d['source_reliability']}{d['info_intelligence']}{d['handling_code']}"
            results.append(d)
        return results

    def ingest_stroom_event(
        self,
        *,
        source_id: str,
        event_type: str,
        message: str,
        severity: str = "INFO",
        jurisdiction: str = "BI_SHARED",
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Insert a structured event into the offline Stroom SQLite sink."""
        event_id = f"stroom_{uuid.uuid4().hex[:12]}"
        now = datetime.now(UTC).isoformat()
        payload_str = json.dumps(payload or {}, sort_keys=True)
        sha = hashlib.sha256(f"{event_id}|{source_id}|{event_type}|{message}|{payload_str}".encode()).hexdigest()

        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO stroom_events (
                        event_id, source_id, event_type, severity, jurisdiction,
                        message, payload_json, event_sha256, recorded_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event_id,
                        source_id,
                        event_type,
                        severity.upper(),
                        jurisdiction.upper(),
                        message,
                        payload_str,
                        sha,
                        now,
                    ),
                )
                conn.commit()
            finally:
                if self._db_path != ":memory:":
                    conn.close()

        return {
            "event_id": event_id,
            "source_id": source_id,
            "event_type": event_type,
            "severity": severity.upper(),
            "event_sha256": sha,
            "recorded_at": now,
        }

    def query_stroom_events(
        self,
        *,
        query: str = "",
        source_id: str | None = None,
        event_type: str | None = None,
        page_size: int = 100,
    ) -> list[dict[str, Any]]:
        """Query offline Stroom events with parameterized substring & filter matching."""
        clauses: list[str] = []
        params: list[Any] = []
        if source_id:
            clauses.append("source_id = ?")
            params.append(source_id)
        if event_type:
            clauses.append("event_type = ?")
            params.append(event_type)
        q = query.strip()
        if q and q != "*":
            clauses.append("(LOWER(message) LIKE ? OR LOWER(payload_json) LIKE ?)")
            like = f"%{q.lower()}%"
            params.extend([like, like])

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(max(1, min(int(page_size), 1000)))

        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    f"SELECT * FROM stroom_events {where} ORDER BY recorded_at DESC LIMIT ?",
                    params,
                ).fetchall()
            finally:
                if self._db_path != ":memory:":
                    conn.close()

        return [
            {
                "event_id": r["event_id"],
                "source_id": r["source_id"],
                "event_type": r["event_type"],
                "severity": r["severity"],
                "jurisdiction": r["jurisdiction"],
                "message": r["message"],
                "payload": json.loads(r["payload_json"]),
                "event_sha256": r["event_sha256"],
                "recorded_at": r["recorded_at"],
            }
            for r in rows
        ]


__all__ = [
    "DurableIntranetCaseStore",
    "NIM_HANDLING_CODES",
    "NIM_INFO_GRADES",
    "NIM_SOURCE_GRADES",
]
