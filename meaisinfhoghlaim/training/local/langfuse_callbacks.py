"""
Langfuse Callbacks for Celtic Education Training.

Provides LLM cost tracking and tracing for fine-tuning runs:
- Token usage tracking across training steps
- Cost estimation per model/run
- Generation quality sampling
- Integration with existing MLflow callbacks

Usage:
    from training import LangfuseTrainingCallback, GaelicOCRMLflowCallback

    langfuse_callback = LangfuseTrainingCallback()
    mlflow_callback = GaelicOCRMLflowCallback(...)

    trainer = UnslothTrainer(config, callbacks=[mlflow_callback, langfuse_callback])
    trainer.train()
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from transformers import TrainerCallback, TrainerControl, TrainerState
    from transformers.training_args import TrainingArguments
else:
    try:
        from transformers import TrainerCallback, TrainerControl, TrainerState
        from transformers.training_args import TrainingArguments
    except ImportError:

        class TrainerCallback:  # type: ignore[no-redef]
            """Lazy fallback base class when `transformers` is not installed."""

        TrainerControl = Any  # type: ignore[assignment,misc]
        TrainerState = Any  # type: ignore[assignment,misc]
        TrainingArguments = Any  # type: ignore[assignment,misc]

logger = logging.getLogger(__name__)

# Lazy import Langfuse
_langfuse_client = None


def _get_langfuse():
    """Lazy load Langfuse v4 client."""
    global _langfuse_client
    if _langfuse_client is None:
        try:
            from langfuse import Langfuse

            _langfuse_client = Langfuse(
                public_key=os.getenv("LANGFUSE_PUBLIC_KEY", ""),
                secret_key=os.getenv("LANGFUSE_SECRET_KEY", ""),
                host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
            )
        except ImportError:
            logger.warning("Langfuse not installed")
            return None
        except Exception as e:
            logger.warning(f"Failed to initialize Langfuse: {e}")
            return None
    return _langfuse_client


@dataclass
class TrainingCostEstimate:
    """Estimated costs for a training run."""

    total_tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    model_name: str = ""
    training_steps: int = 0
    epochs: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_tokens": self.total_tokens,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "estimated_cost_usd": round(self.estimated_cost_usd, 4),
            "model_name": self.model_name,
            "training_steps": self.training_steps,
            "epochs": self.epochs,
        }


# Cost estimates per 1K tokens (approximate)
MODEL_COSTS = {
    "gemini-4-carbon-aistudio": {"input": 0.00125, "output": 0.005},
    "gemini-4-neon-aistudio": {"input": 0.00015, "output": 0.0006},
    "gemini-4-hydrogen-aistudio": {"input": 0.000075, "output": 0.0003},
    "gemini-3.5-flash-aistudio": {"input": 0.00015, "output": 0.0006},
    "gemini-2.0-flash": {"input": 0.0001, "output": 0.0004},  # Deprecated legacy key
    "gemini-2.5-flash": {"input": 0.00015, "output": 0.0006},  # Deprecated legacy key
    "gemini-2.5-pro": {"input": 0.00125, "output": 0.005},  # Deprecated legacy key
    "claude-sonnet": {"input": 0.003, "output": 0.015},
    "claude-haiku": {"input": 0.00025, "output": 0.00125},
    "gpt-4o": {"input": 0.005, "output": 0.015},  # Deprecated legacy key
    "gemma-4-26b-a4b": {"input": 0.0, "output": 0.0},  # Local model (Unsloth Studio :8888)
    "gemma-4-e4b-vision": {"input": 0.0, "output": 0.0},  # Local model
    "olmocr2": {"input": 0.0, "output": 0.0},  # Local model
}


class LangfuseTrainingCallback(TrainerCallback):
    """
    Langfuse v4 OpenTelemetry-native callback for training cost & metric tracking.

    Uses `start_as_current_observation` + `create_score` (Langfuse Python SDK v4).
    """

    def __init__(
        self,
        model_name: str = "gemma-4-e4b-vision",
        project_name: str = "oideachas-training",
        log_every_n_steps: int = 100,
        log_generations: bool = True,
    ):
        self.model_name = model_name
        self.project_name = project_name
        self.log_every_n_steps = log_every_n_steps
        self.log_generations = log_generations

        self._root_observation: Any = None
        self._trace_id: str | None = None
        self._session_id: str | None = None
        self._cost_estimate = TrainingCostEstimate(model_name=model_name)
        self._start_time: datetime | None = None

    def on_train_begin(
        self,
        args: TrainingArguments,
        state: TrainerState,
        control: TrainerControl,
        **kwargs,
    ) -> None:
        """Called at the start of training."""
        langfuse = _get_langfuse()
        if langfuse is None:
            return

        self._start_time = datetime.now()
        self._session_id = f"training_{self._start_time.strftime('%Y%m%d_%H%M%S')}"

        try:
            with langfuse.start_as_current_observation(
                name=f"training_{self.model_name}",
                as_type="span",
                metadata={
                    "session_id": self._session_id,
                    "model_name": self.model_name,
                    "project": self.project_name,
                    "training_started": self._start_time.isoformat(),
                    "max_steps": getattr(state, "max_steps", None),
                    "num_train_epochs": getattr(args, "num_train_epochs", None),
                    "per_device_train_batch_size": getattr(args, "per_device_train_batch_size", 1),
                    "gradient_accumulation_steps": getattr(args, "gradient_accumulation_steps", 1),
                    "tags": ["training", "celtic-education", self.model_name],
                },
                end_on_exit=False,
            ) as obs:
                self._root_observation = obs
                self._trace_id = getattr(obs, "trace_id", None) or getattr(obs, "id", None)
            logger.info(f"Langfuse v4 training observation started: {self._session_id}")
        except Exception as e:
            logger.warning(f"Failed to start Langfuse v4 observation: {e}")

    def on_log(
        self,
        args: TrainingArguments,
        state: TrainerState,
        control: TrainerControl,
        logs: dict[str, float] | None = None,
        **kwargs,
    ) -> None:
        """Called when logging metrics."""
        if logs is None or self._root_observation is None:
            return

        langfuse = _get_langfuse()
        if langfuse is None:
            return

        if state.global_step % self.log_every_n_steps != 0:
            return

        try:
            numeric_logs = {k: v for k, v in logs.items() if isinstance(v, (int, float))}
            trace_ctx: Any = {"trace_id": self._trace_id} if self._trace_id else None
            with langfuse.start_as_current_observation(
                name=f"step_{state.global_step}",
                as_type="span",
                trace_context=trace_ctx,
                metadata={
                    "step": state.global_step,
                    "epoch": getattr(state, "epoch", None),
                    **numeric_logs,
                },
            ) as span:
                update_fn = getattr(span, "update", None)
                if callable(update_fn) and numeric_logs:
                    update_fn(metadata=numeric_logs)

            batch_size = int(getattr(args, "per_device_train_batch_size", 1) or 1)
            batch_tokens = batch_size * 512
            self._cost_estimate.total_tokens += batch_tokens
            self._cost_estimate.prompt_tokens += batch_tokens
            self._cost_estimate.training_steps = state.global_step
        except Exception as e:
            logger.warning(f"Failed to log to Langfuse: {e}")

    def on_evaluate(
        self,
        args: TrainingArguments,
        state: TrainerState,
        control: TrainerControl,
        metrics: dict[str, float] | None = None,
        **kwargs,
    ) -> None:
        """Called after evaluation."""
        if metrics is None or self._root_observation is None:
            return

        langfuse = _get_langfuse()
        if langfuse is None:
            return

        try:
            trace_ctx: Any = {"trace_id": self._trace_id} if self._trace_id else None
            with langfuse.start_as_current_observation(
                name=f"eval_step_{state.global_step}",
                as_type="span",
                trace_context=trace_ctx,
                metadata={
                    "type": "evaluation",
                    "step": state.global_step,
                    "metrics": metrics,
                },
            ):
                pass

            if "eval_loss" in metrics:
                langfuse.create_score(
                    trace_id=self._trace_id,
                    session_id=self._session_id,
                    name="eval_loss",
                    value=float(metrics["eval_loss"]),
                )

            if "eval_cer" in metrics:
                langfuse.create_score(
                    trace_id=self._trace_id,
                    session_id=self._session_id,
                    name="character_error_rate",
                    value=float(metrics["eval_cer"]),
                )
        except Exception as e:
            logger.warning(f"Failed to log evaluation to Langfuse: {e}")

    def on_train_end(
        self,
        args: TrainingArguments,
        state: TrainerState,
        control: TrainerControl,
        **kwargs,
    ) -> None:
        """Called at end of training."""
        if self._root_observation is None:
            return

        langfuse = _get_langfuse()
        if langfuse is None:
            return

        self._cost_estimate.epochs = getattr(state, "epoch", 0.0) or 0.0
        self._cost_estimate.training_steps = state.global_step

        model_costs = MODEL_COSTS.get(self.model_name, {"input": 0.0, "output": 0.0})
        self._cost_estimate.estimated_cost_usd = (
            (self._cost_estimate.prompt_tokens / 1000) * model_costs["input"]
            + (self._cost_estimate.completion_tokens / 1000) * model_costs["output"]
        )

        try:
            best_metric = getattr(state, "best_metric", None)
            update_fn = getattr(self._root_observation, "update", None)
            if callable(update_fn):
                update_fn(
                    metadata={
                        "training_completed": datetime.now().isoformat(),
                        "total_steps": state.global_step,
                        "final_epoch": getattr(state, "epoch", None),
                        "best_metric": best_metric,
                        "cost_estimate": self._cost_estimate.to_dict(),
                    }
                )
            end_fn = getattr(self._root_observation, "end", None)
            if callable(end_fn):
                end_fn()

            if best_metric is not None:
                langfuse.create_score(
                    trace_id=self._trace_id,
                    session_id=self._session_id,
                    name="best_metric",
                    value=float(best_metric),
                )

            langfuse.create_score(
                trace_id=self._trace_id,
                session_id=self._session_id,
                name="estimated_cost_usd",
                value=float(self._cost_estimate.estimated_cost_usd),
            )

            langfuse.flush()
            logger.info(
                f"Training complete. Estimated cost: ${self._cost_estimate.estimated_cost_usd:.4f}"
            )
        except Exception as e:
            logger.warning(f"Failed to finalize Langfuse v4 observation: {e}")


class LangfuseGenerationCallback(TrainerCallback):
    """
    Langfuse v4 callback for logging LLM generations during inference/evaluation.

    Uses `start_as_current_observation(as_type='generation')` + `create_score`.
    """

    def __init__(
        self,
        model_name: str = "gemini-4-neon-aistudio",
        session_id: str | None = None,
    ):
        self.model_name = model_name
        self.session_id = session_id or f"inference_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self._generations: list[dict[str, Any]] = []

    def log_generation(
        self,
        prompt: str,
        response: str,
        latency_ms: float,
        token_usage: dict[str, int] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Log a single generation to Langfuse v4."""
        langfuse = _get_langfuse()
        if langfuse is None:
            return

        try:
            usage_details: dict[str, int] | None = None
            if token_usage:
                usage_details = {
                    "input": int(token_usage.get("prompt_tokens", token_usage.get("input", 0))),
                    "output": int(token_usage.get("completion_tokens", token_usage.get("output", 0))),
                }

            model_costs = MODEL_COSTS.get(self.model_name, {"input": 0.001, "output": 0.002})
            cost = 0.0
            if token_usage:
                cost = (
                    (token_usage.get("prompt_tokens", 0) / 1000) * model_costs["input"]
                    + (token_usage.get("completion_tokens", 0) / 1000) * model_costs["output"]
                )

            with langfuse.start_as_current_observation(
                name=f"generation_{self.model_name}",
                as_type="generation",
                model=self.model_name,
                input=prompt,
                output=response,
                usage_details=usage_details,
                metadata={
                    "session_id": self.session_id,
                    "latency_ms": latency_ms,
                    "tags": ["generation", "celtic-education"],
                    **(metadata or {}),
                },
            ) as gen_obs:
                trace_id = getattr(gen_obs, "trace_id", None) or getattr(gen_obs, "id", None)

            if token_usage:
                langfuse.create_score(
                    trace_id=trace_id,
                    session_id=self.session_id,
                    name="cost_usd",
                    value=float(cost),
                )

            langfuse.flush()

            self._generations.append(
                {
                    "prompt": prompt[:100],
                    "response": response[:100],
                    "latency_ms": latency_ms,
                    "cost_estimate": cost,
                }
            )
        except Exception as e:
            logger.warning(f"Failed to log generation: {e}")

    def get_session_summary(self) -> dict[str, Any]:
        """Get summary of all generations in this session."""
        if not self._generations:
            return {"count": 0, "total_latency_ms": 0, "total_cost": 0}

        total_latency = sum(g["latency_ms"] for g in self._generations)
        total_cost = sum(g.get("cost_estimate", 0) for g in self._generations)

        return {
            "count": len(self._generations),
            "total_latency_ms": total_latency,
            "avg_latency_ms": total_latency / len(self._generations),
            "total_cost": total_cost,
        }
