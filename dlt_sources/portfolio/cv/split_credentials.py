"""Croilar Zero-Egress Split Credential Classifier & DLT Source (Epic-12 / Wave 2).

Deterministically partitions the personal credential corpus at
``cian_mac_an_déisigh_uí_liatháin/`` into two strict privacy zones:

- **Zone A (Public Academic, Teaching & Lineage)**:
  ``README.md``, ``FAMILY_HISTORY.md``, ``achievement/*``,
  ``teaching/teaching_registration.pdf``, ``teaching/bcs_pgce_*``,
  ``identity/lineage/references/clippings/*.md``,
  ``identity/lineage/neil_deacy_*``, ``identity/lineage/uncle_eamonn_*``.
  Emits structured public credential records with a deterministic SHA-256
  ``evidence_hash``.

- **Zone B (Air-Gapped Sensitive)**:
  ``identity/{disability,vetting,politics}/*``,
  ``identity/lineage/*passports*``, ``identity/lineage/*birthcert*``,
  ``teaching/school_placement/plickers_data/*``, plus any unmatched file
  (fail-closed zero-egress default).
  NEVER decodes or emits raw text to public outputs; emits ONLY redacted
  boolean attestation claims (``claim_id``, ``label_en``, ``label_ga``,
  ``verified: True``, ``issuer``, ``doc_sha256_prefix``) and enforces
  local-only Tier-3 Gemma 4 (``http://127.0.0.1:8888/v1``) routing.
"""

from __future__ import annotations

import fnmatch
import hashlib
import mimetypes
import os
from enum import StrEnum
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import dlt

from dlt_sources.common.paths import get_repo_root

DEFAULT_CORPUS_DIR_NAME = "cian_mac_an_déisigh_uí_liatháin"
TIER3_LOCAL_GEMMA4_ENDPOINT = os.getenv(
    "LOCAL_GEMMA4_URL", "http://127.0.0.1:8888/v1"
)
ALLOWED_LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
ALLOWED_LOCAL_PORT = 8888

# Forbidden keys that must NEVER appear on a Zone-B attestation payload.
ZONE_B_FORBIDDEN_FIELDS = frozenset(
    {
        "raw_text",
        "extracted_text",
        "extractable_text",
        "content",
        "body",
        "filepath",
        "relative_path",
        "filename",
    }
)


class PrivacyZone(StrEnum):
    """Strict two-zone privacy partition for the Croilar credential corpus."""

    ZONE_A_PUBLIC = "zone_a_public"
    ZONE_B_SENSITIVE = "zone_b_sensitive"


class ZeroEgressViolationError(PermissionError):
    """Raised when a Zone-B sensitive artefact is routed to a non-local endpoint."""


# Deny-first Zone B patterns (always evaluated before Zone A allowlist).
ZONE_B_EXPLICIT_PATTERNS: tuple[str, ...] = (
    "identity/disability/*",
    "identity/disability/**",
    "identity/vetting/*",
    "identity/vetting/**",
    "identity/politics/*",
    "identity/politics/**",
    "identity/lineage/*passports*",
    "identity/lineage/*birthcert*",
    "teaching/school_placement/plickers_data/*",
    "teaching/school_placement/plickers_data/**",
)

# Explicit Zone A allowlist patterns.
ZONE_A_ALLOWLIST_PATTERNS: tuple[str, ...] = (
    "README.md",
    "FAMILY_HISTORY.md",
    "achievement/*",
    "teaching/teaching_registration.pdf",
    "teaching/bcs_pgce_*",
    "identity/lineage/references/clippings/*.md",
    "identity/lineage/neil_deacy_*",
    "identity/lineage/uncle_eamonn_*",
)

# Canonical bilingual metadata for well-known Zone A public credentials.
_ZONE_A_METADATA: dict[str, tuple[str, str, str, str]] = {
    "README.md": (
        "corpus_index",
        "Verified Personal Credential Corpus Index",
        "Innéacs Fíoraithe na gCáilíochtaí Pearsanta",
        "Cian Mac an Déisigh Uí Liatháin",
    ),
    "FAMILY_HISTORY.md": (
        "lineage",
        "Family History — Mac an Déisigh Uí Liatháin (Deacy-Lyons)",
        "Stair an Teaghlaigh — Mac an Déisigh Uí Liatháin",
        "Cian Mac an Déisigh Uí Liatháin",
    ),
    "achievement/2026_2027_msc_in_ai_university_gaillimhe.pdf": (
        "academic",
        "MSc in Artificial Intelligence Admission (2026–2027)",  # noqa: RUF001
        "Ionad MSc san Intleacht Shaorga (2026–2027)",  # noqa: RUF001
        "Ollscoil na Gaillimhe / University of Galway",
    ),
    "achievement/ba_and_hdip_transcript.pdf": (
        "academic",
        "BSc Maths & Education + HDip Software Design Transcript (1:1)",
        "Tras-scríbhinn BSc Mata & Oideachas + Ard-Dioplóma Bogearraí (1:1)",
        "Ollscoil na Gaillimhe / University of Galway",
    ),
    "achievement/2013_2023_transcript_nuig.pdf": (
        "academic",
        "Academic Transcript (2013–2023)",  # noqa: RUF001
        "Tras-scríbhinn Acadúil (2013–2023)",  # noqa: RUF001
        "Ollscoil na Gaillimhe / NUI Galway",
    ),
    "achievement/bachelors_degree_parchment.jpeg": (
        "academic",
        "BSc (Hons) Mathematics & Education Parchment (First Class Honours)",
        "Pár BSc (Onóracha) Mata & Oideachas (Céad Onóracha)",
        "Ollscoil na Gaillimhe / NUI Galway",
    ),
    "achievement/higher_diploma_parchment.jpeg": (
        "academic",
        "Higher Diploma in Applied Science (Software Design & Development, 1:1)",
        "Ard-Dioplóma san Eolaíocht Fheidhmeach (Dearadh Bogearraí, 1:1)",
        "Ollscoil na Gaillimhe / University of Galway",
    ),
    "achievement/torthai_ghaeilge.pdf": (
        "language",
        "Torthaí Gaeilge — Irish Language Examination Results",
        "Torthaí Gaeilge — Scrúduithe Gaeilge",
        "State Examinations Commission / Ollscoil na Gaillimhe",
    ),
    "achievement/apple_award.pdf": (
        "award",
        "Apple Award (2013)",
        "Duais Apple (2013)",
        "Apple",
    ),
    "achievement/buckingham_letter.pdf": (
        "award",
        "Royal Book Club — Buckingham Palace Correspondence",
        "Club Leabhar Ríoga — Litir Pálás Buckingham",
        "Buckingham Palace",
    ),
    "achievement/cybersecurity_reference.pdf": (
        "academic",
        "Cybersecurity Academic & Professional Reference",
        "Teistiméireacht Cibearshlándála",
        "Ollscoil na Gaillimhe",
    ),
    "teaching/teaching_registration.pdf": (
        "teaching",
        "Teaching Council of Ireland — Full Registration",
        "An Chomhairle Mhúinteoireachta — Clárú Iomlán",
        "Teaching Council of Ireland / An Chomhairle Mhúinteoireachta",
    ),
    "teaching/bcs_pgce_computing_scholarship.png": (
        "teaching",
        "BCS PGCE Computing Scholarship",
        "Scoláireacht Ríomhaireachta BCS PGCE",
        "BCS, The Chartered Institute for IT",
    ),
    "identity/lineage/neil_deacy_cookes_corner-galway_advertiser.pdf": (
        "lineage",
        "Neil Mac an Déisigh (Deacy) — 1986 Galway Advertiser (Cooke's Corner)",
        "Niall Mac an Déisigh — Galway Advertiser 1986 (Cúinne Cooke)",
        "Galway Advertiser (1986)",
    ),
    "identity/lineage/uncle_eamonn_memorial_combined.pdf": (
        "lineage",
        "Éamonn 'Chick' Deacy — Memorial Archive",
        "Éamonn 'Chick' Mac an Déisigh — Cartlann Chuimhneacháin",
        "Galway United / Family Archive",
    ),
}

# Deterministic redacted boolean attestation templates for Zone B documents.
# Format: pattern -> (claim_id, category, label_en, label_ga, issuer)
_ZONE_B_ATTESTATION_RULES: tuple[tuple[str, str, str, str, str, str], ...] = (
    (
        "identity/vetting/garda_vetting*",
        "vetting_garda_roi",
        "vetting",
        "Garda Vetting Clearance Verified (ROI)",
        "Grinnfhiosrúchán an Gharda Síochána Deimhnithe (Éire)",
        "An Garda Síochána National Vetting Bureau",
    ),
    (
        "identity/vetting/children_first*",
        "vetting_children_first",
        "vetting",
        "Children First Safeguarding Certificate Verified",
        "Teastas Cosanta Tús Áite do Leanaí Deimhnithe",
        "Tusla — Child and Family Agency",
    ),
    (
        "identity/vetting/enhanced_cert_ni*",
        "vetting_accessni_enhanced",
        "vetting",
        "AccessNI Enhanced Disclosure Verified (NI)",
        "Nochtadh Feabhsaithe AccessNI Deimhnithe (TÉ)",
        "AccessNI / Department of Justice NI",
    ),
    (
        "identity/vetting/enhanced_cert_ucl*",
        "vetting_dbs_enhanced_uk",
        "vetting",
        "Enhanced DBS Disclosure Verified (GB / UCL)",
        "Nochtadh Feabhsaithe DBS Deimhnithe (RA / UCL)",
        "Disclosure and Barring Service (UK)",
    ),
    (
        "identity/vetting/psni_*",
        "vetting_psni_belfast",
        "vetting",
        "PSNI Identity & Address Verification (Belfast)",
        "Fíorú Céannachta PSNI (Béal Feirste)",
        "Police Service of Northern Ireland",
    ),
    (
        "identity/lineage/*passports*",
        "citizenship_dual_roi_uk",
        "citizenship",
        "Dual Citizenship Verified (Republic of Ireland & United Kingdom)",
        "Dá-Shaoránacht Deimhnithe (Poblacht na hÉireann & An Ríocht Aontaithe)",
        "Department of Foreign Affairs (IE) & HM Passport Office (UK)",
    ),
    (
        "identity/lineage/*birthcert*",
        "civil_registry_birth_verified",
        "civil_registry",
        "Civil Birth & Lineage Registry Record Verified",
        "Taifead Breithe & Ginealaigh Sibhialta Deimhnithe",
        "General Register Office (GRO Ireland)",
    ),
    (
        "identity/disability/*",
        "disability_support_registered",
        "disability",
        "Disability Support Service Registration Verified (Zero-Egress)",
        "Clárú Seirbhíse Tacaíochta Míchumais Deimhnithe (Gan Easpórtáil)",
        "University of Galway Disability Support Service",
    ),
    (
        "identity/politics/fine_gael*",
        "civic_membership_fine_gael",
        "politics",
        "Civic Party Membership Attestation (ROI)",
        "Deimhniú Ballraíochta Páirtí Sibhialta (Éire)",
        "Fine Gael",
    ),
    (
        "identity/politics/alliance*",
        "civic_membership_alliance_ni",
        "politics",
        "Civic Party Membership Attestation (NI)",
        "Deimhniú Ballraíochta Páirtí Sibhialta (TÉ)",
        "Alliance Party of Northern Ireland",
    ),
    (
        "identity/politics/libdems*",
        "civic_membership_libdems_uk",
        "politics",
        "Civic Party Membership Attestation (UK)",
        "Deimhniú Ballraíochta Páirtí Sibhialta (RA)",
        "Liberal Democrats",
    ),
    (
        "identity/politics/*",
        "civic_engagement_record",
        "politics",
        "Civic Engagement Record Verified (Redacted)",
        "Taifead Rannpháirtíochta Sibhialta Deimhnithe (Folaithe)",
        "Civic Archive (Zero-Egress)",
    ),
    (
        "teaching/school_placement/plickers_data/*",
        "placement_classroom_assessment_redacted",
        "school_placement",
        "Classroom Formative Assessment Artefact Verified (Pupil Data Redacted)",
        "Déantán Measúnaithe Foirmitigh Ranga Deimhnithe (Sonraí Daltaí Folaithe)",
        "School Placement Archive (GDPR Zero-Egress)",
    ),
)


def _normalize_rel_path(relative_path: str | Path) -> str:
    """Normalize a corpus-relative path to POSIX format without leading ``./``."""
    raw = relative_path.as_posix() if isinstance(relative_path, Path) else str(relative_path)
    normalized = raw.replace("\\", "/").lstrip("/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def _matches_any(rel_posix: str, patterns: tuple[str, ...]) -> bool:
    """Deterministic POSIX glob match supporting nested paths."""
    for pattern in patterns:
        if pattern.endswith("/**"):
            prefix = pattern[:-3]
            if rel_posix == prefix or rel_posix.startswith(prefix + "/"):
                return True
        elif fnmatch.fnmatchcase(rel_posix, pattern):
            return True
    return False


def classify_privacy_zone(relative_path: str | Path) -> PrivacyZone:
    """Deterministically classify a corpus-relative path into Zone A or Zone B.

    Zone-B deny rules are evaluated FIRST, followed by the Zone-A allowlist.
    Any unmatched path fails closed into ``PrivacyZone.ZONE_B_SENSITIVE``.
    """
    rel = _normalize_rel_path(relative_path)
    if not rel:
        return PrivacyZone.ZONE_B_SENSITIVE

    # 1. Explicit Zone B deny rules always win.
    if _matches_any(rel, ZONE_B_EXPLICIT_PATTERNS):
        return PrivacyZone.ZONE_B_SENSITIVE

    # 2. Explicit Zone A allowlist.
    if _matches_any(rel, ZONE_A_ALLOWLIST_PATTERNS):
        return PrivacyZone.ZONE_A_PUBLIC

    # 3. Fail-closed zero-egress default for any unclassified file.
    return PrivacyZone.ZONE_B_SENSITIVE


def is_zone_a_public(relative_path: str | Path) -> bool:
    """Return True strictly when ``relative_path`` is allowlisted in Zone A."""
    return classify_privacy_zone(relative_path) is PrivacyZone.ZONE_A_PUBLIC


def enforce_local_tier3_route(
    zone: PrivacyZone,
    endpoint: str | None = None,
) -> str:
    """Enforce Tier-3 local-only Gemma 4 (:8888) routing for Zone-B artefacts.

    Raises ``ZeroEgressViolationError`` if a Zone-B artefact is directed to
    any non-loopback host or non-8888 port.
    """
    target = endpoint or TIER3_LOCAL_GEMMA4_ENDPOINT
    if zone is PrivacyZone.ZONE_B_SENSITIVE:
        parsed = urlparse(target)
        host = (parsed.hostname or "").lower()
        port = parsed.port
        if parsed.scheme not in {"http", "https"} or host not in ALLOWED_LOCAL_HOSTS or port != ALLOWED_LOCAL_PORT:
            raise ZeroEgressViolationError(
                f"Zone-B sensitive artefacts MUST route strictly to local Tier-3 Gemma 4 "
                f"(127.0.0.1:{ALLOWED_LOCAL_PORT}); refused endpoint: {target!r}"
            )
    return target


def get_credential_corpus_dir(base_dir: str | Path | None = None) -> Path:
    """Resolve the ``cian_mac_an_déisigh_uí_liatháin/`` credential corpus root."""
    if base_dir is not None:
        return Path(base_dir).expanduser().resolve()
    env = os.getenv("CROILAR_CREDENTIAL_CORPUS_DIR")
    if env:
        return Path(env).expanduser().resolve()
    return get_repo_root() / DEFAULT_CORPUS_DIR_NAME


def compute_file_sha256(file_path: Path) -> str:
    """Compute a deterministic streaming SHA-256 hex digest over raw file bytes."""
    digest = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _zone_a_titles(rel_posix: str) -> tuple[str, str, str, str]:
    """Return ``(category, title_en, title_ga, issuer)`` for a Zone-A path."""
    if rel_posix in _ZONE_A_METADATA:
        return _ZONE_A_METADATA[rel_posix]

    name = Path(rel_posix).stem.replace("_", " ").replace("-", " ").strip()
    pretty = name.title() if name else rel_posix

    if rel_posix.startswith("identity/lineage/references/clippings/"):
        return (
            "lineage_clipping",
            f"Lineage Reference Clipping — {pretty}",
            f"Sleachta Tagartha Ginealaigh — {pretty}",
            "Wikipedia / Códeolas Dual-Write Archive",
        )
    if rel_posix.startswith("identity/lineage/"):
        return (
            "lineage",
            f"Family Lineage Record — {pretty}",
            f"Taifead Ginealaigh Teaghlaigh — {pretty}",
            "Mac an Déisigh Uí Liatháin Family Archive",
        )
    if rel_posix.startswith("achievement/"):
        return (
            "academic",
            f"Academic Achievement — {pretty}",
            f"Éacht Acadúil — {pretty}",
            "Ollscoil na Gaillimhe / Academic Issuer",
        )
    if rel_posix.startswith("teaching/"):
        return (
            "teaching",
            f"Teaching Credential — {pretty}",
            f"Cáilíocht Mhúinteoireachta — {pretty}",
            "Teaching Council / PGCE Computing",
        )
    return ("public", pretty, pretty, "Verified Corpus")


def build_zone_a_record(file_path: Path, corpus_root: Path) -> dict[str, Any]:
    """Build a structured Zone-A public credential record with SHA-256 evidence hash."""
    rel_posix = _normalize_rel_path(file_path.relative_to(corpus_root))
    zone = classify_privacy_zone(rel_posix)
    if zone is not PrivacyZone.ZONE_A_PUBLIC:
        raise ZeroEgressViolationError(
            f"Refusing to build a Zone-A public record for non-public path: {rel_posix!r}"
        )

    evidence_hash = compute_file_sha256(file_path)
    category, title_en, title_ga, issuer = _zone_a_titles(rel_posix)
    media_type, _ = mimetypes.guess_type(file_path.name)

    extractable_text: str | None = None
    if file_path.suffix.lower() in {".md", ".txt"}:
        extractable_text = file_path.read_text(encoding="utf-8", errors="replace")[:50_000]

    return {
        "evidence_hash": evidence_hash,
        "relative_path": rel_posix,
        "filename": file_path.name,
        "category": category,
        "title_en": title_en,
        "title_ga": title_ga,
        "issuer": issuer,
        "zone": PrivacyZone.ZONE_A_PUBLIC.value,
        "privacy_tier": "public",
        "egress_allowed": True,
        "size_bytes": file_path.stat().st_size,
        "media_type": media_type or "application/octet-stream",
        "extractable_text": extractable_text,
    }


def build_zone_b_attestation(
    file_path: Path,
    corpus_root: Path,
    *,
    inference_endpoint: str | None = None,
) -> dict[str, Any]:
    """Build a strictly redacted Zone-B boolean attestation claim.

    NEVER reads, decodes, or emits raw file text or raw file paths. Only the
    first 12 hex characters of the raw-byte SHA-256 digest are retained as
    ``doc_sha256_prefix`` alongside a redacted bilingual boolean claim.
    """
    rel_posix = _normalize_rel_path(file_path.relative_to(corpus_root))
    endpoint = enforce_local_tier3_route(
        PrivacyZone.ZONE_B_SENSITIVE,
        endpoint=inference_endpoint,
    )
    doc_sha256_prefix = compute_file_sha256(file_path)[:12]

    matched: tuple[str, str, str, str, str] | None = None
    for pattern, claim_id, category, label_en, label_ga, issuer in _ZONE_B_ATTESTATION_RULES:
        if _matches_any(rel_posix, (pattern,)):
            matched = (claim_id, category, label_en, label_ga, issuer)
            break

    if matched is not None:
        base_claim_id, category, label_en, label_ga, issuer = matched
        claim_id = f"{base_claim_id}_{doc_sha256_prefix}"
    else:
        top_dir = rel_posix.split("/", 1)[0] if "/" in rel_posix else "restricted"
        category = top_dir if top_dir in {"identity", "teaching", "achievement"} else "restricted"
        claim_id = f"attestation_{category}_{doc_sha256_prefix}"
        label_en = "Restricted Credential Artefact Verified (Zero-Egress)"
        label_ga = "Déantán Cáilíochta Srianta Deimhnithe (Gan Easpórtáil)"
        issuer = "Croilar Zero-Egress Vault"

    attestation: dict[str, Any] = {
        "claim_id": claim_id,
        "category": category,
        "label_en": label_en,
        "label_ga": label_ga,
        "verified": True,
        "issuer": issuer,
        "doc_sha256_prefix": doc_sha256_prefix,
        "zone": PrivacyZone.ZONE_B_SENSITIVE.value,
        "privacy_tier": "vault_zero_egress",
        "inference_route": "local_gemma4_8888",
        "inference_endpoint": endpoint,
        "egress_allowed": False,
    }
    return attestation


def scan_split_credentials(
    base_dir: str | Path | None = None,
    *,
    inference_endpoint: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministically scan the corpus into ``(zone_a_records, zone_b_attestations)``."""
    corpus_root = get_credential_corpus_dir(base_dir)
    if not corpus_root.exists():
        return [], []

    zone_a_records: list[dict[str, Any]] = []
    zone_b_attestations: list[dict[str, Any]] = []

    all_files = sorted(
        (p for p in corpus_root.rglob("*") if p.is_file() and not p.name.startswith(".")),
        key=lambda p: _normalize_rel_path(p.relative_to(corpus_root)),
    )

    for file_path in all_files:
        rel_posix = _normalize_rel_path(file_path.relative_to(corpus_root))
        zone = classify_privacy_zone(rel_posix)
        if zone is PrivacyZone.ZONE_A_PUBLIC:
            zone_a_records.append(build_zone_a_record(file_path, corpus_root))
        else:
            zone_b_attestations.append(
                build_zone_b_attestation(
                    file_path,
                    corpus_root,
                    inference_endpoint=inference_endpoint,
                )
            )

    return zone_a_records, zone_b_attestations


@dlt.resource(
    name="public_credentials",
    write_disposition="merge",
    primary_key="evidence_hash",
)
def public_credentials_resource(base_dir: str | Path | None = None) -> Any:
    """DLT resource yielding Zone-A public credential records with SHA-256 hashes."""
    zone_a_records, _ = scan_split_credentials(base_dir)
    yield from zone_a_records


@dlt.resource(
    name="redacted_attestations",
    write_disposition="merge",
    primary_key="claim_id",
)
def redacted_attestations_resource(
    base_dir: str | Path | None = None,
    inference_endpoint: str | None = None,
) -> Any:
    """DLT resource yielding redacted Zone-B boolean attestation claims only."""
    _, zone_b_attestations = scan_split_credentials(
        base_dir,
        inference_endpoint=inference_endpoint,
    )
    yield from zone_b_attestations


@dlt.source(name="croilar_split_credentials")
def croilar_split_credentials_source(
    base_dir: str | Path | None = None,
    inference_endpoint: str | None = None,
) -> list[Any]:
    """DLT source emitting split Zone-A public credentials & Zone-B attestations."""
    return [
        public_credentials_resource(base_dir=base_dir),
        redacted_attestations_resource(
            base_dir=base_dir,
            inference_endpoint=inference_endpoint,
        ),
    ]


__all__ = [
    "ALLOWED_LOCAL_HOSTS",
    "ALLOWED_LOCAL_PORT",
    "DEFAULT_CORPUS_DIR_NAME",
    "TIER3_LOCAL_GEMMA4_ENDPOINT",
    "ZONE_A_ALLOWLIST_PATTERNS",
    "ZONE_B_EXPLICIT_PATTERNS",
    "ZONE_B_FORBIDDEN_FIELDS",
    "PrivacyZone",
    "ZeroEgressViolationError",
    "build_zone_a_record",
    "build_zone_b_attestation",
    "classify_privacy_zone",
    "compute_file_sha256",
    "croilar_split_credentials_source",
    "enforce_local_tier3_route",
    "get_credential_corpus_dir",
    "is_zone_a_public",
    "public_credentials_resource",
    "redacted_attestations_resource",
    "scan_split_credentials",
]
