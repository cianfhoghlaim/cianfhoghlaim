"""Canonical 4-metric RAGAS scorer for the meaisinfhoghlaim evaluation harness.

Per the 2026-08-15 meaisinfhoghlaim-ireland-england-roadmap (Plan 1).

The 4 canonical metrics:
  - faithfulness      (the answer is grounded in the retrieved context)
  - answer_relevancy  (the answer addresses the question)
  - context_precision (the retrieved context is relevant)
  - context_recall    (the retrieved context covers the ground truth)

Plus the composite RAGAS score (the mean of the 4 metrics).

Graceful degradation: when the ``ragas`` package is not installed,
``RAGAS_AVAILABLE = False`` and ``compute_ragas_metrics`` falls back to
a deterministic synthetic scorer (Jaccard token-overlap) so the pipeline
can run end-to-end in dev/CI without the heavy ML dependencies.
"""

from __future__ import annotations

import logging
import os
import warnings
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from observability.run_lineage import RunLineageRecorder

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class RagasFourMetricScore:
    """The canonical 4-metric RAGAS score for a single cohort evaluation.

    All metric values are in [0.0, 1.0]. The composite is the arithmetic
    mean of the 4 metrics. The BIEP v3 faithfulness gate threshold
    (locked 2026-08-15) is 0.95 -- ``passed_threshold = (faithfulness >= 0.95)``.
    """

    faithfulness: float
    answer_relevancy: float
    context_precision: float
    context_recall: float
    composite: float = field(init=False)

    def __post_init__(self) -> None:
        for name in ("faithfulness", "answer_relevancy", "context_precision", "context_recall"):
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(
                    f"RagasFourMetricScore.{name} must be in [0.0, 1.0]; got {value}"
                )
        object.__setattr__(
            self,
            "composite",
            round(
                (
                    self.faithfulness
                    + self.answer_relevancy
                    + self.context_precision
                    + self.context_recall
                )
                / 4.0,
                4,
            ),
        )

    def passed_threshold(self, threshold: float = 0.95) -> bool:
        """The BIEP v3 gate check: ``faithfulness >= threshold``."""
        return self.faithfulness >= threshold

    @classmethod
    def zero(cls) -> RagasFourMetricScore:
        """The canonical zero score (used for failure cases)."""
        return cls(
            faithfulness=0.0,
            answer_relevancy=0.0,
            context_precision=0.0,
            context_recall=0.0,
        )

    def summary(self) -> dict[str, float]:
        return {
            "faithfulness": self.faithfulness,
            "answer_relevancy": self.answer_relevancy,
            "context_precision": self.context_precision,
            "context_recall": self.context_recall,
            "composite": self.composite,
            "passed_threshold": self.passed_threshold(),
        }


# Try to import the real RAGAS >= 0.4 metric classes (with safe legacy fallback);
# fall back to deterministic synthetic scorer if ragas is not installed.
with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    try:
        from ragas import EvaluationDataset, SingleTurnSample  # type: ignore[import-not-found]
        from ragas import evaluate as _r_evaluate
        from ragas.metrics import (  # type: ignore[import-not-found]
            Faithfulness,
            LLMContextPrecisionWithoutReference,
            ResponseRelevancy,
        )

        RAGAS_AVAILABLE = True
    except ImportError:
        try:
            from ragas import evaluate as _r_evaluate  # type: ignore[import-not-found]
            from ragas.metrics.collections import (  # type: ignore[import-not-found]
                AnswerRelevancy as ResponseRelevancy,
            )
            from ragas.metrics.collections import (
                ContextPrecisionWithoutReference as LLMContextPrecisionWithoutReference,
            )
            from ragas.metrics.collections import (
                Faithfulness,
            )

            EvaluationDataset = None  # type: ignore[assignment]
            SingleTurnSample = None  # type: ignore[assignment]
            RAGAS_AVAILABLE = True
        except ImportError:
            try:
                from ragas import evaluate as _r_evaluate  # type: ignore[import-not-found]
                from ragas.metrics import (  # type: ignore[import-not-found]
                    answer_relevancy as ResponseRelevancy,
                )
                from ragas.metrics import (
                    context_precision as LLMContextPrecisionWithoutReference,
                )
                from ragas.metrics import (
                    faithfulness as Faithfulness,
                )

                EvaluationDataset = None  # type: ignore[assignment]
                SingleTurnSample = None  # type: ignore[assignment]
                RAGAS_AVAILABLE = True
            except ImportError:
                RAGAS_AVAILABLE = False
                EvaluationDataset = None  # type: ignore[assignment]
                SingleTurnSample = None  # type: ignore[assignment]
                Faithfulness = None  # type: ignore[assignment]
                ResponseRelevancy = None  # type: ignore[assignment]
                LLMContextPrecisionWithoutReference = None  # type: ignore[assignment]
                _r_evaluate = None  # type: ignore[assignment]


def compute_ragas_metrics(
    dataset: Sequence[dict[str, Any]],
    *,
    target_asset: str = "ragas_cohort",
    threshold: float = 0.95,
    lineage_db_path: Path | str | None = None,
    record_lineage: bool = True,
) -> RagasFourMetricScore:
    """Compute the 4-metric RAGAS score for a cohort dataset and log lineage."""
    if not dataset:
        zero_score = RagasFourMetricScore.zero()
        if record_lineage:
            with suppress(Exception):
                RunLineageRecorder(
                    db_path=Path(lineage_db_path) if lineage_db_path is not None else None
                ).record_evaluation(
                    evaluator_kind="ragas",
                    target_asset=target_asset,
                    sample_count=0,
                    faithfulness=0.0,
                    answer_relevancy=0.0,
                    context_precision=0.0,
                    composite_score=0.0,
                    threshold=threshold,
                    passed=False,
                )
        return zero_score

    score: RagasFourMetricScore | None = None
    live_enabled = os.getenv("RAGAS_LIVE_EVAL", "0").lower() in {"1", "true", "yes"}

    if (
        live_enabled
        and RAGAS_AVAILABLE
        and _r_evaluate is not None
        and EvaluationDataset is not None
        and SingleTurnSample is not None
    ):
        try:
            from openai import OpenAI
            from ragas.llms import llm_factory  # type: ignore[import-not-found]

            from meaisinfhoghlaim.evaluation.ragas_biep_ensemble import _resolve_judge_model

            model_id, base_url, api_key = _resolve_judge_model()
            client = OpenAI(api_key=api_key, base_url=base_url)
            judge_llm = llm_factory(model_id, client=client)
            samples = [
                SingleTurnSample(
                    user_input=str(item.get("question", "")),
                    response=str(item.get("answer", "")),
                    retrieved_contexts=[str(c) for c in item.get("contexts", [])],
                    reference=str(item.get("ground_truth", "")),
                )
                for item in dataset
            ]
            eval_ds = EvaluationDataset(samples=samples)
            metrics = [
                Faithfulness(llm=judge_llm),
                ResponseRelevancy(llm=judge_llm),
                LLMContextPrecisionWithoutReference(llm=judge_llm),
            ]
            res = _r_evaluate(dataset=eval_ds, metrics=metrics)
            df = res.to_pandas()
            if not df.empty:
                synth = _synthetic_ragas_score(dataset)
                f_val = float(df["faithfulness"].mean()) if "faithfulness" in df else synth.faithfulness
                ar_col = "answer_relevancy" if "answer_relevancy" in df else "response_relevancy"
                ar_val = float(df[ar_col].mean()) if ar_col in df else synth.answer_relevancy
                cp_col = "llm_context_precision_without_reference"
                cp_val = float(df[cp_col].mean()) if cp_col in df else synth.context_precision
                score = RagasFourMetricScore(
                    faithfulness=round(max(0.0, min(1.0, f_val)), 4),
                    answer_relevancy=round(max(0.0, min(1.0, ar_val)), 4),
                    context_precision=round(max(0.0, min(1.0, cp_val)), 4),
                    context_recall=synth.context_recall,
                )
        except Exception as exc:
            logger.info("Live RAGAS judge unavailable; falling back to synthetic scorer (%s)", exc)

    if score is None:
        score = _synthetic_ragas_score(dataset)

    if record_lineage:
        with suppress(Exception):
            RunLineageRecorder(
                db_path=Path(lineage_db_path) if lineage_db_path is not None else None
            ).record_evaluation(
                evaluator_kind="ragas",
                target_asset=target_asset,
                sample_count=len(dataset),
                faithfulness=score.faithfulness,
                answer_relevancy=score.answer_relevancy,
                context_precision=score.context_precision,
                composite_score=score.composite,
                threshold=threshold,
                passed=score.passed_threshold(threshold),
            )

    return score


def _synthetic_ragas_score(dataset: Sequence[dict[str, Any]]) -> RagasFourMetricScore:
    """Deterministic synthetic RAGAS score (dev / CI fallback).

    Computes each metric as the average Jaccard similarity over the dataset:
      - faithfulness      = avg(jaccard(answer, context))
      - answer_relevancy  = avg(jaccard(answer, question))
      - context_precision = avg(jaccard(context, ground_truth))
      - context_recall    = avg(jaccard(ground_truth, context))
    """
    if not dataset:
        return RagasFourMetricScore.zero()

    faithfulness_vals: list[float] = []
    answer_relevancy_vals: list[float] = []
    context_precision_vals: list[float] = []
    context_recall_vals: list[float] = []

    for item in dataset:
        answer_tokens = _tokenize(item.get("answer", ""))
        context_tokens = _tokenize(" ".join(item.get("contexts", [])))
        question_tokens = _tokenize(item.get("question", ""))
        ground_truth_tokens = _tokenize(item.get("ground_truth", ""))

        if context_tokens and answer_tokens:
            faithfulness_vals.append(_jaccard(answer_tokens, context_tokens))
        if answer_tokens and question_tokens:
            answer_relevancy_vals.append(_jaccard(answer_tokens, question_tokens))
        if context_tokens and ground_truth_tokens:
            context_precision_vals.append(_jaccard(context_tokens, ground_truth_tokens))
            context_recall_vals.append(_jaccard(ground_truth_tokens, context_tokens))

    return RagasFourMetricScore(
        faithfulness=_avg(faithfulness_vals),
        answer_relevancy=_avg(answer_relevancy_vals),
        context_precision=_avg(context_precision_vals),
        context_recall=_avg(context_recall_vals),
    )


def _tokenize(text: str) -> set[str]:
    """Whitespace + case-folded tokenization."""
    return {tok for tok in (text or "").lower().split() if tok}


def _jaccard(a: set[str], b: set[str]) -> float:
    """Jaccard similarity in [0.0, 1.0]."""
    if not a or not b:
        return 0.0
    intersection = a & b
    union = a | b
    return len(intersection) / len(union)


def _avg(vals: list[float]) -> float:
    return round(sum(vals) / len(vals), 4) if vals else 0.0


__all__ = [
    "RAGAS_AVAILABLE",
    "RagasFourMetricScore",
    "compute_ragas_metrics",
]
