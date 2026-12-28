# CIANCHOSAINT — Differential Privacy & Budget Accounting for Federated Analytics.
#
# Provides L2 norm clipping, calibrated Gaussian DP noise injection, and a
# conservative cumulative (epsilon, delta) PrivacyBudgetAccountant that halts
# queries or training rounds when an agency's statutory ceiling is reached.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Differential privacy primitives and cumulative budget accounting."""

from __future__ import annotations

import math
import threading
from dataclasses import dataclass

import numpy as np


class PrivacyBudgetExhaustedError(PermissionError):
    """Raised when a Datasite's cumulative epsilon privacy budget is exhausted."""


def clip_l2_norm(vector: np.ndarray, max_norm: float) -> np.ndarray:
    """Clip `vector` to maximum Euclidean L2 norm `max_norm`."""
    if max_norm <= 0.0:
        raise ValueError(f"max_norm must be > 0, got {max_norm}")
    arr = np.asarray(vector, dtype=np.float64)
    norm = float(np.linalg.norm(arr))
    if norm <= max_norm or norm == 0.0:
        return arr.copy()
    return arr * (max_norm / norm)


def add_gaussian_dp_noise(
    vector: np.ndarray,
    *,
    max_norm: float,
    noise_multiplier: float,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Clip `vector` to `max_norm` and add calibrated Gaussian noise N(0, (sigma * C)^2 I)."""
    if noise_multiplier < 0.0:
        raise ValueError(f"noise_multiplier must be >= 0, got {noise_multiplier}")
    clipped = clip_l2_norm(vector, max_norm)
    if noise_multiplier == 0.0:
        return clipped
    generator = rng if rng is not None else np.random.default_rng()
    sigma = float(noise_multiplier) * float(max_norm)
    noise = generator.normal(loc=0.0, scale=sigma, size=clipped.shape)
    return clipped + noise


def compute_gaussian_epsilon(
    *,
    noise_multiplier: float,
    delta: float = 1e-5,
) -> float:
    """Conservative single-step Gaussian mechanism epsilon bound for (epsilon, delta)-DP."""
    if noise_multiplier <= 0.0:
        return float("inf")
    if not (0.0 < delta < 1.0):
        raise ValueError(f"delta must be in (0, 1), got {delta}")
    # Classical analytical Gaussian bound: sqrt(2 * ln(1.25 / delta)) / sigma
    return math.sqrt(2.0 * math.log(1.25 / delta)) / float(noise_multiplier)


@dataclass(frozen=True)
class PrivacyLedgerEntry:
    """Single privacy-budget debit record."""

    datasite_id: str
    asset_id: str
    operation: str
    epsilon_spent: float
    delta_spent: float
    cumulative_epsilon: float


class PrivacyBudgetAccountant:
    """Tracks cumulative (epsilon, delta) expenditure per `(datasite_id, asset_id)`."""

    def __init__(self, *, max_epsilon: float = 10.0, default_delta: float = 1e-5) -> None:
        if max_epsilon <= 0.0:
            raise ValueError(f"max_epsilon must be > 0, got {max_epsilon}")
        if not (0.0 < default_delta < 1.0):
            raise ValueError(f"default_delta must be in (0, 1), got {default_delta}")
        self.max_epsilon = float(max_epsilon)
        self.default_delta = float(default_delta)
        self._spent: dict[tuple[str, str], float] = {}
        self._history: list[PrivacyLedgerEntry] = []
        self._lock = threading.Lock()

    def spent(self, datasite_id: str, asset_id: str) -> float:
        key = (datasite_id.strip().lower(), asset_id.strip())
        with self._lock:
            return self._spent.get(key, 0.0)

    def remaining(self, datasite_id: str, asset_id: str) -> float:
        return max(0.0, self.max_epsilon - self.spent(datasite_id, asset_id))

    def charge(
        self,
        *,
        datasite_id: str,
        asset_id: str,
        epsilon: float,
        delta: float | None = None,
        operation: str = "fl_round",
    ) -> PrivacyLedgerEntry:
        """Charge epsilon against `(datasite_id, asset_id)`; fail closed if cap exceeded."""
        if epsilon < 0.0:
            raise ValueError(f"epsilon must be >= 0, got {epsilon}")
        d = self.default_delta if delta is None else float(delta)
        key = (datasite_id.strip().lower(), asset_id.strip())
        with self._lock:
            current = self._spent.get(key, 0.0)
            projected = current + float(epsilon)
            if projected > self.max_epsilon + 1e-12:
                raise PrivacyBudgetExhaustedError(
                    f"Privacy budget exhausted for datasite={key[0]!r}, asset={key[1]!r}: "
                    f"current={current:.4f}, requested={epsilon:.4f}, max_epsilon={self.max_epsilon:.4f}"
                )
            self._spent[key] = projected
            entry = PrivacyLedgerEntry(
                datasite_id=key[0],
                asset_id=key[1],
                operation=operation,
                epsilon_spent=float(epsilon),
                delta_spent=d,
                cumulative_epsilon=round(projected, 6),
            )
            self._history.append(entry)
            return entry

    def summary(self) -> dict[str, object]:
        with self._lock:
            return {
                "max_epsilon": self.max_epsilon,
                "default_delta": self.default_delta,
                "per_datasite_asset": {
                    f"{ds}:{asset}": round(val, 6) for (ds, asset), val in sorted(self._spent.items())
                },
                "entries": len(self._history),
            }
