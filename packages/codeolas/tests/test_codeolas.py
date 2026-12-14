"""Offline tests for Códeolas: catalog, fetchers (mocked HTTP), diff, store round-trip."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from cianfhoghlaim.codeolas import catalog as cat
from cianfhoghlaim.codeolas.diff import compare
from cianfhoghlaim.codeolas.fetchers import docs, local, media, wikipedia
from cianfhoghlaim.codeolas.models import ChangeKind, Snapshot, Source


# --------------------------------------------------------------------------- catalog
def test_real_catalog_is_valid() -> None:
    sources = cat.load_catalog()
    assert len(sources) >= 50
    assert cat.validate_paths(sources) == []
    domains = {s.domain for s in sources}
    assert {"software_stack", "tuatha_history", "tuatha_media", "lineage"} <= domains


def test_celtic_stub_refs_resolve() -> None:
    ids = {s.id for s in cat.load_catalog()}
    root = Path(__file__).resolve().parents[3]
    stubs = sorted((root / "dlt_sources/media_text/celtic_history_research").glob("*/source.yaml"))
    assert stubs
    import yaml

    for stub in stubs:
        ref = yaml.safe_load(stub.read_text())["source"]["codeolas_ref"]
        assert ref in ids, f"{stub.parent.name}: {ref} not in catalog"


def test_private_network_source_rejected() -> None:
    with pytest.raises(ValidationError):
        Source(
            id="x", kind="wikipedia_page", domain="lineage", title="x", locator="en:X", private=True
        )


def test_duplicate_ids_rejected(tmp_path: Path) -> None:
    entry = "- {id: a, kind: github_repo, domain: software_stack, title: A, locator: o/r}\n"
    (tmp_path / "one.yaml").write_text(entry)
    (tmp_path / "two.yaml").write_text(entry)
    with pytest.raises(cat.CatalogError, match="duplicate"):
        cat.load_catalog(tmp_path)


# --------------------------------------------------------------------------- fetchers
def _client(handler) -> httpx.Client:  # type: ignore[no-untyped-def]
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_wikipedia_fetch_flags_edits_since_clipping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CODEOLAS_REPO_ROOT", str(tmp_path))
    clip = tmp_path / "clip.md"
    clip.write_text("---\ntitle: X\ncreated: 2026-06-25\n---\nbody\n")

    def handler(req: httpx.Request) -> httpx.Response:
        q = dict(req.url.params)
        if "rvend" in q:
            return httpx.Response(
                200,
                json={
                    "query": {
                        "pages": [
                            {
                                "revisions": [
                                    {
                                        "revid": 2,
                                        "timestamp": "2026-11-01T00:00:00Z",
                                        "user": "Ed",
                                        "comment": "fix",
                                    }
                                ]
                            }
                        ]
                    }
                },
            )
        return httpx.Response(
            200,
            json={
                "query": {
                    "pages": [
                        {
                            "title": "Déisi",
                            "fullurl": "https://en.wikipedia.org/wiki/D%C3%A9isi",
                            "extract": "The Déisi…",
                            "revisions": [
                                {
                                    "revid": 2,
                                    "timestamp": "2026-11-01T00:00:00Z",
                                    "user": "Ed",
                                    "comment": "fix",
                                    "size": 9,
                                }
                            ],
                        }
                    ]
                }
            },
        )

    src = Source(
        id="w",
        kind="wikipedia_page",
        domain="lineage",
        title="Déisi",
        locator="en:Déisi",
        clipping=Path("clip.md"),
    )
    snap = wikipedia.fetch(src, _client(handler))
    assert snap.fingerprint == "rev:2"
    assert snap.summary["edited_since_clipped"] is True
    assert len(snap.summary["edits_since_clipped"]) == 1
    assert snap.content == "The Déisi…"


def test_wikipedia_missing_page() -> None:
    handler = lambda req: httpx.Response(200, json={"query": {"pages": [{"missing": True}]}})  # noqa: E731
    src = Source(id="w", kind="wikipedia_page", domain="lineage", title="X", locator="en:Nope")
    with pytest.raises(Exception, match="not found"):
        wikipedia.fetch(src, _client(handler))


def test_docs_fetch_html_normalised() -> None:
    body = "<html><script>x()</script><body><h1>Changelog</h1><p>v1.2 &amp; more</p></body></html>"
    handler = lambda req: httpx.Response(200, text=body, headers={"content-type": "text/html"})  # noqa: E731
    src = Source(
        id="d", kind="docs_site", domain="software_stack", title="D", locator="https://e.x/c"
    )
    snap = docs.fetch(src, _client(handler))
    assert "x()" not in (snap.content or "")
    assert "v1.2 & more" in (snap.content or "")
    assert snap.fingerprint.startswith("sha256:")


def test_local_and_media_manifest(tmp_path: Path) -> None:
    from PIL import Image

    (tmp_path / "a.txt").write_text("hello")
    Image.new("RGB", (4, 3)).save(tmp_path / "pic.png")
    (tmp_path / ".DS_Store").write_text("junk")
    s_local = Source(id="l", kind="local_path", domain="lineage", title="L", locator=str(tmp_path))
    s_media = Source(
        id="m",
        kind="media_dir",
        domain="tuatha_media",
        title="M",
        locator=str(tmp_path),
        private=True,
    )
    snap_l = local.fetch(s_local, None)  # type: ignore[arg-type]
    snap_m = media.fetch(s_media, None)  # type: ignore[arg-type]
    assert snap_l.summary["files"] == 2
    assert snap_m.summary["files"] == 1 and snap_m.summary["images"] == 1
    assert "4x3" in (snap_m.content or "")


# --------------------------------------------------------------------------- diff
def _snap(fp: str, content: str, **summary: object) -> Snapshot:
    return Snapshot(
        source_id="s", taken_at=datetime.now(UTC), fingerprint=fp, content=content, summary=summary
    )


def test_compare_new_unchanged_updated() -> None:
    src = Source(id="s", kind="local_path", domain="lineage", title="S", locator="x")
    first = _snap("f1", "a\t1\t1\nb\t2\t1")
    assert compare(src, None, first).kind == ChangeKind.NEW  # type: ignore[union-attr]
    prev = first.model_dump()
    assert compare(src, prev, _snap("f1", "a\t1\t1\nb\t2\t1")) is None
    ch = compare(src, prev, _snap("f2", "a\t9\t1\nc\t3\t1"))
    assert ch is not None and ch.kind == ChangeKind.UPDATED
    assert ch.headline == "+1 / -1 / ~1 files"


def test_compare_github_release_headline() -> None:
    src = Source(id="s", kind="github_repo", domain="software_stack", title="S", locator="o/r")
    prev = _snap(
        "rel=v1|head=aaa",
        "",
        latest_release={"tag": "v1"},
        recent_commits=[{"sha": "aaa", "date": "d", "message": "old"}],
    ).model_dump()
    new = _snap(
        "rel=v2|head=bbb",
        "",
        latest_release={"tag": "v2"},
        recent_commits=[
            {"sha": "bbb", "date": "d", "message": "feat: x"},
            {"sha": "aaa", "date": "d", "message": "old"},
        ],
    )
    ch = compare(src, prev, new)
    assert ch is not None
    assert "release v1 → v2" in ch.headline and "1 new commit" in ch.headline


def test_private_sources_get_no_diff() -> None:
    src = Source(
        id="s", kind="media_dir", domain="tuatha_media", title="S", locator="x", private=True
    )
    ch = compare(src, _snap("f1", "a\t1\t1").model_dump(), _snap("f2", "b\t1\t1"))
    assert ch is not None and ch.diff is None


# --------------------------------------------------------------------------- store round-trip
def test_sync_store_report_roundtrip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CODEOLAS_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("CODEOLAS_DESTINATION", "duckdb")
    data = tmp_path / "data"
    data.mkdir()
    (data / "one.txt").write_text("1")
    from cianfhoghlaim.codeolas import store
    from cianfhoghlaim.codeolas.report import build_report
    from cianfhoghlaim.codeolas.sync import run_sync

    src = Source(id="local.t", kind="local_path", domain="lineage", title="T", locator=str(data))
    r1 = run_sync([src])
    assert [c.kind for c in r1.changes] == [ChangeKind.NEW]
    r2 = run_sync([src])
    assert r2.changes == []
    (data / "two.txt").write_text("2")
    r3 = run_sync([src])
    assert r3.changes[0].kind == ChangeKind.UPDATED and r3.changes[0].headline.startswith("+1")

    latest = store.latest_snapshots()
    assert latest["local.t"]["summary"]["files"] == 2
    status = {r["id"]: r for r in store.source_status()}
    assert status["local.t"]["last_status"] == "changed"
    assert len(store.changes_since(datetime(2000, 1, 1, tzinfo=UTC))) == 2
    assert "Códeolas report" in build_report(datetime(2000, 1, 1, tzinfo=UTC))
    json.dumps(latest["local.t"]["summary"])  # summary round-trips as JSON
