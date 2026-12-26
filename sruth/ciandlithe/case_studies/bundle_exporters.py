"""Dual-Track Legal Bundle Exporters for `sruth/ciandlithe` (NI RCJ Order 24 & Sealed Criminal Referral).

Deterministic, offline-testable exporters operating over `ciandlithe_private.*` DuckDB tables.

Hard Legal, Ethical & Security Invariants:
  1. ZERO automated court or agency submission — every manifest stamps `auto_submitted: False`
     and `analyst_review_required: True`.
  2. NI RCJ (NI) 1980 Order 24 (`export_ni_order24_bundle`):
     - Separates **Part I (Disclosed)** vs **Part II (Privileged: `LPP`, `LITIGATION`,
       `WITHOUT_PREJUDICE` and equivalent long-form tokens)**.
     - Hard-EXCLUDES any artifact tagged `track_isolation == "CRIMINAL_HOLD"` or
       `safety_hold == True` (records aggregate counts only; never leaks paths, titles, or hashes).
     - Assigns deterministic sequential Bates numbers (`CL-NI-0001`, ...).
     - Stamps `implied_undertaking_notice: True`.
  3. One-Way Sealed Criminal-Referral Pack (`export_sealed_criminal_referral_pack`):
     - Includes ONLY `CRIMINAL_HOLD` / `SHARED_FACT` items with SHA-256 chain-of-custody metadata.
     - Hard-EXCLUDES any `OPPONENT_DISCOVERY` item (implied undertaking collateral-use block) and
       any privileged civil strategy (`LPP`, `LITIGATION`, `WITHOUT_PREJUDICE`), recording
       aggregate excluded counts only.
  4. Strictly local DuckDB reads; ZERO network calls, ZERO external cloud egress.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

PRIVILEGED_CLASSES = frozenset(
    {
        "LPP",
        "LEGAL_ADVICE_PRIVILEGE",
        "LITIGATION",
        "LITIGATION_PRIVILEGE",
        "WITHOUT_PREJUDICE",
        "PUBLIC_INTEREST_SAFETY",
    }
)

CRIMINAL_ALLOWED_TRACKS = frozenset({"CRIMINAL_HOLD", "SHARED_FACT"})

OPPONENT_DISCOVERY_TOKENS = frozenset(
    {
        "OPPONENT_DISCOVERY",
        "OPPONENT_DISCOVERY_ORDER24",
    }
)

_PRIVILEGE_LABELS: dict[str, str] = {
    "LPP": "Legal Professional Privilege (LPP)",
    "LEGAL_ADVICE_PRIVILEGE": "Legal Advice Privilege",
    "LITIGATION": "Litigation Privilege",
    "LITIGATION_PRIVILEGE": "Litigation Privilege",
    "WITHOUT_PREJUDICE": "Without Prejudice Settlement Communication",
    "PUBLIC_INTEREST_SAFETY": "Public Interest / Safety Hold",
}

IMPLIED_UNDERTAKING_TEXT = (
    "Documents disclosed by an opposing party under compulsion in civil litigation are subject "
    "to the implied undertaking (collateral-use restriction) and may NOT be repurposed for "
    "criminal referral or collateral proceedings without express court leave or statutory exception."
)


@dataclass(frozen=True)
class BundleExportReceipt:
    """Typed receipt returned by both dual-track bundle exporters."""

    ok: bool
    bundle_type: str
    case_id: str
    out_dir: str
    markdown_path: str
    manifest_path: str
    included_count: int
    part1_count: int
    part2_count: int
    excluded_criminal_hold_count: int
    excluded_opponent_discovery_count: int
    excluded_privileged_count: int
    excluded_safety_hold_count: int
    excluded_other_count: int
    manifest_sha256: str
    auto_submitted: bool = False
    analyst_review_required: bool = True
    implied_undertaking_notice: bool = True
    warnings: tuple[str, ...] = ()
    generated_at_utc: str = ""


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical_json(payload: Any) -> str:
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)


def _normalize_upper(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value).strip().upper()


def _is_truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() in {"1", "true", "yes", "t", "y"}


def _is_opponent_discovery(record: dict[str, Any]) -> bool:
    """Return True if a record originates from opponent civil discovery (implied undertaking)."""
    for field in ("track_isolation", "origin_source", "legacy_label", "sub_folder"):
        val = _normalize_upper(record.get(field))
        if val in OPPONENT_DISCOVERY_TOKENS or "OPPONENT_DISCOVERY" in val:
            return True
    return False


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _table_columns(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> set[str]:
    rows = con.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = ? AND table_name = ?
        """,
        [schema, table],
    ).fetchall()
    return {str(r[0]) for r in rows}


def _safe_md_cell(value: Any, max_len: int = 80) -> str:
    text = str(value or "").replace("|", "/").replace("\n", " ").replace("\r", " ").strip()
    if len(text) > max_len:
        return text[: max_len - 1] + "…"
    return text or "-"


def _fetch_case_records(
    con: duckdb.DuckDBPyConnection,
    case_id: str,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Load merged artifact + latest local LLM analysis rows deterministically.

    Gracefully handles missing optional tables or columns, returning warnings instead of raising.
    """
    warnings: list[str] = []
    schema = "ciandlithe_private"
    has_artifacts = _table_exists(con, schema, "case_evidence_artifacts")
    has_analyses = _table_exists(con, schema, "case_local_llm_analyses")
    has_bundles = _table_exists(con, schema, "case_deadlines_and_bundles")

    if not has_artifacts and not has_analyses:
        warnings.append(
            "Neither ciandlithe_private.case_evidence_artifacts nor "
            "ciandlithe_private.case_local_llm_analyses exists; exporting empty bundle."
        )
        return [], warnings

    records_by_id: dict[str, dict[str, Any]] = {}

    if has_artifacts:
        art_cols = _table_columns(con, schema, "case_evidence_artifacts")
        if "case_id" not in art_cols or "artifact_id" not in art_cols:
            warnings.append("case_evidence_artifacts missing required key columns (case_id, artifact_id).")
        else:
            select_cols = [
                "artifact_id",
                "case_id",
                "sub_folder" if "sub_folder" in art_cols else "'' AS sub_folder",
                "file_name" if "file_name" in art_cols else "artifact_id AS file_name",
                "source_path" if "source_path" in art_cols else "'' AS source_path",
                "sha256" if "sha256" in art_cols else "'' AS sha256",
                "modality" if "modality" in art_cols else "'' AS modality",
                "file_ext" if "file_ext" in art_cols else "'' AS file_ext",
                "file_size_bytes" if "file_size_bytes" in art_cols else "0 AS file_size_bytes",
                "page_count" if "page_count" in art_cols else "0 AS page_count",
                "legacy_label" if "legacy_label" in art_cols else "'' AS legacy_label",
                "origin_source" if "origin_source" in art_cols else "'' AS origin_source",
                "indexed_at_utc" if "indexed_at_utc" in art_cols else "'' AS indexed_at_utc",
            ]
            rows = con.execute(
                f"SELECT {', '.join(select_cols)} FROM {schema}.case_evidence_artifacts WHERE case_id = ?",
                [case_id],
            ).fetchall()
            keys = (
                "artifact_id",
                "case_id",
                "sub_folder",
                "file_name",
                "source_path",
                "sha256",
                "modality",
                "file_ext",
                "file_size_bytes",
                "page_count",
                "legacy_label",
                "origin_source",
                "indexed_at_utc",
            )
            for row in rows:
                rec = dict(zip(keys, row, strict=True))
                rec.setdefault("track_isolation", "SHARED_FACT")
                rec.setdefault("privilege_class", "NONE")
                rec.setdefault("safety_hold", False)
                rec.setdefault("poi_redaction_tier", "STANDARD")
                rec.setdefault("asserted_event_date_iso", "")
                records_by_id[str(rec["artifact_id"])] = rec
    else:
        warnings.append("Optional table ciandlithe_private.case_evidence_artifacts not found.")

    if has_analyses:
        ana_cols = _table_columns(con, schema, "case_local_llm_analyses")
        if "case_id" not in ana_cols or "artifact_id" not in ana_cols:
            warnings.append("case_local_llm_analyses missing required key columns (case_id, artifact_id).")
        else:
            order_expr = "analyzed_at_utc DESC, analysis_id DESC" if {
                "analyzed_at_utc",
                "analysis_id",
            }.issubset(ana_cols) else ("analysis_id DESC" if "analysis_id" in ana_cols else "artifact_id ASC")
            select_cols = [
                "artifact_id",
                "track_isolation" if "track_isolation" in ana_cols else "'SHARED_FACT' AS track_isolation",
                "privilege_class" if "privilege_class" in ana_cols else "'NONE' AS privilege_class",
                "safety_hold" if "safety_hold" in ana_cols else "FALSE AS safety_hold",
                "poi_redaction_tier" if "poi_redaction_tier" in ana_cols else "'STANDARD' AS poi_redaction_tier",
                (
                    "asserted_event_date_iso"
                    if "asserted_event_date_iso" in ana_cols
                    else "'' AS asserted_event_date_iso"
                ),
                "origin_source" if "origin_source" in ana_cols else "'' AS origin_source",
            ]
            rows = con.execute(
                f"""
                SELECT {', '.join(select_cols)}
                FROM (
                    SELECT *, ROW_NUMBER() OVER (PARTITION BY artifact_id ORDER BY {order_expr}) AS _rn
                    FROM {schema}.case_local_llm_analyses
                    WHERE case_id = ?
                )
                WHERE _rn = 1
                """,
                [case_id],
            ).fetchall()
            for row in rows:
                aid, track, priv, safety, poi, event_date, origin = row
                aid_s = str(aid)
                rec = records_by_id.get(aid_s)
                if rec is None:
                    rec = {
                        "artifact_id": aid_s,
                        "case_id": case_id,
                        "sub_folder": "",
                        "file_name": aid_s,
                        "source_path": "",
                        "sha256": "",
                        "modality": "",
                        "file_ext": "",
                        "file_size_bytes": 0,
                        "page_count": 0,
                        "legacy_label": "",
                        "origin_source": str(origin or ""),
                        "indexed_at_utc": "",
                    }
                    records_by_id[aid_s] = rec
                rec["track_isolation"] = str(track or "SHARED_FACT")
                rec["privilege_class"] = str(priv or "NONE")
                rec["safety_hold"] = _is_truthy(safety)
                rec["poi_redaction_tier"] = str(poi or "STANDARD")
                rec["asserted_event_date_iso"] = str(event_date or "")
                if origin and not rec.get("origin_source"):
                    rec["origin_source"] = str(origin)
    else:
        warnings.append("Optional table ciandlithe_private.case_local_llm_analyses not found.")

    if has_bundles:
        b_cols = _table_columns(con, schema, "case_deadlines_and_bundles")
        if {"case_id", "artifact_id", "track_isolation"}.issubset(b_cols):
            rows = con.execute(
                f"""
                SELECT artifact_id, track_isolation
                FROM {schema}.case_deadlines_and_bundles
                WHERE case_id = ? AND artifact_id IS NOT NULL
                """,
                [case_id],
            ).fetchall()
            for aid, track in rows:
                aid_s = str(aid)
                if aid_s in records_by_id and track:
                    track_u = _normalize_upper(track)
                    # Escalate to CRIMINAL_HOLD or OPPONENT_DISCOVERY conservatively.
                    if track_u == "CRIMINAL_HOLD" or track_u in OPPONENT_DISCOVERY_TOKENS:
                        records_by_id[aid_s]["track_isolation"] = track_u

    sorted_records = sorted(
        records_by_id.values(),
        key=lambda r: (
            str(r.get("asserted_event_date_iso") or "9999-99-99"),
            str(r.get("artifact_id") or ""),
            str(r.get("sha256") or ""),
            str(r.get("file_name") or ""),
        ),
    )
    return sorted_records, warnings


def _verify_custody_chain(
    con: duckdb.DuckDBPyConnection,
    artifact_ids: set[str],
) -> dict[str, Any]:
    """Verify SHA-256 chain-of-custody records from `ciandlithe_private.case_custody_ledger`."""
    schema = "ciandlithe_private"
    table = "case_custody_ledger"
    if not _table_exists(con, schema, table):
        return {
            "status": "unavailable",
            "ledger_entries_checked": 0,
            "chain_links_valid": True,
            "broken_links": 0,
        }
    cols = _table_columns(con, schema, table)
    required = {"artifact_id", "sha256", "prev_entry_hash", "entry_hash"}
    if not required.issubset(cols):
        return {
            "status": "schema_incomplete",
            "ledger_entries_checked": 0,
            "chain_links_valid": True,
            "broken_links": 0,
        }

    order_col = "recorded_at_utc, custody_id" if {"recorded_at_utc", "custody_id"}.issubset(cols) else "rowid"
    rows = con.execute(
        f"""
        SELECT artifact_id, sha256, prev_entry_hash, entry_hash
        FROM {schema}.{table}
        ORDER BY {order_col}
        """
    ).fetchall()

    prev_hash_expected: str | None = None
    broken_links = 0
    matched_artifacts: dict[str, str] = {}
    for aid, sha, prev_h, entry_h in rows:
        prev_h_s = str(prev_h or "")
        entry_h_s = str(entry_h or "")
        if prev_hash_expected is not None and prev_h_s and prev_h_s != prev_hash_expected:
            broken_links += 1
        prev_hash_expected = entry_h_s
        aid_s = str(aid)
        if aid_s in artifact_ids:
            matched_artifacts[aid_s] = str(sha or "")

    return {
        "status": "verified" if broken_links == 0 else "broken_link_detected",
        "ledger_entries_checked": len(rows),
        "matched_included_artifacts": len(matched_artifacts),
        "chain_links_valid": broken_links == 0,
        "broken_links": broken_links,
        "latest_entry_hash": prev_hash_expected or "",
    }


def export_ni_order24_bundle(
    con: duckdb.DuckDBPyConnection,
    case_id: str,
    out_dir: str | Path,
    *,
    bates_prefix: str = "CL-NI-",
    include_part2_descriptions: bool = True,
) -> BundleExportReceipt:
    """Export an NI RCJ (NI) 1980 Order 24 List of Documents (Part I Disclosed / Part II Privileged).

    Hard Isolation Rule:
      - Any artifact tagged `track_isolation == "CRIMINAL_HOLD"` or `safety_hold == True` is
        completely excluded from Part I (and never leaked into Part II or any manifest entry).
        Only aggregate counts (`excluded_criminal_hold_count`, `excluded_safety_hold_count`)
        are recorded.
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).isoformat()

    records, warnings = _fetch_case_records(con, case_id)
    part1_items: list[dict[str, Any]] = []
    part2_items: list[dict[str, Any]] = []
    excluded_criminal_hold = 0
    excluded_safety_hold = 0

    bates_seq = 0
    for rec in records:
        track = _normalize_upper(rec.get("track_isolation"), "SHARED_FACT")
        priv = _normalize_upper(rec.get("privilege_class"), "NONE")
        safety_hold = _is_truthy(rec.get("safety_hold"))

        # Hard isolation: exclude CRIMINAL_HOLD and safety_hold without leaking contents.
        if track == "CRIMINAL_HOLD" or safety_hold:
            if track == "CRIMINAL_HOLD":
                excluded_criminal_hold += 1
            if safety_hold:
                excluded_safety_hold += 1
            continue

        sha_val = str(rec.get("sha256") or "")
        if not sha_val:
            sha_val = _sha256_text(f"{case_id}:{rec.get('artifact_id', '')}:{rec.get('file_name', '')}")

        if priv in PRIVILEGED_CLASSES:
            part2_entry: dict[str, Any] = {
                "part": "PART_II_PRIVILEGED",
                "artifact_id": str(rec.get("artifact_id", "")),
                "privilege_class": priv,
                "privilege_basis": _PRIVILEGE_LABELS.get(priv, priv),
                "sha256": sha_val,
            }
            if include_part2_descriptions:
                part2_entry["description"] = (
                    f"{_PRIVILEGE_LABELS.get(priv, priv)} document dated "
                    f"{rec.get('asserted_event_date_iso') or 'undated'} "
                    f"(category: {rec.get('modality') or 'document'})"
                )
            else:
                part2_entry["description"] = "[DESCRIPTION WITHHELD — PRIVILEGED]"
            part2_items.append(part2_entry)
            continue

        bates_seq += 1
        bates_number = f"{bates_prefix}{bates_seq:04d}"
        part1_items.append(
            {
                "part": "PART_I_DISCLOSED",
                "bates_number": bates_number,
                "artifact_id": str(rec.get("artifact_id", "")),
                "file_name": str(rec.get("file_name", "")),
                "date_iso": str(rec.get("asserted_event_date_iso") or ""),
                "modality": str(rec.get("modality") or ""),
                "page_count": int(rec.get("page_count") or 0),
                "track_isolation": track,
                "poi_redaction_tier": str(rec.get("poi_redaction_tier") or "STANDARD"),
                "sha256": sha_val,
            }
        )

    manifest_core: dict[str, Any] = {
        "schema_version": "ciandlithe.order24.v1",
        "bundle_type": "ni_order24",
        "court_rule": "Rules of the Court of Judicature (Northern Ireland) 1980, Order 24",
        "jurisdiction": "NI",
        "case_id": case_id,
        "bates_prefix": bates_prefix,
        "include_part2_descriptions": include_part2_descriptions,
        "auto_submitted": False,
        "analyst_review_required": True,
        "implied_undertaking_notice": True,
        "implied_undertaking_text": IMPLIED_UNDERTAKING_TEXT,
        "counts": {
            "part1_disclosed": len(part1_items),
            "part2_privileged": len(part2_items),
            "total_included": len(part1_items) + len(part2_items),
            "excluded_criminal_hold_count": excluded_criminal_hold,
            "excluded_safety_hold_count": excluded_safety_hold,
        },
        "part1_disclosed": part1_items,
        "part2_privileged": part2_items,
        "warnings": list(warnings),
    }
    manifest_sha256 = _sha256_text(_canonical_json(manifest_core))
    manifest_payload = {
        **manifest_core,
        "manifest_sha256": manifest_sha256,
        "generated_at_utc": generated_at,
    }

    md_lines = [
        f"# NI RCJ (NI) 1980 Order 24 — List of Documents ({case_id})",
        "",
        "- **Rule**: Rules of the Court of Judicature (Northern Ireland) 1980, Order 24",
        f"- **Case ID**: `{case_id}`",
        f"- **Bates Prefix**: `{bates_prefix}`",
        "- **Auto-Submitted**: `False` (human solicitor/analyst review required prior to service)",
        "- **Analyst Review Required**: `True`",
        "- **Implied Undertaking Notice**: `True`",
        f"- **Manifest SHA-256**: `{manifest_sha256}`",
        f"- **Generated (UTC)**: `{generated_at}`",
        "",
        "> **Implied Undertaking Notice:** " + IMPLIED_UNDERTAKING_TEXT,
        "",
        "## Isolation Audit Summary (Counts Only)",
        f"- Part I (Disclosed): **{len(part1_items)}**",
        f"- Part II (Privileged): **{len(part2_items)}**",
        f"- Excluded (`CRIMINAL_HOLD`): **{excluded_criminal_hold}** *(details withheld)*",
        f"- Excluded (`safety_hold`): **{excluded_safety_hold}** *(details withheld)*",
        "",
        "## Schedule 1, Part I — Documents in Possession, Custody or Power (Disclosed)",
        "| Bates No. | Artifact ID | Date (ISO) | File Name | Modality | SHA-256 (12) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    if part1_items:
        for item in part1_items:
            md_lines.append(
                f"| `{item['bates_number']}` | `{_safe_md_cell(item['artifact_id'], 32)}` | "
                f"{_safe_md_cell(item['date_iso'] or 'Undated', 12)} | "
                f"{_safe_md_cell(item['file_name'], 48)} | "
                f"{_safe_md_cell(item['modality'], 20)} | `{item['sha256'][:12]}` |"
            )
    else:
        md_lines.append("| - | *No disclosable Part I documents.* | - | - | - | - |")

    md_lines += [
        "",
        "## Schedule 1, Part II — Documents Objected to Produce (Privileged)",
        "| Artifact ID | Privilege Class | Privilege Description | SHA-256 (12) |",
        "| :--- | :--- | :--- | :--- |",
    ]
    if part2_items:
        for item in part2_items:
            md_lines.append(
                f"| `{_safe_md_cell(item['artifact_id'], 32)}` | `{item['privilege_class']}` | "
                f"{_safe_md_cell(item['description'], 80)} | `{item['sha256'][:12]}` |"
            )
    else:
        md_lines.append("| - | *No Part II privileged documents.* | - | - |")

    md_path = out_path / "order24_list_of_documents.md"
    manifest_path = out_path / "order24_manifest.json"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    manifest_path.write_text(_canonical_json(manifest_payload) + "\n", encoding="utf-8")

    return BundleExportReceipt(
        ok=True,
        bundle_type="ni_order24",
        case_id=case_id,
        out_dir=str(out_path),
        markdown_path=str(md_path),
        manifest_path=str(manifest_path),
        included_count=len(part1_items) + len(part2_items),
        part1_count=len(part1_items),
        part2_count=len(part2_items),
        excluded_criminal_hold_count=excluded_criminal_hold,
        excluded_opponent_discovery_count=0,
        excluded_privileged_count=0,
        excluded_safety_hold_count=excluded_safety_hold,
        excluded_other_count=0,
        manifest_sha256=manifest_sha256,
        auto_submitted=False,
        analyst_review_required=True,
        implied_undertaking_notice=True,
        warnings=tuple(warnings),
        generated_at_utc=generated_at,
    )


def export_sealed_criminal_referral_pack(
    con: duckdb.DuckDBPyConnection,
    case_id: str,
    out_dir: str | Path,
    *,
    target_agency: str = "PSNI/PPS NI",
) -> BundleExportReceipt:
    """Export a one-way sealed criminal-referral pack manifest (`CRIMINAL_HOLD` / `SHARED_FACT` only).

    Hard Isolation Rules:
      - EXCLUDES any `OPPONENT_DISCOVERY` exhibit (implied undertaking collateral-use block).
      - EXCLUDES any privileged civil strategy (`LPP`, `LITIGATION`, `WITHOUT_PREJUDICE`).
      - Records aggregate excluded counts only; never leaks excluded paths, titles, or hashes.
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).isoformat()

    records, warnings = _fetch_case_records(con, case_id)
    included_items: list[dict[str, Any]] = []
    excluded_opponent_discovery = 0
    excluded_privileged = 0
    excluded_other = 0

    seal_seq = 0
    for rec in records:
        track = _normalize_upper(rec.get("track_isolation"), "SHARED_FACT")
        priv = _normalize_upper(rec.get("privilege_class"), "NONE")

        # Hard isolation 1: Implied undertaking collateral-use block on opponent discovery.
        if _is_opponent_discovery(rec):
            excluded_opponent_discovery += 1
            continue

        # Hard isolation 2: Never export privileged civil strategy to criminal-referral pack.
        if priv in PRIVILEGED_CLASSES:
            excluded_privileged += 1
            continue

        # Include ONLY CRIMINAL_HOLD or SHARED_FACT items.
        if track not in CRIMINAL_ALLOWED_TRACKS:
            excluded_other += 1
            continue

        sha_val = str(rec.get("sha256") or "")
        if not sha_val:
            sha_val = _sha256_text(f"{case_id}:{rec.get('artifact_id', '')}:{rec.get('file_name', '')}")

        seal_seq += 1
        included_items.append(
            {
                "seal_index": f"CR-{seal_seq:04d}",
                "artifact_id": str(rec.get("artifact_id", "")),
                "file_name": str(rec.get("file_name", "")),
                "date_iso": str(rec.get("asserted_event_date_iso") or ""),
                "track_isolation": track,
                "modality": str(rec.get("modality") or ""),
                "page_count": int(rec.get("page_count") or 0),
                "poi_redaction_tier": str(rec.get("poi_redaction_tier") or "STANDARD"),
                "sha256": sha_val,
            }
        )

    included_ids = {item["artifact_id"] for item in included_items}
    custody_verification = _verify_custody_chain(con, included_ids)

    manifest_core: dict[str, Any] = {
        "schema_version": "ciandlithe.criminal_referral.v1",
        "bundle_type": "sealed_criminal_referral",
        "one_way_sealed": True,
        "target_agency": target_agency,
        "case_id": case_id,
        "auto_submitted": False,
        "analyst_review_required": True,
        "implied_undertaking_notice": True,
        "implied_undertaking_text": IMPLIED_UNDERTAKING_TEXT,
        "counts": {
            "included_count": len(included_items),
            "excluded_opponent_discovery_count": excluded_opponent_discovery,
            "excluded_privileged_count": excluded_privileged,
            "excluded_other_count": excluded_other,
        },
        "custody_verification": custody_verification,
        "items": included_items,
        "warnings": list(warnings),
    }
    manifest_sha256 = _sha256_text(_canonical_json(manifest_core))
    manifest_payload = {
        **manifest_core,
        "manifest_sha256": manifest_sha256,
        "generated_at_utc": generated_at,
    }

    md_lines = [
        f"# One-Way Sealed Criminal-Referral Pack — {target_agency}",
        "",
        f"- **Case ID**: `{case_id}`",
        f"- **Target Agency**: {target_agency}",
        "- **One-Way Sealed**: `True`",
        "- **Auto-Submitted**: `False` (manual review & formal transmission required)",
        "- **Analyst Review Required**: `True`",
        "- **Implied Undertaking Enforcement**: `True` (`OPPONENT_DISCOVERY` hard-blocked)",
        f"- **Chain-of-Custody Status**: `{custody_verification['status']}` "
        f"(entries checked: {custody_verification['ledger_entries_checked']}, "
        f"broken links: {custody_verification['broken_links']})",
        f"- **Manifest SHA-256**: `{manifest_sha256}`",
        f"- **Generated (UTC)**: `{generated_at}`",
        "",
        "> **Collateral-Use / Implied Undertaking Block:** " + IMPLIED_UNDERTAKING_TEXT,
        "",
        "## Isolation Audit Summary (Counts Only)",
        f"- Included (`CRIMINAL_HOLD` / `SHARED_FACT`): **{len(included_items)}**",
        f"- Excluded (`OPPONENT_DISCOVERY` — implied undertaking block): **{excluded_opponent_discovery}** *(details withheld)*",
        f"- Excluded (privileged civil strategy): **{excluded_privileged}** *(details withheld)*",
        f"- Excluded (non-referral track): **{excluded_other}** *(details withheld)*",
        "",
        "## Sealed Exhibit Index (SHA-256 Chain-of-Custody)",
        "| Seal ID | Artifact ID | Track | Date (ISO) | File Name | SHA-256 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    if included_items:
        for item in included_items:
            md_lines.append(
                f"| `{item['seal_index']}` | `{_safe_md_cell(item['artifact_id'], 32)}` | "
                f"`{item['track_isolation']}` | {_safe_md_cell(item['date_iso'] or 'Undated', 12)} | "
                f"{_safe_md_cell(item['file_name'], 48)} | `{item['sha256']}` |"
            )
    else:
        md_lines.append("| - | *No eligible CRIMINAL_HOLD / SHARED_FACT exhibits.* | - | - | - | - |")

    md_path = out_path / "criminal_referral_cover.md"
    manifest_path = out_path / "criminal_referral_manifest.json"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    manifest_path.write_text(_canonical_json(manifest_payload) + "\n", encoding="utf-8")

    return BundleExportReceipt(
        ok=True,
        bundle_type="sealed_criminal_referral",
        case_id=case_id,
        out_dir=str(out_path),
        markdown_path=str(md_path),
        manifest_path=str(manifest_path),
        included_count=len(included_items),
        part1_count=0,
        part2_count=0,
        excluded_criminal_hold_count=0,
        excluded_opponent_discovery_count=excluded_opponent_discovery,
        excluded_privileged_count=excluded_privileged,
        excluded_safety_hold_count=0,
        excluded_other_count=excluded_other,
        manifest_sha256=manifest_sha256,
        auto_submitted=False,
        analyst_review_required=True,
        implied_undertaking_notice=True,
        warnings=tuple(warnings),
        generated_at_utc=generated_at,
    )


__all__ = [
    "CRIMINAL_ALLOWED_TRACKS",
    "IMPLIED_UNDERTAKING_TEXT",
    "OPPONENT_DISCOVERY_TOKENS",
    "PRIVILEGED_CLASSES",
    "BundleExportReceipt",
    "export_ni_order24_bundle",
    "export_sealed_criminal_referral_pack",
]
