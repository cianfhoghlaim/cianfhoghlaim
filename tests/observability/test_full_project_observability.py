"""End-to-end verification suite for Phase 5 Full-Project Observability Coverage."""
from __future__ import annotations

from types import SimpleNamespace

from agents.adk.callbacks.observability_callbacks import (
    adk_after_agent_callback,
    adk_after_model_callback,
    adk_after_tool_callback,
    adk_before_agent_callback,
    adk_before_model_callback,
    adk_before_tool_callback,
    attach_adk_observability_callbacks,
    scrub_tool_args,
)
from cianfhoghlaim.dlt_common import trace_dlt_load
from cianfhoghlaim.observability.logfire_config import logfire_span
from cianfhoghlaim.observability.logging import add_environment
from cianfhoghlaim.observability.mlflow_config import (
    CANONICAL_MLFLOW_EXPERIMENTS,
    get_experiment,
)
from observability.hitl_ops_service import get_lakehouse_and_observability_snapshot
from packages.observability.src.cianfhoghlaim.observability.logfire_config import (
    _is_zone_b_or_offline,
    logfire_span as pkg_logfire_span,
)


def test_logfire_span_accepts_arbitrary_keyword_attributes() -> None:
    """Verify `logfire_span(..., agent=...)` never raises TypeError in either module."""
    with logfire_span("agent.turn {agent}", agent="cian_root_agent", domain="curriculum"):
        pass
    with pkg_logfire_span("agent.turn {agent}", agent="cian_root_agent", user_id="u1"):
        pass


def test_zone_b_airgap_blocks_stedding_and_vault_paths() -> None:
    assert _is_zone_b_or_offline("stedding/dlithe_vault/case_01.pdf") is True
    assert _is_zone_b_or_offline("/Users/op/dev/stedding/chosaint_vault/doc.md") is True
    with logfire_span("vault.read", source_path="stedding/dlithe_vault/secret.pdf") as sp:
        assert sp is None


def test_structlog_processor_injects_otel_trace_and_span_ids() -> None:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider

    provider = TracerProvider()
    tracer = provider.get_tracer("test-dozzle-correlation")
    with tracer.start_as_current_span("unit-span") as span:
        # Patch trace.get_current_span ContextVar naturally active inside `with`
        event = add_environment(None, "info", {"event": "hello"})  # type: ignore[arg-type]
        ctx = span.get_span_context()
        assert event["trace_id"] == f"{ctx.trace_id:032x}"
        assert event["span_id"] == f"{ctx.span_id:016x}"
        assert "service" in event


def test_google_adk_lifecycle_callbacks_and_secret_scrubbing() -> None:
    scrubbed = scrub_tool_args({"query": "Leaving Cert Maths", "api_key": "super-secret-value"})
    assert scrubbed["api_key"] == "[REDACTED]"
    assert "super-secret-value" not in str(scrubbed)

    sub_agent = SimpleNamespace(
        name="lc_maths",
        before_agent_callback=None,
        after_agent_callback=None,
        before_model_callback=None,
        after_model_callback=None,
        before_tool_callback=None,
        after_tool_callback=None,
        sub_agents=[],
    )
    root = SimpleNamespace(
        name="root_coordinator",
        before_agent_callback=None,
        after_agent_callback=None,
        before_model_callback=None,
        after_model_callback=None,
        before_tool_callback=None,
        after_tool_callback=None,
        sub_agents=[sub_agent],
    )
    attach_adk_observability_callbacks(root)
    assert callable(root.before_agent_callback)
    assert callable(sub_agent.after_tool_callback)

    ctx = SimpleNamespace(agent_name="root_coordinator", invocation_id="inv-001", state={})
    adk_before_agent_callback(ctx)
    adk_before_model_callback(ctx, SimpleNamespace(model="gemini-4-neon"))
    adk_after_model_callback(
        ctx,
        SimpleNamespace(
            usage_metadata=SimpleNamespace(
                prompt_token_count=120,
                candidates_token_count=45,
                total_token_count=165,
            )
        ),
    )
    tool_obj = SimpleNamespace(name="search_curriculum")
    adk_before_tool_callback(tool_obj, {"subject": "chemistry", "token": "hide-me"}, ctx)
    adk_after_tool_callback(tool_obj, {"subject": "chemistry"}, ctx, {"hits": 4})
    adk_after_agent_callback(ctx)


def test_mlflow_canonical_experiments_and_dlt_trace_helper() -> None:
    assert len(CANONICAL_MLFLOW_EXPERIMENTS) == 6
    assert get_experiment("adk_agents") == "cianfhoghlaim-adk-agents"
    assert get_experiment("structured_output") == "cianfhoghlaim-structured-output"
    assert get_experiment("dagster_dlt") == "cianfhoghlaim-dagster-dlt"

    fake_load = SimpleNamespace(
        loads_ids=["1700000001.1"],
        destination_name="duckdb",
        has_failed_jobs=False,
    )
    summary = trace_dlt_load("biep_lc_maths", fake_load, dataset_name="leaving_cert", duration_ms=42.5)
    assert summary["pipeline_name"] == "biep_lc_maths"
    assert summary["load_packages"] == 1
    assert summary["has_failed_jobs"] is False


def test_ops_observability_snapshot_exposes_all_5_pillars_and_array_links(tmp_path) -> None:
    snap = get_lakehouse_and_observability_snapshot(
        lineage_db_path=tmp_path / "nonexistent.duckdb",
        hitl_db_path=tmp_path / "hitl.duckdb",
    )
    pillars = snap["observability_pillars"]
    assert set(pillars.keys()) == {"logfire", "mlflow", "dozzle", "beszel", "google_adk"}
    assert isinstance(snap["external_links"], list)
    assert len(snap["external_links"]) >= 5
    urls = {item["url"] for item in snap["external_links"]}
    assert "https://dozzle.cianfhoghlaim.ie" in urls
    assert "https://beszel.cianfhoghlaim.ie" in urls
    assert "https://mlflow.cianfhoghlaim.ie" in urls
    assert "https://adk.cianfhoghlaim.ie" in urls
