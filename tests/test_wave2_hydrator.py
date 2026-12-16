"""Unit tests for Wave 2 British Isles polite PDF hydrator."""

from __future__ import annotations

from pathlib import Path

import httpx

from scripts.hydrate_wave2_british_isles_pdfs import _extract_pdf_links, hydrate_wave2


def test_wave2_dry_run_covers_all_five_wave2_subnations() -> None:
    plan = hydrate_wave2(subnation="all", dry_run=True)
    assert plan["dry_run"] is True
    subs = {t["subnation"] for t in plan["planned_targets"]}
    assert subs == {"en", "ni", "sc", "wl", "im"}


def test_extract_pdf_links_enforces_domain_allowlist() -> None:
    html = (
        '<a href="/files/spec.pdf">Spec</a>'
        '<a href="https://evil.example.com/bad.pdf">Bad</a>'
        '<a href="https://www.sqa.org.uk/files_ccc/HigherCourseSpecChemistry.pdf">Chem</a>'
    )
    links = _extract_pdf_links(html, "https://www.sqa.org.uk/sqa/47913.html", ("sqa.org.uk",))
    assert len(links) == 2
    assert all("sqa.org.uk" in u for u in links)


def test_wave2_hydrator_validates_pdf_magic_bytes(tmp_path: Path) -> None:
    def _handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(".pdf"):
            return httpx.Response(200, content=b"%PDF-1.4\n" + b"0" * 1200)
        return httpx.Response(200, text='<a href="https://www.sqa.org.uk/chem_spec.pdf">Chem</a>')

    transport = httpx.MockTransport(_handler)
    with httpx.Client(transport=transport) as client:
        res = hydrate_wave2(subnation="sc", limit_per_subnation=1, dry_run=False, root=tmp_path, client=client)

    assert res["downloaded_or_present"] == 1
    pdfs = list((tmp_path / "scotland").rglob("*.pdf"))
    assert len(pdfs) == 1
    assert pdfs[0].read_bytes().startswith(b"%PDF-")
