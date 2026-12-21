"""Dev-Env Demo Agent — canonical user of the 8 read-only dev-environment tools (`agents.adk.operator.dev_env_demo_agent`)."""
from __future__ import annotations

import datetime
import logging

from google.adk.agents import LlmAgent

from ..litellm_agent import litellm_model
from ..tools.dev_env import (
    CCC_INDEX_TOOL,
    CCC_SEARCH_TOOL,
    DRIFT_DETECT_TOOL,
    FIRECRAWL_REFACTOR_DISCOVER_TOOL,
    HF_BEST_MODEL_TOOL,
    MISE_LINT_SKILLS_TOOL,
    OPENSPEC_LIST_SPECS_TOOL,
    OPENSPEC_VALIDATE_TOOL,
)

logger = logging.getLogger(__name__)

DEV_ENV_DEMO_INSTRUCTION = (
    "You are the **dev_env_demo_agent** for the Cianfhoghlaim monorepo. "
    "Demonstrate the 8 read-only dev-environment tools in order (`ccc_search`, `ccc_index`, "
    "`drift_detect`, `firecrawl_refactor_discover`, `hf_best_model`, `openspec_list_specs`, "
    "`openspec_validate`, `mise_lint_skills`), chain them for migration investigations, and "
    "NEVER mutate any files in the repository. "
    f"Current date: {datetime.datetime.now(tz=datetime.UTC).strftime('%Y-%m-%d')}. Go n-éirí an t-ádh leat!"
)

dev_env_demo_agent = LlmAgent(
    name="dev_env_demo_agent",
    model=litellm_model(),
    description=(
        "Demonstrates the 8 dev-env tools (ccc_search, ccc_index, drift_detect, "
        "firecrawl_refactor_discover, hf_best_model, openspec_list_specs, "
        "openspec_validate, mise_lint_skills). READ-ONLY — never mutates files."
    ),
    instruction=DEV_ENV_DEMO_INSTRUCTION,
    tools=[
        CCC_SEARCH_TOOL,
        CCC_INDEX_TOOL,
        DRIFT_DETECT_TOOL,
        FIRECRAWL_REFACTOR_DISCOVER_TOOL,
        HF_BEST_MODEL_TOOL,
        OPENSPEC_LIST_SPECS_TOOL,
        OPENSPEC_VALIDATE_TOOL,
        MISE_LINT_SKILLS_TOOL,
    ],
    output_key="dev_env_demo_report",
)

__all__ = ["DEV_ENV_DEMO_INSTRUCTION", "dev_env_demo_agent"]
