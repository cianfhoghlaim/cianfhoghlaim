# Agents Reproducer — Cold-to-Green Fleet Verification

> Reproduces and verifies the 25-entry `AGENT_REGISTRY` (12 core fleet + 2 expansion + 8 NCCA Leaving Certificate specialists + 3 educational agents), 4-stage ADK registry, 5-layer observability stack, and 5-backend `MemoryLayer`.

## Pre-Flight Checks

```bash
mise --version
uv --version
bun --version
```

## 6-Command Verification Sequence

```bash
# 1. Install toolchain
mise install

# 2. Sync Python workspace packages
uv sync

# 3. Install TypeScript/Bun dependencies
bun install

# 4. Lint all Python modules in agents/
uv run ruff check agents

# 5. Run the 17-scenario agent fleet smoke & wiring audit tests
mise run agents:smoke
mise run agents:audit

# 6. Run the end-to-end fleet reproducer
PATH="$PWD/.venv/bin:$PATH" bash scripts/reproducers/agents-fleet-reproducer.sh
```

## Post-Reproduce One-Liners

```bash
# 25 registered fleet agents (12 core + 2 expansion + 8 NCCA + 3 educational)
uv run python -c "from agents import AGENT_REGISTRY; print(len(AGENT_REGISTRY))"

# 5-layer observability contract across all registered agents
uv run python -c "from agents.observability_hooks import verify_5_layer_contract; print(all(verify_5_layer_contract().values()))"

# Active MemoryLayer backend (resolves to 'lancedb' when data/lancedb/*.lance is present)
uv run python -c "from agents.memory_layer import get_default_memory_layer; print(get_default_memory_layer().kind)"
```

## Cross-References

- [`AGENTS.md`](AGENTS.md) — Quadrant overview
- [`STATUS.md`](STATUS.md) — Current wiring status of every agent
- [`DEVELOPMENT.md`](DEVELOPMENT.md) — How to add a new agent
