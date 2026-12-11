# Upstream Framework Reference Examples

Upstream vendor repositories (`google/adk-samples`, `hellovai/ai-that-works`, `cocoindex-io/cocoindex`, `CopilotKit/CopilotKit`, `marimo-team/marimo`, `TanStack/ai`) live inside gitignored `./stedding/reference_examples/` so the monorepo avoids broken submodule gitlinks and vendor bloat.

Hydrate or refresh locally with:

```bash
bash scripts/sync_upstream_examples.sh
```
