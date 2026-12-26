"""Tests for Track 2: Zotero Tertiary Research Papers & Highlighted-Section Extraction.

Covers:
1. Pure PyMuPDF (`fitz`) multi-line highlight, underline, squiggly, strikeout, sticky-note,
   and free-text extraction with RGB->`#rrggbb`->semantic tag mapping, normalized `[x0, y0, x1, y1]`
   bounding boxes, `±220`-char surrounding context, and deterministic SHA-256 `annotation_id`.
2. Read-only immutable Zotero 6/7 `zotero.sqlite` (`file:{path}?mode=ro&immutable=1`) extraction.
3. Corpus extraction + `RunLineageRecorder` DuckDB lineage verification.
4. `dlt_sources/raw_files/zotero.py` shared `_iter_zotero_documents` bugfix (100% of PDFs across
   `all_documents`, `pdf_documents`, `arxiv_papers`, `arxiv_papers_baml`, and `zotero_highlights`).
5. `baml_src/processing/research_corpus/author_archive.baml` prompt repairs & `SynthesizeZoteroHighlights` contract.
6. `cocoindex_flows/corpus/leabharlann_embedding.py` & `leabharlann_flow.py` PyMuPDF byte extraction,
   `DEFAULT_LEABHARLANN_ROOT` resolution, `[HIGHLIGHT:<semantic_tag>]` chunks, and air-gap enforcement.
7. Strictly READ-ONLY smoke test on `leabharlann/zotero/MANIFEST.tsv` + 3 real Zotero PDFs verifying
   zero filesystem mutations inside `/Users/cianmacandeisigh/dev/leabharlann/`.
"""

from __future__ import annotations

import asyncio
import json
import pathlib
import sqlite3
from pathlib import Path
from typing import Any

import duckdb
import pymupdf as fitz
import pytest

from cocoindex_flows.local import (
    leabharlann_archives as leabharlann_embedding,
)
from cocoindex_flows.local import (
    leabharlann_corpora as leabharlann_flow,
)
from dlt_sources.local import zotero as zotero_dlt
from meaisinfhoghlaim.document_factory.pdf_annotation_extractor import (
    classify_highlight_color,
    extract_pdf_annotations,
    extract_zotero_corpus_highlights,
    load_readonly_zotero_sqlite_annotations,
    load_zotero_manifest,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_LEABHARLANN_ZOTERO = REPO_ROOT.parent / "leabharlann" / "zotero"


def _build_synthetic_annotated_pdf(pdf_path: Path) -> Path:
    """Create a multi-line, 2-page PDF with real PyMuPDF highlight, underline, and text annotations."""
    doc = fitz.open()

    # Page 1: multi-line academic paragraphs with yellow (multi-line), green, blue, red, purple markups + sticky note
    p1 = doc.new_page(width=612, height=792)
    paragraph_1 = (
        "Introduction to Irish Language Pretraining. "
        "Monolingual transformer pretraining on curated Irish corpora substantially "
        "improves downstream sequence labelling and syntactic parsing across domains. "
        "We train a twenty-four layer encoder using sentencepiece subword vocabularies. "
        "On the Universal Dependencies Irish benchmark our model achieves 86.4 F1 score. "
        "However noisy web crawls introduce synthetic English-calque hallucinations. "
        "Code-switching denotes alternating between Irish and English lexical items."
    )
    p1.insert_textbox(
        fitz.Rect(60, 72, 540, 360),
        paragraph_1,
        fontsize=11,
        lineheight=1.4,
    )

    # 1. Multi-line yellow highlight -> core_claim
    multiline_quads = p1.search_for(
        "Monolingual transformer pretraining on curated Irish corpora substantially improves downstream"
    )
    assert len(multiline_quads) >= 2, "Expected phrase to wrap across at least 2 lines"
    hl_yellow = p1.add_highlight_annot(multiline_quads)
    hl_yellow.set_colors(stroke=(1.0, 1.0, 0.0))
    hl_yellow.set_info(title="Cian", content="Central thesis on monolingual Irish pretraining")
    hl_yellow.update()

    # 2. Green highlight -> methodology
    meth_rects = p1.search_for("twenty-four layer encoder using sentencepiece")
    assert meth_rects
    hl_green = p1.add_highlight_annot(meth_rects)
    hl_green.set_colors(stroke=(0.0, 0.85, 0.15))
    hl_green.update()

    # 3. Blue underline -> evidence_metric
    metric_rects = p1.search_for("achieves 86.4 F1 score")
    assert metric_rects
    ul_blue = p1.add_underline_annot(metric_rects)
    ul_blue.set_colors(stroke=(0.0, 0.35, 1.0))
    ul_blue.set_info(content="UD Irish F1 benchmark")
    ul_blue.update()

    # 4. Red strikeout/critique -> critique
    crit_rects = p1.search_for("synthetic English-calque hallucinations")
    assert crit_rects
    hl_red = p1.add_strikeout_annot(crit_rects)
    hl_red.set_colors(stroke=(1.0, 0.1, 0.1))
    hl_red.set_info(content="Watch corpus filtering stage")
    hl_red.update()

    # 5. Purple squiggly -> definition
    def_rects = p1.search_for("Code-switching denotes alternating")
    assert def_rects
    sq_purple = p1.add_squiggly_annot(def_rects)
    sq_purple.set_colors(stroke=(0.6, 0.1, 0.9))
    sq_purple.update()

    # 6. Sticky note (/Text, type 0)
    note = p1.add_text_annot(fitz.Point(65, 90), "Compare with Barry et al. 2022 gaBERT setup")
    note.set_info(title="Cian")
    note.update()

    # Page 2: FreeText annotation
    p2 = doc.new_page(width=612, height=792)
    p2.insert_text((72, 100), "Appendix A: HTR character error rate tables for Cló Gaelach manuscripts.")
    ft = p2.add_freetext_annot(
        fitz.Rect(72, 130, 340, 175),
        "Evaluate CER on Duanaire Finn folios",
        fontsize=10,
    )
    ft.update()

    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


def _build_synthetic_zotero_sqlite(sqlite_path: Path) -> Path:
    """Create a realistic Zotero 6/7 `zotero.sqlite` schema with `items`, `itemAttachments`, `itemAnnotations`."""
    conn = sqlite3.connect(str(sqlite_path))
    try:
        conn.executescript(
            """
            CREATE TABLE items (
                itemID INTEGER PRIMARY KEY,
                itemTypeID INT NOT NULL,
                key TEXT NOT NULL UNIQUE
            );
            CREATE TABLE itemAttachments (
                itemID INTEGER PRIMARY KEY,
                parentItemID INT,
                contentType TEXT,
                path TEXT
            );
            CREATE TABLE itemAnnotations (
                itemID INTEGER PRIMARY KEY,
                parentItemID INT NOT NULL,
                type INTEGER NOT NULL,
                authorName TEXT,
                text TEXT,
                comment TEXT,
                color TEXT,
                pageLabel TEXT,
                sortIndex TEXT,
                position TEXT
            );
            """
        )
        # Attachment 1: storage_key = '6P7X74DV'
        conn.execute("INSERT INTO items (itemID, itemTypeID, key) VALUES (10, 3, '6P7X74DV')")
        conn.execute(
            "INSERT INTO itemAttachments (itemID, parentItemID, contentType, path) "
            "VALUES (10, 1, 'application/pdf', 'storage:Barry et al. - 2022 - gaBERT.pdf')"
        )
        # Attachment 2: storage_key = 'OTHER999' (used to verify storage_keys filtering)
        conn.execute("INSERT INTO items (itemID, itemTypeID, key) VALUES (20, 3, 'OTHER999')")
        conn.execute(
            "INSERT INTO itemAttachments (itemID, parentItemID, contentType, path) "
            "VALUES (20, 2, 'application/pdf', 'storage:Unrelated.pdf')"
        )

        # Annotations on 6P7X74DV
        conn.execute("INSERT INTO items (itemID, itemTypeID, key) VALUES (101, 28, 'ANNKEY01')")
        conn.execute(
            """
            INSERT INTO itemAnnotations
                (itemID, parentItemID, type, authorName, text, comment, color, pageLabel, sortIndex, position)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                101,
                10,
                1,  # Zotero highlight
                "Cian",
                "gaBERT achieves state-of-the-art POS accuracy on Irish UD",
                "Zotero internal reader highlight",
                "#2ea8e5",  # Zotero blue -> evidence_metric
                "3",
                "00002|000140|000220",
                json.dumps({"pageIndex": 2, "rects": [[72.0, 180.0, 420.0, 196.0]]}),
            ),
        )

        conn.execute("INSERT INTO items (itemID, itemTypeID, key) VALUES (102, 28, 'ANNKEY02')")
        conn.execute(
            """
            INSERT INTO itemAnnotations
                (itemID, parentItemID, type, authorName, text, comment, color, pageLabel, sortIndex, position)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                102,
                10,
                5,  # Zotero underline
                "Cian",
                "Bilingual lexicon alignment under low-resource constraints",
                "",
                "#a28ae5",  # Zotero purple -> definition
                "4",
                "00003|000090|000310",
                json.dumps({"pageIndex": 3, "rects": [[80.0, 200.0, 390.0, 214.0]]}),
            ),
        )

        # Annotation on OTHER999
        conn.execute("INSERT INTO items (itemID, itemTypeID, key) VALUES (201, 28, 'ANNKEY03')")
        conn.execute(
            """
            INSERT INTO itemAnnotations
                (itemID, parentItemID, type, authorName, text, comment, color, pageLabel, sortIndex, position)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                201,
                20,
                1,
                "Cian",
                "Should be filtered out when storage_keys={'6P7X74DV'}",
                "",
                "#ffd400",
                "1",
                "00000|000050|000100",
                json.dumps({"pageIndex": 0, "rects": [[50.0, 50.0, 200.0, 65.0]]}),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return sqlite_path


def test_color_semantic_tag_mapping() -> None:
    assert classify_highlight_color("#ffff00") == "core_claim"
    assert classify_highlight_color("#ffd400") == "core_claim"
    assert classify_highlight_color("#ff0000") == "critique"
    assert classify_highlight_color("#ff6666") == "critique"
    assert classify_highlight_color("#00ff00") == "methodology"
    assert classify_highlight_color("#5fb236") == "methodology"
    assert classify_highlight_color("#0000ff") == "evidence_metric"
    assert classify_highlight_color("#2ea8e5") == "evidence_metric"
    assert classify_highlight_color("#800080") == "definition"
    assert classify_highlight_color("#a28ae5") == "definition"
    assert classify_highlight_color("") == "highlight"
    assert classify_highlight_color("#888888") == "highlight"


def test_extract_pdf_annotations_multiline_and_all_types(tmp_path: Path) -> None:
    pdf_path = _build_synthetic_annotated_pdf(tmp_path / "Barry et al. - 2022 - gaBERT.pdf")

    annots_first = extract_pdf_annotations(pdf_path, storage_key="6P7X74DV")
    annots_second = extract_pdf_annotations(pdf_path, storage_key="6P7X74DV")

    # Deterministic annotation_ids across runs
    assert [a.annotation_id for a in annots_first] == [a.annotation_id for a in annots_second]
    assert len(annots_first) == 7

    by_type_and_tag = {(a.annotation_type, a.semantic_tag): a for a in annots_first}

    # 1. Multi-line yellow highlight
    core = by_type_and_tag[("Highlight", "core_claim")]
    assert core.page_number == 1
    assert core.color_hex == "#ffff00"
    assert "Monolingual transformer pretraining on curated Irish corpora" in core.highlighted_text
    assert "improves downstream" in core.highlighted_text
    assert core.author_comment == "Central thesis on monolingual Irish pretraining"
    assert "Introduction to Irish Language Pretraining." in core.surrounding_context
    assert all(0.0 <= c <= 1.0 for c in core.bbox)
    assert core.bbox[2] > core.bbox[0] and core.bbox[3] > core.bbox[1]

    # 2. Green methodology highlight
    meth = by_type_and_tag[("Highlight", "methodology")]
    assert "twenty-four layer encoder using sentencepiece" in meth.highlighted_text

    # 3. Blue evidence_metric underline
    ev = by_type_and_tag[("Underline", "evidence_metric")]
    assert "achieves 86.4 F1 score" in ev.highlighted_text
    assert ev.author_comment == "UD Irish F1 benchmark"

    # 4. Red critique strikeout
    crit = by_type_and_tag[("StrikeOut", "critique")]
    assert "synthetic English-calque hallucinations" in crit.highlighted_text

    # 5. Purple definition squiggly
    defn = by_type_and_tag[("Squiggly", "definition")]
    assert "Code-switching denotes alternating" in defn.highlighted_text

    # 6. Sticky note (/Text)
    sticky = next(a for a in annots_first if a.annotation_type == "Text")
    assert sticky.annotation_type_code == 0
    assert sticky.author_comment == "Compare with Barry et al. 2022 gaBERT setup"
    assert len(sticky.surrounding_context) > 20

    # 7. FreeText on page 2
    freetext = next(a for a in annots_first if a.annotation_type == "FreeText")
    assert freetext.page_number == 2
    assert "Duanaire Finn" in freetext.highlighted_text


def test_readonly_zotero_sqlite_annotations(tmp_path: Path) -> None:
    sqlite_dir = tmp_path / "zotero_db"
    sqlite_dir.mkdir()
    sqlite_path = _build_synthetic_zotero_sqlite(sqlite_dir / "zotero.sqlite")

    before_files = sorted(p.name for p in sqlite_dir.iterdir())
    filtered = load_readonly_zotero_sqlite_annotations(sqlite_path, storage_keys={"6P7X74DV"})
    after_files = sorted(p.name for p in sqlite_dir.iterdir())

    # immutable=1 & mode=ro must not create -wal / -shm / -journal sidecars
    assert before_files == after_files == ["zotero.sqlite"]
    assert len(filtered) == 2

    first, second = filtered
    assert first.storage_key == "6P7X74DV"
    assert first.page_number == 3  # pageIndex=2 -> 1-based page 3
    assert first.semantic_tag == "evidence_metric"
    assert first.annotation_type == "Highlight"
    assert first.author_comment == "Zotero internal reader highlight"
    assert all(0.0 <= c <= 1.0 for c in first.bbox)

    assert second.page_number == 4
    assert second.annotation_type == "Underline"
    assert second.semantic_tag == "definition"

    all_rows = load_readonly_zotero_sqlite_annotations(sqlite_path)
    assert len(all_rows) == 3


def test_corpus_extraction_dlt_resources_and_lineage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lineage_db = tmp_path / "stedding_test" / "lineage.duckdb"
    monkeypatch.setenv("CIANFHOGHLAIM_LINEAGE_DB", str(lineage_db))
    monkeypatch.setenv("TUATHA_ENABLE_REMOTE_TELEMETRY", "0")

    zdir = tmp_path / "zotero_corpus"
    zdir.mkdir()

    # 0-byte Zotero directory marker placeholder (MUST be skipped everywhere)
    (zdir / "_.pdf").write_bytes(b"")

    # Author-year PDF with embedded annotations
    author_pdf = _build_synthetic_annotated_pdf(
        zdir / "Barry et al. - 2022 - gaBERT -- an Irish Language Model.pdf"
    )

    # arXiv-named PDF without annotations
    arxiv_pdf = zdir / "2504.02890v2.pdf"
    doc2 = fitz.open()
    pg = doc2.new_page()
    pg.insert_text((72, 100), "arXiv:2504.02890v2 Celtic Speech & HTR Transformer Preprint.")
    doc2.save(str(arxiv_pdf))
    doc2.close()

    # MANIFEST.tsv matching leabharlann/zotero/MANIFEST.tsv layout
    (zdir / "MANIFEST.tsv").write_text(
        "source\tstorage_key\tsrc_path\toriginal_zotero_name\tflat_name\tsha256\n"
        f"storage\t6P7X74DV\t/orig/{author_pdf.name}\t{author_pdf.name}\t{author_pdf.name}\tc62a0c8db0a9\n"
        f"storage\tARXIVKEY\t/orig/{arxiv_pdf.name}\t2504.02890v2_orig.pdf\t{arxiv_pdf.name}\t112233445566\n",
        encoding="utf-8",
    )

    sqlite_path = _build_synthetic_zotero_sqlite(tmp_path / "zotero.sqlite")

    # 1. Corpus extractor + lineage verification
    paper_rows, highlight_rows = extract_zotero_corpus_highlights(
        zdir, zotero_sqlite_path=sqlite_path
    )
    assert len(paper_rows) == 2
    # 7 PDF annotations + 2 matched SQLite annotations on storage_key 6P7X74DV
    assert len(highlight_rows) == 9

    # Verify lineage was recorded in DuckDB
    with duckdb.connect(str(lineage_db), read_only=True) as conn:
        row = conn.execute(
            "SELECT pipeline_stage, rows_emitted, status FROM observability.file_processing_runs "
            "WHERE pipeline_stage = 'zotero_highlight_extraction'"
        ).fetchone()
        assert row == ("zotero_highlight_extraction", 9, "completed")

    # 2. DLT zotero_source resources (fixing the globals().get('zotero_documents') bug!)
    src = zotero_dlt.zotero_source(
        base_path=zdir,
        include_extraction=True,
        zotero_sqlite_path=sqlite_path,
    )
    all_docs = list(src.resources["all_documents"])
    pdf_docs = list(src.resources["pdf_documents"])
    arxiv_docs = list(src.resources["arxiv_papers"])
    hl_docs = list(src.resources["zotero_highlights"])

    assert len(all_docs) == 2  # Both author-year and arXiv PDF, skipping 0-byte _.pdf
    assert {d["storage_key"] for d in all_docs} == {"6P7X74DV", "ARXIVKEY"}
    assert {d["sha256"] for d in all_docs} == {"c62a0c8db0a9", "112233445566"}
    assert len(pdf_docs) == 2
    assert all("extraction" in d and d["extraction"]["status"] == "success" for d in pdf_docs)
    assert len(arxiv_docs) == 1
    assert arxiv_docs[0]["arxiv_id"] == "2504.02890"
    assert len(hl_docs) == 9

    # 3. Verify `arxiv_papers_baml` covers 100% of PDFs (both arXiv AND author-year!)
    def _fake_baml_extract(pdf_text: str, file_name: str, arxiv_id: str | None) -> dict[str, Any]:
        return {
            "status": "success",
            "result": {
                "paper_kind": "ARXIV_PREPRINT" if arxiv_id else "CONFERENCE_PAPER",
                "arxiv_id": arxiv_id,
                "doi": None,
                "title": f"Extracted:{file_name}",
                "authors": [{"name": "Cian Mac an Déisigh"}],
                "year": 2025,
                "abstract": pdf_text[:80],
                "venue": "CLTW",
                "irish_relevant": True,
                "htr_relevant": True,
                "confidence": 0.96,
            },
        }

    monkeypatch.setattr(zotero_dlt, "_baml_extract_zotero", _fake_baml_extract)
    baml_rows = list(zotero_dlt.arxiv_papers_baml(base_path=zdir))
    assert len(baml_rows) == 2
    assert {r["storage_key"] for r in baml_rows} == {"6P7X74DV", "ARXIVKEY"}


def test_baml_author_archive_prompts_and_highlight_synthesis_schema() -> None:
    baml_file = REPO_ROOT / "baml_src" / "processing" / "research_corpus" / "author_archive.baml"
    clients_file = REPO_ROOT / "baml_src" / "clients.baml"
    text = baml_file.read_text(encoding="utf-8")
    clients_text = clients_file.read_text(encoding="utf-8")

    assert "client<llm> ExtractEn" in clients_text
    assert "class HighlightedAnnotationSpan" in text
    assert "class ZoteroHighlightedPaperSynthesis" in text
    assert "function SynthesizeZoteroHighlights(" in text
    assert "paper_title: string," in text
    assert "paper_abstract: string," in text
    assert "highlights_json: string" in text
    assert ") -> ZoteroHighlightedPaperSynthesis" in text

    # Ensure the 3 repaired functions ask for their real output schema fields, not shelfmark/author_role
    uog_block = text.split("function ExtractUoGArtifact", 1)[1].split("function ExtractHandwrittenEquations", 1)[0]
    eq_block = text.split("function ExtractHandwrittenEquations", 1)[1].split("function ExtractZoteroMetadata", 1)[0]
    zot_block = text.split("function ExtractZoteroMetadata", 1)[1].split("function SynthesizeZoteroHighlights", 1)[0]

    for repaired_block in (uog_block, eq_block, zot_block):
        assert "shelfmark" not in repaired_block
        assert "archive_collection" not in repaired_block

    assert "artifact_kind" in uog_block and "course_code" in uog_block
    assert "latex" in eq_block and "equation_confidence" in eq_block
    assert "paper_kind" in zot_block and "irish_relevant" in zot_block and "htr_relevant" in zot_block


def test_cocoindex_leabharlann_pdf_bytes_and_highlight_airgap(tmp_path: Path) -> None:
    # 1. DEFAULT_LEABHARLANN_ROOT must resolve to /Users/.../dev/leabharlann (parents[3] / "leabharlann")
    expected_root = REPO_ROOT.parent / "leabharlann"
    assert leabharlann_embedding.DEFAULT_LEABHARLANN_ROOT.resolve() == expected_root.resolve()

    # 2. Binary PDF text extraction via fitz.open(stream=raw_bytes, filetype="pdf")
    pdf_path = _build_synthetic_annotated_pdf(tmp_path / "sample.pdf")
    raw_bytes = pdf_path.read_bytes()
    extracted_text = " ".join(leabharlann_embedding.extract_pdf_text_from_bytes(raw_bytes).split())
    assert "Monolingual transformer pretraining on curated Irish corpora" in extracted_text
    assert "%PDF" not in extracted_text

    if leabharlann_embedding.COCOINDEX_AVAILABLE:

        class _StubFilePath:
            path = pathlib.PurePath("zotero/sample.pdf")

        class _StubFileLike:
            file_path = _StubFilePath()

            async def read(self, size: int = -1) -> bytes:
                return raw_bytes

            async def read_text(self) -> str:
                raise AssertionError("read_text() must NOT be called on binary .pdf files")

        fn = getattr(
            leabharlann_embedding.read_file_text,
            "__wrapped__",
            leabharlann_embedding.read_file_text,
        )
        async_text = " ".join(asyncio.run(fn(_StubFileLike())).split())  # type: ignore[arg-type]
        assert "Universal Dependencies Irish benchmark" in async_text

    # 3. Highlighted chunks in leabharlann_flow + air-gap enforcement
    fake_root = tmp_path / "fake_leabharlann"
    zot_chunks = leabharlann_flow.extract_highlighted_chunks_from_pdf_bytes(
        raw_bytes,
        "zotero/Barry et al. - 2022 - gaBERT.pdf",
        root=fake_root,
    )
    assert len(zot_chunks) == 7
    assert any("[HIGHLIGHT:core_claim]" in c["text"] for c in zot_chunks)
    assert any("[HIGHLIGHT:methodology]" in c["text"] for c in zot_chunks)
    assert any("[HIGHLIGHT:evidence_metric]" in c["text"] for c in zot_chunks)

    # Air-gapped paths MUST return [] when include_airgapped=False
    for airgapped_rel in (
        "gemini_deep_research/law/case_notes.pdf",
        "gemini_deep_research/medical/clinical_record.pdf",
        "aigne/neurogenesis/bpc_157_study.pdf",
    ):
        blocked = leabharlann_flow.extract_highlighted_chunks_from_pdf_bytes(
            raw_bytes,
            airgapped_rel,
            root=fake_root,
        )
        assert blocked == []


@pytest.mark.skipif(
    not REAL_LEABHARLANN_ZOTERO.is_dir(),
    reason="Read-only leabharlann/zotero worktree not mounted on this runner",
)
def test_readonly_smoke_on_real_leabharlann_zotero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CIANFHOGHLAIM_LINEAGE_DB", str(tmp_path / "smoke_lineage.duckdb"))
    monkeypatch.setenv("TUATHA_ENABLE_REMOTE_TELEMETRY", "0")

    def _snapshot(directory: Path) -> dict[str, tuple[int, int]]:
        return {
            p.relative_to(directory).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
            for p in sorted(directory.rglob("*"))
            if p.is_file()
        }

    before_snapshot = _snapshot(REAL_LEABHARLANN_ZOTERO)

    manifest = load_zotero_manifest(REAL_LEABHARLANN_ZOTERO / "MANIFEST.tsv")
    assert len(manifest) >= 100
    assert manifest["Barry et al. - 2022 - gaBERT -- an Irish Language Model.pdf"].storage_key == "6P7X74DV"

    # Pick 3 real PDFs from leabharlann/zotero (including Mothukuri et al. 2021 which has real PDF highlights)
    preferred_names = [
        "Mothukuri et al. - 2021 - A survey on security and privacy of federated lear.pdf",
        "Barry et al. - 2022 - gaBERT -- an Irish Language Model.pdf",
        "2504.02890v2.pdf",
    ]
    selected_pdfs = [
        REAL_LEABHARLANN_ZOTERO / name
        for name in preferred_names
        if (REAL_LEABHARLANN_ZOTERO / name).is_file()
    ]
    if len(selected_pdfs) < 3:
        fallback = [
            p
            for p in sorted(REAL_LEABHARLANN_ZOTERO.glob("*.pdf"))
            if p.name != "_.pdf" and p.stat().st_size > 0 and p not in selected_pdfs
        ]
        selected_pdfs.extend(fallback[: 3 - len(selected_pdfs)])

    assert len(selected_pdfs) == 3

    total_real_annots = 0
    for pdf_file in selected_pdfs:
        entry = manifest.get(pdf_file.name)
        annots = extract_pdf_annotations(
            pdf_file,
            storage_key=entry.storage_key if entry else "",
        )
        total_real_annots += len(annots)
        for ann in annots:
            assert ann.page_number >= 1
            assert len(ann.annotation_id) == 64
            assert all(0.0 <= coord <= 1.0 for coord in ann.bbox)

    assert total_real_annots >= 3

    # Also smoke-test `_iter_zotero_documents` on 3 real files
    sample_docs = list(zotero_dlt._iter_zotero_documents(REAL_LEABHARLANN_ZOTERO, max_files=3))
    assert len(sample_docs) == 3
    assert all(d["file_name"] != "_.pdf" and d["file_size"] > 0 for d in sample_docs)

    after_snapshot = _snapshot(REAL_LEABHARLANN_ZOTERO)
    assert before_snapshot == after_snapshot, "HARD RULE VIOLATION: leabharlann/zotero must have zero mutations!"
