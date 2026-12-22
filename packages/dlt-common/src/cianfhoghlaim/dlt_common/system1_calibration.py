"""Multilingual Celtic & Cascade Calibration Harness for System-1 Decision Models.

Pure NumPy/SciPy (with optional pandas/RunLineageRecorder integration) so unit
tests run offline without Colab, GPU, or network credentials, while Colab
notebooks 07 and 08 can import the exact same functions directly.

Implements the calibration methodology from the Cianfhoghlaim System-1 blueprint:
  - Multiclass Brier Score
  - Equal-Mass Quantile Expected Calibration Error (ECE) — avoids empty-bin
    variance on smaller Manx (`gv`) and Cornish (`kw`) slices
  - Per-language post-hoc temperature scaling (`T_lang`) via bounded NLL
    minimization (`scipy.optimize.minimize_scalar` in `[0.35, 4.0]`)
  - Cross-lingual decision flip rate on official parallel pairs (EN-GA, EN-CY)
  - 96%-accuracy auto-accept probability cutoff (`tau_for_96pct_acc`) and
    per-language confusion matrices
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import minimize_scalar


def compute_brier_and_equal_mass_ece(
    probs: np.ndarray,
    y_true: np.ndarray,
    n_bins: int = 10,
) -> dict[str, float]:
    """Compute accuracy, multiclass Brier score, and equal-mass quantile ECE.

    Args:
        probs: Array of shape ``(N, K)`` whose rows are probabilities summing to 1.
        y_true: Integer class indices of shape ``(N,)`` in ``0..K-1``.
        n_bins: Target number of equal-mass quantile bins (automatically reduced
            for small slices so every bin holds roughly >= 10 items, or 1 bin
            when ``N < 10``).
    """
    probs_arr = np.asarray(probs, dtype=float)
    y_arr = np.asarray(y_true, dtype=int)
    if probs_arr.ndim != 2:
        raise ValueError(f"Expected 2D probs array (N, K), got shape {probs_arr.shape}")
    n, k = probs_arr.shape
    if n == 0:
        raise ValueError("Cannot compute calibration metrics on empty input.")
    if y_arr.shape != (n,):
        raise ValueError(f"Shape mismatch: probs has {n} rows, y_true has {y_arr.shape}")

    row_sums = np.sum(probs_arr, axis=1, keepdims=True)
    probs_norm = np.where(row_sums > 0.0, probs_arr / np.maximum(row_sums, 1e-12), 1.0 / k)

    y_onehot = np.eye(k, dtype=float)[y_arr]
    brier = float(np.mean(np.sum((probs_norm - y_onehot) ** 2, axis=1)))

    y_pred = np.argmax(probs_norm, axis=1)
    p_max = np.max(probs_norm, axis=1)
    correct = (y_pred == y_arr).astype(float)
    accuracy = float(np.mean(correct))

    order = np.argsort(p_max)
    effective_bins = min(max(1, int(n_bins)), max(1, n // 10))
    bins = np.array_split(order, effective_bins)
    ece = 0.0
    for idx in bins:
        if len(idx) == 0:
            continue
        ece += (len(idx) / n) * abs(float(np.mean(correct[idx])) - float(np.mean(p_max[idx])))

    return {
        "accuracy": accuracy,
        "brier_score": brier,
        "ece_equal_mass": float(ece),
    }


def apply_temperature(probs: np.ndarray, temp: float) -> np.ndarray:
    """Apply post-hoc temperature scaling ``softmax(log(p) / T)`` row-wise."""
    if temp <= 0.0:
        raise ValueError(f"Temperature must be > 0, got {temp}")
    probs_arr = np.asarray(probs, dtype=float)
    scaled = np.log(np.clip(probs_arr, 1e-9, 1.0)) / float(temp)
    scaled -= np.max(scaled, axis=1, keepdims=True)
    exp_s = np.exp(scaled)
    return exp_s / np.sum(exp_s, axis=1, keepdims=True)


def fit_optimal_language_temperature(
    probs: np.ndarray,
    y_true: np.ndarray,
    bounds: tuple[float, float] = (0.35, 4.0),
) -> float:
    """Fit post-hoc temperature scalar ``T_lang`` minimizing held-out NLL."""
    probs_arr = np.asarray(probs, dtype=float)
    y_arr = np.asarray(y_true, dtype=int)
    if probs_arr.ndim != 2 or len(y_arr) != probs_arr.shape[0] or len(y_arr) == 0:
        raise ValueError("probs must be non-empty (N, K) matching y_true (N,).")

    log_p = np.log(np.clip(probs_arr, 1e-9, 1.0))
    row_idx = np.arange(len(y_arr))

    def _nll(temp: float) -> float:
        scaled = log_p / temp
        scaled -= np.max(scaled, axis=1, keepdims=True)
        exp_s = np.exp(scaled)
        sm = exp_s / np.sum(exp_s, axis=1, keepdims=True)
        return float(-np.mean(np.log(np.clip(sm[row_idx, y_arr], 1e-12, 1.0))))

    res = minimize_scalar(_nll, bounds=bounds, method="bounded")
    return round(float(res.x), 4)


def compute_cross_lingual_flip_rate(
    en_preds: list[Any] | np.ndarray,
    celtic_preds: list[Any] | np.ndarray,
    pair_ids: list[str] | np.ndarray,
) -> dict[str, Any]:
    """Measure how often a Celtic edition disagrees with its parallel English source.

    Returns ``n_pairs``, ``n_flips``, ``flip_rate``, and ``flipped_pair_ids``.
    """
    en_arr = list(en_preds)
    ce_arr = list(celtic_preds)
    ids = [str(p) for p in pair_ids]
    if not (len(en_arr) == len(ce_arr) == len(ids)):
        raise ValueError("en_preds, celtic_preds, and pair_ids must have equal length.")
    if not ids:
        return {"n_pairs": 0, "n_flips": 0, "flip_rate": 0.0, "flipped_pair_ids": []}

    flipped = [pid for pid, en_p, ce_p in zip(ids, en_arr, ce_arr, strict=True) if en_p != ce_p]
    return {
        "n_pairs": len(ids),
        "n_flips": len(flipped),
        "flip_rate": round(len(flipped) / len(ids), 4),
        "flipped_pair_ids": flipped,
    }


def _confusion_matrix_np(y_true: np.ndarray, y_pred: np.ndarray, num_classes: int) -> np.ndarray:
    """Dependency-free multiclass confusion matrix (matches sklearn layout)."""
    cm = np.zeros((num_classes, num_classes), dtype=int)
    for t, p in zip(y_true, y_pred, strict=True):
        if 0 <= t < num_classes and 0 <= p < num_classes:
            cm[int(t), int(p)] += 1
    return cm


def evaluate_celtic_and_cascade_suite(
    eval_df: Any,
    label_names: list[str],
    target_kept_accuracy: float = 0.96,
    min_split_size: int = 15,
    n_bins: int = 10,
) -> tuple[Any, dict[str, np.ndarray]]:
    """Evaluate per-(model, iso_lang) calibration, ``T_lang``, cutoffs & confusion matrices.

    Expects ``eval_df`` (a ``pandas.DataFrame``) with columns:
      ``['model_name', 'iso_lang', 'pair_id', 'y_true', 'probs_vector', 'split']``
      where ``split`` is in ``{'cal', 'test'}``.
    """
    import pandas as pd

    required = {"model_name", "iso_lang", "y_true", "probs_vector", "split"}
    missing = required - set(eval_df.columns)
    if missing:
        raise ValueError(f"eval_df missing required columns: {sorted(missing)}")

    rows: list[dict[str, Any]] = []
    conf_matrices: dict[str, np.ndarray] = {}
    num_classes = len(label_names)

    for (model_name, lang), grp in eval_df.groupby(["model_name", "iso_lang"]):
        cal = grp[grp["split"] == "cal"]
        test = grp[grp["split"] == "test"]
        if len(cal) < min_split_size or len(test) < min_split_size:
            continue

        cal_probs = np.vstack(cal["probs_vector"].to_numpy())
        test_probs = np.vstack(test["probs_vector"].to_numpy())
        y_cal = cal["y_true"].to_numpy(dtype=int)
        y_test = test["y_true"].to_numpy(dtype=int)

        raw_metrics = compute_brier_and_equal_mass_ece(test_probs, y_test, n_bins=n_bins)
        t_opt = fit_optimal_language_temperature(cal_probs, y_cal)
        cal_test_probs = apply_temperature(test_probs, t_opt)
        post_metrics = compute_brier_and_equal_mass_ece(cal_test_probs, y_test, n_bins=n_bins)

        p_top = np.max(cal_test_probs, axis=1)
        y_pred = np.argmax(cal_test_probs, axis=1)

        min_keep = min(10, len(test))
        recommended_cutoff = 0.99
        auto_coverage = 0.0
        for tau in np.linspace(0.50, 0.98, 49):
            keep_mask = p_top >= tau
            if int(keep_mask.sum()) >= min_keep and float(np.mean(y_pred[keep_mask] == y_test[keep_mask])) >= target_kept_accuracy:
                recommended_cutoff = round(float(tau), 2)
                auto_coverage = round(float(np.mean(keep_mask)), 3)
                break

        conf_matrices[f"{model_name}:{lang}"] = _confusion_matrix_np(y_test, y_pred, num_classes)

        rows.append(
            {
                "model": str(model_name),
                "iso_lang": str(lang),
                "n_test": int(len(test)),
                "acc": round(post_metrics["accuracy"], 4),
                "ece_raw": round(raw_metrics["ece_equal_mass"], 4),
                "ece_calibrated": round(post_metrics["ece_equal_mass"], 4),
                "brier_calibrated": round(post_metrics["brier_score"], 4),
                "T_lang_opt": t_opt,
                "tau_for_96pct_acc": recommended_cutoff,
                "auto_keep_coverage": auto_coverage,
            }
        )

    out_cols = [
        "model",
        "iso_lang",
        "n_test",
        "acc",
        "ece_raw",
        "ece_calibrated",
        "brier_calibrated",
        "T_lang_opt",
        "tau_for_96pct_acc",
        "auto_keep_coverage",
    ]
    if not rows:
        return pd.DataFrame(columns=out_cols), conf_matrices
    return pd.DataFrame(rows).sort_values(["iso_lang", "ece_calibrated"]).reset_index(drop=True), conf_matrices


def record_calibration_runs_to_lineage(
    results_df: Any,
    *,
    lineage_db_path: Path | None = None,
    ece_threshold: float = 0.10,
    evaluator_kind: str = "system1_celtic_calibration",
) -> list[str]:
    """Persist per-(model, iso_lang) calibration rows via ``RunLineageRecorder``."""
    from observability.run_lineage import RunLineageRecorder

    recorder = RunLineageRecorder(db_path=lineage_db_path)
    eval_ids: list[str] = []
    for row in results_df.to_dict(orient="records"):
        ece_cal = float(row["ece_calibrated"])
        composite = round(max(0.0, 1.0 - ece_cal), 4)
        passed = ece_cal <= ece_threshold
        eval_id = recorder.record_evaluation(
            evaluator_kind=evaluator_kind,
            target_asset=f"system1.{row['model']}.{row['iso_lang']}",
            sample_count=int(row["n_test"]),
            composite_score=composite,
            threshold=round(1.0 - ece_threshold, 4),
            passed=passed,
            faithfulness=float(row["acc"]),
            answer_relevancy=round(max(0.0, 1.0 - float(row["brier_calibrated"])), 4),
            context_precision=float(row["auto_keep_coverage"]),
        )
        eval_ids.append(eval_id)
    return eval_ids


__all__ = [
    "apply_temperature",
    "compute_brier_and_equal_mass_ece",
    "compute_cross_lingual_flip_rate",
    "evaluate_celtic_and_cascade_suite",
    "fit_optimal_language_temperature",
    "record_calibration_runs_to_lineage",
]
