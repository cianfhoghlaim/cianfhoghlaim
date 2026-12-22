"""Pure offline unit tests for System-1 Celtic calibration harness."""

from __future__ import annotations

import math

import duckdb
import numpy as np
import pandas as pd
import pytest

from cianfhoghlaim.dlt_common.system1_calibration import (
    apply_temperature,
    compute_brier_and_equal_mass_ece,
    compute_cross_lingual_flip_rate,
    evaluate_celtic_and_cascade_suite,
    fit_optimal_language_temperature,
    record_calibration_runs_to_lineage,
)


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exp_l = np.exp(shifted)
    return exp_l / np.sum(exp_l, axis=1, keepdims=True)


def test_small_slice_equal_mass_ece_no_nan() -> None:
    rng = np.random.default_rng(42)
    n, k = 25, 4
    logits = rng.normal(0.0, 1.0, size=(n, k))
    probs = _softmax(logits)
    y_true = rng.integers(0, k, size=n)

    metrics = compute_brier_and_equal_mass_ece(probs, y_true, n_bins=10)
    assert set(metrics.keys()) == {"accuracy", "brier_score", "ece_equal_mass"}
    for val in metrics.values():
        assert math.isfinite(val)
    assert 0.0 <= metrics["accuracy"] <= 1.0
    assert 0.0 <= metrics["brier_score"] <= 2.0
    assert 0.0 <= metrics["ece_equal_mass"] <= 1.0


def test_temperature_recovery_reduces_ece_on_overconfident_logits() -> None:
    rng = np.random.default_rng(7)
    n_cal, n_test, k = 300, 300, 3
    true_temp = 2.0

    def _sample(n: int) -> tuple[np.ndarray, np.ndarray]:
        logits = rng.normal(0.0, 1.4, size=(n, k))
        true_probs = _softmax(logits / true_temp)
        y = np.array([rng.choice(k, p=p) for p in true_probs], dtype=int)
        overconf_probs = _softmax(logits)
        return overconf_probs, y

    cal_probs, y_cal = _sample(n_cal)
    test_probs, y_test = _sample(n_test)

    raw_metrics = compute_brier_and_equal_mass_ece(test_probs, y_test, n_bins=10)
    t_opt = fit_optimal_language_temperature(cal_probs, y_cal)
    assert 1.4 <= t_opt <= 2.8, f"Expected T_opt near {true_temp}, got {t_opt}"

    calibrated = apply_temperature(test_probs, t_opt)
    post_metrics = compute_brier_and_equal_mass_ece(calibrated, y_test, n_bins=10)
    assert post_metrics["ece_equal_mass"] < raw_metrics["ece_equal_mass"]
    assert post_metrics["brier_score"] < raw_metrics["brier_score"]


def test_compute_cross_lingual_flip_rate() -> None:
    res = compute_cross_lingual_flip_rate(
        en_preds=["oral_aural", "reading_literature", "writing_register", "oral_aural"],
        celtic_preds=["oral_aural", "writing_register", "writing_register", "oral_aural"],
        pair_ids=["p1", "p2", "p3", "p4"],
    )
    assert res["n_pairs"] == 4
    assert res["n_flips"] == 1
    assert res["flip_rate"] == pytest.approx(0.25)
    assert res["flipped_pair_ids"] == ["p2"]

    empty = compute_cross_lingual_flip_rate([], [], [])
    assert empty["n_pairs"] == 0
    assert empty["flip_rate"] == 0.0


def test_evaluate_celtic_and_cascade_suite_schema_and_lineage(tmp_path) -> None:
    rng = np.random.default_rng(123)
    labels = ["oral_aural", "reading_literature", "writing_register"]
    k = len(labels)
    records = []
    for lang, noise in [("ga", 0.3), ("kw", 0.9)]:
        for split in ("cal", "test"):
            for i in range(40):
                y = i % k
                logits = rng.normal(0.0, noise, size=k)
                logits[y] += 2.6 if lang == "ga" else 1.4
                p = _softmax(logits[None, :])[0]
                records.append(
                    {
                        "model_name": "jev-1.16.0",
                        "iso_lang": lang,
                        "pair_id": f"{lang}_{split}_{i}",
                        "y_true": y,
                        "probs_vector": p,
                        "split": split,
                    }
                )
    df = pd.DataFrame(records)
    results_df, cms = evaluate_celtic_and_cascade_suite(df, label_names=labels, target_kept_accuracy=0.96)

    expected_cols = [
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
    assert list(results_df.columns) == expected_cols
    assert set(results_df["iso_lang"]) == {"ga", "kw"}
    assert "jev-1.16.0:ga" in cms and cms["jev-1.16.0:ga"].shape == (3, 3)
    assert "jev-1.16.0:kw" in cms and cms["jev-1.16.0:kw"].shape == (3, 3)
    assert (results_df["tau_for_96pct_acc"].between(0.50, 0.99)).all()

    db = tmp_path / "lineage.duckdb"
    eval_ids = record_calibration_runs_to_lineage(results_df, lineage_db_path=db, ece_threshold=0.25)
    assert len(eval_ids) == 2

    con = duckdb.connect(str(db), read_only=True)
    try:
        rows = con.execute("SELECT target_asset, sample_count FROM observability.evaluation_runs").fetchall()
    finally:
        con.close()
    assert len(rows) == 2
