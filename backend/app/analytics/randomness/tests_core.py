import math
from typing import Any, Dict, List
import numpy as np


def _chi2_sf(chi2_stat: float, df: int) -> float:
    """Upper-tail p-value for Chi-Square via Wilson-Hilferty normal approximation."""
    if df <= 0 or chi2_stat <= 0.0:
        return 1.0
    term = 2.0 / (9.0 * df)
    z = ((chi2_stat / df) ** (1.0 / 3.0) - (1.0 - term)) / math.sqrt(term)
    return round(max(0.0, min(1.0, 0.5 * math.erfc(z / math.sqrt(2.0)))), 4)


def compute_chi_square_uniformity(
    draws: List[Dict[str, Any]], max_num: int = 45
) -> Dict[str, Any]:
    """Goodness-of-fit Chi-Square test against discrete uniform distribution."""
    n_draws = len(draws)
    if n_draws == 0:
        return {"chi2_stat": 0.0, "df": max_num - 1, "p_value": 1.0, "cramers_v": 0.0, "verdict": "insufficient_data"}

    counts = np.zeros(max_num, dtype=np.float64)
    for d in draws:
        for num in d.get("winning_numbers", []):
            if 1 <= num <= max_num:
                counts[num - 1] += 1.0

    total_picks = float(counts.sum())
    expected = total_picks / max(1, max_num)
    if expected <= 0.0:
        return {"chi2_stat": 0.0, "df": max_num - 1, "p_value": 1.0, "cramers_v": 0.0, "verdict": "insufficient_data"}

    chi2_stat = float(np.sum(((counts - expected) ** 2) / expected))
    df = max_num - 1
    p_value = _chi2_sf(chi2_stat, df)
    cramers_v = math.sqrt(chi2_stat / max(1.0, total_picks * df))
    return {
        "chi2_stat": round(chi2_stat, 2),
        "df": df,
        "p_value": p_value,
        "cramers_v": round(cramers_v, 4),
        "expected_per_ball": round(expected, 2),
        "verdict": "uniform_pass" if p_value >= 0.05 else "deviation_detected",
    }


def compute_shannon_entropy(
    draws: List[Dict[str, Any]], max_num: int = 45
) -> Dict[str, Any]:
    """Compute empirical Shannon entropy (bits) and normalized ratio H / log2(M)."""
    counts = np.zeros(max_num, dtype=np.float64)
    for d in draws:
        for num in d.get("winning_numbers", []):
            if 1 <= num <= max_num:
                counts[num - 1] += 1.0

    total = float(counts.sum())
    max_bits = math.log2(max(2, max_num))
    if total <= 0.0:
        return {"entropy_bits": 0.0, "max_bits": round(max_bits, 4), "normalized": 0.0}

    probs = counts[counts > 0] / total
    entropy = float(-np.sum(probs * np.log2(probs)))
    return {
        "entropy_bits": round(entropy, 4),
        "max_bits": round(max_bits, 4),
        "normalized": round(entropy / max_bits, 4),
    }


def compute_lag1_acf(draws: List[Dict[str, Any]], max_num: int = 45) -> Dict[str, Any]:
    """Lag-1 autocorrelation of draw sums and consecutive-draw ball overlap."""
    n = len(draws)
    if n < 5:
        return {"sum_acf_lag1": 0.0, "ci95_bound": 0.0, "mean_overlap": 0.0, "expected_overlap": round(36.0 / max_num, 3), "independent_pass": True}

    sums = np.array([sum(d.get("winning_numbers", [])) for d in draws], dtype=np.float64)
    x, y = sums[:-1], sums[1:]
    sx, sy = float(np.std(x)), float(np.std(y))
    acf = float(np.corrcoef(x, y)[0, 1]) if sx > 1e-9 and sy > 1e-9 else 0.0
    ci95 = 1.96 / math.sqrt(n)

    overlaps = [
        len(set(draws[i - 1].get("winning_numbers", [])) & set(draws[i].get("winning_numbers", [])))
        for i in range(1, n)
    ]
    mean_ov = float(np.mean(overlaps)) if overlaps else 0.0
    exp_ov = 36.0 / max(1, max_num)
    return {
        "sum_acf_lag1": round(acf, 4),
        "ci95_bound": round(ci95, 4),
        "mean_overlap": round(mean_ov, 3),
        "expected_overlap": round(exp_ov, 3),
        "independent_pass": abs(acf) <= ci95,
    }


def compute_random_baseline(
    draws: List[Dict[str, Any]], max_num: int = 45, trials: int = 1500, seed: int = 42
) -> Dict[str, Any]:
    """Exact hypergeometric random baseline + Monte Carlo sum/hit comparison."""
    total_comb = math.comb(max_num, 6)
    theo_probs = {
        str(k): round(math.comb(6, k) * math.comb(max_num - 6, 6 - k) / total_comb, 8)
        for k in (3, 4, 5, 6)
    }
    expected_hits_per_20_rows = {
        k: round(p * 20.0, 5) for k, p in theo_probs.items()
    }

    rng = np.random.default_rng(seed)
    n_sim = max(200, min(trials, 2000))
    sim_sums = np.empty(n_sim, dtype=np.float64)
    hit_counts = {3: 0, 4: 0, 5: 0, 6: 0}
    target_sets = [set(d.get("winning_numbers", [])) for d in draws[-50:]] if draws else []

    for i in range(n_sim):
        ticket = rng.choice(max_num, size=6, replace=False) + 1
        sim_sums[i] = float(ticket.sum())
        if target_sets:
            t_set = set(int(x) for x in ticket)
            mc = len(t_set & target_sets[i % len(target_sets)])
            if mc >= 3:
                hit_counts[mc] += 1

    actual_sums = [sum(d.get("winning_numbers", [])) for d in draws] if draws else [0]
    return {
        "total_combinations": total_comb,
        "theoretical_probs": theo_probs,
        "expected_hits_per_20_rows": expected_hits_per_20_rows,
        "mc_trials": n_sim,
        "mc_hit_rates": {str(k): round(v / n_sim, 5) for k, v in hit_counts.items()},
        "actual_sum_mean": round(float(np.mean(actual_sums)), 2),
        "actual_sum_std": round(float(np.std(actual_sums)), 2),
        "mc_sum_mean": round(float(np.mean(sim_sums)), 2),
        "mc_sum_std": round(float(np.std(sim_sums)), 2),
    }
