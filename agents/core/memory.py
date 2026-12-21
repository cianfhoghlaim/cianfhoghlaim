"""Memory layer protocol + 5 concrete backends (`agents.core.memory`).

Backends in canonical cascade order:
  1. **Cognee** — structured knowledge graph (entities + relationships)
  2. **Graphiti** — bi-temporal episodic knowledge graph (`graphiti_core`)
  3. **LanceDB** — local/REST hybrid vector + BM25 FTS (`open_lance_store()` + 768-d `EmbeddingGemma2Embedder`)
  4. **FalkorDB** — Redis-compatible property graph + vector hybrid
  5. **Memgraph** — Bolt-protocol Cypher graph (`:7687`)

When no network daemon is reachable (or `AGENT_FLEET_DISABLE_MEMORY=1`),
checks local embedded LanceDB (`data/lancedb`) if populated or falls back
cleanly to `InMemoryMemoryLayer`.
"""
from __future__ import annotations

import hashlib
import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class MemoryLayer(Protocol):
    """Canonical memory layer protocol across all 5 backends."""

    @property
    def kind(self) -> str:
        """One of {cognee, graphiti, lancedb, falkordb, memgraph, in_memory_fallback}."""
        ...

    async def is_available(self) -> bool:
        """Probe whether the backend is reachable."""
        ...

    async def add(self, data: str, *, dataset_name: str | None = None) -> bool:
        """Persist `data` to the named dataset."""
        ...

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        dataset_name: str | None = None,
    ) -> list[str]:
        """Return top-k matching items for `query`."""
        ...


def _parse_host_port(url: str, default_host: str, default_port: int) -> tuple[str, int]:
    parsed = urlparse(url)
    return (parsed.hostname or default_host, parsed.port or default_port)


def _build_memory_layers() -> dict[str, dict[str, Any]]:
    try:
        from cianfhoghlaim.observability.env_config import (
            COGNEE_URL,
            FALKORDB_HOST_RESOLVED,
            FALKORDB_PORT_CANONICAL,
            GRAPHITI_URL,
            LANCEDB_HOST_URL,
            MEMGRAPH_HOST,
            MEMGRAPH_PORT,
        )

        cognee_host, cognee_port = _parse_host_port(COGNEE_URL, "localhost", 8100)
        graphiti_host, graphiti_port = _parse_host_port(GRAPHITI_URL, "localhost", 8101)
        lancedb_host, lancedb_port = _parse_host_port(LANCEDB_HOST_URL, "localhost", 8182)
        falkor_host, falkor_port = FALKORDB_HOST_RESOLVED, int(FALKORDB_PORT_CANONICAL)
        memgraph_host, memgraph_port = MEMGRAPH_HOST, int(MEMGRAPH_PORT)
    except Exception:
        cognee_host, cognee_port = "localhost", 8100
        graphiti_host, graphiti_port = "localhost", 8101
        lancedb_host, lancedb_port = "localhost", 8182
        falkor_host, falkor_port = "localhost", 6379
        memgraph_host, memgraph_port = "localhost", 7687

    return {
        "cognee": {
            "port": cognee_port,
            "host": cognee_host,
            "kind": "cognee",
            "description": "Structured knowledge graph (entities + relationships)",
        },
        "graphiti": {
            "port": graphiti_port,
            "host": graphiti_host,
            "kind": "graphiti",
            "description": "Temporal knowledge graph (bi-temporal)",
        },
        "lancedb": {
            "port": lancedb_port,
            "host": lancedb_host,
            "kind": "lancedb",
            "description": "Vector RAG + BM25 FTS (local data/lancedb + REST :8182)",
        },
        "falkordb": {
            "port": falkor_port,
            "host": falkor_host,
            "kind": "falkordb",
            "description": "Vector + graph hybrid (Redis-compatible)",
        },
        "memgraph": {
            "port": memgraph_port,
            "host": memgraph_host,
            "kind": "memgraph",
            "description": "Production graph (Cypher + MAGE)",
        },
    }


MEMORY_LAYERS: dict[str, dict[str, Any]] = _build_memory_layers()

_MEMORY_LAYER_CASCADE: tuple[str, ...] = (
    "cognee",
    "graphiti",
    "lancedb",
    "falkordb",
    "memgraph",
)


class InMemoryMemoryLayer:
    """Hermetic in-memory fallback layer when all 5 network backends are offline."""

    def __init__(self) -> None:
        self._store: dict[str, list[str]] = {}
        self._kind = "in_memory_fallback"

    @property
    def kind(self) -> str:
        return self._kind

    async def is_available(self) -> bool:
        return True

    async def add(self, data: str, *, dataset_name: str | None = None) -> bool:
        ds = dataset_name or "default"
        self._store.setdefault(ds, []).append(data)
        return True

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        dataset_name: str | None = None,
    ) -> list[str]:
        ds = dataset_name or "default"
        items = self._store.get(ds, [])
        qwords = {w.lower() for w in query.split() if w}
        if not qwords:
            return items[:top_k]
        hits = [item for item in items if any(w in item.lower() for w in qwords)]
        return hits[:top_k]


class _CogneeAdapter:
    """Cognee structured knowledge-graph adapter."""

    def __init__(self) -> None:
        self._kind = "cognee"

    @property
    def kind(self) -> str:
        return self._kind

    async def is_available(self) -> bool:
        try:
            import cognee  # type: ignore[import-not-found]  # noqa: F401

            return True
        except ImportError:
            return False

    async def add(self, data: str, *, dataset_name: str | None = None) -> bool:
        try:
            import cognee  # type: ignore[import-not-found]

            ds = dataset_name or "cianfhoghlaim_agent_memory"
            await cognee.add(data=data, dataset_name=ds)
            return True
        except Exception as exc:
            logger.warning("_CogneeAdapter.add() failed: %s", exc)
            return False

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        dataset_name: str | None = None,
    ) -> list[str]:
        try:
            import cognee  # type: ignore[import-not-found]

            hits = await cognee.search(query_text=query, top_k=top_k)
            return [str(getattr(hit, "text", None) or hit) for hit in (hits or [])][:top_k]
        except Exception as exc:
            logger.warning("_CogneeAdapter.search() failed: %s", exc)
            return []


class _GraphitiAdapter:
    """Graphiti bi-temporal knowledge-graph adapter."""

    def __init__(self, uri: str | None = None) -> None:
        self._kind = "graphiti"
        info = MEMORY_LAYERS["falkordb"]
        self._uri = uri or os.getenv("FALKORDB_URI", f"falkor://{info['host']}:{info['port']}")

    @property
    def kind(self) -> str:
        return self._kind

    def _client(self, group_id: str) -> Any:
        from graphiti_core import Graphiti  # type: ignore[import-not-found]

        return Graphiti(uri=self._uri, group_id=group_id)

    async def is_available(self) -> bool:
        try:
            from graphiti_core import Graphiti  # type: ignore[import-not-found]  # noqa: F401

            return True
        except ImportError:
            return False

    async def add(self, data: str, *, dataset_name: str | None = None) -> bool:
        try:
            from graphiti_core.nodes import EpisodeType  # type: ignore[import-not-found]

            group_id = dataset_name or "cianfhoghlaim_agent_memory"
            client = self._client(group_id)
            ep_name = f"ep-{hashlib.sha256(data.encode('utf-8')).hexdigest()[:12]}"
            await client.add_episode(
                name=ep_name,
                episode_body=data,
                source=EpisodeType.text,
                source_description=group_id,
                reference_time=datetime.now(UTC),
            )
            return True
        except Exception as exc:
            logger.warning("_GraphitiAdapter.add() failed: %s", exc)
            return False

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        dataset_name: str | None = None,
    ) -> list[str]:
        try:
            group_id = dataset_name or "cianfhoghlaim_agent_memory"
            client = self._client(group_id)
            results = await client.search(query, num_results=top_k)
            return [
                str(getattr(r, "fact", None) or getattr(r, "summary", None) or r)
                for r in (results or [])
            ][:top_k]
        except Exception as exc:
            logger.warning("_GraphitiAdapter.search() failed: %s", exc)
            return []


class _LanceDBAdapter:
    """LanceDB vector + BM25 hybrid memory adapter (`open_lance_store()` + 768-d EmbeddingGemma 2)."""

    def __init__(self, uri: str | Path | None = None) -> None:
        self._kind = "lancedb"
        self._uri = uri

    @property
    def kind(self) -> str:
        return self._kind

    def _open_db(self) -> Any:
        from cianfhoghlaim.dlt_common import open_lance_store

        return open_lance_store(self._uri)

    def _embed(self, text: str, *, role: str = "query") -> list[float]:
        from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

        embedder = EmbeddingGemma2Embedder(EmbedderConfig())
        return embedder.embed(text, role="query" if role == "query" else "document")

    async def is_available(self) -> bool:
        try:
            self._open_db()
            return True
        except Exception:
            return False

    async def add(self, data: str, *, dataset_name: str | None = None) -> bool:
        try:
            db = self._open_db()
            table_name = (dataset_name or "cianfhoghlaim_agent_memory").replace(".", "_")
            vec = self._embed(data, role="document")
            rec = {
                "chunk_id": hashlib.sha256(data.encode("utf-8")).hexdigest()[:24],
                "text": data,
                "indexed_at": datetime.now(UTC).isoformat(),
                "vector": vec,
            }
            listing = db.list_tables()
            existing = set(getattr(listing, "tables", listing))
            if table_name in existing:
                tbl = db.open_table(table_name)
                tbl.add([rec])
            else:
                db.create_table(table_name, data=[rec])
            return True
        except Exception as exc:
            logger.warning("_LanceDBAdapter.add() failed: %s", exc)
            return False

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        dataset_name: str | None = None,
    ) -> list[str]:
        try:
            db = self._open_db()
            listing = db.list_tables()
            existing = set(getattr(listing, "tables", listing))

            candidate_tables: list[str] = []
            if dataset_name:
                sanitized = dataset_name.replace(".", "_")
                for cand in (dataset_name, sanitized):
                    if cand in existing and cand not in candidate_tables:
                        candidate_tables.append(cand)
            for canonical in ("cianfhoghlaim_extracted_chunks", "ni_roi_secondary_chunks"):
                if canonical in existing and canonical not in candidate_tables:
                    candidate_tables.append(canonical)

            out: list[str] = []
            q_vec: list[float] | None = None
            for tbl_name in candidate_tables:
                if len(out) >= top_k:
                    break
                tbl = db.open_table(tbl_name)
                cols = set(tbl.schema.names)
                vec_col = (
                    "vector"
                    if "vector" in cols
                    else ("embedding" if "embedding" in cols else None)
                )
                if vec_col is not None:
                    if q_vec is None:
                        q_vec = self._embed(query, role="query")
                    rows = tbl.search(q_vec, vector_column_name=vec_col).limit(top_k).to_list()
                else:
                    # Text/keyword fallback for FTS/content-only Lance tables
                    q_terms = [w.lower() for w in query.split() if len(w) > 2]
                    all_rows = tbl.to_arrow().to_pylist()
                    rows = [
                        r
                        for r in all_rows
                        if any(
                            t
                            in str(
                                r.get("text")
                                or r.get("chunk_text")
                                or r.get("embedded_text")
                                or r.get("standardized_text")
                                or r.get("content")
                                or ""
                            ).lower()
                            for t in q_terms
                        )
                    ][:top_k]
                for h in rows:
                    text = str(
                        h.get("text")
                        or h.get("chunk_text")
                        or h.get("embedded_text")
                        or h.get("standardized_text")
                        or h.get("content")
                        or ""
                    ).strip()
                    prefix = (
                        h.get("iso_slug")
                        or h.get("jurisdiction")
                        or h.get("subject")
                        or tbl_name
                    )
                    title = h.get("filename") or h.get("title") or ""
                    label = f"[{prefix}] {title}: {text}" if title else f"[{prefix}] {text}"
                    out.append(label[:500])
                    if len(out) >= top_k:
                        break
            return out[:top_k]
        except Exception as exc:
            logger.warning("_LanceDBAdapter.search() failed: %s", exc)
            return []


class _FalkorDBAdapter:
    """FalkorDB Redis-compatible graph + vector hybrid adapter."""

    def __init__(self) -> None:
        self._kind = "falkordb"
        info = MEMORY_LAYERS["falkordb"]
        self._host = info["host"]
        self._port = int(info["port"])

    @property
    def kind(self) -> str:
        return self._kind

    def _graph(self, dataset_name: str | None) -> Any:
        from falkordb import FalkorDB  # type: ignore[import-not-found]

        db = FalkorDB(host=self._host, port=self._port)
        return db.select_graph((dataset_name or "cianfhoghlaim_memory").replace(".", "_"))

    async def is_available(self) -> bool:
        try:
            from falkordb import FalkorDB  # type: ignore[import-not-found]  # noqa: F401

            return True
        except ImportError:
            return False

    async def add(self, data: str, *, dataset_name: str | None = None) -> bool:
        try:
            graph = self._graph(dataset_name)
            node_id = hashlib.sha256(data.encode("utf-8")).hexdigest()[:20]
            graph.query(
                "MERGE (m:MemoryEntry {id: $id}) SET m.text = $text, m.updated_at = $ts",
                {"id": node_id, "text": data, "ts": datetime.now(UTC).isoformat()},
            )
            return True
        except Exception as exc:
            logger.warning("_FalkorDBAdapter.add() failed: %s", exc)
            return False

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        dataset_name: str | None = None,
    ) -> list[str]:
        try:
            graph = self._graph(dataset_name)
            res = graph.query(
                "MATCH (m:MemoryEntry) WHERE toLower(m.text) CONTAINS toLower($q) "
                "RETURN m.text LIMIT $k",
                {"q": query, "k": top_k},
            )
            return [str(row[0]) for row in (getattr(res, "result_set", None) or [])][:top_k]
        except Exception as exc:
            logger.warning("_FalkorDBAdapter.search() failed: %s", exc)
            return []


class _MemgraphAdapter:
    """Memgraph Bolt-protocol Cypher production graph adapter (`:7687`)."""

    def __init__(self) -> None:
        self._kind = "memgraph"
        info = MEMORY_LAYERS["memgraph"]
        self._uri = f"bolt://{info['host']}:{info['port']}"

    @property
    def kind(self) -> str:
        return self._kind

    def _driver(self) -> Any:
        from neo4j import GraphDatabase  # type: ignore[import-not-found]

        user = os.getenv("MEMGRAPH_USER", "")
        password = os.getenv("MEMGRAPH_PASSWORD", "")
        auth = (user, password) if user else None
        return GraphDatabase.driver(self._uri, auth=auth)

    async def is_available(self) -> bool:
        try:
            from neo4j import GraphDatabase  # type: ignore[import-not-found]  # noqa: F401

            return True
        except ImportError:
            return False

    async def add(self, data: str, *, dataset_name: str | None = None) -> bool:
        try:
            ds = dataset_name or "cianfhoghlaim_memory"
            node_id = hashlib.sha256(f"{ds}:{data}".encode()).hexdigest()[:20]
            driver = self._driver()
            try:
                with driver.session() as session:
                    session.run(
                        "MERGE (m:MemoryEntry {id: $id}) "
                        "SET m.dataset = $ds, m.text = $text",
                        id=node_id,
                        ds=ds,
                        text=data,
                    )
            finally:
                driver.close()
            return True
        except Exception as exc:
            logger.warning("_MemgraphAdapter.add() failed: %s", exc)
            return False

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        dataset_name: str | None = None,
    ) -> list[str]:
        try:
            ds = dataset_name or "cianfhoghlaim_memory"
            driver = self._driver()
            try:
                with driver.session() as session:
                    records = session.run(
                        "MATCH (m:MemoryEntry {dataset: $ds}) "
                        "WHERE toLower(m.text) CONTAINS toLower($q) "
                        "RETURN m.text AS text LIMIT $k",
                        ds=ds,
                        q=query,
                        k=top_k,
                    )
                    return [str(rec["text"]) for rec in records][:top_k]
            finally:
                driver.close()
        except Exception as exc:
            logger.warning("_MemgraphAdapter.search() failed: %s", exc)
            return []


_memory_layer_cache: MemoryLayer | None = None


def _env_disable_memory() -> bool:
    return os.getenv("AGENT_FLEET_DISABLE_MEMORY", "").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _concrete_layer(kind: str, info: dict[str, Any]) -> MemoryLayer:
    if kind == "cognee":
        try:
            import cognee  # type: ignore[import-not-found]  # noqa: F401

            return _CogneeAdapter()
        except ImportError:
            return InMemoryMemoryLayer()
    if kind == "graphiti":
        try:
            from graphiti_core import Graphiti  # type: ignore[import-not-found]  # noqa: F401

            return _GraphitiAdapter()
        except ImportError:
            return InMemoryMemoryLayer()
    if kind == "lancedb":
        try:
            import lancedb  # type: ignore[import-untyped]  # noqa: F401

            return _LanceDBAdapter()
        except ImportError:
            return InMemoryMemoryLayer()
    if kind == "falkordb":
        try:
            import falkordb  # type: ignore[import-not-found]  # noqa: F401

            return _FalkorDBAdapter()
        except ImportError:
            return InMemoryMemoryLayer()
    if kind == "memgraph":
        try:
            from neo4j import GraphDatabase  # type: ignore[import-not-found]  # noqa: F401

            return _MemgraphAdapter()
        except ImportError:
            return InMemoryMemoryLayer()
    return InMemoryMemoryLayer()


def get_default_memory_layer() -> MemoryLayer:
    """Resolve the active `MemoryLayer` across the 5-backend cascade."""
    global _memory_layer_cache
    if _memory_layer_cache is not None:
        return _memory_layer_cache

    if _env_disable_memory():
        logger.warning(
            "AGENT_FLEET_DISABLE_MEMORY=1 — returning in-memory fallback without probing cascade"
        )
        _memory_layer_cache = InMemoryMemoryLayer()
        return _memory_layer_cache

    import socket

    for kind in _MEMORY_LAYER_CASCADE:
        backend_info = MEMORY_LAYERS[kind]
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.1)
            try:
                sock.connect((backend_info["host"], int(backend_info["port"])))
                sock.close()
                layer = _concrete_layer(kind, backend_info)
                if not isinstance(layer, InMemoryMemoryLayer):
                    _memory_layer_cache = layer
                    return _memory_layer_cache
            except (OSError, TimeoutError):
                sock.close()
                # Special check for embedded local LanceDB (`data/lancedb/*.lance`)
                if kind == "lancedb":
                    try:
                        from cianfhoghlaim.dlt_common import DEFAULT_LANCE_URI

                        local_lance = Path(DEFAULT_LANCE_URI)
                        if local_lance.is_dir() and any(local_lance.glob("*.lance")):
                            layer = _concrete_layer("lancedb", backend_info)
                            if not isinstance(layer, InMemoryMemoryLayer):
                                _memory_layer_cache = layer
                                return _memory_layer_cache
                    except Exception:
                        pass
                continue
        except Exception as exc:
            logger.debug("get_default_memory_layer(): %s probe failed: %s", kind, exc)
            continue

    _memory_layer_cache = InMemoryMemoryLayer()
    return _memory_layer_cache


# Alias expected by educational agents (`academic_history_agent.py`)
get_memory_layer = get_default_memory_layer


def reset_default_memory_layer() -> None:
    """Clear the cached `MemoryLayer` singleton."""
    global _memory_layer_cache
    _memory_layer_cache = None


__all__ = [
    "MEMORY_LAYERS",
    "InMemoryMemoryLayer",
    "MemoryLayer",
    "get_default_memory_layer",
    "get_memory_layer",
    "reset_default_memory_layer",
]
