import math
from itertools import combinations
from typing import Any, Dict, List, Tuple
import numpy as np


def compute_top_pair_lift(
    draws: List[Dict[str, Any]], max_num: int = 45, top_k: int = 12
) -> List[Dict[str, Any]]:
    """Compute top co-occurring ball pairs by hypergeometric-adjusted empirical Lift."""
    n = len(draws)
    if n < 10:
        return []

    singles: Dict[int, int] = {}
    pairs: Dict[Tuple[int, int], int] = {}
    for d in draws:
        nums = sorted(x for x in set(d.get("winning_numbers", [])) if 1 <= x <= max_num)
        for x in nums:
            singles[x] = singles.get(x, 0) + 1
        for a, b in combinations(nums, 2):
            pairs[(a, b)] = pairs.get((a, b), 0) + 1

    # Neutral factor for sampling 6 balls without replacement from max_num
    wo_rep_factor = (5.0 / 6.0) * (max_num / max(1.0, float(max_num - 1)))
    min_count = max(3, int(n * 0.015))
    scored: List[Dict[str, Any]] = []
    for (a, b), cnt in pairs.items():
        if cnt < min_count:
            continue
        exp_cnt = (singles[a] * singles[b] / float(n)) * wo_rep_factor
        if exp_cnt <= 1e-6:
            continue
        lift = cnt / exp_cnt
        scored.append({
            "pair": [a, b],
            "count": cnt,
            "expected": round(exp_cnt, 2),
            "lift": round(lift, 3),
        })

    scored.sort(key=lambda r: (r["lift"], r["count"]), reverse=True)
    return scored[:top_k]


def _max_consecutive_run(nums: List[int]) -> int:
    if not nums:
        return 0
    best, cur = 1, 1
    for i in range(1, len(nums)):
        if nums[i] == nums[i - 1] + 1:
            cur += 1
            best = max(best, cur)
        else:
            cur = 1
    return best


def detect_anomalous_draws(
    draws: List[Dict[str, Any]],
    max_num: int = 45,
    z_threshold: float = 2.0,
    limit: int = 8,
) -> Dict[str, Any]:
    """Flag statistically unusual draws using 4-feature RMS z-score (sum, span, parity, runs)."""
    if len(draws) < 15:
        return {"flagged_count": 0, "threshold_z": z_threshold, "anomalies": []}

    feats = []
    valid_draws = []
    for d in draws:
        nums = sorted(x for x in d.get("winning_numbers", []) if 1 <= x <= max_num)
        if len(nums) < 6:
            continue
        valid_draws.append((d, nums))
        feats.append([
            float(sum(nums)),
            float(nums[-1] - nums[0]),
            float(sum(1 for x in nums if x % 2 == 0)),
            float(_max_consecutive_run(nums)),
        ])

    if len(feats) < 15:
        return {"flagged_count": 0, "threshold_z": z_threshold, "anomalies": []}

    mat = np.array(feats, dtype=np.float64)
    means = mat.mean(axis=0)
    stds = np.maximum(mat.std(axis=0), 1e-6)
    z_mat = (mat - means) / stds
    rms_z = np.sqrt(np.mean(z_mat ** 2, axis=1))

    labels = ["Tổng điểm", "Biên độ (Span)", "Chẵn/Lẻ", "Chuỗi liên tiếp"]
    flagged: List[Dict[str, Any]] = []
    for idx, score in enumerate(rms_z):
        if float(score) < z_threshold:
            continue
        d, nums = valid_draws[idx]
        reasons = [
            f"{labels[j]} (z={z_mat[idx, j]:+.1f})"
            for j in range(4)
            if abs(float(z_mat[idx, j])) >= 2.0
        ]
        if not reasons:
            top_j = int(np.argmax(np.abs(z_mat[idx])))
            reasons = [f"{labels[top_j]} (z={z_mat[idx, top_j]:+.1f})"]
        flagged.append({
            "draw_period": d.get("draw_period", ""),
            "winning_numbers": nums,
            "anomaly_score": round(float(score), 2),
            "draw_sum": int(feats[idx][0]),
            "span": int(feats[idx][1]),
            "even_count": int(feats[idx][2]),
            "reasons": reasons,
        })

    flagged.sort(key=lambda r: r["anomaly_score"], reverse=True)
    return {
        "flagged_count": len(flagged),
        "total_checked": len(valid_draws),
        "anomaly_rate_pct": round(100.0 * len(flagged) / max(1, len(valid_draws)), 2),
        "threshold_z": z_threshold,
        "anomalies": flagged[:limit],
    }
