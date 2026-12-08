import random
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from app.analytics.evo.evo_wheel import (
    STRIDE_CHOICES, nums_to_mask, mask_to_nums, build_feature_step,
    make_specialist_head, rank_balls_for_head, build_deterministic_rows,
)
from app.analytics.evo.evo_sniper_wheel import mutate_head
from app.analytics.evo.evo_py_eval import evaluate_genome_py
from app.analytics.evo.rust_bridge import RUST_EVO_AVAILABLE, evaluate_batch_rust


def precompute_window_tensors(
    all_draws: List[Any], max_num: int, days_back: int = 270, is_power: bool = False,
) -> List[Dict[str, Any]]:
    ordered = sorted(all_draws, key=lambda d: (d.draw_date, d.draw_period))
    if len(ordered) < 12:
        return []
    approx = max(10, round(days_back * 3 / 7))
    try:
        cutoff = (datetime.strptime(ordered[-1].draw_date, "%Y-%m-%d") - timedelta(days=days_back)).strftime("%Y-%m-%d")
        recent = [d for d in ordered if d.draw_date >= cutoff]
        targets = recent if len(recent) >= 8 else ordered[-approx:]
    except Exception:
        targets = ordered[-approx:]
    tensors: List[Dict[str, Any]] = []
    for idx, td in enumerate(ordered):
        if td not in targets or idx < 8:
            continue
        hist = [{"winning_numbers": d.winning_numbers, "special_number": d.special_number} for d in ordered[max(0, idx - 50):idx]]
        tensors.append({
            "draw_period": td.draw_period, "draw_date": td.draw_date,
            "win_mask": nums_to_mask(td.winning_numbers), "win_nums": list(td.winning_numbers),
            "special_num": td.special_number if is_power else None, **build_feature_step(hist, max_num, is_power),
        })
    return tensors


def mutate_genome(
    parent: Dict[str, Any], sigma: float = 0.06, max_num: int = 45, rng: Optional[random.Random] = None,
) -> Dict[str, Any]:
    r = rng or random.SystemRandom()
    wh = max(0.10, min(0.55, float(parent.get("w_hot", 0.25)) + r.gauss(0.0, sigma)))
    wl = max(0.12, min(0.55, float(parent.get("w_lateness", 0.35)) + r.gauss(0.0, sigma)))
    wg = max(0.10, min(0.40, float(parent.get("w_gauss_sum", 0.25)) + r.gauss(0.0, sigma * 0.8)))
    wp = max(0.06, min(0.30, float(parent.get("w_parity", 0.15)) + r.gauss(0.0, sigma * 0.7)))
    tot = wh + wl + wg + wp
    wh, wl, wg = round(wh / tot, 3), round(wl / tot, 3), round(wg / tot, 3)
    wp = round(1.0 - (wh + wl + wg), 3)

    old_heads = parent.get("heads")
    if old_heads:
        new_heads = [dict(h) for h in old_heads]
        hi = r.randrange(len(new_heads))
        new_heads[hi] = mutate_head(new_heads[hi], max_num=max_num, sigma=sigma, rng=r)
    else:
        new_heads = [make_specialist_head(parent, max_num=max_num, rng=r) for _ in range(4)]

    h0 = new_heads[0]
    return {
        "w_hot": wh, "w_lateness": wl, "w_gauss_sum": wg, "w_parity": wp,
        "w_hot_fast": h0["wf"], "w_markov": h0["wm"], "w_pair": h0["wpr"],
        "pool_size": h0.get("pool_k", 20), "wheel_stride": h0.get("stride", 5), "max_overlap": 3, "heads": new_heads,
    }


def evaluate_genome_fast(
    genome: Dict[str, Any], tensors: List[Dict[str, Any]], max_num: int,
    is_power: bool = False, rows_per_draw: int = 20, rng: Optional[random.Random] = None,
    include_traces: bool = True,
) -> Dict[str, Any]:
    if RUST_EVO_AVAILABLE and tensors:
        res = evaluate_batch_rust([genome], tensors, max_num, is_power, rows_per_draw, include_traces)
        if res:
            return res[0]
    return evaluate_genome_py(genome, tensors, max_num, is_power, rows_per_draw, rng, include_traces)


def evaluate_population_fast(
    population: List[Dict[str, Any]], tensors: List[Dict[str, Any]], max_num: int,
    is_power: bool = False, rows_per_draw: int = 20, include_traces: bool = False,
) -> None:
    pending = [b for b in population if b.get("eval") is None]
    if not pending:
        return
    if RUST_EVO_AVAILABLE and tensors:
        res = evaluate_batch_rust([b["genome"] for b in pending], tensors, max_num, is_power, rows_per_draw, include_traces)
        if res:
            for b, ev in zip(pending, res):
                b["eval"] = ev
            return
    for b in pending:
        b["eval"] = evaluate_genome_py(b["genome"], tensors, max_num, is_power, rows_per_draw, include_traces=include_traces)
