"""Tests for read-only leabharlann privacy policy & CocoIndex 1.4 flow."""

from __future__ import annotations

from pathlib import Path

import pytest

from cianfhoghlaim.dlt_common.leabharlann_policy import (
    assert_outside_leabharlann,
    classify_leabharlann_path,
    resolve_leabharlann_root,
)


def test_airgapped_vault_classification() -> None:
    root = Path("/tmp/fake_leabharlann")
    law = classify_leabharlann_path(root / "gemini_deep_research/law/case.pdf", root)
    med = classify_leabharlann_path(root / "gemini_deep_research/medical/notes.pdf", root)
    neuro = classify_leabharlann_path(root / "aigne/neurogenesis/bpc157.pdf", root)
    for c in (law, med, neuro):
        assert c.tier == "airgapped_vault"
        assert c.private is True
        assert c.allow_cloud_llm is False
        assert c.allow_public_brief is False

    tech = classify_leabharlann_path(root / "gemini_deep_research/technology/ai_exam.pdf", root)
    assert tech.tier == "public_context"
    assert tech.allow_public_brief is True

    zot = classify_leabharlann_path(root / "zotero/Tran et al.pdf", root)
    assert zot.tier == "local_reference"
    assert zot.allow_public_brief is True
    assert zot.allow_cloud_llm is False


def test_write_guard_blocks_leabharlann() -> None:
    root = resolve_leabharlann_root()
    with pytest.raises(PermissionError):
        assert_outside_leabharlann(root / "mata" / "should_never_write.txt")
    assert assert_outside_leabharlann(Path("/tmp/safe_out.duckdb")) == Path("/tmp/safe_out.duckdb").resolve()
