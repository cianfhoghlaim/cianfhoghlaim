"""meaisinfhoghlaim/document_factory/ipad_exam_bridge.py — Education iPad Apple Pencil Bridge.

Connects downloaded Leaving Cert / Junior Cycle / A-Level / GCSE PDFs into:
  1. WebDAV iPad library (`stedding/education/{jurisdiction}/{exam}/{subject}/{year}/`)
  2. Paperless-ngx consume inbox (`stedding/paperless/consume/`)
  3. Annotated artefact writeback scanner (`stedding/artifacts/education/annotated/`)
     producing canonical `DocumentArtefact` records for DuckLake + ADK grading agents.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
STEDDING_ROOT = Path(os.environ.get("STEDDING_DIR", str(REPO_ROOT.parent / "stedding")))
EDUCATION_WEBDAV_ROOT = STEDDING_ROOT / "education"
ANNOTATED_WRITEBACK_DIR = STEDDING_ROOT / "artifacts" / "education" / "annotated"
PAPERLESS_CONSUME_DIR = STEDDING_ROOT / "paperless" / "consume"


@dataclass(frozen=True)
class DocumentArtefact:
    artefact_id: str
    domain: str
    privacy_tier: str
    jurisdiction: str
    exam: str
    subject: str
    year: int
    filename: str
    local_path: str
    sha256: str
    serving_url: str
    parent_artefact_id: str
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def publish_exam_pdf_to_ipad(
    source_pdf: Path,
    *,
    jurisdiction: str,
    exam: str,
    subject: str,
    year: int,
    also_send_to_paperless: bool = False,
    webdav_root: Path = EDUCATION_WEBDAV_ROOT,
    paperless_consume: Path = PAPERLESS_CONSUME_DIR,
) -> DocumentArtefact:
    """Copy a blank exam paper or syllabus PDF into the iPad WebDAV tree (and optionally Paperless)."""
    if not source_pdf.is_file():
        raise FileNotFoundError(f"Exam PDF not found: {source_pdf}")

    dest_dir = webdav_root / jurisdiction / exam / subject / str(year)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / source_pdf.name
    if source_pdf.resolve() != dest.resolve():
        shutil.copy2(source_pdf, dest)

    if also_send_to_paperless:
        paperless_consume.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dest, paperless_consume / f"{jurisdiction}_{exam}_{subject}_{year}_{dest.name}")

    digest = _sha256_file(dest)
    base_url = os.environ.get("IPAD_WEBDAV_URL", "https://files.cianfhoghlaim.ie").rstrip("/")
    return DocumentArtefact(
        artefact_id=digest[:16],
        domain="education",
        privacy_tier="team_education",
        jurisdiction=jurisdiction,
        exam=exam,
        subject=subject,
        year=year,
        filename=dest.name,
        local_path=str(dest),
        sha256=digest,
        serving_url=f"{base_url}/education/{jurisdiction}/{exam}/{subject}/{year}/{dest.name}",
        parent_artefact_id="",
        created_at=datetime.now(timezone.utc).isoformat(),
    )


def scan_annotated_education_artefacts(
    writeback_dir: Path = ANNOTATED_WRITEBACK_DIR,
) -> list[DocumentArtefact]:
    """Scan Apple Pencil-annotated PDFs saved back from iPad into DuckLake-ready records."""
    if not writeback_dir.is_dir():
        return []

    base_url = os.environ.get("IPAD_WEBDAV_URL", "https://files.cianfhoghlaim.ie").rstrip("/")
    artefacts: list[DocumentArtefact] = []
    for pdf in sorted(writeback_dir.rglob("*.pdf")):
        digest = _sha256_file(pdf)
        rel = pdf.relative_to(writeback_dir)
        parts = rel.parts
        jurisdiction = parts[0] if len(parts) > 3 else "ie"
        exam = parts[1] if len(parts) > 3 else "leaving_cert"
        subject = parts[2] if len(parts) > 3 else "general"
        artefacts.append(
            DocumentArtefact(
                artefact_id=digest[:16],
                domain="education_annotated",
                privacy_tier="team_education",
                jurisdiction=jurisdiction,
                exam=exam,
                subject=subject,
                year=datetime.now(timezone.utc).year,
                filename=pdf.name,
                local_path=str(pdf),
                sha256=digest,
                serving_url=f"{base_url}/artifacts/education/annotated/{rel.as_posix()}",
                parent_artefact_id="",
                created_at=datetime.now(timezone.utc).isoformat(),
            )
        )
    return artefacts
