"""
Agent Registry CocoIndex v1 App — the canonical Antigravity customization & MCP discovery surface.

Indexes workspace `.agents/skills/*/SKILL.md` playbooks, hierarchical `GEMINI.md` rules,
and `.gemini/mcp_config.template.json` `mcpServers` blocks into the `agent_registry`
LanceDB table, embedded with `EMBED_MODEL` (`BAAI/bge-m3` 1024-dim).

Query helper: `await search_agents(query, kind="skill", mode=None, limit=10)`.
"""
from __future__ import annotations

import datetime
import json
import os
import pathlib
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated, Any

import structlog

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    LANCEDB_URI,
    shared_lifespan,
)

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb, localfs  # type: ignore[import-not-found]
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]

    if COCOINDEX_AVAILABLE:
        from .._shared._lifespan import LANCE_DB  # type: ignore[assignment]
    else:
        LANCE_DB = None  # type: ignore[assignment]
except ImportError as e:
    logger.warning("agent_registry_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    localfs = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]
    LANCE_DB = None  # type: ignore[assignment]


LANCEDB_TABLE = "agent_registry"
REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_MCP_CONFIG_JSON = pathlib.Path(
    os.getenv(
        "AGENT_REGISTRY_MCP_CONFIG_JSON",
        str(REPO_ROOT / ".gemini" / "mcp_config.template.json"),
    )
)


@dataclass
class AgentRecord:
    """One row per Antigravity skill/rule OR MCP server in the agent_registry table."""

    id: str
    kind: str  # "skill" | "rule" | "mcp"
    name: str
    description: str
    model: str
    mode: str
    prompt: str
    command: str
    tags: str
    embedding: Annotated[list[float], EMBED_MODEL]


def _extract_frontmatter_description(text: str) -> str:
    if not text.startswith("---"):
        return text.splitlines()[0].lstrip("# ").strip() if text.strip() else ""
    parts = text.split("---", 2)
    if len(parts) < 3:
        return ""
    for line in parts[1].splitlines():
        if line.strip().startswith("description:"):
            return line.split(":", 1)[1].strip().strip(">-").strip()
    return ""


if COCOINDEX_AVAILABLE:

    def _main_fn(builder: coco.AppBuilder):  # type: ignore[valid-type]
        """Index Antigravity skills, GEMINI.md rules, and MCP servers into agent_registry."""
        builder.set_dynamic_input_source(  # type: ignore[attr-defined]
            "antigravity_mcp", localfs.read_file(path=DEFAULT_MCP_CONFIG_JSON)  # type: ignore[union-attr]
        )
        id_gen = IdGenerator()  # type: ignore[call-arg]
        builder.add_flow("customizations", _customizations_flow(id_gen))  # type: ignore[attr-defined]
        builder.add_flow("mcps", _mcps_flow(id_gen))  # type: ignore[attr-defined]

    def _customizations_flow(id_gen: Any) -> Any:  # type: ignore[no-untyped-def]
        @coco.fn(  # type: ignore[misc]
            executor=coco.FunctionExecutor(parallelism=4),  # type: ignore[attr-defined]
        )
        async def parse_customizations(_mcp_path: str) -> AsyncIterator[AgentRecord]:  # type: ignore[no-untyped-def,unused-ignore]
            """Parse .agents/skills/*/SKILL.md and GEMINI.md rule files."""
            for skill_md in sorted((REPO_ROOT / ".agents" / "skills").glob("*/SKILL.md")):
                content = skill_md.read_text(encoding="utf-8", errors="ignore")
                name = skill_md.parent.name
                yield AgentRecord(
                    id=await id_gen.next_id(f"skill::{name}"),  # type: ignore[union-attr]
                    kind="skill",
                    name=name,
                    description=_extract_frontmatter_description(content),
                    model=os.environ.get("CIANFHOGHLAIM_DEFAULT_MODEL", "gemini-4-neon-aistudio"),
                    mode="progressive",
                    prompt=content[:4000],
                    command="",
                    tags="antigravity,skill",
                    embedding=[],
                )
            for gemini_md in [REPO_ROOT / "GEMINI.md", *sorted((REPO_ROOT / "sruth").glob("*/GEMINI.md"))]:
                if gemini_md.is_file():
                    content = gemini_md.read_text(encoding="utf-8", errors="ignore")
                    rel_name = str(gemini_md.relative_to(REPO_ROOT))
                    yield AgentRecord(
                        id=await id_gen.next_id(f"rule::{rel_name}"),  # type: ignore[union-attr]
                        kind="rule",
                        name=rel_name,
                        description=content.splitlines()[0].lstrip("# ").strip() if content else rel_name,
                        model=os.environ.get("CIANFHOGHLAIM_DEFAULT_MODEL", "gemini-4-neon-aistudio"),
                        mode="always_on",
                        prompt=content[:4000],
                        command="",
                        tags="antigravity,rule,gemini-md",
                        embedding=[],
                    )

        _target = lancedb.mount_table_target(  # type: ignore[union-attr]
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=AgentRecord,
            primary_key="id",
        )
        _target.declare_vector_index(column="embedding")

        @coco.index(  # type: ignore[misc]
            target=_target,
            refresh_interval=datetime.timedelta(seconds=300),
        )
        async def index_customizations(  # type: ignore[no-untyped-def,unused-ignore]
            records: AsyncIterator[AgentRecord],
        ) -> AsyncIterator[AgentRecord]:
            async for record in records:
                record.embedding = await _embed(f"{record.name}\n{record.description}\n{record.prompt[:1000]}")
                yield record

    def _mcps_flow(id_gen: Any) -> Any:  # type: ignore[no-untyped-def]
        @coco.fn(  # type: ignore[misc]
            executor=coco.FunctionExecutor(parallelism=4),  # type: ignore[attr-defined]
        )
        async def parse_mcps(mcp_path: str) -> AsyncIterator[AgentRecord]:  # type: ignore[no-untyped-def,unused-ignore]
            """Parse mcpServers blocks out of .gemini/mcp_config.template.json."""
            content = pathlib.Path(mcp_path).read_text(encoding="utf-8")
            config = json.loads(content)
            mcps = config.get("mcpServers", {})
            for name, block in mcps.items():
                cmd = block.get("command", "")
                args = " ".join(block.get("args", []) or [])
                command_str = f"{cmd} {args}".strip() or str(block.get("url", ""))
                transport = "http" if block.get("url") else "stdio"
                yield AgentRecord(
                    id=await id_gen.next_id(f"mcp::{name}"),  # type: ignore[union-attr]
                    kind="mcp",
                    name=name,
                    description=f"Antigravity {transport} MCP server: {name}",
                    model="",
                    mode=transport,
                    prompt="",
                    command=command_str,
                    tags=f"antigravity,mcp,{transport}",
                    embedding=[],
                )

        _mcps_target = lancedb.mount_table_target(  # type: ignore[union-attr]
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=AgentRecord,
            primary_key="id",
        )
        _mcps_target.declare_vector_index(column="embedding")

        @coco.index(  # type: ignore[misc]
            target=_mcps_target,
            refresh_interval=datetime.timedelta(seconds=300),
        )
        async def index_mcps(  # type: ignore[no-untyped-def,unused-ignore]
            records: AsyncIterator[AgentRecord],
        ) -> AsyncIterator[AgentRecord]:
            async for record in records:
                record.embedding = await _embed(f"{record.name} {record.command}")
                yield record

    async def _embed(text: str) -> list[float]:  # type: ignore[no-untyped-def]
        from .._shared._lifespan import EMBEDDER  # type: ignore[assignment]

        return await EMBEDDER.embed(text)  # type: ignore[union-attr]

    agent_registry_app = coco.App(
        "agent_registry",
        _main_fn,
        lifespan=shared_lifespan,
    )
else:
    agent_registry_app = None


async def search_agents(
    query: str,
    kind: str = "skill",
    mode: str | None = None,
    limit: int = 10,
) -> list[AgentRecord]:
    """Search the agent_registry LanceDB table for the top-N matches."""
    if not COCOINDEX_AVAILABLE:
        logger.warning("search_agents: CocoIndex not available; returning empty list")
        return []

    from .._shared._lifespan import EMBEDDER  # type: ignore[assignment]
    from .._shared._lifespan import LANCE_DB as _LANCE_DB  # type: ignore[assignment]

    query_embedding = await EMBEDDER.embed(query)  # type: ignore[union-attr]
    where_clauses = [f"kind = '{kind}'"]
    if mode is not None:
        where_clauses.append(f"mode = '{mode}'")
    where = " AND ".join(where_clauses)

    results: list[AgentRecord] = []
    async for record in _LANCE_DB.search(  # type: ignore[attr-defined]
        LANCEDB_TABLE,
        query_embedding=query_embedding,
        limit=limit,
        where=where,
    ):
        results.append(record)
    return results
