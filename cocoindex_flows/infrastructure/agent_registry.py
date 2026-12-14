"""
Agent Registry CocoIndex v1 App — the canonical Antigravity customization & MCP discovery surface.

Indexes workspace `.agents/skills/*/SKILL.md` playbooks, hierarchical `GEMINI.md` rules,
and `.gemini/mcp_config.template.json` `mcpServers` blocks into the `agent_registry`
LanceDB table, embedded with `EMBEDDER` (from `_shared/_lifespan.py`).

Query helper: `await search_agents(query, kind="skill", mode=None, limit=10)`.
"""
from __future__ import annotations

import asyncio
import json
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    EMBED_DIM,
    EMBED_MODEL,
    LANCE_DB,
    LANCEDB_URI,
    shared_lifespan,  # noqa: F401
)
from .._shared.live import COMMON_EXCLUDES, live_walk

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
except ImportError as e:
    logger.warning("agent_registry_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    FileLike = Any  # type: ignore[assignment,misc]
    PatternFilePathMatcher = None  # type: ignore[assignment]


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

    __coco_memo_type_id__ = "cianfhoghlaim.infrastructure.AgentRecord/v1"

    id: str
    kind: str  # "skill" | "rule" | "mcp"
    name: str
    description: str
    model: str
    mode: str
    prompt: str
    command: str
    tags: str
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE else list[float]  # type: ignore[misc]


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

    @coco.fn(memo=True)
    async def _process_skill_file(
        file: FileLike,  # type: ignore[valid-type]
        table: lancedb.TableTarget[AgentRecord],
    ) -> None:
        """Index one `.agents/skills/<name>/SKILL.md` file."""
        content = await file.read_text()
        file_path = pathlib.Path(str(file.file_path))
        name = file_path.parent.name
        description = _extract_frontmatter_description(content)
        embedder = coco.use_context(EMBEDDER)
        vec = await embedder.embed(f"{name}\n{description}\n{content[:1000]}")
        table.declare_row(
            row=AgentRecord(
                id=f"skill::{name}",
                kind="skill",
                name=name,
                description=description,
                model=os.environ.get("CIANFHOGHLAIM_DEFAULT_MODEL", "gemini-4-neon-aistudio"),
                mode="progressive",
                prompt=content[:4000],
                command="",
                tags="antigravity,skill",
                embedding=vec,
            )
        )

    @coco.fn(memo=True)
    async def _process_rule_file(
        file: FileLike,  # type: ignore[valid-type]
        table: lancedb.TableTarget[AgentRecord],
    ) -> None:
        """Index one `GEMINI.md` rule file."""
        content = await file.read_text()
        rel_name = str(file.file_path)
        description = content.splitlines()[0].lstrip("# ").strip() if content else rel_name
        embedder = coco.use_context(EMBEDDER)
        vec = await embedder.embed(f"{rel_name}\n{description}\n{content[:1000]}")
        table.declare_row(
            row=AgentRecord(
                id=f"rule::{rel_name}",
                kind="rule",
                name=rel_name,
                description=description,
                model=os.environ.get("CIANFHOGHLAIM_DEFAULT_MODEL", "gemini-4-neon-aistudio"),
                mode="always_on",
                prompt=content[:4000],
                command="",
                tags="antigravity,rule,gemini-md",
                embedding=vec,
            )
        )

    @coco.fn(memo=True)
    async def _process_mcp_config_file(
        file: FileLike,  # type: ignore[valid-type]
        table: lancedb.TableTarget[AgentRecord],
    ) -> None:
        """Parse `mcpServers` blocks out of `.gemini/mcp_config.template.json`."""
        content = await file.read_text()
        config = json.loads(content)
        mcps = config.get("mcpServers", {})
        if not mcps:
            return
        embedder = coco.use_context(EMBEDDER)
        items = list(mcps.items())
        embed_inputs: list[str] = []
        commands: list[str] = []
        transports: list[str] = []
        for name, block in items:
            cmd = block.get("command", "")
            args = " ".join(block.get("args", []) or [])
            command_str = f"{cmd} {args}".strip() or str(block.get("url", ""))
            transport = "http" if block.get("url") else "stdio"
            commands.append(command_str)
            transports.append(transport)
            embed_inputs.append(f"{name} {command_str}")

        vecs = await asyncio.gather(*(embedder.embed(text) for text in embed_inputs))
        for (name, _block), command_str, transport, vec in zip(
            items, commands, transports, vecs, strict=True
        ):
            table.declare_row(
                row=AgentRecord(
                    id=f"mcp::{name}",
                    kind="mcp",
                    name=name,
                    description=f"Antigravity {transport} MCP server: {name}",
                    model="",
                    mode=transport,
                    prompt="",
                    command=command_str,
                    tags=f"antigravity,mcp,{transport}",
                    embedding=vec,
                )
            )

    @coco.fn
    async def _agent_registry_main(
        repo_root: pathlib.Path,
        mcp_config_json: pathlib.Path,
    ) -> None:
        """Index Antigravity skills, GEMINI.md rules, and MCP servers into agent_registry."""
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                AgentRecord,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="prompt")

        skills_dir = repo_root / ".agents" / "skills"
        if skills_dir.exists():
            with coco.stats_group("skills"):
                skill_files = live_walk(
                    skills_dir,
                    path_matcher=PatternFilePathMatcher(
                        included_patterns=["*/SKILL.md"],
                        excluded_patterns=list(COMMON_EXCLUDES),
                    ),
                )
                await coco.mount_each(_process_skill_file, skill_files.items(), target_table)

        if repo_root.exists():
            with coco.stats_group("rules"):
                rule_files = live_walk(
                    repo_root,
                    path_matcher=PatternFilePathMatcher(
                        included_patterns=["GEMINI.md", "sruth/*/GEMINI.md"],
                        excluded_patterns=list(COMMON_EXCLUDES),
                    ),
                )
                await coco.mount_each(_process_rule_file, rule_files.items(), target_table)

        if mcp_config_json.parent.exists():
            with coco.stats_group("mcps"):
                mcp_files = live_walk(
                    mcp_config_json.parent,
                    recursive=False,
                    path_matcher=PatternFilePathMatcher(
                        included_patterns=[mcp_config_json.name],
                    ),
                )
                await coco.mount_each(_process_mcp_config_file, mcp_files.items(), target_table)

    agent_registry_app = coco.App(
        coco.AppConfig(name="agent_registry"),
        _agent_registry_main,
        repo_root=REPO_ROOT,
        mcp_config_json=DEFAULT_MCP_CONFIG_JSON,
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

    from .._shared._lifespan import _build_embedder

    embedder = _build_embedder()
    query_embedding = await embedder.embed(query)
    where_clauses = [f"kind = '{kind}'"]
    if mode is not None:
        where_clauses.append(f"mode = '{mode}'")
    where = " AND ".join(where_clauses)

    conn = await lancedb.connect_async(LANCEDB_URI)
    table = await conn.open_table(LANCEDB_TABLE)
    rows = await table.vector_search(query_embedding).where(where).limit(limit).to_list()
    return [
        AgentRecord(
            id=str(r.get("id", "")),
            kind=str(r.get("kind", "")),
            name=str(r.get("name", "")),
            description=str(r.get("description", "")),
            model=str(r.get("model", "")),
            mode=str(r.get("mode", "")),
            prompt=str(r.get("prompt", "")),
            command=str(r.get("command", "")),
            tags=str(r.get("tags", "")),
            embedding=r.get("embedding", []),
        )
        for r in rows
    ]


__all__ = [
    "AgentRecord",
    "DEFAULT_MCP_CONFIG_JSON",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "REPO_ROOT",
    "agent_registry_app",
    "search_agents",
]
