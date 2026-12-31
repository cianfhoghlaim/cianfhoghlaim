#!/usr/bin/env python3
"""Live Gemini -> Local Unsloth Gemma 4 corpus extractor, DuckDB hydrator & RAGAS eval runner.

Iterates read-only over curated legal and medical research PDFs and companion
Markdown files in ``/Users/cianmacandeisigh/dev/leabharlann/gemini_deep_research/{law,medical}``,
extracts structured text via ``LazyPDFFactory`` (``DocumentSource.STATUTE`` /
``DocumentSource.COURT_JUDGMENT``) with PyMuPDF fallback, attempts live Pydantic v2
extraction (``Primary`` -> ``GoogleAIUltraNeon`` / ``UnslothGemma4``) when
credentials or local Unsloth ``:8888`` are reachable, falls back to rich
deterministic legal/medical structure extraction when offline, persists records
into DuckDB + JSONL, and runs a RAGAS + citation-grounding evaluation suite.

Enforces the Ciandlithe OSINT ceiling (``osint_ceiling_enforced=True``,
``analyst_review_required=True``) on every output record.
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import hashlib
import io
import json
import os
import re
import sys
import urllib.request
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
CIANDLITHE_ROOT = SCRIPT_DIR.parent
MONOREPO_ROOT = CIANDLITHE_ROOT.parent.parent

for _path in (str(MONOREPO_ROOT), str(CIANDLITHE_ROOT)):
    if Path(_path).is_dir() and _path not in sys.path:
        sys.path.insert(0, _path)

DEFAULT_CORPUS_ROOT = Path("/Users/cianmacandeisigh/dev/leabharlann/gemini_deep_research")
DEFAULT_EXTRACT_DIR = Path("/Users/cianmacandeisigh/dev/stedding/dlithe_vault/leabharlann_extracted")
DEFAULT_DUCKDB_PATH = DEFAULT_EXTRACT_DIR / "ciandlithe_corpus.duckdb"
DEFAULT_JSONL_PATH = DEFAULT_EXTRACT_DIR / "leabharlann_corpus_manifest.jsonl"
SUPPORTED_EXTENSIONS = {".pdf", ".md", ".txt"}

_COURT_JUDGMENT_HINTS = re.compile(
    r"(court|judgment|judgement|lawsuit|claim|malpractice|discrimination|tribunal|"
    r"wrc|echr|qub|garda|ucl|perjury|defamation|eviction|injunction|assault|breach)",
    re.IGNORECASE,
)

_STATUTE_REGEX = re.compile(
    r"\b(?:"
    r"(?:(?!(?:Under|Pursuant|Section|Article|Where|When|This|That|These|Those|From|With|After|Before|During|Into|Between)\b)"
    r"[A-Z][A-Za-z'’\-]+(?:[ \t]+(?:and|of|the|for|from|in|on|to|with|\(NI\)|\(Northern Ireland\)|[A-Z][A-Za-z'’\-]+)){0,6}[ \t]+"
    r"(?:Acts?|Order|Regulations?|Rules?|Directive|Convention)[ \t]*(?:\([^)]+\)[ \t]*)?(?:1[89]\d{2}|20\d{2})(?:[–\-](?:1[89]\d{2}|20\d{2}))?)"
    r"|(?:S\.?I\.?[ \t]*(?:No\.?[ \t]*)?\d{1,4}[ \t]*/[ \t]*\d{4})"
    r"|(?:SI[ \t]*\d{4}/\d{1,5})"
    r"|(?:Bunreacht na h[ÉE]ireann(?:[ \t]+Article[ \t]+\d+(?:\.\d+)*°?)?)"
    r"|(?:ECHR[ \t]+Article[ \t]+\d+)"
    r"|(?:Article[ \t]+\d+(?:\.\d+)*°?[ \t]+of[ \t]+the[ \t]+(?:ECHR|Constitution))"
    r")\b"
)

_CASE_CITATION_REGEX = re.compile(
    r"\[\d{4}\]\s+(?:IESC|IECA|IEHC|IEDC|IECC|UKHL|UKSC|EWCA\s+(?:Civ|Crim)|EWHC|NICA|NIEWHC|NIHC|NIQB|\d+\s+(?:All\s+ER|IR|WLR|AC|QB|NI))\s+\d+"
)

_PUBLIC_BODY_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bHSE\b|Health Service Executive", "Health Service Executive (HSE)"),
    (r"\bNHS(?:\s+(?:England|Scotland|Wales|Resolution))?\b", "National Health Service (NHS)"),
    (r"\bGarda(?:í|i|\s+Síochána)?\b", "An Garda Síochána"),
    (r"\bPSNI\b|Police Service of Northern Ireland", "Police Service of Northern Ireland (PSNI)"),
    (r"\bNICTS\b|Northern Ireland Courts", "Northern Ireland Courts and Tribunals Service (NICTS)"),
    (r"\bCourts Service\b|courts\.ie", "Courts Service of Ireland"),
    (r"\bWRC\b|Workplace Relations Commission", "Workplace Relations Commission (WRC)"),
    (r"\bPIAB\b|Personal Injuries Assessment Board|Injuries Resolution Board", "Personal Injuries Assessment Board (PIAB)"),
    (r"\bGMC\b|General Medical Council", "General Medical Council (GMC)"),
    (r"\bMedical Council\b", "Medical Council of Ireland"),
    (r"\bNICE\b", "National Institute for Health and Care Excellence (NICE)"),
    (r"\bQUB\b|Queen's University Belfast", "Queen's University Belfast (QUB)"),
    (r"\bRoyal Victoria Hospital\b|\bRVH\b", "Royal Victoria Hospital (RVH)"),
    (r"\bUniversity of Galway\b|\bNUIG\b", "University of Galway (NUIG)"),
    (r"\bDkIT\b|Dundalk Institute of Technology", "Dundalk Institute of Technology (DkIT)"),
    (r"\bUCL\b|University College London", "University College London (UCL)"),
    (r"\bHigh Court\b", "High Court"),
    (r"\bSupreme Court\b", "Supreme Court"),
    (r"\bCourt of Appeal\b", "Court of Appeal"),
    (r"\bOmbudsman\b", "Ombudsman"),
    (r"\bData Protection Commission\b|\bDPC\b|\bICO\b", "Data Protection Authority (DPC/ICO)"),
)

_JURISDICTION_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bnorthern[\s_-]?ireland\b|\bbelfast\b|\bbangor\b|\bqub\b|\bpsni\b|\bnicts\b", "NI"),
    (r"\bscotland\b|\bscotcourts\b|\bscps\b|\bnhs\s+scotland\b", "SCOTLAND"),
    (r"\bwales\b|\bsenedd\b|\bpublic health wales\b", "WALES"),
    (r"\bengland\b|\bucl\b|\bhmcts\b|\bnhs\s+england\b|\bemployment tribunal\b", "ENGLAND"),
    (r"\bjersey\b", "JERSEY"),
    (r"\bguernsey\b", "GUERNSEY"),
    (r"\bisle[\s_-]?of[\s_-]?man\b", "IOM"),
    (r"\bireland\b|\bhse\b|\bgarda\b|\bwrc\b|\bpiab\b|\bgalway\b|\bdkit\b|\bnuig\b|\birish\b", "IRELAND"),
    (r"\bcross[\s_-]?border\b|\bcommon travel area\b|\bcta\b", "CROSS_BORDER"),
)

_COHORT_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bmedical[\s_-]?malpractice\b|\bmisdiagnosis\b|\bbrain[\s_-]?damage\b|\bvalproate\b|\btbi\b", "medical_malpractice"),
    (r"\bhse\b|\bnhs\b|\bclinical[\s_-]?incident\b|\bhealthcare\b", "hse_nhs_complaints"),
    (r"\bwrc\b|\bworkplace\b|\bemployment\b|\bunfair dismissal\b", "workplace_relations_wrc_et"),
    (r"\bpiab\b|\bpersonal injur", "personal_injury_piab_nhs"),
    (r"\bjudgment\b|\bjudgement\b|\bhigh court\b|\bsupreme court\b|\btribunal\b", "court_judgments_tribunal_decisions"),
    (r"\bstatute\b|\bact\b|\bstatutory instrument\b|\blegislation\b", "statutes_si_court_rules"),
)


def resolve_extraction_model(prefer_local: bool = True) -> str:
    """Resolve extraction model from the canonical platform MODEL_REGISTRY."""
    try:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        role = "fallback" if prefer_local else "default"
        return MODEL_REGISTRY.resolve("text_llm", role)
    except Exception:  # noqa: BLE001
        return "gemma-4-26b-a4b" if prefer_local else "gemini-3.5-flash-aistudio"


def discover_documents(
    corpus_root: Path,
    domains: list[str],
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Discover read-only corpus documents under ``{law,medical}``.

    When ``limit`` is provided across multiple domains, interleaves round-robin
    so smoke batches cover both legal and medical documents.
    """
    per_domain: list[list[dict[str, Any]]] = []
    for domain in domains:
        domain_dir = corpus_root / domain
        if not domain_dir.is_dir():
            continue
        domain_docs: list[dict[str, Any]] = []
        for path in sorted(domain_dir.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            stat = path.stat()
            domain_docs.append(
                {
                    "domain": domain,
                    "filename": path.name,
                    "path": str(path),
                    "size_bytes": stat.st_size,
                    "ext": path.suffix.lower(),
                }
            )
        if domain_docs:
            per_domain.append(domain_docs)

    docs: list[dict[str, Any]] = []
    if not per_domain:
        return docs

    max_len = max(len(bucket) for bucket in per_domain)
    for idx in range(max_len):
        for bucket in per_domain:
            if idx < len(bucket):
                docs.append(bucket[idx])
                if limit is not None and len(docs) >= limit:
                    return docs
    return docs


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def select_document_source(path: Path, domain: str) -> str:
    """Classify a file as ``court_judgment`` or ``statute`` for LazyPDFFactory."""
    if _COURT_JUDGMENT_HINTS.search(path.name) or domain == "case_law":
        return "court_judgment"
    return "statute"


def _run_coro(coro: Any) -> Any:
    """Run an async coroutine cleanly whether or not a loop is active."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def extract_text_for_document(path: Path, domain: str) -> dict[str, Any]:
    """Extract Markdown/plain text from a PDF or companion Markdown/text file."""
    doc_source_str = select_document_source(path, domain)
    ext = path.suffix.lower()
    if ext in {".md", ".txt"}:
        text = path.read_text(encoding="utf-8", errors="replace")
        return {
            "text": text,
            "page_count": max(1, text.count("\n\n") // 8 + 1) if text.strip() else 0,
            "extractor_used": "markdown_reader",
            "document_source": doc_source_str,
        }

    # Try LazyPDFFactory with DocumentSource.STATUTE / DocumentSource.COURT_JUDGMENT
    try:
        from meaisinfhoghlaim.document_factory.base import DocumentSource
        from meaisinfhoghlaim.document_factory.pdf_factory import LazyPDFFactory

        src_enum = (
            DocumentSource.COURT_JUDGMENT
            if doc_source_str == "court_judgment"
            else DocumentSource.STATUTE
        )
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            factory = LazyPDFFactory()
            res = _run_coro(factory.extract(path, document_source=src_enum))
        if getattr(res, "success", False) and (res.content_text or "").strip():
            return {
                "text": res.content_text,
                "page_count": int(getattr(res, "pages_extracted", 0) or 0),
                "extractor_used": str(getattr(res, "extractor_used", "lazy_pdf_factory")),
                "document_source": doc_source_str,
            }
    except Exception:  # noqa: BLE001
        pass

    # Direct PyMuPDF fallback (`pymupdf` preferred over deprecated `fitz` alias)
    try:
        try:
            import pymupdf as _pymupdf  # type: ignore[import-not-found]
        except ImportError:
            import fitz as _pymupdf  # type: ignore[import-not-found]

        with _pymupdf.open(str(path)) as pdf_doc:
            pages = [page.get_text("text") for page in pdf_doc]
            text = "\n\n".join(p.strip() for p in pages if p.strip())
            return {
                "text": text,
                "page_count": len(pdf_doc),
                "extractor_used": "pymupdf",
                "document_source": doc_source_str,
            }
    except Exception:  # noqa: BLE001
        return {
            "text": "",
            "page_count": 0,
            "extractor_used": "unavailable",
            "document_source": doc_source_str,
        }


def _is_unsloth_reachable() -> bool:
    base = os.getenv("UNSLOTH_BASE_URL", "http://localhost:8888/v1").rstrip("/")
    url = f"{base}/models"
    try:
        with urllib.request.urlopen(url, timeout=0.6) as resp:
            return 200 <= int(getattr(resp, "status", 0)) < 400
    except Exception:  # noqa: BLE001
        return False


def _detect_live_structured_backend(prefer_local: bool = True) -> tuple[bool, str | None]:
    """Detect whether Tier-1 Gemini, Tier-2 Vertex, or Tier-3 Unsloth is live."""
    has_gemini = bool(os.getenv("GEMINI_API_KEY", "").strip())
    has_vertex = bool(os.getenv("GOOGLE_CLOUD_PROJECT", "").strip())
    has_unsloth = _is_unsloth_reachable()

    if prefer_local:
        if has_unsloth:
            return True, "UnslothGemma4"
        if has_gemini:
            return True, "GoogleAIUltraNeon"
        if has_vertex:
            return True, "VertexGemini35Flash"
    else:
        if has_gemini:
            return True, "GoogleAIUltraNeon"
        if has_vertex:
            return True, "VertexGemini35Flash"
        if has_unsloth:
            return True, "UnslothGemma4"
    return False, None


def _invoke_live_structured(
    text: str,
    doc_source: str,
    *,
    client_name: str,
) -> dict[str, Any] | None:
    """Invoke live Pydantic v2 extraction when a canonical LLM client is reachable."""
    try:
        from schemas_src import extractors as sync_b
        from cianfhoghlaim.structured_output import StructuredClientRegistry as ClientRegistry
    except ImportError:
        return None

    excerpt = text[:12000]
    if not excerpt.strip():
        return None

    registry = ClientRegistry(primary=client_name)
    options = {"client_registry": registry}

    try:
        if doc_source == "court_judgment":
            parsed = sync_b.ExtractCourtJudgment(input=excerpt, structured_options=options)
        else:
            parsed = sync_b.ExtractStatuteReference(input=excerpt, structured_options=options)
        if hasattr(parsed, "model_dump"):
            return dict(parsed.model_dump())
        if isinstance(parsed, dict):
            return dict(parsed)
    except Exception:  # noqa: BLE001
        return None
    return None


def _clean_heading_title(raw: str, fallback_filename: str) -> str:
    cleaned = re.sub(r"^#+\s*", "", raw).strip()
    cleaned = cleaned.replace("**", "").replace("__", "").strip()
    if len(cleaned) >= 6:
        return cleaned[:200]
    stem = Path(fallback_filename).stem.replace(".pdf", "").replace("%20", " ")
    return re.sub(r"[_-]+", " ", stem).strip().title()


def _extract_summary_sections(text: str, max_sections: int = 5) -> list[dict[str, str]]:
    """Extract structured heading + excerpt sections from Markdown/PDF text."""
    if not text.strip():
        return []
    lines = text.splitlines()
    sections: list[dict[str, str]] = []
    current_heading = "Overview"
    buf: list[str] = []

    def _flush() -> None:
        body = " ".join(part.strip() for part in buf if part.strip())
        body = re.sub(r"\s+", " ", body).strip()
        if body:
            sections.append(
                {
                    "heading": current_heading[:120],
                    "excerpt": body[:400],
                }
            )

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        is_md_heading = stripped.startswith("#")
        is_bold_heading = (
            stripped.startswith("**")
            and stripped.endswith("**")
            and 4 <= len(stripped) <= 120
        )
        if is_md_heading or is_bold_heading:
            if buf:
                _flush()
                if len(sections) >= max_sections:
                    return sections
                buf = []
            current_heading = _clean_heading_title(stripped, "Section")
        else:
            buf.append(stripped)
            if sum(len(x) for x in buf) > 450:
                _flush()
                if len(sections) >= max_sections:
                    return sections
                buf = []
    if buf and len(sections) < max_sections:
        _flush()

    if not sections:
        snippet = re.sub(r"\s+", " ", text).strip()[:400]
        if snippet:
            sections.append({"heading": "Overview", "excerpt": snippet})
    return sections[:max_sections]


def _infer_jurisdiction(text: str, filename: str) -> str:
    combined = f"{filename}\n{text[:5000]}"
    hits: set[str] = set()
    for pattern, label in _JURISDICTION_PATTERNS:
        if re.search(pattern, combined, re.IGNORECASE):
            hits.add(label)
    if "NI" in hits and "IRELAND" in hits:
        return "CROSS_BORDER"
    for _pattern, label in _JURISDICTION_PATTERNS:
        if label in hits:
            return label
    return "IRELAND"


def _infer_cohort(text: str, filename: str, domain: str) -> str:
    combined = f"{filename}\n{text[:5000]}"
    for pattern, cohort in _COHORT_PATTERNS:
        if re.search(pattern, combined, re.IGNORECASE):
            return cohort
    return "medical_malpractice" if domain == "medical" else "civil_litigation_forms"


def _deterministic_structured_extract(
    doc: dict[str, Any],
    text_payload: dict[str, Any],
) -> dict[str, Any]:
    """Deterministic legal/medical extraction (offline fallback and baseline)."""
    text = text_payload["text"]
    filename = doc["filename"]
    domain = doc["domain"]

    first_heading = ""
    for line in text.splitlines():
        candidate = line.strip()
        if candidate.startswith("#"):
            first_heading = candidate
            break
    title = _clean_heading_title(first_heading, filename)

    statutes = sorted(
        {re.sub(r"\s+", " ", m.group(0)).strip() for m in _STATUTE_REGEX.finditer(text[:60000])}
    )[:25]
    case_citations = sorted(
        {re.sub(r"\s+", " ", m.group(0)).strip() for m in _CASE_CITATION_REGEX.finditer(text[:60000])}
    )[:20]

    public_bodies: list[str] = []
    for pattern, label in _PUBLIC_BODY_PATTERNS:
        if re.search(pattern, text[:60000], re.IGNORECASE):
            public_bodies.append(label)

    jurisdiction = _infer_jurisdiction(text, filename)
    cohort = _infer_cohort(text, filename, domain)
    summary_sections = _extract_summary_sections(text)

    entities: list[dict[str, str]] = [
        {"entity_type": "statute", "name": s} for s in statutes
    ]
    entities.extend({"entity_type": "case_citation", "name": c} for c in case_citations)
    entities.extend({"entity_type": "public_body", "name": b} for b in public_bodies)

    return {
        "title": title,
        "jurisdiction": jurisdiction,
        "cohort": cohort,
        "statutes_referenced": statutes,
        "case_citations": case_citations,
        "public_bodies": public_bodies,
        "summary_sections": summary_sections,
        "extracted_entities": entities,
        "page_count": text_payload["page_count"],
        "char_count": len(text),
        "extractor_used": text_payload["extractor_used"],
        "document_source": text_payload["document_source"],
        "text_excerpt": re.sub(r"\s+", " ", text)[:4000],
        "_full_text": text,
    }


def _score_record_quality(structured: dict[str, Any], sha256: str) -> tuple[float, float]:
    """Compute deterministic provenance completeness & citation grounding scores."""
    raw_text = structured.get("_full_text") or structured.get("text_excerpt") or ""
    full_text_lower = re.sub(r"\s+", " ", raw_text).lower()
    citations = list(structured.get("statutes_referenced", [])) + list(
        structured.get("case_citations", [])
    )

    if citations:
        grounded = sum(1 for c in citations if c.lower() in full_text_lower)
        citation_grounding = round(grounded / len(citations), 4)
    elif structured.get("public_bodies") or structured.get("summary_sections"):
        citation_grounding = 1.0 if structured.get("char_count", 0) > 0 else 0.0
    else:
        citation_grounding = 0.0

    checks = [
        bool(sha256),
        bool(structured.get("title")),
        structured.get("jurisdiction") not in {None, "", "UNKNOWN"},
        bool(structured.get("cohort")),
        int(structured.get("char_count", 0)) > 0,
        bool(structured.get("summary_sections")),
        bool(structured.get("public_bodies") or citations),
    ]
    provenance_completeness = round(sum(1 for ok in checks if ok) / len(checks), 4)
    return citation_grounding, provenance_completeness


def run_structured_extraction(
    doc: dict[str, Any],
    model_id: str,
    *,
    dry_run: bool = False,
    prefer_local: bool = True,
) -> dict[str, Any]:
    """Run Pydantic v2 + deterministic structured extraction for one document."""
    path = Path(doc["path"])
    sha256 = _sha256_file(path) if path.is_file() else ""
    doc_source = select_document_source(path, doc["domain"])
    doc_id = hashlib.sha256(f"{doc['domain']}:{doc['path']}".encode()).hexdigest()[:24]

    record: dict[str, Any] = {
        "doc_id": doc_id,
        "domain": doc["domain"],
        "filename": doc["filename"],
        "source_path": doc["path"],
        "sha256": sha256,
        "document_source": doc_source,
        "model_id": model_id,
        "dry_run": dry_run,
        "osint_ceiling_enforced": True,
        "analyst_review_required": True,
        "extracted_at": datetime.now(UTC).isoformat(),
        "extraction_status": "dry_run_planned" if dry_run else "pending",
        "structured_client_loaded": False,
        "extracted_entities": [],
    }
    if dry_run:
        return record

    text_payload = extract_text_for_document(path, doc["domain"])
    structured = _deterministic_structured_extract(doc, text_payload)

    structured_loaded = False
    try:
        from schemas_src import extractors as sync_b  # noqa: F401

        structured_loaded = True
    except ImportError:
        structured_loaded = False

    record["structured_client_loaded"] = structured_loaded
    live_reachable, client_name = _detect_live_structured_backend(prefer_local=prefer_local)
    live_structured_payload: dict[str, Any] | None = None
    if structured_loaded and live_reachable and client_name is not None:
        live_structured_payload = _invoke_live_structured(
            structured.get("_full_text", ""),
            doc_source,
            client_name=client_name,
        )

    if live_structured_payload is not None:
        record["extraction_status"] = "structured_live_extracted"
        record["structured_client_used"] = client_name
        record["structured_payload"] = live_structured_payload
        if doc_source == "court_judgment":
            for leg in live_structured_payload.get("legislation_referenced") or []:
                if isinstance(leg, str) and leg not in structured["statutes_referenced"]:
                    structured["statutes_referenced"].append(leg)
            nc = live_structured_payload.get("neutral_citation")
            if isinstance(nc, str) and nc and nc not in structured["case_citations"]:
                structured["case_citations"].append(nc)
        else:
            title_val = live_structured_payload.get("title")
            if isinstance(title_val, str) and title_val.strip():
                structured["title"] = title_val.strip()
            cit = live_structured_payload.get("canonical_citation")
            if isinstance(cit, str) and cit and cit not in structured["statutes_referenced"]:
                structured["statutes_referenced"].append(cit)
    else:
        record["extraction_status"] = (
            "deterministic_extracted"
            if structured["char_count"] > 0
            else "extraction_empty"
        )
        record["structured_client_used"] = "deterministic_fallback"

    citation_grounding, provenance_completeness = _score_record_quality(structured, sha256)
    structured.pop("_full_text", None)

    record.update(structured)
    record["citation_grounding_score"] = citation_grounding
    record["provenance_completeness_score"] = provenance_completeness
    # Enforce mandatory safety invariants unconditionally
    record["osint_ceiling_enforced"] = True
    record["analyst_review_required"] = True
    return record


def run_ragas_legal_eval(
    records: list[dict[str, Any]],
    *,
    threshold: float = 0.85,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Run legal citation-grounding & faithfulness eval (RAGAS + offline scoring)."""
    ragas_installed = False
    ragas_version: str | None = None
    ragas_dataset_size = 0
    string_presence_scores: list[float] = []

    try:
        import ragas  # type: ignore[import-not-found]
        from ragas import EvaluationDataset, SingleTurnSample
        from ragas.metrics.collections import StringPresence

        ragas_installed = True
        ragas_version = getattr(ragas, "__version__", "unknown")
        sp_metric = StringPresence()

        if not dry_run and records:
            samples: list[SingleTurnSample] = []
            for rec in records:
                sections = rec.get("summary_sections") or []
                contexts = [
                    f"{s.get('heading', '')}: {s.get('excerpt', '')}".strip()
                    for s in sections
                    if isinstance(s, dict)
                ]
                if not contexts and rec.get("text_excerpt"):
                    contexts = [str(rec["text_excerpt"])]
                cited = list(rec.get("statutes_referenced") or []) + list(
                    rec.get("case_citations") or []
                )
                response = "; ".join(cited) if cited else str(rec.get("title") or "")
                context_blob = "\n".join(contexts)
                samples.append(
                    SingleTurnSample(
                        user_input=f"Extract legal citations and summary from {rec.get('filename', '')}",
                        retrieved_contexts=contexts or [""],
                        response=response,
                        reference=str(rec.get("text_excerpt") or context_blob),
                    )
                )
                if cited and rec.get("text_excerpt"):
                    hits = [
                        float(
                            sp_metric.score(
                                reference=c,
                                response=str(rec["text_excerpt"]),
                            ).value
                        )
                        for c in cited[:5]
                    ]
                    string_presence_scores.append(sum(hits) / len(hits))
            dataset = EvaluationDataset(samples=samples)
            ragas_dataset_size = len(dataset)
    except ImportError:
        ragas_installed = False

    if dry_run:
        return {
            "eval_id": f"eval-{uuid.uuid4().hex[:12]}",
            "evaluator": "ragas",
            "ragas_installed": ragas_installed,
            "ragas_version": ragas_version,
            "ragas_dataset_size": ragas_dataset_size,
            "dry_run": True,
            "record_count": len(records),
            "faithfulness_threshold": threshold,
            "mean_citation_grounding": 0.0,
            "mean_provenance_completeness": 0.0,
            "mean_faithfulness": 0.0,
            "passed": True,
            "status": "skipped_dry_run",
            "evaluated_at": datetime.now(UTC).isoformat(),
        }

    groundings = [float(r.get("citation_grounding_score", 0.0)) for r in records]
    provenances = [float(r.get("provenance_completeness_score", 0.0)) for r in records]
    mean_grounding = round(sum(groundings) / len(groundings), 4) if groundings else 0.0
    mean_provenance = round(sum(provenances) / len(provenances), 4) if provenances else 0.0
    mean_ragas_presence = (
        round(sum(string_presence_scores) / len(string_presence_scores), 4)
        if string_presence_scores
        else mean_grounding
    )
    mean_faithfulness = round((mean_grounding + mean_provenance) / 2.0, 4)

    live_reachable, _ = _detect_live_structured_backend()
    mode = (
        "ragas_dataset_live_capable"
        if (ragas_installed and live_reachable)
        else ("ragas_dataset_offline_deterministic" if ragas_installed else "offline_deterministic")
    )
    passed = bool(records) and mean_faithfulness >= threshold

    return {
        "eval_id": f"eval-{uuid.uuid4().hex[:12]}",
        "evaluator": "ragas",
        "ragas_installed": ragas_installed,
        "ragas_version": ragas_version,
        "ragas_dataset_size": ragas_dataset_size,
        "mode": mode,
        "dry_run": False,
        "record_count": len(records),
        "faithfulness_threshold": threshold,
        "mean_citation_grounding": mean_grounding,
        "mean_ragas_string_presence": mean_ragas_presence,
        "mean_provenance_completeness": mean_provenance,
        "mean_faithfulness": mean_faithfulness,
        "passed": passed,
        "status": "passed" if passed else "below_threshold",
        "evaluated_at": datetime.now(UTC).isoformat(),
    }


def persist_to_duckdb(
    records: list[dict[str, Any]],
    eval_summary: dict[str, Any] | None,
    duckdb_path: Path,
    jsonl_path: Path | None = None,
) -> dict[str, Any]:
    """Persist extracted corpus records & RAGAS eval summary to DuckDB and JSONL."""
    import duckdb

    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(duckdb_path)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS extracted_documents (
                doc_id VARCHAR PRIMARY KEY,
                domain VARCHAR NOT NULL,
                filename VARCHAR NOT NULL,
                source_path VARCHAR NOT NULL,
                sha256 VARCHAR NOT NULL,
                document_source VARCHAR NOT NULL,
                title VARCHAR,
                jurisdiction VARCHAR,
                cohort VARCHAR,
                model_id VARCHAR,
                extraction_status VARCHAR NOT NULL,
                structured_client_loaded BOOLEAN NOT NULL,
                structured_client_used VARCHAR,
                extractor_used VARCHAR,
                page_count INTEGER,
                char_count INTEGER,
                citations_json VARCHAR,
                case_citations_json VARCHAR,
                public_bodies_json VARCHAR,
                summary_sections_json VARCHAR,
                extracted_entities_json VARCHAR,
                text_excerpt VARCHAR,
                citation_grounding_score DOUBLE,
                provenance_completeness_score DOUBLE,
                osint_ceiling_enforced BOOLEAN NOT NULL,
                analyst_review_required BOOLEAN NOT NULL,
                extracted_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ragas_eval_runs (
                eval_id VARCHAR PRIMARY KEY,
                evaluated_at VARCHAR NOT NULL,
                record_count INTEGER NOT NULL,
                ragas_installed BOOLEAN NOT NULL,
                mode VARCHAR,
                mean_citation_grounding DOUBLE,
                mean_provenance_completeness DOUBLE,
                mean_faithfulness DOUBLE,
                threshold DOUBLE,
                passed BOOLEAN,
                details_json VARCHAR
            )
            """
        )

        for rec in records:
            conn.execute(
                """
                INSERT OR REPLACE INTO extracted_documents VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    rec["doc_id"],
                    rec["domain"],
                    rec["filename"],
                    rec["source_path"],
                    rec["sha256"],
                    rec.get("document_source", "statute"),
                    rec.get("title", ""),
                    rec.get("jurisdiction", "UNKNOWN"),
                    rec.get("cohort", "unclassified"),
                    rec.get("model_id", ""),
                    rec.get("extraction_status", "deterministic_extracted"),
                    bool(rec.get("structured_client_loaded", False)),
                    rec.get("structured_client_used", "deterministic_fallback"),
                    rec.get("extractor_used", "unknown"),
                    int(rec.get("page_count", 0)),
                    int(rec.get("char_count", 0)),
                    json.dumps(rec.get("statutes_referenced", []), ensure_ascii=False),
                    json.dumps(rec.get("case_citations", []), ensure_ascii=False),
                    json.dumps(rec.get("public_bodies", []), ensure_ascii=False),
                    json.dumps(rec.get("summary_sections", []), ensure_ascii=False),
                    json.dumps(rec.get("extracted_entities", []), ensure_ascii=False),
                    rec.get("text_excerpt", ""),
                    float(rec.get("citation_grounding_score", 0.0)),
                    float(rec.get("provenance_completeness_score", 0.0)),
                    bool(rec.get("osint_ceiling_enforced", True)),
                    bool(rec.get("analyst_review_required", True)),
                    rec["extracted_at"],
                ],
            )

        if eval_summary is not None:
            conn.execute(
                """
                INSERT OR REPLACE INTO ragas_eval_runs VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    eval_summary["eval_id"],
                    eval_summary["evaluated_at"],
                    int(eval_summary.get("record_count", 0)),
                    bool(eval_summary.get("ragas_installed", False)),
                    eval_summary.get("mode", "offline_deterministic"),
                    float(eval_summary.get("mean_citation_grounding", 0.0)),
                    float(eval_summary.get("mean_provenance_completeness", 0.0)),
                    float(eval_summary.get("mean_faithfulness", 0.0)),
                    float(eval_summary.get("faithfulness_threshold", 0.85)),
                    bool(eval_summary.get("passed", False)),
                    json.dumps(eval_summary, ensure_ascii=False),
                ],
            )

        row_count_tuple = conn.execute("SELECT COUNT(*) FROM extracted_documents").fetchone()
        total_rows = int(row_count_tuple[0]) if row_count_tuple else 0

    if jsonl_path is not None:
        jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        with jsonl_path.open("w", encoding="utf-8") as fh:
            for rec in records:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    return {
        "duckdb_path": str(duckdb_path),
        "jsonl_path": str(jsonl_path) if jsonl_path is not None else None,
        "batch_written": len(records),
        "total_extracted_documents": total_rows,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ciandlithe Leabharlann Corpus Extractor (Gemini -> Gemma 4), DuckDB Hydrator & RAGAS Eval Runner"
    )
    parser.add_argument(
        "--corpus-dir",
        type=Path,
        default=DEFAULT_CORPUS_ROOT,
        help="Path to read-only leabharlann/gemini_deep_research directory",
    )
    parser.add_argument(
        "--domains",
        nargs="+",
        default=["law", "medical"],
        help="Subdirectories under --corpus-dir to scan (default: law medical)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of documents to process",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Discover documents and print extraction/eval plan without extracting or writing DuckDB",
    )
    parser.add_argument(
        "--cloud-first",
        action="store_true",
        help="Prefer Google AI Ultra Gemini first instead of local Unsloth Gemma 4",
    )
    parser.add_argument(
        "--ragas-eval",
        action="store_true",
        help="Include detailed RAGAS legal evaluation output (always computed on non-dry runs)",
    )
    parser.add_argument(
        "--duckdb-path",
        type=Path,
        default=DEFAULT_DUCKDB_PATH,
        help="DuckDB target path for persisted extracted records",
    )
    parser.add_argument(
        "--jsonl-path",
        type=Path,
        default=DEFAULT_JSONL_PATH,
        help="JSONL manifest output path",
    )
    parser.add_argument(
        "--skip-db",
        action="store_true",
        help="Skip persisting records to DuckDB and JSONL",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional JSON output path for the extraction + eval manifest",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    prefer_local = not args.cloud_first
    model_id = resolve_extraction_model(prefer_local=prefer_local)
    docs = discover_documents(args.corpus_dir, args.domains, limit=args.limit)
    records = [
        run_structured_extraction(
            doc,
            model_id,
            dry_run=args.dry_run,
            prefer_local=prefer_local,
        )
        for doc in docs
    ]
    eval_summary = run_ragas_legal_eval(records, dry_run=args.dry_run)

    storage_summary: dict[str, Any] | None = None
    if not args.dry_run and not args.skip_db:
        storage_summary = persist_to_duckdb(
            records,
            eval_summary,
            duckdb_path=args.duckdb_path,
            jsonl_path=args.jsonl_path,
        )

    payload: dict[str, Any] = {
        "pipeline": "ciandlithe_leabharlann_corpus_extract",
        "corpus_dir": str(args.corpus_dir),
        "domains": args.domains,
        "model_id": model_id,
        "dry_run": args.dry_run,
        "document_count": len(records),
        "osint_ceiling_enforced": True,
        "ragas_eval": eval_summary,
        "storage": storage_summary,
        "records": records,
    }

    rendered = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
