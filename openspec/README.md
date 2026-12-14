# `openspec/` — Spec-Driven Change Governance (`OpenSpec v2.3`)

Every cross-cutting architectural change, data pipeline contract, infrastructure convention, and verification gate in `cianfhoghlaim` is governed under `openspec/`.

## Directory Layout

| Path | Role |
|:--|:--|
| [`ACTIVE_ROADMAP.md`](ACTIVE_ROADMAP.md) | Consolidated active epics (`epic-01`..`epic-10`) and current platform priorities |
| [`AGENTS.md`](AGENTS.md) | Full OpenSpec quick reference, priority specs table, and CLI workflow guide |
| `specs/` | Canonical capability specifications (217 specs) |
| `changes/` | Active proposals (`proposal.md`, `tasks.md`, `specs/<cap>/spec.md`) and `archive/` (589 archived changes) |

## Essential Commands

```bash
mise run openspec:list                       # List active changes
mise run openspec:list-specs                 # List all capability specs
mise run openspec:validate -- <change-id>    # Strict validation for one change (required before commit)
mise run openspec:validate-all               # Strict CI gate across all specs and changes
mise run openspec:archive -- <change-id>     # Merge deltas into canonical specs and archive
```

See [`openspec/AGENTS.md`](AGENTS.md) and [`.agents/skills/openspec/SKILL.md`](../.agents/skills/openspec/SKILL.md) for full authoring conventions.
