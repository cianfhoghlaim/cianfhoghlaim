# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Deterministic HSC MCHP Lexical Firewall, EHR Probity Fork & DDA 1995 s. 25 Watchdog.

Implements the core deterministic verification logic of `BLIP-NI-2026-014`
(**NI Healthcare Redress Agent Architecture**) with zero network calls and zero
cloud LLM dependencies:
  1. `deterministic_mchp_lint(draft_text, forum)` — rejects litigation-freeze
     tokens on `FORUM_PRACTICE_MCHP_STAGE1_2`, `FORUM_SPPG_HONEST_BROKER`, and
     `FORUM_NIPSO_S15_S16` so outbound Compartment B drafts never trigger the
     1 January 2026 NI GP MCHP cessation clause.
  2. `ProbityForkEvaluator.evaluate(...)` — maps EMIS Web / Vision `VIEW_ATTACHMENT`
     audit timestamps to `BRANCH_A_PROBITY_DISHONESTY` (GMC GMP 2024 paras 81–82 +
     UK GDPR Art. 16 factual rectification addendum) vs
     `BRANCH_B_ACTUAL_DISABILITY_KNOWLEDGE` (actual notice + supplementary notice
     of dispute), routing `GP_REGISTRAR_TRAINEE` → `FORUM_NIMDTA_REGISTRAR_RO`
     and sessional/partner GPs → `FORUM_SPPG_PERFORMERS_RO` (*S.R. 2010 No. 222*).
  3. `compute_dda_s25_hard_deadline(act_date_iso)` — deterministic
     `(act_date + 6 months) - 1 day` per *DDA 1995* Sch. 3 Part II para. 6(1).
  4. `VENTO_BANDS_APRIL_2026` — Ninth Addendum Presidential Guidance (30 Mar 2026,
     effective 6 Apr 2026) persuasive NI County Court injury-to-feelings bands.
"""
from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Any


class ActorRole(StrEnum):
    GP_PARTNER = "GP_PARTNER"
    SESSIONAL_LOCUM_GP = "SESSIONAL_LOCUM_GP"
    GP_REGISTRAR_TRAINEE = "GP_REGISTRAR_TRAINEE"
    PRACTICE_MANAGER = "PRACTICE_MANAGER"
    RECEPTION_ADMIN = "RECEPTION_ADMIN"
    SEHSCT_OOH_CLINICIAN = "SEHSCT_OOH_CLINICIAN"
    PHARMACIST_REG225 = "PHARMACIST_REG225"
    BSO_REGISTRATION_OFFICER = "BSO_REGISTRATION_OFFICER"
    NIHE_HOMELESSNESS_OFFICER = "NIHE_HOMELESSNESS_OFFICER"
    DFC_NI_DECISION_MAKER = "DFC_NI_DECISION_MAKER"
    PATIENT_CLAIMANT = "PATIENT_CLAIMANT"


class EhrActionType(StrEnum):
    VIEW_ATTACHMENT = "VIEW_ATTACHMENT"
    WRITE_NOTE = "WRITE_NOTE"
    CODE_ENTRY = "CODE_ENTRY"
    VIEW_RECORD = "VIEW_RECORD"
    MODIFY_PRIOR_ENTRY = "MODIFY_PRIOR_ENTRY"


class TargetForum(StrEnum):
    FORUM_PRACTICE_MCHP_STAGE1_2 = "FORUM_PRACTICE_MCHP_STAGE1_2"
    FORUM_SPPG_HONEST_BROKER = "FORUM_SPPG_HONEST_BROKER"
    FORUM_SPPG_CONTRACT_PARA107 = "FORUM_SPPG_CONTRACT_PARA107"
    FORUM_SPPG_PERFORMERS_RO = "FORUM_SPPG_PERFORMERS_RO"
    FORUM_NIMDTA_REGISTRAR_RO = "FORUM_NIMDTA_REGISTRAR_RO"
    FORUM_NIPSO_S15_S16 = "FORUM_NIPSO_S15_S16"
    FORUM_ICO_DPA2018_S165 = "FORUM_ICO_DPA2018_S165"
    FORUM_ECNI_S28_DDA_S25_COUNTY_COURT = "FORUM_ECNI_S28_DDA_S25_COUNTY_COURT"
    FORUM_DFC_NI_UC_PIP = "FORUM_DFC_NI_UC_PIP"
    FORUM_NIHE_PART_II_DDA = "FORUM_NIHE_PART_II_DDA"


@dataclass(frozen=True)
class EhrAuditLogEntry:
    log_row_id: str
    ehr_platform: str
    user_id: str
    clinician_role: ActorRole
    action_type: EhrActionType
    event_iso_timestamp: str
    target_attachment_name: str | None = None
    user_display_name: str | None = None
    snomed_code: str | None = None
    snomed_term: str | None = None
    timestamp_delta_seconds: int = 0


@dataclass(frozen=True)
class ProbityForkEvaluation:
    consultation_iso_timestamp: str
    clinician_role: ActorRole
    verbal_claim_read_roi_report: bool
    prior_view_attachment_found: bool
    matched_audit_log_ids: tuple[str, ...]
    active_branch: str
    engaged_gmc_gmp_2024_paras: tuple[int, ...]
    performers_list_ro_target: TargetForum
    uk_gdpr_art16_remedy: str
    evidentiary_rationale: str


FORBIDDEN_MCHP_LITIGATION_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bcounty\s+court\b",
        r"\bhigh\s+court\b",
        r"\bcivil\s+bill\b",
        r"\bpre[-\s]?action\s+protocol\b",
        r"\bletter\s+before\s+(?:claim|action)\b",
        r"\bsection\s+25\b",
        r"\bsection\s+167\b",
        r"\bvento\b",
        r"\binjury\s+to\s+feelings\b",
        r"\bdamages\b",
        r"\bvicarious\s+liability\b",
        r"\binstruct(?:ed|ing)?\s+(?:counsel|solicitors)\s+to\s+issue\b",
        r"\bformal\s+legal\s+(?:action|proceedings)\b",
        r"\blitigation\b",
        r"\bwrit\b",
    )
)

MCHP_SENSITIVE_FORUMS: frozenset[TargetForum] = frozenset(
    {
        TargetForum.FORUM_PRACTICE_MCHP_STAGE1_2,
        TargetForum.FORUM_SPPG_HONEST_BROKER,
        TargetForum.FORUM_NIPSO_S15_S16,
    }
)

VENTO_BANDS_APRIL_2026: dict[str, dict[str, Any]] = {
    "LOWER_1300_12600": {
        "currency": "GBP",
        "low": 1300.0,
        "high": 12600.0,
        "effective_from": "2026-04-06",
        "source": "Ninth Addendum Presidential Guidance (30 Mar 2026) — persuasive NI County Court quantum",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "MIDDLE_12600_37700": {
        "currency": "GBP",
        "low": 12600.0,
        "high": 37700.0,
        "effective_from": "2026-04-06",
        "source": "Ninth Addendum Presidential Guidance (30 Mar 2026) — persuasive NI County Court quantum",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "UPPER_37700_62900": {
        "currency": "GBP",
        "low": 37700.0,
        "high": 62900.0,
        "effective_from": "2026-04-06",
        "source": "Ninth Addendum Presidential Guidance (30 Mar 2026) — persuasive NI County Court quantum",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "EXCEPTIONAL_GT_62900": {
        "currency": "GBP",
        "low": 62900.0,
        "high": None,
        "effective_from": "2026-04-06",
        "source": "Ninth Addendum Presidential Guidance (30 Mar 2026) — exceptional cases only",
        "reference_only": True,
        "analyst_review_required": True,
    },
}


def deterministic_mchp_lint(draft_text: str, forum: TargetForum | str) -> list[str]:
    """Return sorted unique litigation-freeze token hits on MCHP-sensitive forums."""
    resolved = forum if isinstance(forum, TargetForum) else TargetForum(forum)
    if resolved not in MCHP_SENSITIVE_FORUMS:
        return []
    hits: list[str] = []
    for pattern in FORBIDDEN_MCHP_LITIGATION_PATTERNS:
        for match in pattern.finditer(draft_text or ""):
            hits.append(match.group(0))
    return sorted(set(hits))


def _parse_iso_dt(value: str) -> datetime:
    norm = value.strip()
    if norm.endswith("Z"):
        norm = norm[:-1] + "+00:00"
    return datetime.fromisoformat(norm)


def _add_months(src: date, months: int) -> date:
    month_idx = src.month - 1 + months
    year = src.year + month_idx // 12
    month = month_idx % 12 + 1
    day = min(src.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def compute_dda_s25_hard_deadline(act_date_iso: str) -> str:
    """Compute NI County Court DDA 1995 s. 25 deadline: `(act_date + 6 months) - 1 day`.

    Per Disability Discrimination Act 1995 (NI extent) Schedule 3, Part II, Paragraph 6(1).
    """
    act_date = date.fromisoformat(act_date_iso.strip()[:10])
    return (_add_months(act_date, 6) - timedelta(days=1)).isoformat()


def classify_vento_band_2026(estimated_gbp: float) -> str:
    """Classify an indicative GBP injury-to-feelings estimate under the 6 Apr 2026 Vento bands."""
    if estimated_gbp > 62900.0:
        return "EXCEPTIONAL_GT_62900"
    if estimated_gbp >= 37700.0:
        return "UPPER_37700_62900"
    if estimated_gbp >= 12600.0:
        return "MIDDLE_12600_37700"
    return "LOWER_1300_12600"


class ProbityForkEvaluator:
    """Deterministic evaluator mapping EMIS/Vision audit rows to GMC GMP 2024 and NI RO targets."""

    @staticmethod
    def evaluate(
        audit_entries: list[EhrAuditLogEntry],
        consultation_iso: str,
        clinician_role: ActorRole,
        verbal_claim_read_roi_report: bool,
        roi_attachment_token: str = "roi",
    ) -> ProbityForkEvaluation:
        t_consult = _parse_iso_dt(consultation_iso)
        token_low = roi_attachment_token.lower()
        prior_views = [
            row
            for row in audit_entries
            if row.action_type == EhrActionType.VIEW_ATTACHMENT
            and row.target_attachment_name is not None
            and token_low in row.target_attachment_name.lower()
            and _parse_iso_dt(row.event_iso_timestamp) <= t_consult
        ]

        ro_target = (
            TargetForum.FORUM_NIMDTA_REGISTRAR_RO
            if clinician_role == ActorRole.GP_REGISTRAR_TRAINEE
            else TargetForum.FORUM_SPPG_PERFORMERS_RO
        )

        if verbal_claim_read_roi_report and len(prior_views) == 0:
            return ProbityForkEvaluation(
                consultation_iso_timestamp=consultation_iso,
                clinician_role=clinician_role,
                verbal_claim_read_roi_report=True,
                prior_view_attachment_found=False,
                matched_audit_log_ids=(),
                active_branch="BRANCH_A_PROBITY_DISHONESTY",
                engaged_gmc_gmp_2024_paras=(43, 45, 69, 70, 81, 82),
                performers_list_ro_target=ro_target,
                uk_gdpr_art16_remedy="FACTUAL_RECTIFICATION_ADDENDUM",
                evidentiary_rationale=(
                    "Zero VIEW_ATTACHMENT audit records exist on or prior to consultation timestamp "
                    "despite clinician's verbal assertion of having reviewed the RoI specialist report."
                ),
            )

        return ProbityForkEvaluation(
            consultation_iso_timestamp=consultation_iso,
            clinician_role=clinician_role,
            verbal_claim_read_roi_report=verbal_claim_read_roi_report,
            prior_view_attachment_found=len(prior_views) > 0,
            matched_audit_log_ids=tuple(r.log_row_id for r in prior_views),
            active_branch="BRANCH_B_ACTUAL_DISABILITY_KNOWLEDGE",
            engaged_gmc_gmp_2024_paras=(9, 33, 43, 69, 70, 75),
            performers_list_ro_target=ro_target,
            uk_gdpr_art16_remedy="SUPPLEMENTARY_NOTICE_OF_DISPUTE",
            evidentiary_rationale=(
                "EHR audit log establishes attachment review prior to consultation; clinician held "
                "documented notice of cognitive reflex epilepsy, C-PTSD, skull/cervical/TMJ injury, "
                "and unilateral hearing loss before withholding care during witnessed seizures."
            ),
        )


__all__ = [
    "ActorRole",
    "EhrActionType",
    "EhrAuditLogEntry",
    "FORBIDDEN_MCHP_LITIGATION_PATTERNS",
    "MCHP_SENSITIVE_FORUMS",
    "ProbityForkEvaluation",
    "ProbityForkEvaluator",
    "TargetForum",
    "VENTO_BANDS_APRIL_2026",
    "classify_vento_band_2026",
    "compute_dda_s25_hard_deadline",
    "deterministic_mchp_lint",
]
