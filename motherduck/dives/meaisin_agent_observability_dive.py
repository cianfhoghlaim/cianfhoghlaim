"""meaisinfhoghlaim Agent Observability Dive — BIEP v3 MotherDuck Dive.

Per the meaisinfhoghlaim v5 umbrella spec.

The BIEP v3 Agent Observability Dive. Surfaces per-agent Langfuse traces
+ token usage + observability state.

Dive name: ``meaisin_agent_observability_dive``
DuckLake tables read:
  - ``md:cianfhoghlaim.education.meaisin.agent.<name>.trace.runs``
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

AGENTS = (
    "root", "curriculum", "translation", "corpus", "geospatial",
    "statistics", "research", "curriculum_comparison", "bunchloch_research",
    "ag_ui_curriculum", "site_analysis", "hitl_agent",
)


@dataclass
class DiveSpec:
    name: str
    description: str
    sql: str
    charts: list[dict[str, Any]] = field(default_factory=list)
    filters: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "sql": self.sql,
            "charts": self.charts,
            "filters": self.filters,
        }


DIVE_SQL = f"""
WITH agent_obs AS (
    {' UNION ALL BY NAME '.join(
        f"SELECT '{a}' AS agent_name, "
        f"COUNT(*) AS trace_count, "
        f"AVG(latency_ms) AS avg_latency_ms, "
        f"AVG(token_count) AS avg_token_count, "
        f"AVG(cost_usd) AS avg_cost_usd "
        f"FROM cianfhoghlaim.education.meaisin.agent.{a}.trace.runs"
        for a in AGENTS
    )}
)
SELECT * FROM agent_obs
ORDER BY agent_name
"""


MEASIN_AGENT_OBSERVABILITY_DIVE = DiveSpec(
    name="meaisin_agent_observability_dive",
    description=(
        "BIEP v3 — meaisinfhoghlaim 12-agent observability. "
        "Surfaces per-agent Langfuse trace count, avg latency, "
        "avg token count, and avg cost."
    ),
    sql=DIVE_SQL,
    charts=[
        {
            "type": "bar",
            "title": "Trace count per agent (bar chart)",
            "x": "agent_name",
            "y": "trace_count",
        },
        {
            "type": "bar",
            "title": "Avg latency per agent (bar chart)",
            "x": "agent_name",
            "y": "avg_latency_ms",
        },
        {
            "type": "bar",
            "title": "Avg cost per agent (bar chart)",
            "x": "agent_name",
            "y": "avg_cost_usd",
        },
    ],
    filters=[
        {"column": "agent_name", "type": "multi_select", "options": list(AGENTS)},
    ],
)


AGENT_TRACE_JEV_CASCADE_SQL = """
-- Two-tier OpenTelemetry agent-trace cascade (MotherDuck OTel pattern):
--   1. Deterministic span counts/retries/latency/tokens remain in plain SQL.
--   2. Screen 100% of turns with fast System-1 turn_efficiency (score) + grounding (noul) + atomic RAGAS nouls.
--   3. Trigger diagnostic main_waste_reason (choice) ONLY on low-scoring turns; flag disagreement bugs.
CREATE OR REPLACE TABLE md:cianfhoghlaim.education.meaisin.agent_trace_jev_audit AS
WITH tier1_screen AS (
    SELECT
        trace_id,
        agent_name,
        latency_ms,
        token_count,
        cost_usd,
        repeated_tool_call_count,
        retry_count,
        trace_excerpt,
        prompt_jev(
            trace_excerpt,
            questions := {
                turn_efficiency: {
                    type: 'score',
                    instructions: 'Rate how efficiently this agent turn used tool calls and reasoning steps to advance the user task.',
                    criteria: [
                        'Wasteful loop: repeated failing tool calls, hallucinated arguments, or no progress toward the goal',
                        'Suboptimal: completed the step but with unnecessary retries or redundant retrievals',
                        'Efficient: direct tool selection and grounded reasoning with minimal wasted calls'
                    ]
                },
                is_grounded_in_retrieved_chunks: {
                    type: 'noul',
                    instructions: 'Are the factual claims in the agent response strictly grounded in the retrieved context chunks?'
                },
                context_contains_answer: {
                    type: 'noul',
                    instructions: 'Does the retrieved context actually contain the facts required to answer the user query?'
                },
                response_has_unsupported_claim: {
                    type: 'noul',
                    instructions: 'Does the agent response introduce any factual claim not supported by the retrieved context?'
                },
                response_answers_user_intent: {
                    type: 'noul',
                    instructions: 'Does the agent response directly address what the user asked?'
                }
            }
        ) AS t1
    FROM cianfhoghlaim.education.meaisin.agent_trace_spans
    WHERE trace_excerpt IS NOT NULL
      AND length(trim(trace_excerpt)) >= 20
),
tier2_diagnose AS (
    SELECT
        *,
        CASE
            WHEN t1.turn_efficiency.score < 1.2 OR repeated_tool_call_count > 1 THEN
                prompt_jev(
                    trace_excerpt,
                    questions := {
                        main_waste_reason: {
                            type: 'choice',
                            instructions: 'Identify the primary source of wasted tool calls or inefficiency in this agent turn.',
                            criteria: {
                                hallucinated_column: 'Agent queried a nonexistent table, column, or API field',
                                redundant_retrieval: 'Agent repeated the same search or retrieval unnecessarily',
                                ignored_error: 'Agent retried after an explicit error without adjusting its call',
                                none: 'No clear waste pattern is visible in the excerpt'
                            }
                        }
                    }
                )
            ELSE NULL
        END AS t2
    FROM tier1_screen
)
SELECT
    trace_id,
    agent_name,
    latency_ms,
    token_count,
    cost_usd,
    repeated_tool_call_count,
    retry_count,
    t1.turn_efficiency.score AS turn_efficiency_0_to_2,
    t1.turn_efficiency.confidence AS turn_efficiency_confidence,
    t1.is_grounded_in_retrieved_chunks AS p_grounded,
    t1.context_contains_answer AS p_context_contains_answer,
    t1.response_has_unsupported_claim AS p_unsupported_claim,
    t1.response_answers_user_intent AS p_answers_intent,
    t2.main_waste_reason.choice AS main_waste_reason,
    t2.main_waste_reason.confidence AS main_waste_confidence,
    -- Disagreement signal: low efficiency score yet diagnostic choice picks 'none'
    (t1.turn_efficiency.score < 1.2 AND coalesce(t2.main_waste_reason.choice, 'none') = 'none') AS harness_bug_disagreement_flag
FROM tier2_diagnose;
""".strip()


def save_dive_definition() -> dict[str, Any]:
    return MEASIN_AGENT_OBSERVABILITY_DIVE.to_dict()


if __name__ == "__main__":
    import json
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--json":
        print(json.dumps(save_dive_definition(), indent=2))
    else:
        print(f"Dive: {MEASIN_AGENT_OBSERVABILITY_DIVE.name}")
        print(f"Description: {MEASIN_AGENT_OBSERVABILITY_DIVE.description}")
        print(f"Charts: {len(MEASIN_AGENT_OBSERVABILITY_DIVE.charts)}")
        print(f"Filters: {len(MEASIN_AGENT_OBSERVABILITY_DIVE.filters)}")
