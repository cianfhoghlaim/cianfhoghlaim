# Agents Development — Adding a New Agent

> Canonical 6-step recipe for adding a new specialist agent to `agents/`.

## 6-Step Recipe

1. **Choose the Domain Subpackage**:
   - Google ADK (`agents/adk/{orchestrators,curriculum,domain,research,stages,tuatha_mmo,media,operator}/`)
   - Google Antigravity SDK / Paseo (`agents/antigravity_sdk/`)
   - NCCA Subject Specialist (`agents/tuatha/`)
   - Educational Specialist (`agents/meaisinfhoghlaim/educational/`)
2. **Add Routing Keywords**: Add domain keywords in `agents/core/routing.py` (`ROUTING_KEYWORDS`).
3. **Register in `agents/core/registry.py`**: Add an `AgentFleetWiring` entry to `AGENT_REGISTRY` (and add to `agents/adk/agent_registry.py` if it is a Google ADK `LlmAgent`).
4. **Construct via `make_litellm_agent()`**:
   ```python
   from agents.adk.litellm_agent import make_litellm_agent
   from agents.core.registry import AGENT_REGISTRY
   from agents.core.wiring import wire_agent

   my_new_agent = make_litellm_agent(
       name="my_new_agent",
       description="Specialist agent routed via MODEL_REGISTRY.",
       model_alias="default",
       instruction="...",
       tools=[...],
   )
   wire = wire_agent(AGENT_REGISTRY["my_new_agent"])
   ```
5. **Expose ADK Web App (Optional)**: Add `agents/adk/apps/<slug>/agent.py` exporting `root_agent` so it appears in ADK Web Studio (`:8020`).
6. **Verify**:
   ```bash
   uv run ruff check agents
   mise run agents:smoke
   mise run agents:audit
   ```

## Cross-References

- [`AGENTS.md`](AGENTS.md) — Architecture & invariants
- [`STATUS.md`](STATUS.md) — Current fleet status
- [`REPRODUCER.md`](REPRODUCER.md) — Reproducer commands
