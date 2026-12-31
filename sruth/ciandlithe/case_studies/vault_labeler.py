"""Zero-Egress Tier-3 Pydantic v2 Litigation Vault Labeler (`sruth/ciandlithe`).

Enforces:
  1. `UnslothVaultOnly` / loopback `http://127.0.0.1:8888/v1` via `assert_airgapped_endpoint`
     loaded from `sruth/ciandlithe/dlt_sources/common/named_destinations.py`.
  2. NI Statutory Guard rejecting GB `Equality Act 2010` citations for NI claims and
     recommending `Disability Discrimination Act 1995 (NI as amended)`.
  3. NI / ROI Limitation Deadline Calculator (`Limitation (NI) Order 1989` vs
     `Statute of Limitations 1991 s.3` + PIAB `s.50` stop-clock note).
  4. Reference-only NI Green Book (6th Ed., GBP) & ROI Judicial Council Personal Injuries
     Guidelines (EUR) damages brackets (always `reference_only=True`,
     `analyst_review_required=True`).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[3]
_NAMED_DESTINATIONS_PATH = _REPO_ROOT / "sruth" / "ciandlithe" / "dlt_sources" / "common" / "named_destinations.py"


def _load_named_destinations_module() -> Any:
    spec = importlib.util.spec_from_file_location(
        "ciandlithe_named_destinations",
        _NAMED_DESTINATIONS_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load named_destinations module from {_NAMED_DESTINATIONS_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_NAMED_DESTINATIONS = _load_named_destinations_module()
assert_airgapped_endpoint: Callable[[str], str] = _NAMED_DESTINATIONS.assert_airgapped_endpoint
ZeroEgressViolationError: type[RuntimeError] = _NAMED_DESTINATIONS.ZeroEgressViolationError

STRUCTURED_VAULT_CLIENT_NAME = "UnslothVaultOnly"
DEFAULT_UNSLOTH_VAULT_BASE_URL = os.environ.get("UNSLOTH_VAULT_BASE_URL", "http://127.0.0.1:8888/v1")
DEFAULT_UNSLOTH_MODEL = os.environ.get("UNSLOTH_VAULT_MODEL", "unsloth/gemma-4-26B-A4B-it-GGUF")

_NI_JURISDICTION_TOKENS = frozenset({"NI", "NI_PRIMARY", "UK-NIR", "NORTHERN_IRELAND"})
_ROI_JURISDICTION_TOKENS = frozenset({"ROI", "IE", "ROI_SECONDARY", "IRELAND", "REPUBLIC_OF_IRELAND"})
_EQUALITY_ACT_2010_RE = re.compile(r"\bequality\s+act\s*(?:2010)\b", re.IGNORECASE)
_NI_DDA_RECOMMENDATION = "Disability Discrimination Act 1995 (NI as amended)"

# Reference-only indicative general-damages brackets (GBP).
# Operators and counsel must verify current editions before pleading or valuation.
NI_GREEN_BOOK_6TH_ED_BRACKETS: dict[str, dict[str, Any]] = {
    "severe_psychiatric_cptsd": {
        "currency": "GBP",
        "low": 40000.0,
        "high": 100000.0,
        "severity_band": "severe",
        "source": "NI JSB Green Book (6th Ed.) — Psychiatric Damage / PTSD (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "moderate_psychiatric_anxiety_depression": {
        "currency": "GBP",
        "low": 15000.0,
        "high": 45000.0,
        "severity_band": "moderate",
        "source": "NI JSB Green Book (6th Ed.) — Psychiatric Damage (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "minor_psychiatric_adjustment": {
        "currency": "GBP",
        "low": 3500.0,
        "high": 15000.0,
        "severity_band": "minor",
        "source": "NI JSB Green Book (6th Ed.) — Psychiatric Damage (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "moderate_brain_injury_tbi": {
        "currency": "GBP",
        "low": 55000.0,
        "high": 175000.0,
        "severity_band": "moderate",
        "source": "NI JSB Green Book (6th Ed.) — Head / Brain Injuries (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "minor_brain_injury_concussion": {
        "currency": "GBP",
        "low": 5000.0,
        "high": 25000.0,
        "severity_band": "minor",
        "source": "NI JSB Green Book (6th Ed.) — Head / Brain Injuries (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "harassment_vento_lower": {
        "currency": "GBP",
        "low": 1200.0,
        "high": 11700.0,
        "severity_band": "lower",
        "source": "NI Green Book / Vento Guidelines (indicative injury to feelings)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "harassment_vento_middle": {
        "currency": "GBP",
        "low": 11700.0,
        "high": 35200.0,
        "severity_band": "middle",
        "source": "NI Green Book / Vento Guidelines (indicative injury to feelings)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "harassment_vento_upper": {
        "currency": "GBP",
        "low": 35200.0,
        "high": 58700.0,
        "severity_band": "upper",
        "source": "NI Green Book / Vento Guidelines (indicative injury to feelings)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "disability_discrimination_injury_to_feelings_lower": {
        "currency": "GBP",
        "low": 1200.0,
        "high": 11700.0,
        "severity_band": "lower",
        "source": "NI DDA 1995 / Vento Lower Band (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "disability_discrimination_injury_to_feelings_middle": {
        "currency": "GBP",
        "low": 11700.0,
        "high": 35200.0,
        "severity_band": "middle",
        "source": "NI DDA 1995 / Vento Middle Band (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "disability_discrimination_injury_to_feelings_upper": {
        "currency": "GBP",
        "low": 35200.0,
        "high": 58700.0,
        "severity_band": "upper",
        "source": "NI DDA 1995 / Vento Upper Band (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "glycemic_t1d_exacerbation_general": {
        "currency": "GBP",
        "low": 7500.0,
        "high": 35000.0,
        "severity_band": "moderate_to_severe",
        "source": "NI JSB Green Book (6th Ed.) — Metabolic/Endocrine Exacerbation Analog (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
}

# Reference-only indicative general-damages brackets (EUR).
# Operators and counsel must verify current editions before pleading or valuation.
ROI_JC_PI_GUIDELINES_BRACKETS: dict[str, dict[str, Any]] = {
    "severe_psychiatric_cptsd": {
        "currency": "EUR",
        "low": 40000.0,
        "high": 120000.0,
        "severity_band": "severe",
        "source": "ROI Judicial Council Personal Injuries Guidelines — Psychiatric Damage (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "moderate_psychiatric_anxiety_depression": {
        "currency": "EUR",
        "low": 15000.0,
        "high": 40000.0,
        "severity_band": "moderate",
        "source": "ROI Judicial Council Personal Injuries Guidelines — Psychiatric Damage (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "minor_psychiatric_adjustment": {
        "currency": "EUR",
        "low": 500.0,
        "high": 15000.0,
        "severity_band": "minor",
        "source": "ROI Judicial Council Personal Injuries Guidelines — Psychiatric Damage (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "moderate_brain_injury_tbi": {
        "currency": "EUR",
        "low": 50000.0,
        "high": 200000.0,
        "severity_band": "moderate",
        "source": "ROI Judicial Council Personal Injuries Guidelines — Head / Brain Injuries (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "minor_brain_injury_concussion": {
        "currency": "EUR",
        "low": 500.0,
        "high": 25000.0,
        "severity_band": "minor",
        "source": "ROI Judicial Council Personal Injuries Guidelines — Head / Brain Injuries (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "harassment_emotional_distress_moderate": {
        "currency": "EUR",
        "low": 10000.0,
        "high": 35000.0,
        "severity_band": "moderate",
        "source": "ROI Judicial Council Personal Injuries Guidelines — Psychiatric / Distress Analog (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "disability_discrimination_equal_status_cap": {
        "currency": "EUR",
        "low": 1000.0,
        "high": 15000.0,
        "severity_band": "statutory_cap",
        "source": "ROI Equal Status Acts 2000-2018 (District Court / WRC statutory cap reference)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "glycemic_t1d_exacerbation_general": {
        "currency": "EUR",
        "low": 7500.0,
        "high": 40000.0,
        "severity_band": "moderate_to_severe",
        "source": "ROI Judicial Council Personal Injuries Guidelines — Chronic Condition Exacerbation Analog (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
}


def _normalize_jurisdiction(jurisdiction: str) -> str:
    token = (jurisdiction or "").strip().upper().replace(" ", "_")
    if token in _NI_JURISDICTION_TOKENS:
        return "NI"
    if token in _ROI_JURISDICTION_TOKENS:
        return "ROI"
    return token or "UNKNOWN"


def validate_ni_statutory_citation(
    jurisdiction: str,
    statutes: Sequence[str],
) -> dict[str, Any]:
    """Flag/reject GB `Equality Act 2010` citations when jurisdiction is Northern Ireland.

    Recommends `Disability Discrimination Act 1995 (NI as amended)` for NI claims.
    """
    norm = _normalize_jurisdiction(jurisdiction)
    flagged: list[str] = []
    if norm == "NI":
        for citation in statutes:
            text = str(citation or "")
            if _EQUALITY_ACT_2010_RE.search(text):
                flagged.append(text)

    if flagged:
        return {
            "valid": False,
            "jurisdiction": jurisdiction,
            "normalized_jurisdiction": norm,
            "flagged_citations": flagged,
            "recommended_replacement": _NI_DDA_RECOMMENDATION,
            "message": (
                "Equality Act 2010 (Great Britain) does not generally apply in Northern Ireland. "
                f"Replace with {_NI_DDA_RECOMMENDATION}."
            ),
        }

    return {
        "valid": True,
        "jurisdiction": jurisdiction,
        "normalized_jurisdiction": norm,
        "flagged_citations": [],
        "recommended_replacement": None,
        "message": "No NI/GB statutory mismatch detected.",
    }


def _add_years(base_date: date, years: int) -> date:
    target_year = base_date.year + years
    try:
        return base_date.replace(year=target_year)
    except ValueError:
        # Handle Feb 29 on non-leap target year -> Feb 28
        return base_date.replace(year=target_year, day=28)


def compute_limitation_deadlines(
    jurisdiction: str,
    event_date_iso: str,
    *,
    cause_type: str = "personal_injury",
    date_of_knowledge_iso: str | None = None,
    as_of_date_iso: str | None = None,
    incapacity_window_start_iso: str | None = None,
    incapacity_window_end_iso: str | None = None,
    nipso_review_active: bool = False,
) -> dict[str, Any]:
    """Compute indicative NI or ROI limitation deadline from event/knowledge ISO dates.

    NI (`Limitation (NI) Order 1989`):
      - `personal_injury`: 3 years from later of event date or Art. 7 date of knowledge.
      - `defamation`: 1 year (Art. 6).
      - `tort` / `contract` / `general` / `unlawful_eviction` / `tenancy_deposit`: 6 years.
      - Supports indicative `Arts. 48-50` medical-incapacity tolling review notes and
        explicit `NIPSO` non-stay warning for overlapping private landlord claims.

    ROI:
      - `personal_injury`: 2 years from later of event date or date of knowledge
        (`Statute of Limitations 1991 s.3`), with PIAB `s.50` stop-clock note.
      - `defamation`: 1 year (`Defamation Act 2009 s.38`, extendable to 2 years).
      - `tort` / `contract` / `general`: 6 years (`Statute of Limitations 1957 s.11`).
    """
    norm = _normalize_jurisdiction(jurisdiction)
    cause = (cause_type or "personal_injury").strip().lower()
    event_date = date.fromisoformat(event_date_iso[:10])
    knowledge_date = date.fromisoformat(date_of_knowledge_iso[:10]) if date_of_knowledge_iso else None
    as_of = date.fromisoformat(as_of_date_iso[:10]) if as_of_date_iso else datetime.now(UTC).date()

    base_date = event_date
    stop_clock_note: str | None = None
    incapacity_tolling_note: str | None = None
    nipso_non_stay_warning = False

    if norm == "NI":
        if cause == "personal_injury":
            years = 3
            if knowledge_date and knowledge_date > event_date:
                base_date = knowledge_date
            statute = "Limitation (NI) Order 1989, Art. 7 (3-yr PI / date of knowledge)"
        elif cause == "defamation":
            years = 1
            statute = "Limitation (NI) Order 1989, Art. 6 (1-yr defamation)"
        elif cause in {"tenancy_deposit", "unlawful_eviction"}:
            years = 6
            if knowledge_date and knowledge_date > event_date:
                stop_clock_note = (
                    "Primary 6-year civil contract/tort clock shown from event date; solicitor to verify "
                    "separate Private Tenancies (NI) Order 2006 / 2022 summary-offence limits & Art. 7 DoK "
                    f"({knowledge_date.isoformat()}) for any unseen deposit-expiry notice."
                )
            statute = (
                "Limitation (NI) Order 1989 (6-yr civil tort/contract) · "
                "Tenancy Deposit Schemes Regs (NI) 2012 · Rent (NI) Order 1978 Art. 54"
            )
        elif cause in {"tort", "contract", "general", "breach_of_contract"}:
            years = 6
            statute = "Limitation (NI) Order 1989 (6-yr tort/contract)"
        else:
            years = 6
            statute = f"Limitation (NI) Order 1989 (default 6-yr review for {cause})"

        if incapacity_window_start_iso and incapacity_window_end_iso:
            incapacity_tolling_note = (
                "Indicative medical-incapacity review window "
                f"{incapacity_window_start_iso[:10]}..{incapacity_window_end_iso[:10]}: "
                "solicitor to assess Limitation (NI) Order 1989 Arts. 48-50 (disability/discretion) "
                "and Art. 7 Date of Knowledge; do NOT rely on unverified tolling."
            )
        if nipso_review_active:
            nipso_non_stay_warning = True
            non_stay_msg = (
                "NIPSO NON-STAY WARNING: A Public Services Ombudsman investigation (e.g. QUB/NIHE/HSC) "
                "does NOT pause or stay statutory limitation clocks against private landlords or other "
                "civil defendants."
            )
            stop_clock_note = f"{stop_clock_note} {non_stay_msg}".strip() if stop_clock_note else non_stay_msg
    elif norm == "ROI":
        if cause == "personal_injury":
            years = 2
            if knowledge_date and knowledge_date > event_date:
                base_date = knowledge_date
            statute = "Statute of Limitations (Amendment) Act 1991, s.3 (2-yr PI alert)"
            stop_clock_note = (
                "PIAB / Injuries Resolution Board s.50 stop-clock applies from valid application "
                "submission until 6 months after authorisation is issued; verify exact dates with solicitor."
            )
        elif cause == "defamation":
            years = 1
            statute = "Defamation Act 2009, s.38 (1-yr defamation, extendable up to 2 yrs)"
        elif cause in {"tort", "contract", "general", "breach_of_contract"}:
            years = 6
            statute = "Statute of Limitations 1957, s.11 (6-yr tort/contract)"
        else:
            years = 6
            statute = f"Statute of Limitations 1957 (default 6-yr review for {cause})"
    else:
        raise ValueError(f"Unsupported jurisdiction for limitation calculation: {jurisdiction!r} (use 'NI' or 'ROI')")

    expiry_date = _add_years(base_date, years)
    days_remaining = (expiry_date - as_of).days
    is_expired = days_remaining < 0
    if is_expired:
        alert_level = "EXPIRED"
    elif days_remaining <= 90:
        alert_level = "CRITICAL_90D"
    elif days_remaining <= 180:
        alert_level = "WARNING_180D"
    else:
        alert_level = "MONITOR"

    return {
        "jurisdiction": jurisdiction,
        "normalized_jurisdiction": norm,
        "cause_type": cause,
        "event_date_iso": event_date.isoformat(),
        "date_of_knowledge_iso": knowledge_date.isoformat() if knowledge_date else None,
        "base_date_iso": base_date.isoformat(),
        "years_limit": float(years),
        "limitation_expiry_iso": expiry_date.isoformat(),
        "statute_authority": statute,
        "stop_clock_note": stop_clock_note,
        "incapacity_tolling_note": incapacity_tolling_note,
        "nipso_non_stay_warning": nipso_non_stay_warning,
        "is_expired": is_expired,
        "days_remaining": days_remaining,
        "alert_level": alert_level,
        "reference_only": True,
        "analyst_review_required": True,
    }


def _short_id(prefix: str, *parts: str) -> str:
    digest = hashlib.sha256("::".join(parts).encode("utf-8")).hexdigest()[:16]
    return f"{prefix}_{digest}"


def _default_local_llm_post(
    exhibit: dict[str, Any],
    *,
    endpoint_url: str,
    client_name: str,
    timeout_s: float = 2.0,
) -> dict[str, Any] | None:
    """Best-effort loopback call to Unsloth Studio Gemma 4; returns None when offline."""
    assert_airgapped_endpoint(endpoint_url)
    url = f"{endpoint_url.rstrip('/')}/chat/completions"
    prompt = (
        f"Client={client_name}. Analyze exhibit {exhibit.get('artifact_id')} "
        f"({exhibit.get('modality', 'document')}) for NI/ROI civil litigation labeling. "
        "Return strict JSON with keys: jurisdiction_scope, track_isolation, privilege_class, "
        "poi_redaction_tier, safety_hold, actors, claim_elements, disability_causal_links, "
        "contradictions, green_book_or_jc_bracket_hint, osint_ceiling_enforced, analyst_review_required.\n"
        f"Metadata: {exhibit.get('metadata_json', '{}')}\n"
        f"Spans:\n{exhibit.get('extracted_spans_text', '')[:6000]}"
    )
    payload = json.dumps(
        {
            "model": DEFAULT_UNSLOTH_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
        return json.loads(content) if isinstance(content, str) else content
    except (urllib.error.URLError, OSError, TimeoutError, KeyError, IndexError, json.JSONDecodeError):
        return None


def _ensure_litigation_tables(con: Any) -> None:
    from sruth.ciandlithe.case_studies.private_case_engine import _init_schema

    _init_schema(con)


def _persist_analysis_result(
    con: Any,
    *,
    analysis_id: str,
    exhibit: dict[str, Any],
    result: dict[str, Any],
    status: str,
    guard_result: dict[str, Any],
    now_iso: str,
) -> None:
    artifact_id = str(exhibit["artifact_id"])
    case_id = str(exhibit.get("case_id", "unknown_case"))
    jurisdiction_scope = str(result.get("jurisdiction_scope", "NI_PRIMARY"))
    track_isolation = str(result.get("track_isolation", "SHARED_FACT"))
    privilege_class = str(result.get("privilege_class", "NONE"))
    poi_redaction_tier = str(result.get("poi_redaction_tier", "TIER_2_COUNSEL_BRIEF"))
    safety_hold = bool(result.get("safety_hold", False))
    asserted_date = result.get("asserted_event_date_iso") or exhibit.get("event_date_iso")
    actors = list(result.get("actors") or [])
    contradictions = list(result.get("contradictions") or [])
    bracket_hint = result.get("green_book_or_jc_bracket_hint") or exhibit.get("damages_bracket_key")
    guard_flags = list(guard_result.get("flagged_citations") or [])

    con.execute(
        """
        INSERT OR REPLACE INTO ciandlithe_private.case_local_llm_analyses (
            analysis_id, artifact_id, case_id, jurisdiction_scope, track_isolation,
            privilege_class, poi_redaction_tier, safety_hold, asserted_event_date_iso,
            actors_json, contradictions_json, green_book_or_jc_bracket_hint,
            model_client, status, statutory_guard_flags_json,
            osint_ceiling_enforced, analyst_review_required, raw_result_json, analyzed_at_utc
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            analysis_id,
            artifact_id,
            case_id,
            jurisdiction_scope,
            track_isolation,
            privilege_class,
            poi_redaction_tier,
            safety_hold,
            str(asserted_date) if asserted_date else None,
            json.dumps(actors),
            json.dumps(contradictions),
            str(bracket_hint) if bracket_hint else None,
            STRUCTURED_VAULT_CLIENT_NAME,
            status,
            json.dumps(guard_flags),
            True,
            True,
            json.dumps(result),
            now_iso,
        ],
    )

    for idx, actor in enumerate(actors):
        if isinstance(actor, dict):
            role = str(actor.get("actor_role") or actor.get("role") or "WITNESS_THIRD_PARTY")
            label = str(actor.get("entity_label") or actor.get("label") or role)
            pseudo = actor.get("pseudonym_token")
        else:
            role = str(actor)
            label = role
            pseudo = None
        entity_id = _short_id("ent", analysis_id, str(idx), role, label)
        con.execute(
            """
            INSERT OR REPLACE INTO ciandlithe_private.case_entities_and_actors (
                entity_id, analysis_id, artifact_id, case_id, actor_role,
                entity_label, pseudonym_token, safety_hold, track_isolation, recorded_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [entity_id, analysis_id, artifact_id, case_id, role, label, pseudo, safety_hold, track_isolation, now_iso],
        )

    for idx, elem in enumerate(result.get("claim_elements") or []):
        if not isinstance(elem, dict):
            continue
        elem_id = _short_id("clm", analysis_id, str(idx), str(elem.get("cause_of_action", "")))
        con.execute(
            """
            INSERT OR REPLACE INTO ciandlithe_private.case_claim_elements (
                element_id, analysis_id, artifact_id, case_id, jurisdiction,
                cause_of_action, legal_element, strength_score, rationale,
                span_anchors_json, statutory_guard_ok, recorded_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                elem_id,
                analysis_id,
                artifact_id,
                case_id,
                str(elem.get("jurisdiction", jurisdiction_scope)),
                str(elem.get("cause_of_action", "")),
                str(elem.get("legal_element", "")),
                float(elem.get("strength_score", 0.0)),
                str(elem.get("rationale", "")),
                json.dumps(list(elem.get("span_anchors") or [])),
                bool(guard_result.get("valid", True)),
                now_iso,
            ],
        )

    for idx, harm in enumerate(result.get("disability_causal_links") or []):
        if not isinstance(harm, dict):
            continue
        harm_id = _short_id("hrm", analysis_id, str(idx), str(harm.get("condition_domain", "")))
        con.execute(
            """
            INSERT OR REPLACE INTO ciandlithe_private.case_disability_harm_ledger (
                harm_id, analysis_id, artifact_id, case_id, condition_domain,
                pre_conduct_baseline_summary, alleged_ceo_conduct_or_omission,
                post_conduct_exacerbation_delta, thin_skull_foreseeability_note,
                supporting_span_anchors_json, clinical_corroboration_level,
                analyst_review_required, recorded_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                harm_id,
                analysis_id,
                artifact_id,
                case_id,
                str(harm.get("condition_domain", "")),
                str(harm.get("pre_conduct_baseline_summary", "")),
                str(harm.get("alleged_ceo_conduct_or_omission", "")),
                str(harm.get("post_conduct_exacerbation_delta", "")),
                str(harm.get("thin_skull_foreseeability_note", "")),
                json.dumps(list(harm.get("supporting_span_anchors") or [])),
                str(harm.get("clinical_corroboration_level", "SELF_REPORT_ONLY")),
                True,
                now_iso,
            ],
        )

    if bracket_hint:
        norm_jur = _normalize_jurisdiction(jurisdiction_scope)
        table = ROI_JC_PI_GUIDELINES_BRACKETS if norm_jur == "ROI" else NI_GREEN_BOOK_6TH_ED_BRACKETS
        bracket = table.get(str(bracket_hint))
        if bracket is not None:
            damages_id = _short_id("dmg", analysis_id, norm_jur, str(bracket_hint))
            low_amt = float(bracket["low"])
            high_amt = float(bracket["high"])
            con.execute(
                """
                INSERT OR REPLACE INTO ciandlithe_private.case_damages_ledger (
                    damages_id, analysis_id, artifact_id, case_id, jurisdiction,
                    head_of_loss, bracket_source, currency, low_amount, high_amount,
                    midpoint_amount, severity_band, reference_only,
                    analyst_review_required, notes, recorded_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    damages_id,
                    analysis_id,
                    artifact_id,
                    case_id,
                    norm_jur,
                    str(bracket_hint),
                    str(bracket["source"]),
                    str(bracket["currency"]),
                    low_amt,
                    high_amt,
                    (low_amt + high_amt) / 2.0,
                    str(bracket["severity_band"]),
                    True,
                    True,
                    "Indicative reference bracket only; verify current edition with counsel.",
                    now_iso,
                ],
            )

    if asserted_date:
        norm_jur = _normalize_jurisdiction(jurisdiction_scope)
        if norm_jur in {"NI", "ROI"}:
            cause_type = str(exhibit.get("cause_type", "personal_injury"))
            dok = exhibit.get("date_of_knowledge_iso")
            deadline = compute_limitation_deadlines(
                norm_jur,
                str(asserted_date),
                cause_type=cause_type,
                date_of_knowledge_iso=str(dok) if dok else None,
            )
            bundle_part = "CRIMINAL_SEALED_PACK" if track_isolation == "CRIMINAL_HOLD" else "CIVIL_PART_I_REVIEW"
            if privilege_class in {"LEGAL_ADVICE_PRIVILEGE", "LITIGATION_PRIVILEGE"}:
                bundle_part = "CIVIL_PART_II_PRIVILEGED"
            deadline_id = _short_id("ddl", case_id, artifact_id, norm_jur, cause_type, str(asserted_date))
            con.execute(
                """
                INSERT OR REPLACE INTO ciandlithe_private.case_deadlines_and_bundles (
                    deadline_id, case_id, artifact_id, jurisdiction, cause_type,
                    event_date_iso, date_of_knowledge_iso, limitation_expiry_iso,
                    statute_authority, years_limit, stop_clock_note,
                    track_isolation, bundle_part, is_expired, analyst_review_required, recorded_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    deadline_id,
                    case_id,
                    artifact_id,
                    norm_jur,
                    cause_type,
                    deadline["event_date_iso"],
                    deadline["date_of_knowledge_iso"],
                    deadline["limitation_expiry_iso"],
                    deadline["statute_authority"],
                    deadline["years_limit"],
                    deadline["stop_clock_note"],
                    track_isolation,
                    bundle_part,
                    deadline["is_expired"],
                    True,
                    now_iso,
                ],
            )


def label_vault_exhibits_batch(
    con: Any,
    exhibits: Sequence[dict[str, Any]],
    *,
    endpoint_url: str = DEFAULT_UNSLOTH_VAULT_BASE_URL,
    llm_runner: Callable[..., dict[str, Any] | None] | None = None,
    default_jurisdiction: str = "NI_PRIMARY",
    write_to_db: bool = True,
) -> dict[str, Any]:
    """Run zero-egress Tier-3 Pydantic v2 exhibit labeling batch against local Unsloth (`:8888`).

    - Enforces `assert_airgapped_endpoint(endpoint_url)` before any runner call.
    - Supports injectable `llm_runner(exhibit, endpoint_url=..., client_name=...)` for offline tests.
    - Falls back gracefully to `status="offline_deferred"` when local `:8888` is unreachable.
    - Applies the NI statutory guard (`Equality Act 2010` vs `Disability Discrimination Act 1995`).
    """
    assert_airgapped_endpoint(endpoint_url)
    if write_to_db and con is not None:
        _ensure_litigation_tables(con)

    runner = llm_runner or _default_local_llm_post
    now_iso = datetime.now(UTC).isoformat()

    labeled_count = 0
    offline_deferred_count = 0
    statutory_guard_flags_count = 0
    results: list[dict[str, Any]] = []

    for exhibit in exhibits:
        artifact_id = str(exhibit["artifact_id"])
        raw = runner(exhibit, endpoint_url=endpoint_url, client_name=STRUCTURED_VAULT_CLIENT_NAME)
        if raw is None:
            status = "offline_deferred"
            offline_deferred_count += 1
            result: dict[str, Any] = {
                "artifact_id": artifact_id,
                "jurisdiction_scope": str(exhibit.get("jurisdiction_scope", default_jurisdiction)),
                "track_isolation": str(exhibit.get("track_isolation", "SHARED_FACT")),
                "privilege_class": str(exhibit.get("privilege_class", "NONE")),
                "poi_redaction_tier": "TIER_2_COUNSEL_BRIEF",
                "safety_hold": bool(exhibit.get("safety_hold", False)),
                "asserted_event_date_iso": exhibit.get("event_date_iso"),
                "actors": [],
                "claim_elements": [],
                "disability_causal_links": [],
                "contradictions": [],
                "green_book_or_jc_bracket_hint": exhibit.get("damages_bracket_key"),
                "osint_ceiling_enforced": True,
                "analyst_review_required": True,
            }
        else:
            status = "labeled"
            labeled_count += 1
            result = dict(raw)
            result.setdefault("artifact_id", artifact_id)
            result.setdefault("jurisdiction_scope", default_jurisdiction)
            result["osint_ceiling_enforced"] = True
            result["analyst_review_required"] = True

        cited_statutes: list[str] = [str(s) for s in (exhibit.get("statutes") or [])]
        for elem in result.get("claim_elements") or []:
            if isinstance(elem, dict) and elem.get("cause_of_action"):
                cited_statutes.append(str(elem["cause_of_action"]))
        if isinstance(result.get("cited_statutes"), list):
            cited_statutes.extend(str(s) for s in result["cited_statutes"])

        guard = validate_ni_statutory_citation(
            str(result.get("jurisdiction_scope", default_jurisdiction)),
            cited_statutes,
        )
        if not guard["valid"]:
            statutory_guard_flags_count += 1

        analysis_id = _short_id("anl", artifact_id, status, STRUCTURED_VAULT_CLIENT_NAME)
        if write_to_db and con is not None:
            _persist_analysis_result(
                con,
                analysis_id=analysis_id,
                exhibit=exhibit,
                result=result,
                status=status,
                guard_result=guard,
                now_iso=now_iso,
            )

        results.append(
            {
                "analysis_id": analysis_id,
                "artifact_id": artifact_id,
                "status": status,
                "statutory_guard": guard,
                "result": result,
            }
        )

    return {
        "endpoint_url": endpoint_url,
        "client_name": STRUCTURED_VAULT_CLIENT_NAME,
        "total": len(exhibits),
        "labeled_count": labeled_count,
        "offline_deferred_count": offline_deferred_count,
        "statutory_guard_flags_count": statutory_guard_flags_count,
        "results": results,
    }


__all__ = [
    "STRUCTURED_VAULT_CLIENT_NAME",
    "DEFAULT_UNSLOTH_MODEL",
    "DEFAULT_UNSLOTH_VAULT_BASE_URL",
    "NI_GREEN_BOOK_6TH_ED_BRACKETS",
    "ROI_JC_PI_GUIDELINES_BRACKETS",
    "ZeroEgressViolationError",
    "assert_airgapped_endpoint",
    "compute_limitation_deadlines",
    "label_vault_exhibits_batch",
    "validate_ni_statutory_citation",
]
