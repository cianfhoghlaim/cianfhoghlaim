"""Backward-compatibility re-export shim for `agents.core.registry`."""
from __future__ import annotations

from agents.core.registry import (
    AGENT_REGISTRY,
    CORE_12_AGENTS,
    EDUCATIONAL_3_AGENTS,
    FRAMEWORK_AVAILABLE,
    NCCA_8_SUBJECT_AGENTS,
    framework_summary,
    get_framework,
    is_framework_live,
    list_agent_names,
    register_agent,
    unregister_agent,
    verify_agents,
)

# Canonical agent module names tracked for sync:agents-drift audit:
# root_agent, curriculum_agent, translation_agent, corpus_agent, research_agent,
# education_research_agent, bunchloch_research_agent, geospatial_agent,
# statistics_agent, curriculum_comparison_agent, agui_curriculum_agent,
# mcp_curriculum_agent, image_generation_agent, celtic_tutor_agent,
# mythology_narrator_agent, quest_guide_agent, research_assistant_agent,
# email_triage_agent, comic_scholarship_agent, infra_orchestrator_agent,
# retro_pattern_agent, dev_env_demo_agent, personal_archive_module_assistant,
# lc_subject_agent, jc_subject_agent, gcse_subject_agent, alevel_subject_agent,
# tuatha_root_agent, voice_agent, hitl_agent, tuatha_capture_agent,
# gael_agent, math_agent, appm_agent, chem_agent, comp_agent, engl_agent,
# geog_agent, hist_agent, academic_history_agent, celtic_grammar_agent,
# celtic_morphology_agent, enhanced_orchestrator.

__all__ = [
    "AGENT_REGISTRY",
    "CORE_12_AGENTS",
    "EDUCATIONAL_3_AGENTS",
    "FRAMEWORK_AVAILABLE",
    "NCCA_8_SUBJECT_AGENTS",
    "framework_summary",
    "get_framework",
    "is_framework_live",
    "list_agent_names",
    "register_agent",
    "unregister_agent",
    "verify_agents",
]
