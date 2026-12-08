from typing import Any, Dict, List
from .tests_core import (
    compute_chi_square_uniformity,
    compute_shannon_entropy,
    compute_lag1_acf,
    compute_random_baseline,
)
from .anomalies import compute_top_pair_lift, detect_anomalous_draws


def analyze_randomness(
    draws: List[Dict[str, Any]], max_num: int = 45
) -> Dict[str, Any]:
    """Run full statistical randomness diagnostics, baseline benchmark, pair lift & anomaly scan."""
    return {
        "total_draws_analyzed": len(draws),
        "max_number": max_num,
        "chi_square": compute_chi_square_uniformity(draws, max_num=max_num),
        "shannon_entropy": compute_shannon_entropy(draws, max_num=max_num),
        "autocorrelation": compute_lag1_acf(draws, max_num=max_num),
        "random_baseline": compute_random_baseline(draws, max_num=max_num),
        "top_pair_lift": compute_top_pair_lift(draws, max_num=max_num, top_k=12),
        "anomaly_scan": detect_anomalous_draws(draws, max_num=max_num, z_threshold=2.0, limit=8),
    }


__all__ = [
    "analyze_randomness",
    "compute_chi_square_uniformity",
    "compute_shannon_entropy",
    "compute_lag1_acf",
    "compute_random_baseline",
    "compute_top_pair_lift",
    "detect_anomalous_draws",
]
