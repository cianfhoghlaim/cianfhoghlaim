"""Unit tests for Leabharlann PDF/Markdown extraction, DuckDB hydration, RAGAS eval, CocoIndex flow & Langfuse mirror."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import duckdb
import pymupdf
import pytest

CIANDLITHE_ROOT = Path(__file__).resolve().parents[1]
MONOREPO_ROOT = CIANDLITHE_ROOT.parent.parent
if str(MONOREPO_ROOT) not in sys.path:
    sys.path.insert(0, str(MONOREPO_ROOT))

from sruth.ciandlithe.cocoindex_flows import _shared as coco_shared  # noqa: E402
from sruth.ciandlithe.cocoindex_flows.ciandlithe.corpus import (  # noqa: E402
    leabharlann_law_flow as law_flow,
)
from sruth.ciandlithe.scripts import run_leabharlann_corpus_extract as extractor  # noqa: E402
from sruth.ciandlithe.scripts import sync_langfuse_prompts as langfuse_sync  # noqa: E402


def _make_sample_pdf(path: Path, body: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), body)
    doc.save(str(path))
    doc.close()
    return path


def test_discover_documents_interleaves_law_and_medical(tmp_path: Path) -> None:
    _make_sample_pdf(tmp_path / "law" / "a_law.pdf", "Human Rights Act 1998")
    _make_sample_pdf(tmp_path / "law" / "b_law.pdf", "Equal Status Act 2000")
    (tmp_path / "law" / "companion.md").write_text("# Legal Note\nCourts Service", encoding="utf-8")
    _make_sample_pdf(tmp_path / "medical" / "a_med.pdf", "Mental Health Act 2001")
    _make_sample_pdf(tmp_path / "medical" / "b_med.pdf", "HSE clinical guidelines")

    docs = extractor.discover_documents(tmp_path, ["law", "medical"], limit=4)
    assert len(docs) == 4
    assert [d["domain"] for d in docs] == ["law", "medical", "law", "medical"]


def test_select_document_source_distinguishes_judgment_and_statute() -> None:
    assert extractor.select_document_source(Path("qub_malpractice_lawsuit.pdf"), "law") == "court_judgment"
    assert extractor.select_document_source(Path("irish_statute_guide.pdf"), "law") == "statute"


def test_deterministic_extraction_and_duckdb_persistence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(extractor, "_detect_live_structured_backend", lambda prefer_local=True: (False, None))

    pdf_path = _make_sample_pdf(
        tmp_path / "law" / "high_court_claim.pdf",
        (
            "# High Court Civil Claim Summary\n\n"
            "Under the Equal Status Acts 2000 and Human Rights Act 1998, "
            "the Courts Service and HSE reviewed [2024] IEHC 312.\n"
        ),
    )
    md_path = tmp_path / "medical" / "hse_review.md"
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(
        "# HSE Clinical Review\n\nUnder the Health Act 2004, the Medical Council issued guidance.",
        encoding="utf-8",
    )

    docs = extractor.discover_documents(tmp_path, ["law", "medical"])
    records = [extractor.run_structured_extraction(d, "gemma-4-26b-a4b", dry_run=False) for d in docs]
    assert len(records) == 2

    for rec in records:
        assert rec["osint_ceiling_enforced"] is True
        assert rec["analyst_review_required"] is True
        assert rec["extraction_status"] == "deterministic_extracted"
        assert rec["char_count"] > 0
        assert len(rec["sha256"]) == 64
        assert rec["summary_sections"]

    pdf_rec = next(r for r in records if r["filename"] == pdf_path.name)
    assert pdf_rec["document_source"] == "court_judgment"
    assert "[2024] IEHC 312" in pdf_rec["case_citations"]
    assert any("Human Rights Act 1998" in s for s in pdf_rec["statutes_referenced"])

    eval_summary = extractor.run_ragas_legal_eval(records, threshold=0.8)
    assert eval_summary["ragas_installed"] is True
    assert eval_summary["ragas_dataset_size"] == 2
    assert eval_summary["mean_citation_grounding"] == 1.0
    assert eval_summary["passed"] is True

    db_path = tmp_path / "out" / "corpus.duckdb"
    jsonl_path = tmp_path / "out" / "corpus.jsonl"
    storage = extractor.persist_to_duckdb(records, eval_summary, db_path, jsonl_path)
    assert storage["total_extracted_documents"] == 2
    assert jsonl_path.is_file()
    assert len(jsonl_path.read_text(encoding="utf-8").splitlines()) == 2

    # Idempotent re-write
    storage_again = extractor.persist_to_duckdb(records, eval_summary, db_path, jsonl_path)
    assert storage_again["total_extracted_documents"] == 2

    with duckdb.connect(str(db_path), read_only=True) as conn:
        count = conn.execute("SELECT COUNT(*) FROM extracted_documents").fetchone()[0]
        eval_count = conn.execute("SELECT COUNT(*) FROM ragas_eval_runs").fetchone()[0]
    assert count == 2
    assert eval_count == 1


def test_live_structured_extraction_hook_merges_when_reachable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pdf_path = _make_sample_pdf(
        tmp_path / "law" / "court_ruling.pdf",
        "High Court ruling referencing Civil Liability Act 1961.",
    )
    monkeypatch.setattr(
        extractor,
        "_detect_live_structured_backend",
        lambda prefer_local=True: (True, "GoogleAIUltraNeon"),
    )
    monkeypatch.setattr(
        extractor,
        "_invoke_live_structured",
        lambda text, doc_source, client_name: {
            "neutral_citation": "[2025] IEHC 42",
            "legislation_referenced": ["Civil Liability Act 1961"],
        },
    )

    docs = extractor.discover_documents(tmp_path, ["law"])
    rec = extractor.run_structured_extraction(docs[0], "gemini-3.5-flash-aistudio", dry_run=False)
    assert rec["extraction_status"] == "structured_live_extracted"
    assert rec["structured_client_used"] == "GoogleAIUltraNeon"
    assert "[2025] IEHC 42" in rec["case_citations"]
    assert "Civil Liability Act 1961" in rec["statutes_referenced"]
    assert rec["osint_ceiling_enforced"] is True
    assert pdf_path.name == rec["filename"]


def test_cli_main_emits_pure_json_stdout(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(extractor, "_detect_live_structured_backend", lambda prefer_local=True: (False, None))
    _make_sample_pdf(tmp_path / "law" / "statute_sample.pdf", "Data Protection Act 2018 overview.")
    db_path = tmp_path / "cli.duckdb"
    jsonl_path = tmp_path / "cli.jsonl"

    rc = extractor.main(
        [
            "--corpus-dir",
            str(tmp_path),
            "--domains",
            "law",
            "--limit",
            "1",
            "--duckdb-path",
            str(db_path),
            "--jsonl-path",
            str(jsonl_path),
        ]
    )
    assert rc == 0
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert parsed["document_count"] == 1
    assert parsed["osint_ceiling_enforced"] is True
    assert parsed["storage"]["total_extracted_documents"] == 1


def test_cocoindex_embeddinggemma2_and_law_flow(tmp_path: Path) -> None:
    assert coco_shared.DEFAULT_EMBED_MODEL == "google/embeddinggemma-2"
    assert law_flow.EMBED_MODEL == "google/embeddinggemma-2"

    _make_sample_pdf(
        tmp_path / "qub_royal_victoria_malpractice.pdf",
        "Northern Ireland QUB Royal Victoria Hospital clinical negligence review.\n\nSecond paragraph.",
    )
    (tmp_path / "garda_notes.md").write_text(
        "# Garda Data Request\n\nIreland Data Protection Commission notice.",
        encoding="utf-8",
    )

    out_jsonl = tmp_path / "chunks.jsonl"
    result = law_flow.run_law_flow(tmp_path, write_to=out_jsonl)
    assert result.embed_model == "google/embeddinggemma-2"
    assert result.total_documents == 2
    assert result.total_pdfs == 1
    assert result.successful_pdfs == 2
    assert result.total_chunks >= 2
    assert all(c.embed_model == "google/embeddinggemma-2" for c in result.chunks)
    assert all(c.osint_ceiling_enforced is True for c in result.chunks)
    assert out_jsonl.is_file()


def test_blig_spec_cross_references_and_agents_md_scrubbed() -> None:
    spec_path = MONOREPO_ROOT / "openspec" / "specs" / "ciandlithe-blig-v1" / "spec.md"
    spec_text = spec_path.read_text(encoding="utf-8")
    assert "../../../cianchosaint/" not in spec_text
    assert (spec_path.parent / "../cianchosaint-bipp-v2/spec.md").resolve().is_file()
    assert (spec_path.parent / "../ciandlithe-pipeline/spec.md").resolve().is_file()
    assert (
        spec_path.parent / "../../../sruth/ciandlithe/docs/case-study/composite-pilot.md"
    ).resolve().is_file()

    agents_text = (CIANDLITHE_ROOT / "AGENTS.md").read_text(encoding="utf-8").lower()
    assert "minimax" not in agents_text
    assert "opencode" not in agents_text


def test_sync_langfuse_prompts_offline_snapshot_and_stub_v4(tmp_path: Path) -> None:
    records = langfuse_sync.build_prompt_records(MONOREPO_ROOT)
    assert len(records) >= 15
    assert all(r["osint_ceiling_enforced"] is True for r in records)

    snap_path = langfuse_sync.write_local_snapshot(records, tmp_path / "snapshot.json")
    data = json.loads(snap_path.read_text(encoding="utf-8"))
    assert data["mode"] == "offline_snapshot"
    assert data["prompt_count"] == len(records)

    class _StubLangfuseV4:
        def __init__(self) -> None:
            self.created: list[dict[str, Any]] = []
            self.updated: list[dict[str, Any]] = []

        def create_prompt(self, **kwargs: Any) -> None:
            self.created.append(kwargs)

        def update_prompt(self, **kwargs: Any) -> None:
            self.updated.append(kwargs)

    stub = _StubLangfuseV4()
    assert langfuse_sync.push_prompt(stub, records[0], dry_run=False) is True
    assert len(stub.created) == 1
    assert stub.created[0]["type"] == "text"
    assert langfuse_sync.promote_prompt(stub, records[0]["prompt_name"], 1) is True
    assert stub.updated[0]["new_labels"] == ["production"]
