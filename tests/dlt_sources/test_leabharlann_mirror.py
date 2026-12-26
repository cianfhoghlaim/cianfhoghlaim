"""Offline unit tests for dlt_sources.local.leabharlann_mirror."""

from __future__ import annotations

from pathlib import Path

from dlt_sources.local.leabharlann_mirror import (
    LEABHARLANN_DEFAULT_BRANCH,
    LEABHARLANN_GITHUB_BASE,
    scan_leabharlann_collection,
    to_leabharlann_mirror_url,
    write_mirror_docs,
)


def test_default_branch_and_url_encoding() -> None:
    assert LEABHARLANN_DEFAULT_BRANCH == "leabharlann-main"
    assert LEABHARLANN_GITHUB_BASE == "https://github.com/cianfhoghlaim/leabharlann"

    url = to_leabharlann_mirror_url("mata/Linear Algebra & Proofs (Gaeilge).pdf")
    assert url == (
        "https://github.com/cianfhoghlaim/leabharlann/blob/leabharlann-main/"
        "mata/Linear%20Algebra%20%26%20Proofs%20%28Gaeilge%29.pdf"
    )

    dir_url = to_leabharlann_mirror_url("ollscoil_na_gaillimhe/mata", is_dir=True)
    assert dir_url == (
        "https://github.com/cianfhoghlaim/leabharlann/tree/leabharlann-main/"
        "ollscoil_na_gaillimhe/mata"
    )


def test_strips_absolute_local_leabharlann_prefix() -> None:
    url = to_leabharlann_mirror_url("/Users/someone/dev/leabharlann/zotero/ABC123/paper.pdf")
    assert "/Users/" not in url
    assert url.endswith("/blob/leabharlann-main/zotero/ABC123/paper.pdf")

    rel_url = to_leabharlann_mirror_url("leabharlann/zotero/paper.pdf")
    assert rel_url.endswith("/blob/leabharlann-main/zotero/paper.pdf")


def test_scan_collection_ignores_ds_store_and_writes_clean_docs(tmp_path: Path) -> None:
    root = tmp_path / "leabharlann"
    (root / "zotero" / "KEY1").mkdir(parents=True)
    (root / "zotero" / "KEY1" / "study notes.pdf").write_bytes(b"pdf-bytes")
    (root / "zotero" / ".DS_Store").write_bytes(b"junk")

    (root / "ollscoil_na_gaillimhe" / "mata" / "cs402").mkdir(parents=True)
    (root / "ollscoil_na_gaillimhe" / "mata" / "cs402" / "lab1.pdf").write_bytes(b"lab")

    (root / "mata").mkdir(parents=True)
    (root / "mata" / "Textbook.pdf").write_bytes(b"book")

    zotero_files = scan_leabharlann_collection(root, "zotero")
    assert len(zotero_files) == 1
    assert zotero_files[0].rel_path == "zotero/KEY1/study notes.pdf"
    assert "study%20notes.pdf" in zotero_files[0].mirror_url

    out_dir = tmp_path / "docs_research"
    counts = write_mirror_docs(leabharlann_root=root, out_dir=out_dir)
    assert counts == {"zotero": 1, "uog_mata": 1, "top_level_mata": 1}

    for doc_name in (
        "LEABHARLANN-ZOTERO-MIRROR.md",
        "LEABHARLANN-UOG-MATA-MIRROR.md",
        "LEABHARLANN-LAKEHOUSE-AND-AGENTIC-WIRING.md",
    ):
        text = (out_dir / doc_name).read_text(encoding="utf-8")
        assert "/Users/" not in text
        assert "leabharlann-main" in text
