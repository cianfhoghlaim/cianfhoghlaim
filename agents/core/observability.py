"""5-layer observability hooks for the Cianfhoghlaim agent fleet (`agents.core.observability`).

Layers:
  1. `LangfuseLogger` — Langfuse OTLP / v4 tracing (`cianfhoghlaim.observability.langfuse_config`)
  2. `LogfireSpan` — Pydantic Logfire OpenTelemetry spans (`cianfhoghlaim.observability.logfire_config`)
  3. `MLflowTracker` — MLflow experiment & metric logging
  4. `RAGASScorer` — RAGAS faithfulness / token-overlap grounding evaluation
  5. `structlogLogger` — structlog JSON / stdlib structured per-agent logger
"""
from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .wiring import WireAgent

logger = logging.getLogger(__name__)


class LangfuseLogger:
    """Per-agent Langfuse trace context manager."""

    def __init__(self, agent_name: str, trace_name: str) -> None:
        self.agent_name = agent_name
        self.trace_name = trace_name
        self._ctx: Any = None

    def __enter__(self) -> LangfuseLogger:
        try:
            from cianfhoghlaim.observability.langfuse_config import langfuse_trace

            self._ctx = langfuse_trace(
                name=self.trace_name,
                metadata={"agent": self.agent_name},
            )
            self._ctx.__enter__()
        except Exception as exc:
            logger.debug("LangfuseLogger(%s).enter: %s", self.agent_name, exc)
        return self

    def __exit__(self, *exc_info: object) -> None:
        if self._ctx is not None:
            try:
                self._ctx.__exit__(*exc_info)
            except Exception as exc:
                logger.debug("LangfuseLogger(%s).exit: %s", self.agent_name, exc)


class LogfireSpan:
    """Per-agent Pydantic Logfire span context manager."""

    def __init__(self, agent_name: str, span_name: str) -> None:
        self.agent_name = agent_name
        self.span_name = span_name
        self._ctx: Any = None

    def __enter__(self) -> LogfireSpan:
        try:
            from cianfhoghlaim.observability.logfire_config import logfire_span

            self._ctx = logfire_span(self.span_name, agent=self.agent_name)
            self._ctx.__enter__()
        except Exception as exc:
            logger.debug("LogfireSpan(%s).enter: %s", self.agent_name, exc)
        return self

    def __exit__(self, *exc_info: object) -> None:
        if self._ctx is not None:
            try:
                self._ctx.__exit__(*exc_info)
            except Exception as exc:
                logger.debug("LogfireSpan(%s).exit: %s", self.agent_name, exc)


class MLflowTracker:
    """Per-agent MLflow experiment tracker."""

    def __init__(self, agent_name: str, experiment_name: str) -> None:
        self.agent_name = agent_name
        self.experiment_name = experiment_name

    def log_run(
        self,
        metrics: dict[str, float],
        *,
        params: dict[str, Any] | None = None,
    ) -> str | None:
        try:
            import mlflow  # type: ignore[import-untyped]

            mlflow.set_experiment(self.experiment_name)
            with mlflow.start_run(tags={"agent": self.agent_name}) as run:
                if params:
                    mlflow.log_params({k: str(v) for k, v in params.items()})
                mlflow.log_metrics(metrics)
                return str(run.info.run_id)
        except Exception as exc:
            logger.debug("MLflowTracker(%s).log_run: %s", self.agent_name, exc)
            return None


class RAGASScorer:
    """Per-agent RAGAS faithfulness & context-overlap scorer."""

    def __init__(self, agent_name: str, dataset_name: str) -> None:
        self.agent_name = agent_name
        self.dataset_name = dataset_name

    def score(
        self,
        query: str,
        response: str,
        *,
        contexts: list[str] | None = None,
    ) -> float:
        """Compute deterministic grounding/faithfulness score in [0.0, 1.0]."""
        tokenize = lambda text: {  # noqa: E731
            tok for tok in re.findall(r"[\wáéíóúÁÉÍÓÚ]+", text.lower()) if len(tok) > 1
        }
        qwords = tokenize(query)
        rwords = tokenize(response)
        if not qwords or not rwords:
            return 0.0
        query_recall = len(qwords & rwords) / len(qwords)
        if not contexts:
            return round(query_recall, 4)
        cwords = set().union(*(tokenize(ctx) for ctx in contexts))
        if not cwords:
            return round(query_recall, 4)
        context_grounding = len(rwords & cwords) / len(rwords)
        return round(0.5 * query_recall + 0.5 * context_grounding, 4)


class structlogLogger:
    """Per-agent structured logger backed by `structlog` (with stdlib fallback)."""

    def __init__(self, agent_name: str) -> None:
        self.agent_name = agent_name
        self._stdlib = logging.getLogger(f"agent.{agent_name}")
        try:
            import structlog  # type: ignore[import-untyped]

            self._structlog: Any = structlog.get_logger(f"agent.{agent_name}").bind(
                agent=agent_name
            )
        except ImportError:
            self._structlog = None

    def info(self, message: str, **context: object) -> None:
        if self._structlog is not None:
            self._structlog.info(message, **context)
        else:
            self._stdlib.info(message, extra={"agent": self.agent_name, **context})

    def warning(self, message: str, **context: object) -> None:
        if self._structlog is not None:
            self._structlog.warning(message, **context)
        else:
            self._stdlib.warning(message, extra={"agent": self.agent_name, **context})

    def error(self, message: str, **context: object) -> None:
        if self._structlog is not None:
            self._structlog.error(message, **context)
        else:
            self._stdlib.error(message, extra={"agent": self.agent_name, **context})


def attach_observability(wire: WireAgent) -> WireAgent:
    """Wire all 5 observability layers onto `wire` (idempotent, never raises)."""
    agent_name = getattr(wire.agent, "agent_name", "unknown")

    # Layer 1: Langfuse
    try:
        import cianfhoghlaim.observability.langfuse_config as _lf
        from cianfhoghlaim.observability.langfuse_config import get_langfuse_client

        client = get_langfuse_client()
        wire.langfuse_wired = client is not None or callable(getattr(_lf, "langfuse_trace", None))
    except Exception as exc:
        logger.debug("attach_observability(%s): Langfuse probe failed: %s", agent_name, exc)
        wire.langfuse_wired = False

    # Layer 2: Logfire
    try:
        import cianfhoghlaim.observability.logfire_config as _lgf
        from cianfhoghlaim.observability.logfire_config import (
            ensure_initialized as ensure_logfire,
        )

        wire.logfire_wired = bool(ensure_logfire()) or callable(getattr(_lgf, "logfire_span", None))
    except Exception:
        try:
            import logfire  # noqa: F401

            wire.logfire_wired = True
        except Exception as exc:
            logger.debug("attach_observability(%s): Logfire probe failed: %s", agent_name, exc)
            wire.logfire_wired = False

    # Layer 3: MLflow
    try:
        import mlflow  # type: ignore[import-untyped]  # noqa: F401

        wire.mlflow_wired = True
    except Exception as exc:
        logger.debug("attach_observability(%s): MLflow probe failed: %s", agent_name, exc)
        wire.mlflow_wired = False

    # Layer 4: RAGAS scorer
    wire.ragas_scorer_wired = True

    # Layer 5: structlog / structured logging + Google ADK OTel instrumentor when framework == ADK
    wire.structlog_wired = True
    if getattr(wire.agent, "is_adk", False):
        try:
            from cianfhoghlaim.observability.adk_otel import init_adk_full_observability

            init_adk_full_observability()
        except Exception:
            pass

    wire.observability_wired = all(
        [
            wire.langfuse_wired,
            wire.logfire_wired,
            wire.mlflow_wired,
            wire.ragas_scorer_wired,
            wire.structlog_wired,
        ]
    )
    return wire


def verify_5_layer_contract(
    agent_name: str | None = None,
) -> bool | dict[str, bool]:
    """Verify the 5-layer observability contract for one or all registered agents."""
    from .registry import AGENT_REGISTRY
    from .wiring import WireAgent

    if agent_name is not None:
        wiring = AGENT_REGISTRY[agent_name]
        return attach_observability(WireAgent(agent=wiring)).observability_wired

    out: dict[str, bool] = {}
    for name, wiring in AGENT_REGISTRY.items():
        try:
            out[name] = attach_observability(WireAgent(agent=wiring)).observability_wired
        except Exception as exc:
            logger.debug("verify_5_layer_contract(%s): %s", name, exc)
            out[name] = False
    return out


__all__ = [
    "LangfuseLogger",
    "LogfireSpan",
    "MLflowTracker",
    "RAGASScorer",
    "attach_observability",
    "structlogLogger",
    "verify_5_layer_contract",
]
