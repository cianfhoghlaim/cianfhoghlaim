"""Offline Cryptocurrency & Threat-to-Life IOC Preservation Extractor (`sruth/ciandlithe`).

100% offline, read-only pattern extractor for `CRIMINAL_HOLD` / safety-hold cases
(e.g., `eric_employer_breach`, `belfast_earlscourt_deposit_lockout_psni`, `willow_park_case`).
Extracts candidate BTC, ETH/EVM, TXID (context-anchored 64-hex), and exchange mentions
from local DuckDB artifacts/emails/spans/IG DMs into
`ciandlithe_private.case_crypto_threat_iocs` with:
  - `track_isolation = "CRIMINAL_HOLD"`
  - `safety_hold = TRUE`
  - ZERO external blockchain/API lookups.
"""
from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

_BTC_BECH32_RE = re.compile(r"\bbc1[ac-hj-np-z02-9]{25,62}\b")
_BTC_LEGACY_RE = re.compile(r"\b[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b")
_ETH_ADDR_RE = re.compile(r"\b0x[a-fA-F0-9]{40}\b")
_TXID_CONTEXT_RE = re.compile(
    r"(?:tx|txid|transaction|hash|transfer)[^\n]{0,24}\b([a-fA-F0-9]{64})\b",
    re.IGNORECASE,
)
_CRYPTO_CONTEXT_RE = re.compile(
    r"\b(?:btc|bitcoin|eth|ethereum|usdt|usdc|solana|crypto|wallet|binance|coinbase|kraken|metamask|ledger|trezor|ransom|threat)\b",
    re.IGNORECASE,
)
_EXCHANGE_RE = re.compile(
    r"\b(?:binance|coinbase|kraken|bitstamp|kucoin|okx|revolut|metamask|trust wallet|ledger|trezor)\b",
    re.IGNORECASE,
)


def init_crypto_ioc_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_private")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_crypto_threat_iocs (
            ioc_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            source_table VARCHAR NOT NULL,
            source_record_id VARCHAR NOT NULL,
            ioc_kind VARCHAR NOT NULL,
            ioc_value VARCHAR NOT NULL,
            track_isolation VARCHAR NOT NULL,
            safety_hold BOOLEAN NOT NULL,
            context_excerpt VARCHAR NOT NULL,
            recorded_at_utc VARCHAR NOT NULL
        )
        """
    )


def extract_iocs_from_text(text: str) -> list[tuple[str, str]]:
    """Return `(ioc_kind, ioc_value)` tuples strictly offline."""
    if not text or not _CRYPTO_CONTEXT_RE.search(text):
        return []
    found: set[tuple[str, str]] = set()
    for m in _BTC_BECH32_RE.finditer(text):
        found.add(("BTC_BECH32", m.group(0)))
    for m in _BTC_LEGACY_RE.finditer(text):
        found.add(("BTC_BASE58", m.group(0)))
    for m in _ETH_ADDR_RE.finditer(text):
        found.add(("ETH_EVM_ADDRESS", m.group(0)))
    for m in _TXID_CONTEXT_RE.finditer(text):
        found.add(("TXID_64HEX", m.group(1)))
    for m in _EXCHANGE_RE.finditer(text):
        found.add(("EXCHANGE_MENTION", m.group(0).lower()))
    return sorted(found)


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def extract_crypto_threat_iocs(db_path: Path) -> dict[str, Any]:
    """Scan local vault tables offline and persist quarantined `CRIMINAL_HOLD` crypto IOCs."""
    con = duckdb.connect(str(db_path))
    init_crypto_ioc_schema(con)
    now_iso = datetime.now(UTC).isoformat()
    inserted = 0
    by_kind: dict[str, int] = {}

    def _record(case_id: str, src_tbl: str, src_id: str, text: str) -> None:
        nonlocal inserted
        hits = extract_iocs_from_text(text)
        for kind, val in hits:
            ioc_id = f"cioc_{hashlib.sha256(f'{case_id}::{kind}::{val}'.encode('utf-8')).hexdigest()[:16]}"
            con.execute(
                """
                INSERT OR REPLACE INTO ciandlithe_private.case_crypto_threat_iocs
                (ioc_id, case_id, source_table, source_record_id, ioc_kind, ioc_value,
                 track_isolation, safety_hold, context_excerpt, recorded_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, 'CRIMINAL_HOLD', TRUE, ?, ?)
                """,
                [ioc_id, case_id, src_tbl, src_id, kind, val, (text or "")[:240], now_iso],
            )
            inserted += 1
            by_kind[kind] = by_kind.get(kind, 0) + 1

    try:
        if _table_exists(con, "ciandlithe_private", "case_email_chronology"):
            for cid, tid, subj, body in con.execute(
                "SELECT case_id, turn_id, raw_subject, body_excerpt FROM ciandlithe_private.case_email_chronology"
            ).fetchall():
                _record(str(cid), "case_email_chronology", str(tid), f"{subj}\n{body}")

        if _table_exists(con, "ciandlithe_private", "case_multimodal_spans"):
            for cid, sid, txt in con.execute(
                "SELECT case_id, span_id, text_content FROM ciandlithe_private.case_multimodal_spans "
                "WHERE text_content IS NOT NULL AND length(text_content) >= 20"
            ).fetchall():
                if _CRYPTO_CONTEXT_RE.search(str(txt)):
                    _record(str(cid), "case_multimodal_spans", str(sid), str(txt))

        if _table_exists(con, "ciandlithe_private", "case_gdocs_sections"):
            for sid, title, body, cases_j in con.execute(
                "SELECT section_id, heading_title, body_excerpt, matched_case_ids_json FROM ciandlithe_private.case_gdocs_sections"
            ).fetchall():
                import json

                cids = json.loads(cases_j) if cases_j else ["eric_employer_breach"]
                cid = str(cids[0]) if cids else "eric_employer_breach"
                _record(cid, "case_gdocs_sections", str(sid), f"{title}\n{body}")

        if _table_exists(con, "ciandlithe_private_instagram", "ig_dm_messages"):
            for mpk, content in con.execute(
                "SELECT message_pk, content_text FROM ciandlithe_private_instagram.ig_dm_messages"
            ).fetchall():
                _record("eric_employer_breach", "ig_dm_messages", str(mpk), str(content))

        return {
            "ok": True,
            "iocs_persisted": inserted,
            "by_kind": by_kind,
            "track_isolation": "CRIMINAL_HOLD",
            "safety_hold": True,
            "zero_external_blockchain_calls": True,
        }
    finally:
        con.close()


__all__ = [
    "extract_crypto_threat_iocs",
    "extract_iocs_from_text",
    "init_crypto_ioc_schema",
]
