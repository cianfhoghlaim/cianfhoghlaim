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
