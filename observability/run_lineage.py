"""Unified DuckLake + Langfuse v4 + MLflow File-Processing & Evaluation Lineage Recorder.

Every future PDF extraction, screenshot/media capture, VLM description, Pydantic v2
extraction, 2.5D/3D asset generation, or RAGAS/Delta-E evaluation run records a
structured lineage row into the `observability` schema in DuckLake (falling back
to local DuckDB when Postgres `:5433` is offline) while correlating `trace_id`
(Langfuse v4) and `mlflow_run_id` (MLflow v3.15).
"""

from __future__ import annotations

import os
import uuid
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

_REPO_ROOT = Path(__file__).resolve().parents[1]


def resolve_stedding_root() -> Path:
    """Resolve canonical air-gapped `stedding/` root (`../stedding` sibling vault).

    Honours `CIANFHOGHLAIM_STEDDING_ROOT`, prefers sibling `../stedding` when it
    exists, and falls back to `<repo>/stedding`.
    """
    env_val = os.getenv("CIANFHOGHLAIM_STEDDING_ROOT")
    if env_val:
        return Path(env_val).expanduser().resolve()
    sibling = (_REPO_ROOT.parent / "stedding").resolve()
    if sibling.exists():
        return sibling
    return (_REPO_ROOT / "stedding").resolve()


DEFAULT_LOCAL_LINEAGE_DB = resolve_stedding_root() / "lakehouse" / "observability_lineage.duckdb"

_DDL_STATEMENTS: tuple[str, ...] = (
    "CREATE SCHEMA IF NOT EXISTS observability",
    """
    CREATE TABLE IF NOT EXISTS observability.file_processing_runs (
        run_id VARCHAR PRIMARY KEY,
        dagster_run_id VARCHAR,
        trace_id VARCHAR,
        mlflow_run_id VARCHAR,
        pipeline_stage VARCHAR NOT NULL,
        source_path VARCHAR NOT NULL,
        source_sha256 VARCHAR NOT NULL,
        jurisdiction VARCHAR,
        subject_slug VARCHAR,
        model_key VARCHAR,
        converter_or_structured_fn VARCHAR,
        status VARCHAR NOT NULL,
        duration_ms DOUBLE,
        input_tokens BIGINT,
        output_tokens BIGINT,
        cost_usd DOUBLE,
        output_table VARCHAR,
        rows_emitted BIGINT,
        error_message VARCHAR,
        started_at TIMESTAMP,
        completed_at TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS observability.media_capture_runs (
        run_id VARCHAR PRIMARY KEY,
        trace_id VARCHAR,
        mlflow_run_id VARCHAR,
        media_class VARCHAR NOT NULL,
        work_slug VARCHAR NOT NULL,
        capture_method VARCHAR NOT NULL,
        frames_captured INTEGER NOT NULL,
        keyframes_kept INTEGER NOT NULL,
        vlm_model_key VARCHAR,
        structured_function VARCHAR,
        descriptors_emitted INTEGER NOT NULL,
        shippable_enforced BOOLEAN NOT NULL,
        mean_delta_e DOUBLE,
        started_at TIMESTAMP,
        completed_at TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS observability.asset_generation_runs (
        run_id VARCHAR PRIMARY KEY,
        trace_id VARCHAR,
        mlflow_run_id VARCHAR,
        subject_slug VARCHAR NOT NULL,
        language_code VARCHAR NOT NULL,
        asset_key VARCHAR NOT NULL,
        asset_kind VARCHAR NOT NULL,
        generator_model_key VARCHAR,
        prompt_sha256 VARCHAR,
        output_uri VARCHAR,
        output_sha256 VARCHAR,
        source_syllabus_sha256 VARCHAR NOT NULL,
        vlm_validator_model VARCHAR,
        vlm_accuracy_score DOUBLE,
        refinement_iteration INTEGER,
        passed_gate BOOLEAN NOT NULL,
        created_at TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS observability.evaluation_runs (
        eval_run_id VARCHAR PRIMARY KEY,
        parent_run_id VARCHAR,
        trace_id VARCHAR,
        mlflow_run_id VARCHAR,
        evaluator_kind VARCHAR NOT NULL,
        target_asset VARCHAR NOT NULL,
        sample_count INTEGER NOT NULL,
        faithfulness DOUBLE,
        answer_relevancy DOUBLE,
        context_precision DOUBLE,
        delta_e_pass_rate DOUBLE,
        composite_score DOUBLE NOT NULL,
        threshold DOUBLE NOT NULL,
        passed BOOLEAN NOT NULL,
        evaluated_at TIMESTAMP
    )
    """,
)


_EVAL_EXPERIMENT_MAP: dict[str, str] = {
    "structured_output": "cianfhoghlaim-structured-output",
    "adk_agents": "cianfhoghlaim-adk-agents",
    "security_llm_guard_dlp": "cianfhoghlaim-adk-agents",
    "cocoindex_citation_rag": "cianfhoghlaim-cocoindex",
    "ragas_syllabus_provenance": "cianfhoghlaim-cocoindex",
    "ocr_htr_eval": "cianfhoghlaim-ocr-htr-eval",
    "dagster_dlt": "cianfhoghlaim-dagster-dlt",
    "sruth_verticals": "cianfhoghlaim-sruth-verticals",
}


def _active_otel_trace_id() -> str | None:
    with suppress(Exception):
        from opentelemetry import trace

        ctx = trace.get_current_span().get_span_context()
        if ctx and ctx.is_valid:
            return f"{ctx.trace_id:032x}"
    return None


@dataclass
class RunLineageRecorder:
    """Append-only lineage writer targeting DuckLake/DuckDB + Langfuse v4 + MLflow."""

    db_path: Path | None = None
    enable_remote_telemetry: bool = field(
        default_factory=lambda: os.getenv(
            "CIANFHOGHLAIM_ENABLE_EVAL_TELEMETRY",
            os.getenv("TUATHA_ENABLE_REMOTE_TELEMETRY", "true"),
        ).strip().lower()
        in {"1", "true", "yes", "on"}
    )

    def _connect(self) -> duckdb.DuckDBPyConnection:
        target = self.db_path or Path(
            os.getenv("CIANFHOGHLAIM_LINEAGE_DB", str(DEFAULT_LOCAL_LINEAGE_DB))
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = duckdb.connect(str(target))
        for stmt in _DDL_STATEMENTS:
            conn.execute(stmt)
        return conn

    def _emit_langfuse_score(
        self,
        *,
        trace_id: str | None,
        name: str,
        value: float,
        comment: str | None = None,
    ) -> None:
        if not self.enable_remote_telemetry or not trace_id:
            return
        with suppress(Exception):
            from langfuse import get_client  # type: ignore[import-not-found]

            client = get_client()
            if hasattr(client, "create_score"):
                client.create_score(
                    trace_id=trace_id,
                    name=name,
                    value=float(value),
                    comment=comment,
                )

    def _emit_mlflow_metrics(
        self,
        *,
        experiment: str,
        run_name: str,
        params: dict[str, Any],
        metrics: dict[str, float],
    ) -> str | None:
        if not self.enable_remote_telemetry:
            return None
        with suppress(Exception):
            import mlflow  # type: ignore[import-not-found]
            from observability.env_config import MLFLOW_HOST_URL

            mlflow.set_tracking_uri(MLFLOW_HOST_URL)
            mlflow.set_experiment(experiment)
            with mlflow.start_run(run_name=run_name) as run:
                for k, v in params.items():
                    if v is not None:
                        mlflow.log_param(k, str(v)[:250])
                for k, v in metrics.items():
                    if v is not None:
                        mlflow.log_metric(k, float(v))
                return str(run.info.run_id)
        return None

    def record_file_processing(
        self,
        *,
        pipeline_stage: str,
        source_path: str,
        source_sha256: str,
        status: str = "completed",
        run_id: str | None = None,
        dagster_run_id: str | None = None,
        trace_id: str | None = None,
        mlflow_run_id: str | None = None,
        jurisdiction: str | None = None,
        subject_slug: str | None = None,
        model_key: str | None = None,
        converter_or_structured_fn: str | None = None,
        duration_ms: float = 0.0,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cost_usd: float = 0.0,
        output_table: str | None = None,
        rows_emitted: int = 0,
        error_message: str | None = None,
    ) -> str:
        rid = run_id or f"fp_{uuid.uuid4().hex[:16]}"
        now = datetime.now(UTC).replace(tzinfo=None)
        mlf_id = mlflow_run_id or self._emit_mlflow_metrics(
            experiment="cianfhoghlaim-file-processing",
            run_name=f"{pipeline_stage}:{subject_slug or 'general'}",
            params={
                "pipeline_stage": pipeline_stage,
                "source_sha256": source_sha256,
                "model_key": model_key,
                "converter_or_structured_fn": converter_or_structured_fn,
            },
            metrics={
                "duration_ms": duration_ms,
                "rows_emitted": float(rows_emitted),
                "input_tokens": float(input_tokens),
                "output_tokens": float(output_tokens),
                "cost_usd": cost_usd,
            },
        )
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO observability.file_processing_runs VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    rid,
                    dagster_run_id,
                    trace_id,
                    mlf_id,
                    pipeline_stage,
                    source_path,
                    source_sha256,
                    jurisdiction,
                    subject_slug,
                    model_key,
                    converter_or_structured_fn,
                    status,
                    duration_ms,
                    input_tokens,
                    output_tokens,
                    cost_usd,
                    output_table,
                    rows_emitted,
                    error_message,
                    now,
                    now,
                ],
            )
        finally:
            conn.close()
        return rid

    def record_media_capture(
        self,
        *,
        media_class: str,
        work_slug: str,
        capture_method: str,
        frames_captured: int,
        keyframes_kept: int,
        descriptors_emitted: int,
        shippable_enforced: bool = True,
        vlm_model_key: str | None = None,
        structured_function: str | None = None,
        mean_delta_e: float | None = None,
        run_id: str | None = None,
        trace_id: str | None = None,
        mlflow_run_id: str | None = None,
    ) -> str:
        if not shippable_enforced:
            raise ValueError(
                "CRRA / S.I. 567/2021 Gate violation: media_capture_runs requires shippable_enforced=True"
            )
        rid = run_id or f"mc_{uuid.uuid4().hex[:16]}"
        now = datetime.now(UTC).replace(tzinfo=None)
        mlf_id = mlflow_run_id or self._emit_mlflow_metrics(
            experiment="tuatha-media-capture",
            run_name=f"{media_class}:{work_slug}",
            params={
                "media_class": media_class,
                "work_slug": work_slug,
                "capture_method": capture_method,
                "vlm_model_key": vlm_model_key,
            },
            metrics={
                "frames_captured": float(frames_captured),
                "keyframes_kept": float(keyframes_kept),
                "descriptors_emitted": float(descriptors_emitted),
                **({"mean_delta_e": float(mean_delta_e)} if mean_delta_e is not None else {}),
            },
        )
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO observability.media_capture_runs VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    rid,
                    trace_id,
                    mlf_id,
                    media_class,
                    work_slug,
                    capture_method,
                    frames_captured,
                    keyframes_kept,
                    vlm_model_key,
                    structured_function,
                    descriptors_emitted,
                    True,
                    mean_delta_e,
                    now,
                    now,
                ],
            )
        finally:
            conn.close()
        return rid

    def record_asset_generation(
        self,
        *,
        subject_slug: str,
        language_code: str,
        asset_key: str,
        asset_kind: str,
        source_syllabus_sha256: str,
        passed_gate: bool,
        generator_model_key: str | None = None,
        prompt_sha256: str | None = None,
        output_uri: str | None = None,
        output_sha256: str | None = None,
        vlm_validator_model: str | None = None,
        vlm_accuracy_score: float | None = None,
        refinement_iteration: int = 1,
        run_id: str | None = None,
        trace_id: str | None = None,
        mlflow_run_id: str | None = None,
    ) -> str:
        rid = run_id or f"ag_{uuid.uuid4().hex[:16]}"
        now = datetime.now(UTC).replace(tzinfo=None)
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO observability.asset_generation_runs VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    rid,
                    trace_id,
                    mlflow_run_id,
                    subject_slug,
                    language_code,
                    asset_key,
                    asset_kind,
                    generator_model_key,
                    prompt_sha256,
                    output_uri,
                    output_sha256,
                    source_syllabus_sha256,
                    vlm_validator_model,
                    vlm_accuracy_score,
                    refinement_iteration,
                    passed_gate,
                    now,
                ],
            )
        finally:
            conn.close()
        return rid

    def record_evaluation(
        self,
        *,
        evaluator_kind: str,
        target_asset: str,
        sample_count: int,
        composite_score: float,
        threshold: float,
        passed: bool,
        parent_run_id: str | None = None,
        trace_id: str | None = None,
        mlflow_run_id: str | None = None,
        faithfulness: float | None = None,
        answer_relevancy: float | None = None,
        context_precision: float | None = None,
        delta_e_pass_rate: float | None = None,
    ) -> str:
        eid = f"ev_{uuid.uuid4().hex[:16]}"
        now = datetime.now(UTC).replace(tzinfo=None)
        resolved_trace_id = trace_id or _active_otel_trace_id()
        target_exp = _EVAL_EXPERIMENT_MAP.get(evaluator_kind, "cianfhoghlaim-adk-agents")
        self._emit_langfuse_score(
            trace_id=resolved_trace_id,
            name=f"{evaluator_kind}:{target_asset}",
            value=composite_score,
            comment=f"passed={passed} threshold={threshold}",
        )
        mlf_id = mlflow_run_id or self._emit_mlflow_metrics(
            experiment=target_exp,
            run_name=f"{evaluator_kind}:{target_asset}",
            params={"evaluator_kind": evaluator_kind, "target_asset": target_asset, "trace_id": resolved_trace_id or ""},
            metrics={
                "composite_score": composite_score,
                "threshold": threshold,
                "passed": 1.0 if passed else 0.0,
            },
        )
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO observability.evaluation_runs VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    eid,
                    parent_run_id,
                    resolved_trace_id,
                    mlf_id,
                    evaluator_kind,
                    target_asset,
                    sample_count,
                    faithfulness,
                    answer_relevancy,
                    context_precision,
                    delta_e_pass_rate,
                    composite_score,
                    threshold,
                    passed,
                    now,
                ],
            )
        finally:
            conn.close()
        return eid
