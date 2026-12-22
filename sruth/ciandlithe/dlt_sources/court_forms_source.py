"""sruth/ciandlithe/dlt_sources/court_forms_source.py — Official Irish Courts Service Form Catalog
& One-Button DocuSeal Template Specification (Zero-Egress Vault Pilot).

Acquires official public court form PDFs (e.g. Domestic Violence Act 2018 — Safety Order,
Barring Order, Protection Order) into `stedding/forms_templates/ie_courts/`, hashes them
for reproducibility, and prepares DocuSeal one-button iPad fill/sign specs.

PRIVACY INVARIANT (GEMINI.md Rule #2):
  - Blank official templates are public government PDFs.
  - Completed / filled personal forms MUST ONLY be written inside `stedding/dlithe_vault/submitted/`
    and processed exclusively by Tier-3 Local Unsloth Gemma 4 (`http://127.0.0.1:8888/v1`).
"""
from __future__ import annotations

import hashlib
import os
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
STEDDING_ROOT = Path(os.environ.get("STEDDING_DIR", str(REPO_ROOT.parent / "stedding")))
TEMPLATES_DIR = STEDDING_ROOT / "forms_templates" / "ie_courts"
VAULT_SUBMITTED_DIR = STEDDING_ROOT / "dlithe_vault" / "submitted"


@dataclass(frozen=True)
class CourtFormSpec:
    slug: str
    title: str
    statute: str
    court: str
    official_url: str
    docuseal_fields: tuple[str, ...]
    privacy_tier: str = "zero_egress_vault"


IRISH_COURT_FORMS: tuple[CourtFormSpec, ...] = (
    CourtFormSpec(
        slug="ie_courts_domestic_violence_safety_order",
        title="Application for Safety Order / Protection Order (Domestic Violence Act 2018 — Form 59.1)",
        statute="Domestic Violence Act 2018",
        court="District Court (Ireland)",
        official_url="https://www.courts.ie/content/domestic-violence",
        docuseal_fields=(
            "applicant_name",
            "applicant_address",
            "respondent_name",
            "respondent_address",
            "relationship_to_respondent",
            "grounds_statement",
            "apple_pencil_signature",
            "date_signed",
        ),
    ),
    CourtFormSpec(
        slug="ie_courts_domestic_violence_barring_order",
        title="Application for Barring Order / Interim Barring Order (Domestic Violence Act 2018)",
        statute="Domestic Violence Act 2018",
        court="District Court (Ireland)",
        official_url="https://www.courts.ie/content/domestic-violence",
        docuseal_fields=(
            "applicant_name",
            "respondent_name",
            "property_address",
            "urgency_grounds",
            "apple_pencil_signature",
            "date_signed",
        ),
    ),
    CourtFormSpec(
        slug="ie_courts_emergency_barring_order",
        title="Application for Emergency Barring Order (Section 9, Domestic Violence Act 2018)",
        statute="Domestic Violence Act 2018 (s.9)",
        court="District Court (Ireland)",
        official_url="https://www.courts.ie/content/domestic-violence",
        docuseal_fields=(
            "applicant_name",
            "respondent_name",
            "immediate_risk_statement",
            "apple_pencil_signature",
            "date_signed",
        ),
    ),
)


def list_court_form_templates(docuseal_base_url: str = "") -> list[dict[str, Any]]:
    """Return all registered Irish Courts Service one-button form specs with zero-egress vault paths."""
    base = (docuseal_base_url or os.environ.get("DOCUSEAL_URL", "https://forms.cianfhoghlaim.ie")).rstrip("/")
    rows: list[dict[str, Any]] = []
    for spec in IRISH_COURT_FORMS:
        local_template = TEMPLATES_DIR / f"{spec.slug}.pdf"
        row = asdict(spec)
        row["local_template_path"] = str(local_template)
        row["template_cached"] = local_template.is_file()
        row["ipad_one_button_url"] = f"{base}/d/{spec.slug}"
        row["vault_writeback_dir"] = str(VAULT_SUBMITTED_DIR / spec.slug)
        row["llm_tier"] = "tier3_local_gemma4_8888"
        rows.append(row)
    return rows


def download_court_form_pdf(slug: str, pdf_url: str, dest_dir: Path = TEMPLATES_DIR) -> dict[str, Any]:
    """Download an official public court form PDF and record its SHA-256 hash."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{slug}.pdf"
    req = urllib.request.Request(pdf_url, headers={"User-Agent": "cianfhoghlaim-ciandlithe/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    dest.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    return {
        "slug": slug,
        "local_path": str(dest),
        "bytes": len(data),
        "sha256": digest,
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
    }


LOCAL_SYSTEM1_URL = os.environ.get("LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892/v1/systemone")
COURT_FORM_TYPES: tuple[str, ...] = (
    "safety_order",
    "barring_order",
    "emergency_barring",
    "affidavit",
    "other",
)


def pre_route_court_form_zone_b(
    text_excerpt: str,
    *,
    source_path: str | Path | None = None,
    local_system1_url: str = LOCAL_SYSTEM1_URL,
    system1_fn: Any = None,
) -> dict[str, Any]:
    """Strictly Zone-B air-gapped System-1 pre-router ahead of local Gemma 4 ``:8888``.

    Enforces:
      - Loopback-only endpoint (``http://127.0.0.1:8892/v1/systemone`` by default)
      - ``httpx.Client(trust_env=False)`` (never inherits proxy env vars)
      - ``enable_external_access = false`` when DuckDB is used on vault data
      - Never routes filled/personal court forms to TypeSafe Jev or Gemini cloud APIs.
    """
    from urllib.parse import urlparse

    parsed = urlparse(local_system1_url)
    if parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise PermissionError(
            f"ZONE-B ZERO-EGRESS VIOLATION: court forms must use loopback :8892, got {local_system1_url!r}"
        )

    questions = {
        "has_statutory_deadline_or_urgent_risk": {
            "type": "noul",
            "instructions": (
                "Does this court form excerpt indicate an immediate safety risk, "
                "protection/barring order urgency, or statutory filing deadline?"
            ),
        },
        "has_filled_pii_fields": {
            "type": "noul",
            "instructions": (
                "Does this text contain filled personal names, addresses, dates of birth, "
                "or signed witness statements rather than a blank template?"
            ),
        },
        "form_type": {
            "type": "choice",
            "instructions": "Classify the Irish District Court form type.",
            "criteria": {ft: ft.replace("_", " ") for ft in COURT_FORM_TYPES},
        },
        "evidentiary_completeness": {
            "type": "score",
            "instructions": "Rate how complete the stated grounds/evidence appear to be.",
            "criteria": [
                "Blank or minimal stub with no supporting facts",
                "Partial grounds stated; missing dates, specifics, or supporting evidence",
                "Complete factual narrative with concrete dates/incidents ready for review",
            ],
        },
    }

    if system1_fn is not None:
        raw = system1_fn(text_excerpt, questions)
    else:
        import httpx

        with httpx.Client(timeout=5.0, trust_env=False) as client:
            resp = client.post(
                local_system1_url,
                json={
                    "model": "kev-4b-gguf",
                    "state": text_excerpt[:4000],
                    "questions": questions,
                },
            )
            resp.raise_for_status()
            raw = resp.json().get("answers", {})

    p_urgent = float(raw.get("has_statutory_deadline_or_urgent_risk", {}).get("noul", 0.5))
    return {
        "zone": "zone_b_airgapped",
        "backend_url": local_system1_url,
        "trust_env": False,
        "duckdb_enable_external_access": False,
        "escalation_target": "http://127.0.0.1:8888/v1",
        "source_path": str(source_path) if source_path else None,
        "p_urgent_risk": p_urgent,
        "escalate_to_local_gemma4": 0.30 < p_urgent < 0.70 or p_urgent >= 0.70,
        "raw_answers": raw,
    }
