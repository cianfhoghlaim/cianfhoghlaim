"""Mathematical & statistical security verification primitives.

Pure-Python / NumPy / SciPy verification suite spanning six canonical applied
mathematics domains so `crypteolas`, `tuatha`, and `cianchosaint` can share
deterministic security and stability proofs without cross-`sruth` imports:

1. Modular arithmetic, primality & cryptographic byte-entropy diagnostics
2. Statistical hypothesis testing (Welch t, Wilcoxon rank-sum, Sign test,
   one-way ANOVA, Benjamini-Hochberg FDR, logistic risk, bootstrap CIs)
3. Numerical analysis (Chebyshev nodes/interpolation, Fritsch-Carlson monotone
   PCHIP curves, Newton-Raphson with empirical convergence order)
4. Nonlinear 2D ODE equilibrium stability & Hopf bifurcation distance
5. Complex-network eigenvector centrality & Sybil clique diagnostics
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import Any

import numpy as np
from scipy import stats

# ---------------------------------------------------------------------------
# 1. Modular Arithmetic, Primality & Entropy Diagnostics (Number Theory/Crypto)
# ---------------------------------------------------------------------------


def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    """Return ``(g, x, y)`` satisfying ``a*x + b*y == g == gcd(a, b)``."""
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    return old_r, old_s, old_t


def mod_inverse(a: int, m: int) -> int:
    """Return the multiplicative inverse of ``a`` modulo ``m``."""
    if m <= 0:
        raise ValueError("Modulus m must be positive")
    g, x, _ = extended_gcd(a % m, m)
    if g != 1:
        raise ValueError(f"{a} has no modular inverse modulo {m} (gcd={g})")
    return x % m


def chinese_remainder_solve(remainders: Sequence[int], moduli: Sequence[int]) -> tuple[int, int]:
    """Solve ``x ≡ r_i (mod m_i)`` for pairwise-coprime moduli; returns ``(x, M)``."""
    if not remainders or len(remainders) != len(moduli):
        raise ValueError("remainders and moduli must be non-empty sequences of equal length")
    for i in range(len(moduli)):
        if moduli[i] <= 1:
            raise ValueError("All moduli must be > 1")
        for j in range(i + 1, len(moduli)):
            if math.gcd(moduli[i], moduli[j]) != 1:
                raise ValueError(f"Moduli {moduli[i]} and {moduli[j]} are not coprime")
    total_mod = math.prod(moduli)
    acc = 0
    for r_i, m_i in zip(remainders, moduli, strict=True):
        m_other = total_mod // m_i
        inv = mod_inverse(m_other, m_i)
        acc = (acc + (r_i % m_i) * m_other * inv) % total_mod
    return acc, total_mod


def miller_rabin_primality(n: int, rounds: int = 16) -> bool:
    """Probabilistic Miller-Rabin primality test (error bound <= ``4**-rounds``)."""
    if n < 2:
        return False
    small_primes = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small_primes:
        if n == p:
            return True
        if n % p == 0:
            return False
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    # Deterministic bases for 64-bit integers when rounds <= len(bases), else extend deterministically
    bases = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53)
    for a in bases[: max(1, rounds)]:
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        composite = True
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                composite = False
                break
        if composite:
            return False
    return True


def audit_byte_entropy_and_uniformity(
    samples: Sequence[bytes],
    *,
    alpha: float = 0.01,
    min_entropy_bits_per_byte: float = 7.8,
) -> dict[str, Any]:
    """Audit cryptographic random bytes for Shannon entropy, lag-1 correlation, and χ² uniformity."""
    raw = b"".join(samples)
    if len(raw) < 256:
        raise ValueError("Provide at least 256 total bytes for a meaningful χ² uniformity audit")
    arr = np.frombuffer(raw, dtype=np.uint8)
    counts = np.bincount(arr, minlength=256).astype(np.float64)
    probs = counts / counts.sum()
    nz = probs[probs > 0]
    shannon_entropy = float(-np.sum(nz * np.log2(nz)))

    expected = np.full(256, counts.sum() / 256.0, dtype=np.float64)
    chi2_stat, p_value = stats.chisquare(counts, f_exp=expected)

    if len(arr) >= 2 and float(np.std(arr)) > 0:
        lag1_corr = float(np.corrcoef(arr[:-1].astype(np.float64), arr[1:].astype(np.float64))[0, 1])
    else:
        lag1_corr = 0.0

    passed = bool(
        shannon_entropy >= min_entropy_bits_per_byte
        and float(p_value) >= alpha
        and abs(lag1_corr) < 0.05
    )
    return {
        "sample_bytes": len(raw),
        "shannon_entropy_bits_per_byte": round(shannon_entropy, 6),
        "min_entropy_threshold": min_entropy_bits_per_byte,
        "chi2_statistic": round(float(chi2_stat), 4),
        "chi2_df": 255,
        "chi2_p_value": float(p_value),
        "alpha": alpha,
        "lag1_autocorrelation": round(lag1_corr, 6),
        "passed": passed,
    }


# ---------------------------------------------------------------------------
# 2. Statistical Security Hypothesis Testing (Welch t, Wilcoxon, ANOVA, FDR)
# ---------------------------------------------------------------------------


def verify_constant_time_resistance(
    group_match_ns: Sequence[float],
    group_mismatch_ns: Sequence[float],
    *,
    alpha: float = 0.01,
) -> dict[str, Any]:
    """Test whether match vs mismatch verification timings are statistically indistinguishable."""
    a = np.asarray(group_match_ns, dtype=np.float64)
    b = np.asarray(group_mismatch_ns, dtype=np.float64)
    if len(a) < 10 or len(b) < 10:
        raise ValueError("Need at least 10 timing samples per group")

    t_stat, t_p = stats.ttest_ind(a, b, equal_var=False)
    u_stat, u_p = stats.mannwhitneyu(a, b, alternative="two-sided")

    n_pair = min(len(a), len(b))
    diffs = a[:n_pair] - b[:n_pair]
    nz_diffs = diffs[diffs != 0]
    if len(nz_diffs) > 0:
        sign_res = stats.binomtest(int(np.sum(nz_diffs > 0)), n=len(nz_diffs), p=0.5)
        sign_p = float(sign_res.pvalue)
    else:
        sign_p = 1.0

    # Replace NaN p-values (identical constant series) with 1.0
    t_p_f = 1.0 if math.isnan(float(t_p)) else float(t_p)
    u_p_f = float(u_p)
    timing_leak_detected = bool(t_p_f < alpha and u_p_f < alpha)

    return {
        "n_match": len(a),
        "n_mismatch": len(b),
        "mean_match_ns": round(float(np.mean(a)), 3),
        "mean_mismatch_ns": round(float(np.mean(b)), 3),
        "welch_t_stat": 0.0 if math.isnan(float(t_stat)) else round(float(t_stat), 4),
        "welch_p_value": t_p_f,
        "wilcoxon_u_stat": round(float(u_stat), 4),
        "wilcoxon_p_value": u_p_f,
        "sign_test_p_value": sign_p,
        "alpha": alpha,
        "timing_leak_detected": timing_leak_detected,
        "constant_time_verified": not timing_leak_detected,
    }


def anova_and_fdr_security_audit(
    metric_groups: dict[str, Sequence[float]],
    p_values: dict[str, float],
    *,
    fdr_q: float = 0.05,
) -> dict[str, Any]:
    """Run one-way ANOVA across metric groups and Benjamini-Hochberg FDR across test p-values."""
    if len(metric_groups) < 2:
        raise ValueError("ANOVA requires at least 2 metric groups")
    arrays = [np.asarray(v, dtype=np.float64) for v in metric_groups.values()]
    f_stat, anova_p = stats.f_oneway(*arrays)
    anova_p_f = 1.0 if math.isnan(float(anova_p)) else float(anova_p)

    # Benjamini-Hochberg FDR
    items = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(items)
    bh_results: list[dict[str, Any]] = []
    max_sig_rank = 0
    for rank, (_name, pval) in enumerate(items, start=1):
        threshold = (rank / m) * fdr_q if m > 0 else fdr_q
        if pval <= threshold:
            max_sig_rank = rank
    for rank, (name, pval) in enumerate(items, start=1):
        threshold = (rank / m) * fdr_q if m > 0 else fdr_q
        bh_results.append(
            {
                "test_name": name,
                "rank": rank,
                "p_value": float(pval),
                "bh_threshold": round(threshold, 6),
                "rejected_null_anomaly": rank <= max_sig_rank,
            }
        )

    return {
        "anova_f_stat": 0.0 if math.isnan(float(f_stat)) else round(float(f_stat), 4),
        "anova_p_value": anova_p_f,
        "groups_differ_at_005": anova_p_f < 0.05,
        "fdr_q": fdr_q,
        "fdr_test_count": m,
        "fdr_flagged_anomalies": [r["test_name"] for r in bh_results if r["rejected_null_anomaly"]],
        "fdr_table": bh_results,
    }


def logistic_risk_probability(
    features: Sequence[float],
    weights: Sequence[float],
    intercept: float,
) -> float:
    """Compute calibrated logistic risk probability ``sigmoid(intercept + w · x)``."""
    if len(features) != len(weights):
        raise ValueError("features and weights must have equal length")
    z = float(intercept + sum(w * x for w, x in zip(weights, features, strict=True)))
    if z >= 0:
        ez = math.exp(-z)
        return 1.0 / (1.0 + ez)
    ez = math.exp(z)
    return ez / (1.0 + ez)


def bootstrap_confidence_interval(
    samples: Sequence[float],
    *,
    stat_fn: Callable[[np.ndarray], float] = lambda x: float(np.mean(x)),
    n_boot: int = 1000,
    ci: float = 0.95,
    seed: int = 42,
) -> dict[str, float]:
    """Non-parametric percentile bootstrap confidence interval."""
    arr = np.asarray(samples, dtype=np.float64)
    if len(arr) < 2:
        raise ValueError("Need at least 2 samples for bootstrap CI")
    rng = np.random.default_rng(seed)
    boot_stats = np.empty(n_boot, dtype=np.float64)
    for i in range(n_boot):
        resample = rng.choice(arr, size=len(arr), replace=True)
        boot_stats[i] = stat_fn(resample)
    alpha = (1.0 - ci) / 2.0
    lower = float(np.quantile(boot_stats, alpha))
    upper = float(np.quantile(boot_stats, 1.0 - alpha))
    return {
        "point_estimate": round(stat_fn(arr), 6),
        "ci_level": ci,
        "lower": round(lower, 6),
        "upper": round(upper, 6),
        "n_boot": float(n_boot),
    }


# ---------------------------------------------------------------------------
# 3. Numerical Analysis (Chebyshev Nodes, Monotone PCHIP, Newton-Raphson)
# ---------------------------------------------------------------------------


def chebyshev_nodes_and_barycentric_interp(
    f_fn: Callable[[float], float],
    a: float,
    b: float,
    n_nodes: int,
    x_eval: Sequence[float],
) -> dict[str, Any]:
    """Evaluate barycentric Lagrange interpolation at Chebyshev nodes of the first kind."""
    if n_nodes < 2:
        raise ValueError("n_nodes must be >= 2")
    k = np.arange(n_nodes, dtype=np.float64)
    nodes = 0.5 * (a + b) + 0.5 * (b - a) * np.cos(((2.0 * k + 1.0) * math.pi) / (2.0 * n_nodes))
    vals = np.array([float(f_fn(float(x))) for x in nodes], dtype=np.float64)
    weights = np.array(
        [((-1.0) ** i) * math.sin(((2.0 * i + 1.0) * math.pi) / (2.0 * n_nodes)) for i in range(n_nodes)],
        dtype=np.float64,
    )

    preds: list[float] = []
    max_err = 0.0
    for x in x_eval:
        diffs = x - nodes
        hit = np.where(np.abs(diffs) < 1e-14)[0]
        if len(hit) > 0:
            y_hat = float(vals[hit[0]])
        else:
            terms = weights / diffs
            y_hat = float(np.sum(terms * vals) / np.sum(terms))
        preds.append(y_hat)
        max_err = max(max_err, abs(y_hat - float(f_fn(float(x)))))

    return {
        "nodes": [round(float(x), 8) for x in nodes],
        "interpolated": preds,
        "max_abs_error": float(max_err),
    }


def pchip_monotone_interp(
    x_knots: Sequence[float],
    y_knots: Sequence[float],
    x_eval: Sequence[float],
) -> list[float]:
    """Fritsch-Carlson Piecewise Cubic Hermite Interpolating Polynomial (PCHIP).

    Preserves local monotonicity (ideal for DeFi slippage and utilisation/APY curves
    where standard cubic splines can produce spurious negative or overshooting values).
    """
    x = np.asarray(x_knots, dtype=np.float64)
    y = np.asarray(y_knots, dtype=np.float64)
    if len(x) < 2 or len(x) != len(y):
        raise ValueError("x_knots and y_knots must have equal length >= 2")
    if not np.all(np.diff(x) > 0):
        raise ValueError("x_knots must be strictly increasing")

    n = len(x)
    h = np.diff(x)
    delta = np.diff(y) / h
    d = np.zeros(n, dtype=np.float64)

    if n == 2:
        d[:] = delta[0]
    else:
        for k in range(1, n - 1):
            if delta[k - 1] * delta[k] > 0:
                w1 = 2.0 * h[k] + h[k - 1]
                w2 = h[k] + 2.0 * h[k - 1]
                d[k] = (w1 + w2) / (w1 / delta[k - 1] + w2 / delta[k])
        # Endpoint slopes (shape-preserving three-point formula)
        d0 = ((2.0 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1])
        if np.sign(d0) != np.sign(delta[0]):
            d0 = 0.0
        elif np.sign(delta[0]) != np.sign(delta[1]) and abs(d0) > abs(3.0 * delta[0]):
            d0 = 3.0 * delta[0]
        d[0] = d0

        dn = ((2.0 * h[-1] + h[-2]) * delta[-1] - h[-1] * delta[-2]) / (h[-1] + h[-2])
        if np.sign(dn) != np.sign(delta[-1]):
            dn = 0.0
        elif np.sign(delta[-1]) != np.sign(delta[-2]) and abs(dn) > abs(3.0 * delta[-1]):
            dn = 3.0 * delta[-1]
        d[-1] = dn

    results: list[float] = []
    for xv in x_eval:
        xq = float(xv)
        if xq <= x[0]:
            results.append(float(y[0]))
            continue
        if xq >= x[-1]:
            results.append(float(y[-1]))
            continue
        i = int(np.searchsorted(x, xq) - 1)
        i = max(0, min(i, n - 2))
        t = (xq - x[i]) / h[i]
        h00 = 2 * t**3 - 3 * t**2 + 1
        h10 = t**3 - 2 * t**2 + t
        h01 = -2 * t**3 + 3 * t**2
        h11 = t**3 - t**2
        yq = h00 * y[i] + h10 * h[i] * d[i] + h01 * y[i + 1] + h11 * h[i] * d[i + 1]
        results.append(float(yq))
    return results


def newton_raphson_verified(
    f: Callable[[float], float],
    df: Callable[[float], float],
    x0: float,
    *,
    tol: float = 1e-10,
    max_iter: int = 50,
) -> dict[str, Any]:
    """Solve ``f(x) = 0`` via Newton-Raphson and estimate empirical convergence order."""
    x = float(x0)
    history = [x]
    converged = False
    for _ in range(max_iter):
        fx = float(f(x))
        if abs(fx) <= tol:
            converged = True
            break
        dfx = float(df(x))
        if abs(dfx) < 1e-15:
            break
        x_next = x - fx / dfx
        history.append(x_next)
        if abs(x_next - x) <= tol:
            x = x_next
            converged = True
            break
        x = x_next

    order = None
    if len(history) >= 4:
        e_k_1 = abs(history[-3] - x)
        e_k = abs(history[-2] - x)
        e_k_p1 = abs(history[-1] - x)
        if e_k_1 > 0 and e_k > 0 and e_k_p1 > 0 and e_k != e_k_1:
            denom = math.log(e_k / e_k_1)
            if abs(denom) > 1e-12:
                order = round(math.log(e_k_p1 / e_k) / denom, 3)

    return {
        "root": x,
        "residual": abs(float(f(x))),
        "iterations": len(history) - 1,
        "converged": converged,
        "empirical_order": order,
    }


# ---------------------------------------------------------------------------
# 4. Nonlinear 2D ODE Equilibrium Stability & Hopf Bifurcation Analysis
# ---------------------------------------------------------------------------


def analyze_2d_equilibrium_stability(jacobian_2x2: Sequence[Sequence[float]]) -> dict[str, Any]:
    """Classify a 2D equilibrium from its Jacobian matrix ``[[a, b], [c, d]]``."""
    a, b = float(jacobian_2x2[0][0]), float(jacobian_2x2[0][1])
    c, d = float(jacobian_2x2[1][0]), float(jacobian_2x2[1][1])
    trace = a + d
    det = a * d - b * c
    disc = trace * trace - 4.0 * det
    eigvals = np.linalg.eigvals(np.array([[a, b], [c, d]], dtype=np.float64))
    max_real = float(np.max(np.real(eigvals)))

    if det < 0:
        classification = "saddle_point"
    elif abs(trace) < 1e-9 and det > 0:
        classification = "center_or_hopf_boundary"
    elif trace < 0 and det > 0:
        classification = "stable_node" if disc >= 0 else "stable_spiral"
    elif trace > 0 and det > 0:
        classification = "unstable_node" if disc >= 0 else "unstable_spiral"
    else:
        classification = "non_hyperbolic_degenerate"

    return {
        "trace": round(trace, 6),
        "determinant": round(det, 6),
        "discriminant": round(disc, 6),
        "eigenvalues": [f"{ev.real:.5f}{ev.imag:+.5f}j" for ev in eigvals],
        "max_real_part": round(max_real, 6),
        "asymptotically_stable": max_real < 0.0,
        "classification": classification,
        "distance_to_hopf_boundary": round(abs(trace), 6) if det > 0 else None,
    }


def evaluate_peg_collateral_dynamics(
    *,
    arbitrage_restore_rate: float = 0.65,
    redemption_lag_coupling: float = 0.35,
    collateral_shock_feedback: float = 0.25,
    collateral_dampening_rate: float = 0.55,
) -> dict[str, Any]:
    """Model synthetic/collateralized stablecoin peg deviation ``dp`` & collateral ratio ``dr``."""
    jacobian = [
        [-arbitrage_restore_rate, redemption_lag_coupling],
        [-collateral_shock_feedback, -collateral_dampening_rate],
    ]
    res = analyze_2d_equilibrium_stability(jacobian)
    res["model"] = "stablecoin_peg_collateral_2d_ode"
    return res


def evaluate_educational_token_sink_faucet_stability(
    *,
    faucet_damping: float = 0.45,
    mastery_sink_rate: float = 0.30,
    vernacular_multiplier: float = 1.5,
    difficulty_feedback: float = 0.22,
    retention_decay: float = 0.50,
) -> dict[str, Any]:
    """Model non-economic formative-assessment token supply vs learner mastery equilibrium."""
    effective_faucet_pressure = round(0.12 * vernacular_multiplier, 6)
    jacobian = [
        [-faucet_damping, -mastery_sink_rate],
        [effective_faucet_pressure + difficulty_feedback, -retention_decay],
    ]
    res = analyze_2d_equilibrium_stability(jacobian)
    res["model"] = "formative_assessment_sink_faucet_2d_ode"
    res["vernacular_multiplier"] = vernacular_multiplier
    return res


# ---------------------------------------------------------------------------
# 5. Complex Network Spectral Centrality & Sybil Clique Detection
# ---------------------------------------------------------------------------


def spectral_centrality_and_sybil_audit(
    num_nodes: int,
    edges: Sequence[tuple[int, int]],
    *,
    clustering_threshold: float = 0.85,
) -> dict[str, Any]:
    """Compute eigenvector centrality and local clustering to flag dense Sybil cliques."""
    if num_nodes < 2:
        raise ValueError("num_nodes must be >= 2")
    adj = np.zeros((num_nodes, num_nodes), dtype=np.float64)
    for u, v in edges:
        if 0 <= u < num_nodes and 0 <= v < num_nodes and u != v:
            adj[u, v] = 1.0
            adj[v, u] = 1.0

    # Power iteration for dominant eigenvector centrality
    vec = np.ones(num_nodes, dtype=np.float64) / math.sqrt(num_nodes)
    eigval = 0.0
    for _ in range(100):
        nxt = adj @ vec
        norm = float(np.linalg.norm(nxt))
        if norm == 0.0:
            vec = np.zeros(num_nodes, dtype=np.float64)
            break
        vec_next = nxt / norm
        eigval = float(vec_next @ (adj @ vec_next))
        if float(np.linalg.norm(vec_next - vec)) < 1e-10:
            vec = vec_next
            break
        vec = vec_next

    clustering: list[float] = []
    flagged_cliques: list[int] = []
    for i in range(num_nodes):
        nbrs = np.where(adj[i] > 0)[0]
        k = len(nbrs)
        if k < 2:
            c_i = 0.0
        else:
            sub = adj[np.ix_(nbrs, nbrs)]
            possible = k * (k - 1)
            c_i = float(np.sum(sub) / possible)
        clustering.append(round(c_i, 4))
        if c_i >= clustering_threshold and k >= 3:
            flagged_cliques.append(i)

    return {
        "num_nodes": num_nodes,
        "edge_count": int(np.sum(adj) // 2),
        "dominant_eigenvalue": round(eigval, 6),
        "eigenvector_centrality": [round(float(x), 6) for x in vec],
        "clustering_coefficients": clustering,
        "sybil_clique_suspect_nodes": flagged_cliques,
        "sybil_risk_detected": len(flagged_cliques) > 0,
    }


def evaluate_network_lateralisation_and_epidemic_threshold(
    num_nodes: int,
    edges: Sequence[tuple[int, int]],
    *,
    transmission_rate_beta: float = 0.28,
    containment_rate_gamma: float = 0.65,
) -> dict[str, Any]:
    """Evaluate SIS/SIRS lateral-movement spectral reproduction threshold (CS4423 + MP491).

    In networked epidemic / worm / ransomware lateralisation over adjacency matrix ``A``,
    linearized Jacobian stability around the infection-free equilibrium holds iff
    ``R_eff = (beta / gamma) * lambda_max(A) < 1`` (equivalently ``beta * lambda_max(A) - gamma < 0``).
    Also computes worst-case connected-component blast-radius fraction from any single compromised host.
    """
    if num_nodes < 2:
        raise ValueError("num_nodes must be >= 2")
    if transmission_rate_beta < 0.0 or containment_rate_gamma <= 0.0:
        raise ValueError("transmission_rate_beta must be >= 0 and containment_rate_gamma must be > 0")

    adj = np.zeros((num_nodes, num_nodes), dtype=np.float64)
    adj_list: dict[int, set[int]] = {i: set() for i in range(num_nodes)}
    for u, v in edges:
        if 0 <= u < num_nodes and 0 <= v < num_nodes and u != v:
            adj[u, v] = 1.0
            adj[v, u] = 1.0
            adj_list[u].add(v)
            adj_list[v].add(u)

    eigvals = np.linalg.eigvalsh(adj)
    lambda_max = max(0.0, float(np.max(eigvals)))
    r_eff = (transmission_rate_beta / containment_rate_gamma) * lambda_max
    dominant_jacobian_eigenvalue = transmission_rate_beta * lambda_max - containment_rate_gamma

    # BFS reachability for worst-case lateral blast-radius fraction
    visited_global: set[int] = set()
    max_component = 1
    for start in range(num_nodes):
        if start in visited_global:
            continue
        comp: set[int] = {start}
        queue = [start]
        while queue:
            curr = queue.pop()
            for nxt in adj_list[curr]:
                if nxt not in comp:
                    comp.add(nxt)
                    queue.append(nxt)
        visited_global.update(comp)
        max_component = max(max_component, len(comp))

    # Blast radius = fraction of OTHER nodes reachable from worst-case single compromise
    max_other_fraction = (max_component - 1) / float(num_nodes - 1)
    return {
        "num_nodes": num_nodes,
        "edge_count": int(np.sum(adj) // 2),
        "spectral_radius_lambda_max": round(lambda_max, 6),
        "transmission_rate_beta": transmission_rate_beta,
        "containment_rate_gamma": containment_rate_gamma,
        "effective_reproduction_r_eff": round(r_eff, 6),
        "dominant_jacobian_eigenvalue": round(dominant_jacobian_eigenvalue, 6),
        "lateral_spread_dies_out": bool(r_eff < 1.0),
        "max_reachable_component_nodes": max_component,
        "max_lateral_blast_radius_fraction": round(max_other_fraction, 6),
    }


def evaluate_mmc_queue_and_pchip_degradation(
    *,
    arrival_rate_per_sec: float,
    service_rate_per_worker_per_sec: float,
    workers_c: int = 2,
    lost_corridor_fractions: Sequence[float] = (0.0, 0.20, 0.40, 0.60, 0.80, 1.0),
    remaining_capacity_pcts: Sequence[float] = (100.0, 88.0, 71.0, 46.0, 21.0, 5.0),
    query_loss_fractions: Sequence[float] = (0.15, 0.35, 0.50),
) -> dict[str, Any]:
    """Compute MP307 Erlang-C M/M/c SOC queue stability and MA378 monotone PCHIP capacity retention."""
    if arrival_rate_per_sec < 0.0 or service_rate_per_worker_per_sec <= 0.0 or workers_c < 1:
        raise ValueError("arrival_rate_per_sec >= 0, service_rate_per_worker_per_sec > 0, workers_c >= 1 required")

    traffic_a = arrival_rate_per_sec / service_rate_per_worker_per_sec
    rho = traffic_a / float(workers_c)
    stable = rho < 1.0

    if not stable:
        erlang_c_pq = 1.0
        mean_wait_wq_s = float("inf")
        mean_sojourn_w_s = float("inf")
    elif arrival_rate_per_sec == 0.0:
        erlang_c_pq = 0.0
        mean_wait_wq_s = 0.0
        mean_sojourn_w_s = round(1.0 / service_rate_per_worker_per_sec, 6)
    else:
        sum_terms = sum((traffic_a**k) / math.factorial(k) for k in range(workers_c))
        tail_term = ((traffic_a**workers_c) / math.factorial(workers_c)) * (1.0 / (1.0 - rho))
        p0 = 1.0 / (sum_terms + tail_term)
        erlang_c_pq = tail_term * p0
        mean_wait_wq_s = erlang_c_pq / (workers_c * service_rate_per_worker_per_sec - arrival_rate_per_sec)
        mean_sojourn_w_s = mean_wait_wq_s + (1.0 / service_rate_per_worker_per_sec)

    interp_vals = pchip_monotone_interp(
        lost_corridor_fractions,
        remaining_capacity_pcts,
        query_loss_fractions,
    )
    monotone_non_increasing = all(
        interp_vals[i] >= interp_vals[i + 1] - 1e-9
        for i in range(len(interp_vals) - 1)
    ) if sorted(query_loss_fractions) == list(query_loss_fractions) else True

    return {
        "arrival_rate_per_sec": arrival_rate_per_sec,
        "service_rate_per_worker_per_sec": service_rate_per_worker_per_sec,
        "workers_c": workers_c,
        "offered_traffic_erlangs": round(traffic_a, 6),
        "utilization_rho": round(rho, 6),
        "queue_stable": stable,
        "erlang_c_queue_probability": round(float(erlang_c_pq), 6),
        "mean_queue_wait_ms": round(float(mean_wait_wq_s) * 1000.0, 3) if stable else None,
        "mean_total_triage_ms": round(float(mean_sojourn_w_s) * 1000.0, 3) if stable else None,
        "pchip_query_loss_fractions": [round(float(x), 4) for x in query_loss_fractions],
        "pchip_remaining_capacity_pct": [round(float(y), 4) for y in interp_vals],
        "pchip_monotone_preserved": monotone_non_increasing,
    }


__all__ = [
    "analyze_2d_equilibrium_stability",
    "anova_and_fdr_security_audit",
    "audit_byte_entropy_and_uniformity",
    "bootstrap_confidence_interval",
    "chebyshev_nodes_and_barycentric_interp",
    "chinese_remainder_solve",
    "evaluate_educational_token_sink_faucet_stability",
    "evaluate_mmc_queue_and_pchip_degradation",
    "evaluate_network_lateralisation_and_epidemic_threshold",
    "evaluate_peg_collateral_dynamics",
    "extended_gcd",
    "logistic_risk_probability",
    "miller_rabin_primality",
    "mod_inverse",
    "newton_raphson_verified",
    "pchip_monotone_interp",
    "spectral_centrality_and_sybil_audit",
    "verify_constant_time_resistance",
]
