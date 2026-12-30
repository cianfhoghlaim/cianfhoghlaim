# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Deep 8-Section Five-Domain Master Dossier & Proceeding Plan Builder (`sruth/ciandlithe` Phase 11).

Generates rich, exhibit-cited, counsel-ready 8-section proceeding blueprints strictly inside
gitignored `stedding/dlithe_vault/representation_packs/domains/`:
  1. `01_MEDICAL_MALPRACTICE_HSE_AND_NI_HSC_DOSSIER.md`
  2. `02_EDUCATIONAL_MALPRACTICE_QUB_AND_NUIG_DOSSIER.md`
  3. `03_BANGOR_CASTLE_COURT_13_BELFAST_RD_56_DUFFERIN_DOSSIER.md`
  4. `04_NIHE_HOMELESSNESS_LICENSEE_AND_DDA_S21D_DOSSIER.md`
  5. `05_ERIC_CASE_GALWAY_LONDON_BELFAST_DUAL_TRACK_DOSSIER.md`
  6. `FIVE-DOMAIN-EXECUTIVE-PRIORITY-ROADMAP.md` (+ `sar_foi_packets/`)

Every generated dossier renders all 8 canonical sections backed by live local DuckDB queries:
  - Section 1: Domain Posture, Standing / Compartment Firewalls & Forum Table
  - Section 2: Statutory Limitation & Pre-Action Clock Schedule
  - Section 3: Element-by-Element Proof & Evidentiary Gap Matrix (with SHA-256 & span excerpts)
  - Section 4: Reconstructed Chronological Timeline (Emails, Messaging, AV & Spans)
  - Section 5: Cross-Domain Causation & Contradiction Proof Table
  - Section 6: Dual-Track Exhibit & AV Custody Schedule (Track A Civil vs Track B CRIMINAL_HOLD)
  - Section 7: Ready-to-Paste Multi-Mailbox Search Queries (Gmail, Outlook M365 KQL, DuckDB FTS)
  - Section 8: Phase-by-Phase Proceeding Action Plan (Days 1–7, Days 8–30, Days 31–90)

Enforces `osint_ceiling_enforced = True`, `analyst_review_required = True`, and
`automated_submission_allowed = False`.
"""
from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .private_case_engine import DEFAULT_PRIVATE_CASES_DB


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _clean_one_line(text: str, max_len: int = 210) -> str:
    collapsed = re.sub(r"\s+", " ", (text or "")).strip().replace("|", "·")
    if len(collapsed) > max_len:
        return collapsed[: max_len - 3] + "..."
    return collapsed


def _case_counts(con: duckdb.DuckDBPyConnection, case_id: str) -> dict[str, int]:
    art = con.execute(
        "SELECT COUNT(*) FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ?",
        [case_id],
    ).fetchone()
    sp = 0
    if _table_exists(con, "ciandlithe_private", "case_multimodal_spans"):
        r = con.execute(
            "SELECT COUNT(*) FROM ciandlithe_private.case_multimodal_spans WHERE case_id = ? AND length(trim(text_content)) > 0",
            [case_id],
        ).fetchone()
        sp = int(r[0]) if r else 0
    em = 0
    if _table_exists(con, "ciandlithe_private", "case_email_chronology"):
        r2 = con.execute(
            "SELECT COUNT(*) FROM ciandlithe_private.case_email_chronology WHERE case_id = ?",
            [case_id],
        ).fetchone()
        em = int(r2[0]) if r2 else 0
    return {
        "artifacts": int(art[0]) if art else 0,
        "spans": sp,
        "email_turns": em,
    }


def _fetch_exhibits(con: duckdb.DuckDBPyConnection, case_ids: tuple[str, ...], limit: int = 28) -> list[tuple[Any, ...]]:
    if not case_ids or not _table_exists(con, "ciandlithe_private", "case_evidence_artifacts"):
        return []
    ph = ",".join("?" for _ in case_ids)
    return con.execute(
        f"""
        SELECT case_id, sub_folder, file_name, modality, file_ext,
               ROUND(file_size_bytes / 1024.0, 1) AS kb, LEFT(sha256, 12) AS sha12
        FROM ciandlithe_private.case_evidence_artifacts
        WHERE case_id IN ({ph})
        ORDER BY case_id, sub_folder, file_name
        LIMIT {int(limit)}
        """,
        list(case_ids),
    ).fetchall()


def _fetch_span_highlights(
    con: duckdb.DuckDBPyConnection,
    case_ids: tuple[str, ...],
    keywords: tuple[str, ...],
    limit: int = 12,
) -> list[tuple[str, str, int, str, str]]:
    if not case_ids or not _table_exists(con, "ciandlithe_private", "case_multimodal_spans"):
        return []
    ph = ",".join("?" for _ in case_ids)
    rows = con.execute(
        f"""
        SELECT s.case_id, COALESCE(a.file_name, s.artifact_id) AS fname,
               COALESCE(s.page_number, 1) AS pno, LEFT(s.sha256, 10) AS sha10, s.text_content
        FROM ciandlithe_private.case_multimodal_spans s
        LEFT JOIN ciandlithe_private.case_evidence_artifacts a ON s.artifact_id = a.artifact_id
        WHERE s.case_id IN ({ph}) AND length(trim(s.text_content)) >= 35
        ORDER BY s.confidence DESC, s.page_number ASC
        LIMIT 800
        """,
        list(case_ids),
    ).fetchall()
    scored: list[tuple[int, str, str, int, str, str]] = []
    for cid, fname, pno, sha10, txt in rows:
        low = str(txt).lower()
        hits = sum(1 for kw in keywords if kw.lower() in low)
        scored.append((hits, str(cid), str(fname), int(pno or 1), str(sha10), _clean_one_line(str(txt), 230)))
    scored.sort(key=lambda r: (-r[0], r[1], r[2], r[3]))
    out: list[tuple[str, str, int, str, str]] = []
    seen_files: dict[str, int] = {}
    for _h, cid, fname, pno, sha10, exc in scored:
        if seen_files.get(fname, 0) >= 3:
            continue
        seen_files[fname] = seen_files.get(fname, 0) + 1
        out.append((cid, fname, pno, sha10, exc))
        if len(out) >= limit:
            break
    return out


def _fetch_timeline_rows(con: duckdb.DuckDBPyConnection, case_ids: tuple[str, ...], limit: int = 20) -> list[str]:
    ph = ",".join("?" for _ in case_ids)
    events: list[tuple[str, str]] = []
    if _table_exists(con, "ciandlithe_private", "case_email_chronology"):
        for dt_iso, cid, fname, sender, subj in con.execute(
            f"""
            SELECT COALESCE(CAST(sent_at_iso AS VARCHAR), 'UNDATED'), case_id, source_file_name, sender, raw_subject
            FROM ciandlithe_private.case_email_chronology
            WHERE case_id IN ({ph})
            ORDER BY COALESCE(CAST(sent_at_iso AS VARCHAR), '9999') ASC
            LIMIT {int(limit)}
            """,
            list(case_ids),
        ).fetchall():
            events.append((str(dt_iso)[:19], f"- `{str(dt_iso)[:19]}` · **Email** (`{cid}` / `{fname}`) — `{_clean_one_line(str(sender), 45)}`: {_clean_one_line(str(subj), 110)}"))

    if _table_exists(con, "ciandlithe_private", "case_messaging_chronology"):
        for dt_iso, plat, track, sender, body in con.execute(
            f"""
            SELECT COALESCE(sent_at_iso, sent_at_raw, 'UNDATED'), platform, track_isolation, sender, body_text
            FROM ciandlithe_private.case_messaging_chronology
            WHERE case_id IN ({ph})
            ORDER BY CASE WHEN track_isolation='CRIMINAL_HOLD' THEN 0 WHEN track_isolation='CIVIL_CONTRACT_QUANTUM_MERUIT' THEN 1 ELSE 2 END,
                     COALESCE(sent_at_iso, '9999') ASC
            LIMIT {int(limit)}
            """,
            list(case_ids),
        ).fetchall():
            events.append((str(dt_iso)[:19], f"- `{str(dt_iso)[:19]}` · **{plat}** [`{track}`] (`{_clean_one_line(str(sender), 32)}`): {_clean_one_line(str(body), 130)}"))

    if _table_exists(con, "ciandlithe_private", "case_av_forensic_inventory"):
        for dt_iso, fname, dur, codec, track, sha12 in con.execute(
            f"""
            SELECT COALESCE(inferred_date_iso, 'UNDATED'), file_name, duration_seconds, codec_name, track_isolation, LEFT(sha256, 12)
            FROM ciandlithe_private.case_av_forensic_inventory
            WHERE case_id IN ({ph})
            ORDER BY COALESCE(inferred_date_iso, '9999') ASC, file_name ASC
            LIMIT 12
            """,
            list(case_ids),
        ).fetchall():
            dur_s = f"{float(dur):.1f}s" if dur is not None else "n/a"
            events.append((str(dt_iso)[:19], f"- `{str(dt_iso)[:19]}` · **AV Exhibit** `{fname}` (`{dur_s}`, `{codec}`, `sha:{sha12}`, `{track}`)"))

    events.sort(key=lambda x: x[0] if x[0] and x[0] != "UNDATED" else "9999")
    if not events:
        return ["- *No timestamped correspondence or AV rows indexed yet for these case IDs — run targeted email/chat export step in Section 7 & 8.*"]
    return [line for _, line in events[:limit]]


def _fetch_chains(con: duckdb.DuckDBPyConnection, domain_pillars: tuple[str, ...]) -> list[str]:
    if not _table_exists(con, "ciandlithe_private", "domain_contradiction_chains"):
        return ["- *Run `--stage domain-forensics` to populate cross-domain chains.*"]
    ph = ",".join("?" for _ in domain_pillars)
    rows = con.execute(
        f"""
        SELECT source_case_id, target_case_id, basis, summary
        FROM ciandlithe_private.domain_contradiction_chains
        WHERE domain_pillar IN ({ph})
        ORDER BY source_case_id, target_case_id
        """,
        list(domain_pillars),
    ).fetchall()
    if not rows:
        return ["- *No cross-domain chains registered for this pillar.*"]
    out = ["| Source Case | Target Case | Evidentiary Basis | Causation / Contradiction Link |", "| --- | --- | --- | --- |"]
    for src, tgt, basis, summ in rows:
        out.append(f"| `{src}` | `{tgt}` | `{basis}` | {_clean_one_line(str(summ), 180)} |")
    return out


def _fetch_av_schedule(con: duckdb.DuckDBPyConnection, case_ids: tuple[str, ...]) -> list[str]:
    if not _table_exists(con, "ciandlithe_private", "case_av_forensic_inventory"):
        return []
    ph = ",".join("?" for _ in case_ids)
    rows = con.execute(
        f"""
        SELECT file_name, sub_folder, duration_seconds, codec_name, COALESCE(inferred_date_iso, 'undated'),
               track_isolation, LEFT(sha256, 12)
        FROM ciandlithe_private.case_av_forensic_inventory
        WHERE case_id IN ({ph})
        ORDER BY track_isolation, file_name
        LIMIT 25
        """,
        list(case_ids),
    ).fetchall()
    if not rows:
        return []
    lines = [
        "### Audio / Voice-Note & Video Forensic Custody Table (`ffprobe` Verified)",
        "| File Name | Sub-Folder | Duration | Codec | Inferred Date | Track Isolation | SHA-256 (12) |",
        "| --- | --- | ---: | --- | --- | --- | --- |",
    ]
    for fname, subf, dur, codec, dt_s, trk, sha12 in rows:
        d_str = f"{float(dur):.1f}s" if dur is not None else "n/a"
        lines.append(f"| `{fname}` | `{subf}` | {d_str} | `{codec}` | `{dt_s}` | `{trk}` | `{sha12}` |")
    return lines


def _fetch_queries(con: duckdb.DuckDBPyConnection, case_ids: tuple[str, ...]) -> list[str]:
    if not _table_exists(con, "ciandlithe_private", "case_email_search_queries"):
        return ["- *Run `--stage extract-lexicon` to generate multi-dialect mailbox search queries.*"]
    ph = ",".join("?" for _ in case_ids)
    rows = con.execute(
        f"""
        SELECT case_id, dialect, query_text
        FROM ciandlithe_private.case_email_search_queries
        WHERE case_id IN ({ph}) AND dialect IN ('gmail_query', 'outlook_m365_kql', 'duckdb_fts')
        ORDER BY case_id, dialect
        """,
        list(case_ids),
    ).fetchall()
    if not rows:
        return ["- *No compiled mailbox queries yet for these case IDs — run `--stage extract-lexicon`.*"]
    lines: list[str] = []
    for cid, dialect, qtxt in rows[:12]:
        lines.append(f"- **`{cid}` · `{dialect}`**:\n  ```text\n  {str(qtxt).strip()}\n  ```")
    return lines


def _render_8_section_dossier(
    con: duckdb.DuckDBPyConnection,
    *,
    title: str,
    generated_at: str,
    case_ids: tuple[str, ...],
    domain_pillars: tuple[str, ...],
    posture_md: str,
    limitation_table_md: str,
    elements_rows: list[tuple[str, str, str]],
    span_keywords: tuple[str, ...],
    action_plan_md: str,
) -> str:
    exhibits = _fetch_exhibits(con, case_ids, limit=28)
    highlights = _fetch_span_highlights(con, case_ids, span_keywords, limit=14)
    timeline = _fetch_timeline_rows(con, case_ids, limit=20)
    chains = _fetch_chains(con, domain_pillars)
    av_lines = _fetch_av_schedule(con, case_ids)
    queries = _fetch_queries(con, case_ids)

    crim_holds: list[tuple[str, str]] = []
    if _table_exists(con, "ciandlithe_private", "case_search_entities"):
        ph = ",".join("?" for _ in case_ids)
        crim_holds = con.execute(
            f"""
            SELECT case_id, entity_kind, entity_value
            FROM ciandlithe_private.case_search_entities
            WHERE case_id IN ({ph}) AND (track_isolation = 'CRIMINAL_HOLD' OR safety_hold = TRUE)
            LIMIT 20
            """,
            list(case_ids),
        ).fetchall()

    parts: list[str] = [
        f"# {title}\n",
        f"> Generated: `{generated_at}` | **Zone-B `PRIVATE_VAULT` (gitignored)** | `osint_ceiling_enforced = True` | `analyst_review_required = True` | `automated_submission_allowed = False`\n",
        "---\n",
        "## Section 1 — Domain Posture, Standing / Compartment Firewalls & Forum Table\n",
        posture_md.strip() + "\n",
        "---\n",
        "## Section 2 — Statutory Limitation & Pre-Action Clock Schedule\n",
        limitation_table_md.strip() + "\n",
        "---\n",
        "## Section 3 — Element-by-Element Proof & Evidentiary Gap Matrix\n",
        "| Statutory / Common-Law Element | Primary Supporting Exhibits & Statutes | Evidentiary Gap / Verification Needed |",
        "| --- | --- | --- |",
    ]
    for elem, supp, gap in elements_rows:
        parts.append(f"| **{elem}** | {supp} | {gap} |")

    parts.append("\n### Extracted Vault Span Citations (Local Zero-Egress Verification)")
    if highlights:
        for cid, fname, pno, sha10, exc in highlights:
            parts.append(f"- **`{fname}`** (`{cid}`, p./chunk `{pno}`, `sha:{sha10}`): *\"{exc}\"*")
    else:
        parts.append("- *No extracted text spans matched yet — run `--stage extract-pdfs-local` and `--stage extract-docs`.*")

    parts.extend(
        [
            "\n---\n",
            "## Section 4 — Reconstructed Chronological Timeline\n",
            *timeline,
            "\n---\n",
            "## Section 5 — Cross-Domain Causation & Contradiction Proof Table\n",
            *chains,
            "\n---\n",
            "## Section 6 — Dual-Track Exhibit & AV Custody Schedule (`Track A Civil` vs `Track B CRIMINAL_HOLD`)\n",
            "### Indexed Vault Exhibits (SHA-256 Custody Verified)",
            "| Case ID | Sub-Folder | File Name | Modality | Ext | Size (KB) | SHA-256 (12) |",
            "| --- | --- | --- | --- | --- | ---: | --- |",
        ]
    )
    if exhibits:
        for cid, subf, fname, mod, fext, kb, sha12 in exhibits:
            parts.append(f"| `{cid}` | `{subf}` | `{_clean_one_line(str(fname), 62)}` | `{mod}` | `{fext}` | {kb} | `{sha12}` |")
    else:
        parts.append("| *(none)* | `-` | *Drop raw exhibits into vault folder & run `--stage intake`* | `-` | `-` | 0.0 | `-` |")

    if av_lines:
        parts.append("")
        parts.extend(av_lines)

    parts.append("\n### Quarantined Track B `CRIMINAL_HOLD` / Safety-Hold Entities (Excluded from Civil Order 24 Part I)")
    if crim_holds:
        for cid, ekind, eval_s in crim_holds:
            parts.append(f"- **`{cid}`** · `{ekind}`: `{_clean_one_line(str(eval_s), 90)}` *(SEALED — Police / PPS / Garda referral track only)*")
    else:
        parts.append("- *Zero `CRIMINAL_HOLD` entities flagged on this domain's civil exhibit set.*")

    parts.extend(
        [
            "\n---\n",
            "## Section 7 — Ready-to-Paste Multi-Mailbox & Vault Search Queries\n",
            *queries,
            "\n---\n",
            "## Section 8 — Phase-by-Phase Proceeding Action Plan (`Days 1–7` → `Days 8–30` → `Days 31–90`)\n",
            action_plan_md.strip() + "\n",
        ]
    )
    return "\n".join(parts)


def build_five_domain_master_dossiers(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    output_root: Path | None = None,
) -> dict[str, Any]:
    """Generate all 5 deep 8-section domain master dossiers + executive roadmap inside `stedding/`."""
    dom_dir = output_root or (db_path.parent / "representation_packs" / "domains")
    sar_dir = dom_dir / "sar_foi_packets"
    dom_dir.mkdir(parents=True, exist_ok=True)
    sar_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(UTC).isoformat()

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        has_standing = _table_exists(con, "ciandlithe_private", "domain_standing_and_claims")
        has_msgs = _table_exists(con, "ciandlithe_private", "case_messaging_chronology")
        has_alerts = _table_exists(con, "ciandlithe_private", "domain_safeguarding_and_limitation_alerts")
        has_av = _table_exists(con, "ciandlithe_private", "case_av_forensic_inventory")

        hse = _case_counts(con, "roi_hse_clinical_negligence_and_family_iatrogenic_harm")
        nihsc = _case_counts(con, "ni_hsc_rvh_bch_clinical_malpractice")
        qub = _case_counts(con, "qub_equality_act_nipso")
        nuig = _case_counts(con, "uog_dean_of_students_and_mgo")
        dkit = _case_counts(con, "dkit_equal_status_ombudsman")
        cp = _case_counts(con, "bangor_castle_park_medical_redress")
        bfr = _case_counts(con, "bangor_13_belfast_road")
        duf = _case_counts(con, "bangor_56_dufferin_avenue")
        bms = _case_counts(con, "bangor_shared_tenancy_and_council")
        nihe = _case_counts(con, "belfast_nihe_homelessness_intimidation")
        earl = _case_counts(con, "belfast_earlscourt_deposit_lockout_psni")
        eric = _case_counts(con, "eric_employer_breach")

        hse_standing = (
            dict(
                con.execute(
                    "SELECT standing_lane, COUNT(*) FROM ciandlithe_private.domain_standing_and_claims "
                    "WHERE case_id = 'roi_hse_clinical_negligence_and_family_iatrogenic_harm' GROUP BY standing_lane"
                ).fetchall()
            )
            if has_standing
            else {}
        )
        eric_standing = (
            dict(
                con.execute(
                    "SELECT standing_lane, COUNT(*) FROM ciandlithe_private.domain_standing_and_claims "
                    "WHERE case_id = 'eric_employer_breach' GROUP BY standing_lane"
                ).fetchall()
            )
            if has_standing
            else {}
        )
        eric_msgs = (
            dict(
                con.execute(
                    "SELECT track_isolation, COUNT(*) FROM ciandlithe_private.case_messaging_chronology "
                    "WHERE case_id = 'eric_employer_breach' GROUP BY track_isolation"
                ).fetchall()
            )
            if has_msgs
            else {}
        )
        eric_av_cnt = (
            int(
                con.execute(
                    "SELECT COUNT(*) FROM ciandlithe_private.case_av_forensic_inventory WHERE case_id = 'eric_employer_breach'"
                ).fetchone()[0]
                or 0
            )
            if has_av
            else 0
        )

        # ------------------------------------------------------------------
        # DOMAIN 1: MEDICAL MALPRACTICE (HSE ROI + NI HSC / RVH / BCH / BANGOR)
        # ------------------------------------------------------------------
        d1 = _render_8_section_dossier(
            con,
            title="Domain 1 — Medical Malpractice (`HSE` ROI Clinical Negligence & `NI HSC` / RVH / BCH / Bangor)",
            generated_at=now_iso,
            case_ids=(
                "roi_hse_clinical_negligence_and_family_iatrogenic_harm",
                "ni_hsc_rvh_bch_clinical_malpractice",
                "bangor_castle_park_medical_redress",
            ),
            domain_pillars=("medical_malpractice",),
            posture_md=(
                f"- **ROI HSE Footprint (`EUR` locked)**: `{hse['artifacts']}` artifacts · `{hse['spans']}` extracted spans · `{hse['email_turns']}` email turns\n"
                f"  - **Sub-Track 1A (`CLAIMANT_DIRECT`)**: `{hse_standing.get('CLAIMANT_DIRECT', 0)}` exhibits (direct HSE / Claddagh Medical / psychiatric / GDPR Art. 16 & FOI s. 9 rectification).\n"
                f"  - **Sub-Track 1B (`FAMILY_SIBLING_ADM_2015`)**: `{hse_standing.get('FAMILY_SIBLING_ADM_2015', 0)}` exhibits (sibling/family `2017–2026` misdiagnosis & harm — strictly isolated until direct plaintiff authorisation or *Assisted Decision-Making (Capacity) Act 2015* decision-making representation is verified).\n"
                f"- **NI HSC Secondary & Primary Footprint (`GBP` locked)**: RVH/BCH `{nihsc['artifacts']}` artifacts (`{nihsc['spans']}` spans) + Castle Park/Court `{cp['artifacts']}` artifacts (`{cp['spans']}` spans)."
            ),
            limitation_table_md=(
                "| Sub-Track | Forum & Currency | Statutory Limitation Rule | Stop-Clock / Trap Warning |\n"
                "| --- | --- | --- | --- |\n"
                "| **1A / 1B ROI Clinical Negligence** | ROI High Court (`EUR`) | **2 years** from accrual or s. 2 Date of Knowledge (*1991 Act* ss. 2–3; *1957 Act* s. 48 disability tolling) | **CRITICAL**: **PIAB Act 2003 s. 3(d) EXEMPT** — PIAB Form A does **NOT** stop the 2-year clock! |\n"
                "| **1A ROI Record Rectification** | Data Controller / DPC / OIC (`EUR`) | 1 calendar month GDPR Art. 15/16; 4 weeks FOI Act 2014 s. 9 | Does NOT stay High Court negligence limitation. |\n"
                "| **1C NI HSC Secondary Care (RVH/BCH)** | NI High Court KBD (`GBP`) | **3 years** from accrual or Art. 7 Date of Knowledge (*Limitation (NI) Order 1989* Arts. 7, 48–50) | NIPSO *2016 c. 4* clinical-judgment review does **NOT** stay High Court clocks. |\n"
                "| **1D NI Primary Care DDA Part III** | NI County Court (`GBP`) | **`(act_date + 6 months) - 1 day`** (*DDA 1995* Sch. 3 Pt. II para. 6(1)) | Keep Compartment B MCHP free of litigation tokens until Stage 2 finishes or cliff approaches. |"
            ),
            elements_rows=[
                ("Duty of Care & Clinical Relationship", "HSE / Claddagh Medical / RVH / BCH / Castle Park clinical & SAR exhibits", "Complete full pagination of primary + hospital charts via GDPR Art. 15 / DPA 2018 Sch. 2 para. 17."),
                ("Breach of Standard of Care (*Dunne* `[1989] IR 91` / *Bolam-Bolitho-Montgomery*)", "Prescribing, misdiagnosis, acute reflex-epilepsy refusal, and RVH/BCH statement discrepancy records", "**Mandatory *Cooke v Cronin* `[1999] IESC 54` gate**: obtain independent consultant expert report before issuing ROI High Court Summons."),
                ("Causation & *Talem Qualem* Iatrogenic Harm", "Longitudinal `2015–2026` disability/neurology/T1D/C-PTSD & Sep 2024 RVH TBI records", "Map baseline vs post-breach exacerbation dates cleanly in chronological schedule for medical expert."),
                ("Standing Capacity (Sub-Track 1A vs Sub-Track 1B)", "`domain_standing_and_claims` firewall (`CLAIMANT_DIRECT` vs `FAMILY_SIBLING_ADM_2015`)", "Confirm sibling direct consent or *ADM (Capacity) Act 2015* authority before serving any Sub-Track 1B pre-action notice."),
            ],
            span_keywords=("malpractice", "misdiagnosis", "hse", "claddagh", "valproate", "olanzapine", "epilepsy", "rvh", "belfast city hospital", "sar"),
            action_plan_md=(
                "### Days 1–7 (Immediate Records & Standing Lock)\n"
                "1. Dispatch **Sub-Track 1A** GDPR Art. 15 SAR & FOI Act 2014 s. 9 personal-record request (`sar_foi_packets/hse_claddagh_gdpr_foi_s9.md`) covering complete HSE & Claddagh Medical charts and audit trails.\n"
                "2. Dispatch **NI HSC** UK GDPR Art. 15 SAR (`sar_foi_packets/belfast_rvh_bch_castle_park_sar.md`) to Belfast HSC Trust (RVH & BCH) citing **DPA 2018 Sch. 2 Pt. 3 para. 17** for unredacted clinician audit stamps.\n"
                "3. Keep **Sub-Track 1B** (`FAMILY_SIBLING_ADM_2015`) strictly segregated; document exact Date-of-Knowledge milestones and confirm direct plaintiff instructions or *ADM (Capacity) Act 2015* representation.\n\n"
                "### Days 8–30 (Chronology Freeze & Specialist Counsel Triage)\n"
                "4. Ingest returned SAR PDFs into `stedding/dlithe_vault/health/` and run `vault_cli --stage intake` + `--stage extract-pdfs-local`.\n"
                "5. Shortlist an ROI clinical-negligence solicitor (Law Society ROI panel / AVMA-experienced) to audit **Statute of Limitations 1991 s. 2 Date of Knowledge** (remembering PIAB s. 3(d) never pauses the clock!).\n"
                "6. File parallel administrative complaints (**HSE *Your Service Your Say*** / **Mental Health Commission** / **BHSCT MCHP Stage 1–2**) strictly free of civil-litigation threats where MCHP applies.\n\n"
                "### Days 31–90 (*Cooke v Cronin* Expert Gate & Pre-Action Service)\n"
                "7. Through instructed ROI counsel, commission the independent consultant neurology/psychiatry report required under ***Cooke v Cronin* `[1999] IESC 54`**.\n"
                "8. Serve *Civil Liability and Courts Act 2004* **s. 8 Letter of Claim** (ROI) and NI Clinical Negligence Pre-Action Protocol Letter of Claim (NI KBD) only after counsel sign-off."
            ),
        )

        # ------------------------------------------------------------------
        # DOMAIN 2: EDUCATIONAL MALPRACTICE (QUB + NUIG / UoG + DkIT)
        # ------------------------------------------------------------------
        d2 = _render_8_section_dossier(
            con,
            title="Domain 2 — Educational Malpractice (`QUB` Northern Ireland & `NUIG / University of Galway` ROI)",
            generated_at=now_iso,
            case_ids=("uog_dean_of_students_and_mgo", "qub_equality_act_nipso", "dkit_equal_status_ombudsman"),
            domain_pillars=("educational_malpractice",),
            posture_md=(
                f"- **NUIG / University of Galway (`EUR` locked)**: `{nuig['artifacts']}` artifacts · `{nuig['spans']}` extracted spans · `{nuig['email_turns']}` email turns (`corroboration_index = 1.0`).\n"
                f"- **Queen's University Belfast (`GBP` locked)**: `{qub['artifacts']}` artifacts · `{qub['spans']}` extracted spans · `{qub['email_turns']}` email turns.\n"
                f"- **DkIT Comparator Archive (`EUR` locked)**: `{dkit['artifacts']}` artifacts · `{dkit['spans']}` spans (`OMB-160020` / `OMB-160075`).\n"
                "- **Jurisdictional Hard Rule**: Cite **SENDO 2005 & DDA 1995 (NI)** for QUB (NEVER *Equality Act 2010*); cite **Equal Status Acts 2000–2018 & Disability Act 2005** for NUIG/DkIT."
            ),
            limitation_table_md=(
                "| Institution | Track / Forum | Statutory Time Limit | Critical Procedural Gate |\n"
                "| --- | --- | --- | --- |\n"
                "| **NUIG (`IE`)** | WRC Equal Status (`EUR`) | **2 months** Form `ES.1` notice (max 4 mo); **6 months** WRC complaint (max 12 mo) | *Equal Status Act 2000* s. 21 mandatory pre-complaint `ES.1` notification! |\n"
                "| **NUIG (`IE`)** | ROI High Court Order 84 JR (`EUR`) | **3 months** from impugned disciplinary/suspension/withdrawal decision | RSC Order 84 r. 21 — promptness required for *certiorari* quashing invalid suspension. |\n"
                "| **NUIG (`IE`)** | Office of the Ombudsman (`OMB-152443-V2W8R5`) | 12 months administrative window (*Ombudsman (Amendment) Act 2012*) | Does NOT pause WRC or High Court contract (6-yr) / PI (2-yr) clocks. |\n"
                "| **QUB (`UK-NIR`)** | NI County Court (`SENDO 2005` / `DDA 1995`) (`GBP`) | **6 months** less 1 day (+ 2 mo if referred to ECNI conciliation under SENDO) | **NIPSO (`0_latest_nipso_qub_2026.pdf`) does NOT stay County Court or private-landlord clocks!** |\n"
                "| **QUB (`UK-NIR`)** | Whistleblower / Tort / Contract (`GBP`) | 3 mo OITFET (if worker status) / 6 yr contract / 3 yr PI | Audit student vs worker/researcher standing under *PID (NI) Order 1998*. |"
            ),
            elements_rows=[
                ("Actual Prior Knowledge of Disability (`2017–2024`)", "8 longitudinal `Needs Assessment (LENS)` PDFs + `Proof of Registration 2425 11476078.pdf`", "Cross-tabulate exact LENS accommodation clauses against both NUIG MGO and QUB advisor timelines."),
                ("Failure to Make Reasonable Accommodations (`NUIG` & `QUB`)", "MGO/PME refusal correspondence, `a_e_discharge_galway_seizures.png`, QUB disability advisor emails", "Verify exact date of most recent refusal/continuing act for `ES.1` (ROI) and `SENDO` 6-mo (NI) clocks."),
                ("Procedural Unfairness / Ultra Vires Suspension (`NUIG`)", "`0_invalid_suspension_09_09_26.pdf`, `Random Withdrawal`, PSA `INT:2025:0305`, `QA611`", "Confirm status of internal appeal exhaustion vs 3-month High Court Order 84 JR window."),
                ("Whistleblower Mishandling & Retaliatory Eviction (`QUB`)", "`initiate_qub_whistleblower_process_07_25.pdf`, `refusing_to_begin_process_07_25.pdf`, `retaliatory_qub_student_accom_eviction_...`, `belfast_city_hospital_lied_to_by_rvh_lied_to_by_qub.pdf`", "Export missing July–Oct 2025 QUB email headers (`.eml`) to lock exact chronology for NIPSO & counsel."),
            ],
            span_keywords=("qa611", "ombudsman", "suspension", "withdrawal", "mgo", "whistleblow", "nipso", "sendo", "accommodation", "rvh"),
            action_plan_md=(
                "### Days 1–7 (Limitation & Record Audit)\n"
                "1. **NUIG**: Audit exact dates on `0_invalid_suspension_09_09_26.pdf` and `Letter to CMacL 6 Oct 2026.pdf` with an ROI education/public-law solicitor against the **2-month Form ES.1** and **3-month RSC Order 84 Judicial Review** clocks.\n"
                "2. **QUB**: Serve `sar_foi_packets/qub_dpa2018_sar_and_pid_hold.md` demanding all internal whistleblower triage emails, accommodation eviction notes, and third-party communications with RVH/BCH.\n"
                "3. Harvest any unexported `@universityofgalway.ie`, `@qub.ac.uk`, and `@nipso.org.uk` `.eml`/`.mbox` threads using Section 7 queries.\n\n"
                "### Days 8–30 (Administrative & Statutory Pre-Action Steps)\n"
                "4. **NUIG**: Serve draft **Form ES.1** (if within window/continuing-act advice) and file supplemental LENS-to-breach schedule under Ombudsman ref `OMB-152443-V2W8R5`.\n"
                "5. **QUB**: Engage **Equality Commission for Northern Ireland (ECNI)** (`028 9050 0600`) on *SENDO 2005* Part III conciliation & assistance, and submit the contradiction appendix (`initiate_..._07_25` vs `refusing_..._07_25` + RVH/BCH discrepancy) to **NIPSO**.\n\n"
                "### Days 31–90 (Forum Filing Gate)\n"
                "6. **NUIG**: Counsel decision on WRC Equal Status adjudication vs High Court Order 84 JR / 6-year breach-of-student-contract plenary proceedings.\n"
                "7. **QUB**: Issue protective NI County Court Civil Bill (*SENDO 2005* / *DDA 1995*) prior to the 6-month cliff if unresolved, keeping parallel Earlscourt private-landlord deadlines strictly independent."
            ),
        )

        # ------------------------------------------------------------------
        # DOMAIN 3: BANGOR CLUSTER (CASTLE PARK/COURT, 13 BELFAST RD, 56 DUFFERIN AVE)
        # ------------------------------------------------------------------
        d3 = _render_8_section_dossier(
            con,
            title="Domain 3 — Bangor Cluster (`Castle Park Medical / Castle Court`, `13 Belfast Road`, `56 Dufferin Avenue`)",
            generated_at=now_iso,
            case_ids=(
                "bangor_castle_park_medical_redress",
                "bangor_13_belfast_road",
                "bangor_56_dufferin_avenue",
                "bangor_shared_tenancy_and_council",
            ),
            domain_pillars=("bangor_cluster", "nihe_housing"),
            posture_md=(
                f"- **`bangor_castle_park_medical_redress` (`GBP`)**: `{cp['artifacts']}` exhibits · `{cp['spans']}` extracted spans (`BLIP-NI-2026-014` baseline, including `Castle Court` / `Castle Park` primary care & access guide).\n"
                f"- **`bangor_13_belfast_road` (`GBP`)**: `{bfr['artifacts']}` rescued plain-text exhibit · `{bfr['spans']}` span (bedroom speech/accessibility harassment + **sealed Track B food-tampering hold**).\n"
                f"- **`bangor_56_dufferin_avenue` (`GBP`)**: `{duf['artifacts']}` `.docx` exhibits · **`{duf['spans']}` extracted spans** (NI stalking data architecture, NI noise laws, hostility & cognitive damage, hate-crime prompt, trauma & epilepsy).\n"
                f"- **`bangor_shared_tenancy_and_council` (`GBP`)**: `{bms['artifacts']}` master markdown exhibits · `{bms['spans']}` spans (*Southwark LBC v Mills*, `34 dBA` night threshold, DARVO, JSB NI *Green Book* 6th Ed., LSANI Reg. 34)."
            ),
            limitation_table_md=(
                "| Bangor Track | Forum (`GBP`) | Statutory Limitation / Target | Critical Firewall / Rule |\n"
                "| --- | --- | --- | --- |\n"
                "| **Castle Park Compartment A (SAR)** | Practice DPO -> ICO (`DPA 2018 s. 165`) | **1 calendar month** (*UK GDPR Art. 12(3)*) | Demand EMIS/Vision `VIEW_ATTACHMENT` logs citing **DPA 2018 Sch. 2 Pt. 3 para. 17**; withhold s. 167 court threats during MCHP. |\n"
                "| **Castle Park Compartment B (MCHP / SPPG)** | Practice -> DoH SPPG (`Para. 107` / RO) -> NIPSO | Stage 1: `5 wd`; Stage 2: `20 wd`; NIPSO: `6 mo` post-exhaustion | **1 Jan 2026 MCHP Cessation Guard**: MUST pass `vault_cli --stage mchp-lint` with **zero** litigation/damages tokens! |\n"
                "| **Castle Park Compartment C (DDA s. 25)** | ECNI (`s. 28`) -> NI County Court (`s. 25`) | **`(act_date + 6 months) - 1 day`** (*DDA 1995* Sch. 3 Pt. II para. 6(1)) | Quantify persuasively under **6 Apr 2026 Ninth Addendum *Vento* bands** (`£12,600–£37,700` middle / `£37,700–£62,900` upper). |\n"
                "| **13 Belfast Rd & 56 Dufferin Ave (Civil)** | NI County Court / High Court KBD / Ards & North Down BC | **3 years** PI/harassment injury; **6 years** tenancy/contract; **1 year** defamation | JSB NI *Green Book* (6th Ed.) *talem qualem* C-PTSD & cognitive reflex-epilepsy brackets. |\n"
                "| **13 Belfast Rd & 56 Dufferin Ave (Track B)** | PSNI / PPS NI (SEALED) | Summary: 6 mo; Indictable (*Harassment Art. 4/6*, *Stalking Act 2022*, *OAPA 1861 s. 24/47*, *s. 5(3) false report*): no 6-mo bar | Strictly quarantined from Track A civil bundles. |"
            ),
            elements_rows=[
                ("Double-Bind GMS Breach & Sch. 5 Para. 21 Defeat (`Castle Park`)", "`S.R. 2004 No. 140` Reg. 15(6)/(8), Reg. 20 & Sch. 5 paras 15, 17, 20, 21(1)(b), 107", "Export exact SMS timestamps (`T0` registration confirm, `T1` paper block, `T3 = T2+4d` routine offer) into `clinical_forensics.communication_artifacts`."),
                ("Binary EHR Audit-Log Probity Fork (`SPPG RO` vs `NIMDTA RO`)", "`DPA 2018 Sch. 2 para. 17` + `S.R. 2004/149` + `S.R. 2010/222` Sch. 1 Pt. 1", "Await SAR EMIS/Vision `VIEW_ATTACHMENT` table to lock Branch A (GMC GMP 2024 paras 81–82) vs Branch B (actual prior disability knowledge)."),
                ("Lawful Domestic Speech & Auxiliary-Aid Protection (`13 Belfast Rd` & `56 Dufferin`)", "*Southwark LBC v Mills* `[1999]`, *Noise Act 1996* (`34 dBA`), *DDA 1995 (NI)*, ECHR Arts. 8 & 10", "Pair Ards & North Down BC Environmental Health non-breach records with Castle Park unilateral-hearing/speech-to-text clinical evidence."),
                ("Course of Harassment, Stalking & *Talem Qualem* Seizure Exacerbation", "*Protection from Harassment (NI) Order 1997* Art. 5, *Protection from Stalking Act (NI) 2022*, `7` Dufferin `.docx` exhibits (`1,002` spans) + `belfast_road`", "Separate Track A civil injunction/damages schedule from sealed Track B PSNI food-tampering & false-police-report packet."),
            ],
            span_keywords=("epilepsy", "seizure", "mchp", "sppg", "stalking", "noise", "34 dba", "southwark", "darvo", "harassment", "belfast road", "dufferin"),
            action_plan_md=(
                "### Days 1–7 (Compartments A & B + Track 5 Unblocking)\n"
                "1. Serve **Compartment A** (`bangor_castle_park_medical_redress/compartments/compartment_a_uk_gdpr_sar_ico.md`) on Castle Park Medical DPO demanding full health record + unredacted EMIS/Vision `VIEW_ATTACHMENT` audit trail under **DPA 2018 Sch. 2 Pt. 3 para. 17**.\n"
                "2. Re-verify **Compartment B** via `vault_cli --stage mchp-lint` (`forbidden_tokens == []`) and submit to Practice Complaints Manager + **DoH SPPG** (`complaints.sppg@hscni.net`) requesting **S.R. 2004/140 Sch. 5 para. 107** review and BSO `HSC/R1` / `HS200` registration confirmation (`0300 555 0113`).\n"
                "3. Submit **Track 5** DfC NI `UC50` / `LCWRA` packet citing **S.R. 1976/175 reg. 2(1)(b)** & **S.R. 2019/77** (without waiting for an NI GP fit note).\n\n"
                "### Days 8–30 (Bangor Housing Advocacy, LSANI & SAR Probity Evaluation)\n"
                "4. Present the Bangor Shared-Tenancy & Acoustic brief (`03` + `04` dossiers) to **Housing Rights NI** (`028 9024 5640`) / **Law Centre NI** and instruct an NI civil solicitor on **LSANI Regulation 34** legal aid for Harassment Restraining Order / damages.\n"
                "5. Keep the `13 Belfast Road` kitchen food-interference and disproven-police-report incidents strictly inside **Track B (`CRIMINAL_HOLD`)** for PSNI / PONI review.\n"
                "6. Upon SAR receipt (or Day-31 silence -> **ICO DPA 2018 s. 165** complaint), run `vault_cli --stage bangor-forensics` to lock Branch A vs Branch B and route to **SPPG RO** or **NIMDTA RO**.\n\n"
                "### Days 31–90 (Compartment C County Court Gate & NIPSO Clinical Escalation)\n"
                "7. Engage **ECNI** under **DDA 1995 s. 28** and serve **s. 56** statutory questionnaire.\n"
                "8. Issue **DDA 1995 s. 25** NI County Court Civil Bill strictly prior to **`(act_date + 6 months) - 1 day`**, and escalate final MCHP Stage 2 outcome to **NIPSO** under *2016 c. 4 (N.I.)* ss. 15(2)(b) & 16(2)(b)."
            ),
        )

        # ------------------------------------------------------------------
        # DOMAIN 4: NIHE HOMELESSNESS, LICENSEE REVIEW & DDA 1995 s. 21D
        # ------------------------------------------------------------------
        d4 = _render_8_section_dossier(
            con,
            title="Domain 4 — NIHE Homelessness, HMO Licensee Noise/Speech Defense, Earlscourt Link & `DDA 1995 s. 21D`",
            generated_at=now_iso,
            case_ids=("belfast_nihe_homelessness_intimidation", "belfast_earlscourt_deposit_lockout_psni"),
            domain_pillars=("nihe_housing",),
            posture_md=(
                f"- **`belfast_nihe_homelessness_intimidation` (`GBP`)**: `{nihe['artifacts']}` core exhibits (`nihe.pdf` 10 pp. + `university_quarter_housing_ltd`) · **`{nihe['spans']}` extracted spans** + cross-linked `22_09_2024` RVH TBI & PSNI threat-to-life exhibits.\n"
                f"- **`belfast_earlscourt_deposit_lockout_psni` (`GBP`)**: `56 Earlscourt Street, Belfast BT12 7AS` — TDS NI `NI31001306` unilateral expiry notice (`16/03/2025`), September 2024 RVH TBI hospitalisation, landlord key refusal & PSNI threat-to-life displacement feeding statutory homelessness priority need."
            ),
            limitation_table_md=(
                "| Housing / Tenancy Remedy | Forum (`GBP`) | Statutory Deadline | Critical Trap / Rule |\n"
                "| --- | --- | --- | --- |\n"
                "| **NIHE Statutory Internal Review** | NIHE Review Team (*Housing (NI) Order 1988 Art. 11A*) | **21 days** from notification of adverse homelessness/suitability decision | Request interim accommodation continuation pending review! |\n"
                "| **NIHE Point-of-Law Appeal** | NI County Court (*Art. 11B*) | **21 days** from Art. 11A review decision | County Court may extend only on good reason shown. |\n"
                "| **Unlawful Summary Licensee Action / Failure to Inquire** | NI High Court KBD Judicial Review (*RCJ Order 53*) | Promptly and within **3 months** | Emergency interim relief available via LSANI emergency certificate. |\n"
                "| **NIHE Reasonable-Adjustment Failure** | NI County Court (*DDA 1995 ss. 19–21, 21B–21E, 25*) | **`(act_date + 6 months) - 1 day`** | **s. 21D(2)(b)** places the legal burden on NIHE to prove justification! |\n"
                "| **56 Earlscourt St Deposit & Unlawful Eviction** | NI County Court / Belfast City Council (*TDS Regs 2012*, *Rent Order 1978 Art. 54*) | **3 years** PI (*Art. 7 DoK* / *Arts. 48–50*) · **6 years** contract/tenancy | **NIPSO review of QUB/NIHE does NOT pause private landlord clocks!** |"
            ),
            elements_rows=[
                ("Apparent Priority Need & Vulnerability (*Art. 5* / *Art. 8* Interim Duty)", "Sep 2024 RVH TBI records, PSNI `22_09_24` threat-to-life notice, cognitive reflex epilepsy & C-PTSD dossier", "Ensure PSNI incident reference metadata and clinical barrier summary are formally receipted on NIHE file."),
                ("DDA 1995 s. 21D Crisis-Transfer Reasonable Adjustments", "`track5_cta_welfare_and_nihe_unblocking.md` + Castle Park / RoI neurology barrier list", "Serve written notice barring unassisted single-day physical packing or simultaneous in-person attendance during transfers."),
                ("HMO Licensee Speech-to-Text & Acoustic Attenuation Defense (`nihe.pdf` pp. 2–6)", "`nihe.pdf` (`166` spans): `55–60 dBA` speech minus `50–55 dB` wall SRI < `34 dBA` *Noise Act 1996* night limit", "Distinguish Council Environmental Health statutory noise verification from unverified co-resident DARVO complaints."),
                ("Instagram Public-Upload Safeguarding Shield (`nihe.pdf` p. 7) & Earlscourt `NI31001306`", "`463` SHA-256 preserved IG media rows in `ciandlithe_private_instagram` + TDS NI `NI31001306` (`16/03/2025`)", "Keep HMO incident clips archived OFF public Instagram feeds while preserving local SHA-256 vault originals; export full TDS NI email thread."),
            ],
            span_keywords=("nihe", "environmental health", "55", "dba", "speech", "instagram", "licensee", "hmo", "interim", "dda", "deposit"),
            action_plan_md=(
                "### Days 1–7 (Statutory Notices, IG Safeguard & Earlscourt Email Drop)\n"
                "1. **Instagram Safeguarding Check (`nihe.pdf` p. 7)**: Confirm any video/audio involving HMO co-residents is **archived/removed from public Instagram visibility** while retaining the SHA-256 verified original inside `stedding/dlithe_vault/`.\n"
                "2. Serve written **DDA 1995 ss. 19–21 & 21B–21E (`s. 21D(2)(b)`) Reasonable-Adjustment & Speech-to-Text Auxiliary-Aid Notice** on NIHE (`track5_cta_welfare_and_nihe_unblocking.md`).\n"
                "3. Copy the `16/03/2025` TDS Northern Ireland (`NI31001306`) email `.eml`/PDF and landlord key-refusal messages into `stedding/dlithe_vault/private_case_evidence/belfast/earlscourt_street/` and run `vault_cli --stage intake`.\n\n"
                "### Days 8–30 (21-Day Art. 11A Review & Council Enforcement)\n"
                "4. For any adverse NIHE suitability, licensee, or discharge decision, lodge a written **Article 11A Statutory Review Request within 21 days** supported by Housing Rights NI / Law Centre NI.\n"
                "5. Submit factual deposit/lockout inquiry regarding `56 Earlscourt Street (BT12 7AS)` (`NI31001306`) to TDS NI & Belfast City Council Environmental Health (Private Tenancies unit).\n\n"
                "### Days 31–90 (County Court Art. 11B / Civil Bill Gate)\n"
                "6. Instruct NI housing/tenancy solicitor on (a) **Art. 11B County Court appeal** (`21 days` post-review) or Order 53 JR if NIHE breaches Part II duties, and (b) separate **NI County Court Civil Bill** against the Earlscourt private landlord (*Tenancy Deposit Schemes Regs (NI) 2012* + *Rent (NI) Order 1978* Art. 54)."
            ),
        )

        # ------------------------------------------------------------------
        # DOMAIN 5: CROSS-BORDER ERIC_CASE (GALWAY / LONDON / BELFAST)
        # ------------------------------------------------------------------
        d5 = _render_8_section_dossier(
            con,
            title="Domain 5 — Cross-Border `eric_case` (Galway / London / Belfast Threat Hold, Harassment & Shared-Work Contract)",
            generated_at=now_iso,
            case_ids=("eric_employer_breach",),
            domain_pillars=("cross_border_eric_threat_and_contract",),
            posture_md=(
                f"- **Total Indexed Footprint**: `{eric['artifacts']}` unique first-party exhibits · **`{eric['spans']}` extracted spans** · **`{eric_av_cnt}` `ffprobe`-verified audio/video exhibits** (`35` `.opus` voice notes + video captures).\n"
                f"- **Artifact Sub-Track Partition**:\n"
                f"  - `CRIMINAL_HOLD_AND_HARASSMENT_REVIEW`: `{eric_standing.get('CRIMINAL_HOLD_AND_HARASSMENT_REVIEW', 0)}` exhibits (SMS/WhatsApp/Telegram screenshots, `.opus` voice notes, Sept 2024 IG JSONs).\n"
                f"  - `CIVIL_CONTRACT_QUANTUM_MERUIT`: `{eric_standing.get('CIVIL_CONTRACT_QUANTUM_MERUIT', 0)}` exhibits (`evidence_of_verbal_contract_sharing_work` + `ethena_dilution_time_limit` PDFs/JSONs/MDs).\n"
                f"  - `SHARED_FACT`: `{eric_standing.get('SHARED_FACT', 0)}` exhibits.\n"
                f"- **Parsed Messaging Chronology (`case_messaging_chronology`)**: `CRIMINAL_HOLD={eric_msgs.get('CRIMINAL_HOLD', 0)}` · `CIVIL_CONTRACT_QUANTUM_MERUIT={eric_msgs.get('CIVIL_CONTRACT_QUANTUM_MERUIT', 0)}` · `SHARED_FACT={eric_msgs.get('SHARED_FACT', 0)}`.\n"
                "- **Hard Boundary**: Strictly first-party vault files only (`LICENSE.md §5.1–§5.2` — zero external OSINT wallet/asset surveillance; **ZERO direct contact** with respondent)."
            ),
            limitation_table_md=(
                "| Sub-Track | Territorial Forum & Currency | Statutory Limitation Period | Critical Conflict-of-Laws & Risk Rule |\n"
                "| --- | --- | --- | --- |\n"
                "| **Track B1 — London Threats to Life** | Metropolitan Police / CPS (E&W) | Indictable (*OAPA 1861 s. 16*, *PHA 1997 s. 4*): no 6-mo summary bar | Update existing **Met Crime Reference** remotely from Belfast (Victims' Code / PSNI mutual assistance). |\n"
                "| **Track B2 — Galway Threats / Harassment** | An Garda Síochána / DPP (ROI) | Indictable (*NFOAPA 1997 ss. 5, 10* / *2020 Act*): no 6-mo summary bar | Keep original `.txt`/`.json`/`.opus` files byte-for-byte unaltered (`SHA-256`). |\n"
                "| **Track A1 — London Civil Harassment** | E&W High Court KBD / County Court (`GBP`) | **6 years** (*PHA 1997 s. 3* / *Limitation Act 1980 s. 27AB*!) · **3 years** standalone PI | Crucial advantage: E&W statutory harassment carries a **6-year** clock (unlike 3-yr PI). |\n"
                "| **Track A1 — Galway Civil Harassment / PI** | ROI High Court / Circuit Court (`EUR`) | **2 years** PI (*1991 Act s. 3*) · **6 years** non-PI tort | Cannot sue in Belfast court solely due to claimant's current NI residence unless NI jurisdictional gateway applies. |\n"
                "| **Track A2 — Verbal Contract / Shared Work / *Quantum Meruit*** | E&W High Court (`GBP`) or ROI High Court (`EUR`) | **6 years** from breach/accrual (E&W *1980 Act s. 5*; ROI *1957 Act s. 11*) | Post-July 2025 **Hague Judgments Convention 2019** enables UK <-> ROI money-judgment recognition after trial. |\n"
                "| **Pre-Judgment Worldwide Freezing Order (*Mareva*)** | Forum court only (Extraordinary) | N/A — ancillary interim remedy | **HIGH COST-RISK CAUTION**: Requires verified proof of respondent's personal assets + dissipation risk + **cross-undertaking in damages**. Do NOT pursue without senior counsel clearance. |"
            ),
            elements_rows=[
                ("Track B — Credible Threat-to-Life & Course of Harassment", "`18+` `CRIMINAL_HOLD` chat turns, `35` `.opus` voice notes (`case_av_forensic_inventory`), Sept 2024 IG JSONs, existing Met Crime Reference", "Transcribe priority `.opus` voice notes offline locally and compile exact timestamped exhibit index for Met OIC."),
                ("Track A1 — Territorial Forum Link (London vs Galway vs Belfast)", "Location-tagged WhatsApp/Telegram messages (`Galway`, `London`) + medical C-PTSD/TBI exacerbation records", "Have dual-qualified (NI/E&W or NI/ROI) counsel confirm respondent's current domicile for service (`CJJA 1982 Sch. 4` vs *Brussels Ia*)."),
                ("Track A2 — Contractual Agreement or *Quantum Meruit* Shared Work", "`358+` files in `evidence_of_verbal_contract_sharing_work` (`214` MDs, `54` JSONs, `26` PDFs) + `30+` contract chat turns", "Isolate the top 10–15 smoking-gun written messages showing explicit promise of remuneration/split vs informal collaboration."),
                ("Track A2 — Breach / Dilution / Valuation Anchor", "`ethena_dilution_time_limit` (`3` PDFs) + Git/timestamp commit & contribution proofs", "Counsel must verify certainty of terms & governing law before any letter before claim (and only after confirming no prejudice to Met criminal file)."),
            ],
            span_keywords=("contract", "equity", "dilution", "ethena", "threat", "london", "galway", "share", "repo", "agreement", "police"),
            action_plan_md=(
                "### Days 1–7 (Safety Lock & Track B Custody Packaging from Belfast)\n"
                "1. **Strict Zero-Contact Rule**: Maintain **zero direct or indirect contact** with the respondent across all platforms.\n"
                "2. Record your existing **Metropolitan Police Crime Reference Number** inside gitignored `stedding/dlithe_vault/case_party_overlays.yaml` (`MET_CRIME_REF_HOLD`).\n"
                "3. Review the `ffprobe`-verified `35` `.opus` voice notes and `18+` `CRIMINAL_HOLD` WhatsApp/Telegram turns in Section 6 (or Marimo `05`) to shortlist the exact threat-to-life exhibits.\n\n"
                "### Days 8–30 (Remote Belfast → Met Police / Garda Update & Dual-Qualified Counsel Triage)\n"
                "4. Submit a concise, chronological **Remote Victim Supplementary Evidence Schedule** (referencing your existing Met Crime Reference, SHA-256 hashes, and requesting Victims' Code update / remote statement capture via PSNI liaison in Belfast so no travel to London is needed); lodge parallel Galway territorial threat report with **An Garda Síochána** where applicable.\n"
                "5. Assemble a clean **Top-20 Shared-Work & Representation Bundle** from `evidence_of_verbal_contract_sharing_work` and `ethena_dilution_time_limit` (dates, exact quotes, deliverables delivered, and promised terms).\n\n"
                "### Days 31–90 (Conflict-of-Laws Counsel Opinion — Before Any Civil Letter Before Action)\n"
                "6. Instruct a Belfast-accessible **dual-qualified commercial/civil litigation solicitor** (admitted in NI + E&W or NI + ROI) to provide a written merits & forum opinion on:\n"
                "   - **Forum**: England & Wales High Court/County Court (benefiting from the **6-year** *PHA 1997* s. 3 / s. 27AB harassment clock + 6-yr contract) vs Republic of Ireland High Court.\n"
                "   - **Sequencing**: Ensuring civil pre-action correspondence does not interfere with active Met Police / Garda inquiries.\n"
                "   - **Cost Protection**: Proceeding via ordinary money/damages claim + Hague 2019 enforcement rather than high-exposure *ex parte* freezing-order applications unless counsel confirms strict *Mareva* asset & dissipation thresholds are met."
            ),
        )

        # Write SAR / FOI Starter Packets
        (sar_dir / "hse_claddagh_gdpr_foi_s9.md").write_text(
            "# Draft SAR / FOI s. 9 Packet — HSE & Primary Care (ROI)\n\n"
            "Request complete clinical records, prescribing histories, and access audit logs under **GDPR Art. 15** and reserve **Art. 16** / **FOI Act 2014 s. 9** personal-record rectification. Keep Sub-Track 1A direct requests strictly separate from any Sub-Track 1B request lacking *Assisted Decision-Making (Capacity) Act 2015* / direct plaintiff authorisation.\n",
            encoding="utf-8",
        )
        (sar_dir / "belfast_rvh_bch_castle_park_sar.md").write_text(
            "# Draft UK GDPR Art. 15 SAR — Belfast HSC Trust (RVH / BCH) & Castle Park Medical\n\n"
            "Demand full health records and unredacted user-stamped EHR access audit trails (`VIEW_ATTACHMENT`, `VIEW_RECORD`, `WRITE_NOTE`, `MODIFY_PRIOR_ENTRY`) citing **Data Protection Act 2018 Schedule 2, Part 3, Paragraph 17** (health data test overriding clinician third-party name redaction).\n",
            encoding="utf-8",
        )
        (sar_dir / "qub_dpa2018_sar_and_pid_hold.md").write_text(
            "# Draft DPA 2018 SAR & Litigation Hold — Queen's University Belfast\n\n"
            "Request all internal whistleblower intake/refusal records (`July–Oct 2025`), third-party correspondence with RVH/BCH, disability advisor notes, and student accommodation eviction records under **UK GDPR Art. 15 / DPA 2018**. Cite **SENDO 2005 / DDA 1995 (NI)** (never *Equality Act 2010*).\n",
            encoding="utf-8",
        )
        (sar_dir / "nuig_gdpr_art15_and_foi2014_pack.md").write_text(
            "# Draft GDPR Art. 15 & FOI Act 2014 Request — University of Galway (NUIG)\n\n"
            "Request all records, minutes, and audit logs relating to `QA611`, PSA `INT:2025:0305`, suspension/withdrawal notices, School of Education PME/MGO refusal, and `2017–2024` LENS Needs Assessment implementation.\n",
            encoding="utf-8",
        )

        paths_map = {
            "01_medical": dom_dir / "01_MEDICAL_MALPRACTICE_HSE_AND_NI_HSC_DOSSIER.md",
            "02_education": dom_dir / "02_EDUCATIONAL_MALPRACTICE_QUB_AND_NUIG_DOSSIER.md",
            "03_bangor": dom_dir / "03_BANGOR_CASTLE_COURT_13_BELFAST_RD_56_DUFFERIN_DOSSIER.md",
            "04_nihe": dom_dir / "04_NIHE_HOMELESSNESS_LICENSEE_AND_DDA_S21D_DOSSIER.md",
            "05_eric": dom_dir / "05_ERIC_CASE_GALWAY_LONDON_BELFAST_DUAL_TRACK_DOSSIER.md",
        }
        paths_map["01_medical"].write_text(d1, encoding="utf-8")
        paths_map["02_education"].write_text(d2, encoding="utf-8")
        paths_map["03_bangor"].write_text(d3, encoding="utf-8")
        paths_map["04_nihe"].write_text(d4, encoding="utf-8")
        paths_map["05_eric"].write_text(d5, encoding="utf-8")

        alert_rows = (
            con.execute(
                "SELECT severity, alert_code, case_id, message "
                "FROM ciandlithe_private.domain_safeguarding_and_limitation_alerts ORDER BY severity, alert_code"
            ).fetchall()
            if has_alerts
            else []
        )

        line_counts = {k: len(p.read_text(encoding="utf-8").splitlines()) for k, p in paths_map.items()}
        road_lines = [
            "# Five-Domain Executive Priority Roadmap (`sruth/ciandlithe` Phase 11 Deep Edition)\n",
            f"> Generated: `{now_iso}` | **Zone-B `PRIVATE_VAULT` (gitignored)** | `analyst_review_required = True` | `automated_submission_allowed = False`\n",
            "## 1. Dossier Inventory & Extracted Evidence Depth\n",
            "| Domain Dossier | Lines | Artifacts | Extracted Spans | Email / Chat / AV Highlights |",
            "| --- | ---: | ---: | ---: | --- |",
            f"| `01_MEDICAL_MALPRACTICE_HSE_AND_NI_HSC_DOSSIER.md` | {line_counts['01_medical']} | {hse['artifacts'] + nihsc['artifacts'] + cp['artifacts']} | {hse['spans'] + nihsc['spans'] + cp['spans']} | HSE `1A={hse_standing.get('CLAIMANT_DIRECT', 0)}` / `1B={hse_standing.get('FAMILY_SIBLING_ADM_2015', 0)}`; `{hse['email_turns'] + nihsc['email_turns']}` email turns |",
            f"| `02_EDUCATIONAL_MALPRACTICE_QUB_AND_NUIG_DOSSIER.md` | {line_counts['02_education']} | {nuig['artifacts'] + qub['artifacts'] + dkit['artifacts']} | {nuig['spans'] + qub['spans'] + dkit['spans']} | NUIG `{nuig['email_turns']}` turns; QUB `{qub['email_turns']}` turns; DkIT `{dkit['email_turns']}` turns |",
            f"| `03_BANGOR_CASTLE_COURT_13_BELFAST_RD_56_DUFFERIN_DOSSIER.md` | {line_counts['03_bangor']} | {cp['artifacts'] + bfr['artifacts'] + duf['artifacts'] + bms['artifacts']} | {cp['spans'] + bfr['spans'] + duf['spans'] + bms['spans']} | Compartments A/B/C (`mchp_lint` clean) + 4 Bangor 5-file packs |",
            f"| `04_NIHE_HOMELESSNESS_LICENSEE_AND_DDA_S21D_DOSSIER.md` | {line_counts['04_nihe']} | {nihe['artifacts'] + earl['artifacts']} | {nihe['spans'] + earl['spans']} | `nihe.pdf` 10 pp. + Earlscourt `NI31001306` + RVH/PSNI cross-links |",
            f"| `05_ERIC_CASE_GALWAY_LONDON_BELFAST_DUAL_TRACK_DOSSIER.md` | {line_counts['05_eric']} | {eric['artifacts']} | {eric['spans']} | `{sum(eric_msgs.values())}` chat rows (`{eric_msgs.get('CRIMINAL_HOLD', 0)}` hold) + `{eric_av_cnt}` `ffprobe` AV files |",
            "\n## 2. Active Statutory, Standing & Safeguarding Gates\n",
            "| Severity | Alert Code | Case ID | Action Summary |",
            "| --- | --- | --- | --- |",
        ]
        for sev, code, cid, msg in alert_rows:
            road_lines.append(f"| `{sev}` | `{code}` | `{cid}` | {msg} |")

        road_lines.extend(
            [
                "\n## 3. Master Execution Sequence Across All 5 Domains (Next 14 Days)\n",
                "1. **Bangor & NIHE Immediate Filings (Domain 3 & 4)**: Dispatch Castle Park **Compartment A** (SAR + `DPA 2018 Sch. 2 para. 17`), lint-clean **Compartment B** (MCHP / SPPG `Para. 107`), **Track 5** (`S.R. 1976/175 reg. 2(1)(b)` UC50 + NIHE `DDA s. 21D` notice), and verify HMO recordings are archived OFF public Instagram feeds (`nihe.pdf` p. 7).",
                "2. **Earlscourt & QUB / NUIG Limitation Locks (Domain 2 & 4)**: Drop the `16/03/2025` TDS NI `NI31001306` email into `earlscourt_street/`, serve QUB & NUIG SARs, and audit NUIG `ES.1` (2-mo) / Order 84 JR (3-mo) + QUB `SENDO` (6-mo) deadlines with ROI/NI solicitors (remembering NIPSO never stays court or landlord clocks).",
                "3. **HSE Medical Malpractice Records & Standing Gate (Domain 1)**: Dispatch Sub-Track 1A HSE/Claddagh GDPR Art. 15 & FOI s. 9 requests, keep Sub-Track 1B (`2017–2026` sibling track) separated pending *ADM Act 2015* / direct plaintiff authority, and instruct ROI clinical-negligence counsel toward the mandatory *Cooke v Cronin* expert report (PIAB s. 3(d) exempt).",
                "4. **`eric_case` Remote Criminal Update & Dual-Qualified Forum Opinion (Domain 5)**: Maintain **zero direct contact**, send the SHA-256 supplementary threat/voice-note schedule remotely from Belfast under your existing Met Crime Reference (+ Garda for Galway), and obtain dual-qualified E&W/ROI counsel advice on the 6-year E&W *PHA 1997 s. 27AB* / 6-year contract track before any civil letter before claim.",
            ]
        )
        roadmap_path = dom_dir / "FIVE-DOMAIN-EXECUTIVE-PRIORITY-ROADMAP.md"
        roadmap_path.write_text("\n".join(road_lines) + "\n", encoding="utf-8")

        return {
            "ok": True,
            "output_dir": str(dom_dir),
            "dossiers_written": 5,
            "sar_packets_written": 4,
            "dossier_line_counts": line_counts,
            "roadmap_path": str(roadmap_path),
            "counts": {
                "hse": hse,
                "ni_hsc_rvh": nihsc,
                "qub": qub,
                "nuig": nuig,
                "dkit": dkit,
                "castle_park": cp,
                "belfast_road": bfr,
                "dufferin_avenue": duf,
                "bangor_master": bms,
                "nihe": nihe,
                "eric_case": eric,
            },
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_calls": True,
        }
    finally:
        con.close()


__all__ = ["build_five_domain_master_dossiers"]
