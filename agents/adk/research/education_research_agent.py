"""Education Research Agent for British Isles Education Platform (`agents.adk.research.education_research_agent`)."""
from __future__ import annotations

import datetime
import logging
from collections.abc import AsyncGenerator

from google.adk.agents import BaseAgent, LlmAgent, LoopAgent, SequentialAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions
from google.adk.planners import BuiltInPlanner
from google.adk.tools import google_search
from google.adk.tools.agent_tool import AgentTool
from google.genai import types as genai_types
from pydantic import BaseModel, Field

from agents.core.registry import AGENT_REGISTRY
from agents.core.wiring import wire_agent
from cianfhoghlaim.model_registry import MODEL_REGISTRY

from ..callbacks.citation_callbacks import (
    collect_education_sources_callback,
    format_education_citations_callback,
)
from ..config import config
from ..litellm_agent import litellm_model


class ResearchQuery(BaseModel):
    """A specific research query."""

    query: str = Field(description="Targeted search query for education research")
    focus_nations: list[str] | None = Field(default=None, description="Nations to focus on")


class ResearchFeedback(BaseModel):
    """Evaluation feedback on research quality."""

    grade: str = Field(description="'pass' if sufficient, 'fail' if needs revision")
    comment: str = Field(description="Detailed evaluation explanation")
    follow_up_queries: list[ResearchQuery] | None = Field(
        default=None, description="Follow-up queries if grade is fail"
    )


class ResearchEscalationChecker(BaseAgent):
    """Check if research evaluation passed and escalate to stop loop."""

    def __init__(self, name: str) -> None:
        super().__init__(name=name)

    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event]:
        evaluation = ctx.session.state.get("research_evaluation")
        if evaluation and evaluation.get("grade") == "pass":
            logging.info("[%s] Research passed. Stopping loop.", self.name)
            yield Event(author=self.name, actions=EventActions(escalate=True))
        else:
            logging.info("[%s] Research needs improvement. Continuing.", self.name)
            yield Event(author=self.name)


_TODAY = datetime.datetime.now(tz=datetime.UTC).strftime("%Y-%m-%d")

education_research_planner = LlmAgent(
    model=litellm_model(MODEL_REGISTRY.resolve("text_llm", "default")),
    name="education_research_planner",
    description="Plans education research across British Isles nations.",
    instruction=(
        "You are an education research strategist specializing in British Isles education "
        "systems (England, Scotland, Wales, Northern Ireland, Ireland, Isle of Man, Jersey, Guernsey). "
        "Create a structured plan with [RESEARCH], [COMPARISON], and [DELIVERABLE] tasks. "
        f"Current date: {_TODAY}."
    ),
    tools=[google_search],
    output_key="research_plan",
)

education_researcher = LlmAgent(
    model=litellm_model(MODEL_REGISTRY.resolve("text_llm", "default")),
    name="education_researcher",
    description="Executes education research plan with web search.",
    planner=BuiltInPlanner(thinking_config=genai_types.ThinkingConfig(include_thoughts=True)),
    instruction=(
        "Execute the research plan in `research_plan` across official British Isles sources "
        "(DfE, Ofsted, SQA, Education Scotland, Estyn, Qualifications Wales, DE NI, CCEA, NCCA, SEC, CSO)."
    ),
    tools=[google_search],
    output_key="research_findings",
    after_agent_callback=collect_education_sources_callback,
)

education_research_evaluator = LlmAgent(
    model=litellm_model(MODEL_REGISTRY.resolve("text_llm", "strong")),
    name="research_evaluator",
    description="Evaluates education research quality.",
    instruction=(
        "Evaluate `research_findings` for cross-nation coverage, authoritative sources, "
        f"qualification equivalencies, and bilingual education coverage. Current date: {_TODAY}."
    ),
    output_schema=ResearchFeedback,
    output_key="research_evaluation",
)

follow_up_researcher = LlmAgent(
    model=litellm_model(MODEL_REGISTRY.resolve("text_llm", "default")),
    name="follow_up_researcher",
    description="Executes follow-up research queries.",
    planner=BuiltInPlanner(thinking_config=genai_types.ThinkingConfig(include_thoughts=True)),
    instruction=(
        "Execute EVERY follow-up query in `research_evaluation` using google_search and "
        "synthesize into `research_findings`."
    ),
    tools=[google_search],
    output_key="research_findings",
    after_agent_callback=collect_education_sources_callback,
)

education_report_composer = LlmAgent(
    model=litellm_model(MODEL_REGISTRY.resolve("text_llm", "strong")),
    name="education_report_composer",
    include_contents="none",
    description="Composes final cited education research report.",
    instruction=(
        "Transform `{research_plan}`, `{research_findings}`, and `{sources}` into a "
        "professional cross-nation education report with `<cite source=\"src-ID\" />` citations."
    ),
    output_key="final_report",
    after_agent_callback=format_education_citations_callback,
)

education_research_pipeline = SequentialAgent(
    name="education_research_pipeline",
    description="Complete education research pipeline with iteration.",
    sub_agents=[
        education_researcher,
        LoopAgent(
            name="research_refinement_loop",
            max_iterations=config.max_research_iterations,
            sub_agents=[
                education_research_evaluator,
                ResearchEscalationChecker(name="research_checker"),
                follow_up_researcher,
            ],
        ),
        education_report_composer,
    ],
)

education_research_agent = LlmAgent(
    name="education_research_agent",
    model=litellm_model(MODEL_REGISTRY.resolve("text_llm", "default")),
    description="Interactive education research assistant for British Isles.",
    instruction=(
        "You are an education research assistant specializing in British Isles education systems. "
        "1. Plan with `education_research_planner`, 2. Refine with user feedback, "
        f"3. Execute via `education_research_pipeline`. Current date: {_TODAY}."
    ),
    sub_agents=[education_research_pipeline],
    tools=[AgentTool(education_research_planner)],
    output_key="research_plan",
)

wire = wire_agent(AGENT_REGISTRY["education_research_agent"])

__all__ = [
    "ResearchEscalationChecker",
    "ResearchFeedback",
    "ResearchQuery",
    "education_report_composer",
    "education_research_agent",
    "education_research_evaluator",
    "education_research_pipeline",
    "education_research_planner",
    "education_researcher",
    "follow_up_researcher",
    "wire",
]
