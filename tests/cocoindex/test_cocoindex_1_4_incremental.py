"""Tests for CocoIndex 1.4 incremental indexing, R6 API conformance, and Códeolas mirror."""

from __future__ import annotations

import asyncio
import hashlib
import os
import pathlib
import subprocess
import sys
from datetime import UTC, datetime

import cocoindex as coco
import pytest

from cianfhoghlaim.codeolas import mirror
from cianfhoghlaim.codeolas.models import Snapshot, Source


def test_cocoindex_version_is_1_4_plus() -> None:
    parts = tuple(int(p) for p in coco.__version__.split(".")[:2])
    assert parts >= (1, 4), f"expected cocoindex >= 1.4, got {coco.__version__}"


def test_repo_wide_cocoindex_api_scan_zero_findings() -> None:
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    res = subprocess.run(
        [sys.executable, "-W", "ignore", str(repo_root / "scripts/lint/cocoindex_api_scan.py")],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"API scan findings:\n{res.stdout}\n{res.stderr}"


def test_double_import_alias_returns_same_module() -> None:
    import cianfhoghlaim.cocoindex_flows.infrastructure.codebase_indexing as a
    import cocoindex_flows.infrastructure.codebase_indexing as b

    assert a is b
    assert (a.DEFAULT_REPO_ROOT / "pyproject.toml").is_file()
    assert a.EMBED_DIM == 768


def test_mirror_writes_network_skips_private_and_prunes(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CODEOLAS_HOME", str(tmp_path / "home"))
    net = Source(
        id="wikipedia.en.deisi",
        kind="wikipedia_page",
        domain="lineage",
        title="Déisi",
        locator="en:Déisi",
        licence="CC-BY-SA-4.0",
    )
    priv = Source(
        id="media.screenshots",
        kind="media_dir",
        domain="tuatha_media",
        title="Screenshots",
        locator=str(tmp_path),
        private=True,
    )
    snap_net = Snapshot(
        source_id=net.id,
        taken_at=datetime.now(UTC),
        fingerprint="rev:1",
        url="https://en.wikipedia.org/wiki/D%C3%A9isi",
        content="The Déisi settled in Dyfed.",
    )
    snap_priv = Snapshot(
        source_id=priv.id,
        taken_at=datetime.now(UTC),
        fingerprint="manifest:abc",
        content="secret.png\tabc\t10",
    )
    rel = mirror.write_mirror(net, snap_net)
    assert rel == pathlib.Path("lineage/wikipedia.en.deisi.md")
    assert mirror.write_mirror(priv, snap_priv) is None

    # Prune with empty catalog removes the file.
    pruned = mirror.prune_mirror([])
    assert pruned == [rel]


def test_cocoindex_1_4_incremental_selector_memo_preview_and_delete(
    tmp_path: pathlib.Path,
) -> None:
    """Exercise CocoIndex 1.4 end-to-end: memo reuse, component_selector, preview=True, deletes."""
    from dataclasses import dataclass

    from cocoindex.connectors import lancedb
    from cocoindex.resources.file import FileLike, PatternFilePathMatcher
    from cocoindex.resources.id import IdGenerator

    from cocoindex_flows._shared.live import live_walk

    mirror_root = tmp_path / "mirror"
    (mirror_root / "lineage").mkdir(parents=True)
    doc_a = mirror_root / "lineage" / "a.md"
    doc_b = mirror_root / "lineage" / "b.md"
    doc_a.write_text("# Déisi\n\nEarly medieval settlement of Dyfed.\n", encoding="utf-8")
    doc_b.write_text("# Uí Liatháin\n\nPresence in south-west Wales and Cornwall.\n", encoding="utf-8")

    lance_uri = str(tmp_path / "lancedb")
    db_path = tmp_path / "coco.db"
    calls: list[str] = []

    @dataclass
    class MiniChunk:
        __coco_memo_type_id__ = "cianfhoghlaim.test.MiniChunk/v1"
        id: int
        path: str
        text: str

    TEST_DB = coco.ContextKey[lancedb.LanceAsyncConnection](f"test_codeolas_db_{id(tmp_path)}")

    @coco.fn(memo=True)
    async def process_mini(file: FileLike, table: lancedb.TableTarget[MiniChunk]) -> int:
        text = await file.read_text()
        rel = file.file_path.path.relative_to(mirror_root).as_posix()
        calls.append(rel)
        id_gen = IdGenerator()
        table.declare_row(
            row=MiniChunk(
                id=await id_gen.next_id(text),
                path=rel,
                text=text.strip(),
            )
        )
        return 1

    @coco.fn
    async def mini_main(root: pathlib.Path) -> None:
        table = await lancedb.mount_table_target(
            TEST_DB,
            table_name="mini_chunks",
            table_schema=await lancedb.TableSchema.from_class(MiniChunk, primary_key=["id"]),
        )
        table.declare_fts_index(column="text")
        files = live_walk(
            root,
            path_matcher=PatternFilePathMatcher(included_patterns=["**/*.md"]),
            live=False,
        )
        await coco.mount_each(process_mini, files.items(), table)

    async def _run() -> None:
        @coco.lifespan
        async def _ls(builder: coco.EnvironmentBuilder):
            conn = await lancedb.connect_async(lance_uri)
            builder.provide(TEST_DB, conn)
            yield

        app = coco.App(coco.AppConfig(name="TestMiniDocs"), mini_main, root=mirror_root)
        os.environ["COCOINDEX_DB"] = str(db_path)
        await coco.start()
        try:
            # 1. Full initial run processes both files.
            await app.update().result()
            assert sorted(calls) == ["lineage/a.md", "lineage/b.md"]

            # 2. Second full run with no edits -> 0 calls (memo reuse).
            calls.clear()
            await app.update().result()
            assert calls == []

            # 3. Preview on unchanged state succeeds without running processors.
            await app.update(preview=True).result()
            assert calls == []

            # 4. Edit BOTH files, but select ONLY lineage/a.md via component_selector.
            doc_a.write_text("# Déisi\n\nUpdated settlement of Dyfed.\n", encoding="utf-8")
            doc_b.write_text("# Uí Liatháin\n\nUpdated Cornwall note.\n", encoding="utf-8")
            sel = [coco.ROOT_PATH / coco.Symbol("process_mini") / "lineage/a.md"]
            await app.update(component_selector=sel).result()
            assert calls == ["lineage/a.md"]

            # 5. Delete doc_b and run covering update -> rows for doc_b are removed.
            doc_b.unlink()
            calls.clear()
            await app.update().result()
            conn = await lancedb.connect_async(lance_uri)
            tbl = await conn.open_table("mini_chunks")
            rows = await tbl.query().to_list()
            assert {r["path"] for r in rows} == {"lineage/a.md"}
        finally:
            await coco.stop()

    asyncio.run(_run())


def test_cocoindex_1_2_data_dep_invalidation(tmp_path: pathlib.Path) -> None:
    """Verify coco.DataDep + coco.use_data_dep() invalidates memo when external file changes."""
    ext = tmp_path / "external.txt"
    ext.write_text("v1", encoding="utf-8")
    runs = 0

    def _validate(key: str, prev: tuple[int, bytes]) -> coco.MemoStateOutcome:
        try:
            st = os.stat(key)
        except FileNotFoundError:
            return coco.MemoStateOutcome(state=prev)
        if st.st_mtime_ns == prev[0]:
            return coco.MemoStateOutcome(state=prev, memo_valid=True)
        digest = hashlib.sha256(pathlib.Path(key).read_bytes()).digest()
        return coco.MemoStateOutcome(state=(st.st_mtime_ns, digest), memo_valid=digest == prev[1])

    EXT_DEP = coco.DataDep(f"test_ext_file_{id(tmp_path)}", validate=_validate)

    @coco.fn(memo=True)
    def read_ext(label: str) -> str:
        nonlocal runs
        runs += 1
        st = os.stat(ext)
        raw = ext.read_bytes()
        coco.use_data_dep(EXT_DEP, key=str(ext.resolve()), state=(st.st_mtime_ns, hashlib.sha256(raw).digest()))
        return f"{label}:{raw.decode()}"

    @coco.fn
    def main_fn() -> str:
        return read_ext("doc")

    async def _run() -> None:
        app = coco.App(coco.AppConfig(name="TestDataDep"), main_fn)
        os.environ["COCOINDEX_DB"] = str(tmp_path / "dd.db")
        await coco.start()
        try:
            assert await app.update().result() == "doc:v1"
            assert runs == 1
            # Unchanged -> memo reused
            assert await app.update().result() == "doc:v1"
            assert runs == 1
            # Modify external file -> DataDep invalidates memo!
            ext.write_text("v2", encoding="utf-8")
            assert await app.update().result() == "doc:v2"
            assert runs == 2
        finally:
            await coco.stop()

    asyncio.run(_run())
