# `agents/adk/` — Google ADK Agent Surface

Google Agent Development Kit (`google-adk 2.16+`) agents for British Isles & Celtic education, curriculum alignment, Tuatha MMO tutoring, media-intel scholarship, and self-hosted operator workflows.

## Quick Start

```python
from agents.adk import (
    cian_root_agent,
    curriculum_comparison_agent,
    geospatial_agent,
    jc_subject_agent,
    lc_subject_agent,
    research_agent,
)
from agents.adk.agent_registry import get_agent_registry

registry = get_agent_registry()
print(sorted(registry))
```

See [`AGENTS.md`](AGENTS.md) for the full domain subpackage map and [`../AGENTS.md`](../AGENTS.md) for fleet-wide rules.
