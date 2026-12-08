import math
import random
from typing import Any, Dict, List, Optional
from app.analytics.evo.evo_wheel import (
    nums_to_mask, mask_to_nums, rank_balls_for_head, build_deterministic_rows,
)


def evaluate_genome_py(
    genome: Dict[str, Any], tensors: List[Dict[str, Any]], max_num: int,
    is_power: bool = False, rows_per_draw: int = 20, rng: Optional[random.Random] = None,
    include_traces: bool = True,
) -> Dict[str, Any]:
    """Pure-Python 6/6-first evaluation (serves as parity reference & fallback)."""
    jp2 = m5 = m4 = m3 = 0
    funnel_score = 0.0
    total_draws = max(1, len(tensors))
    z1_start = max(0, total_draws - min(total_draws, 30))
    recent_total = max(1, total_draws - z1_start)
    m6_draws, recent_m6, m5_draws, recent_m5, m4_draws = set(), set(), set(), set(), set()
    funnel_6_best_k: Dict[int, int] = {}
    recent_funnel_6: Dict[int, int] = {}
    latest_6_idx, latest_6_period, latest_6_date = -1, "", ""
    heads = genome.get("heads") or []
    head_stats = [
        {"recent_m6": set(), "m6_draws": set(), "rec_m5": 0, "rec_sq": 0.0, "long_m5": 0, "long_sq": 0.0}
        for _ in range(max(4, len(heads)))
    ]
    best_hit: Dict[str, Any] = {"match_count": 0, "matched_special": False, "draw_period": "", "row": []}
    traces: List[Dict[str, Any]] = []

    for idx, step in enumerate(tensors):
        row_masks, sp_picks = build_deterministic_rows(genome, step, max_num, is_power, rows_per_draw)
        win_mask, sp_target, in_rec = step["win_mask"], step["special_num"], idx >= z1_start
        rec_mult = 1.0 + 2.4 * math.exp(-0.06 * (total_draws - 1 - idx))
        for hi, h in enumerate(heads):
            ranked = rank_balls_for_head(h, step, max_num)
            pk = max(12, min(max_num, int(h.get("pool_k", 20))))
            if (nums_to_mask(ranked[:pk]) & win_mask).bit_count() == 6:
                funnel_6_best_k[idx] = min(funnel_6_best_k.get(idx, pk), pk)
                if in_rec:
                    recent_funnel_6[idx] = min(recent_funnel_6.get(idx, pk), pk)
            fh = (nums_to_mask(ranked[:15]) & win_mask).bit_count()
            if fh >= 4:
                f_pts = ((fh - 3) ** 3) * (25.0 * rec_mult)
                funnel_score += f_pts
                head_stats[hi]["long_sq"] += f_pts
                if in_rec:
                    head_stats[hi]["rec_sq"] += f_pts

        for r_i, (cm, cand_sp) in enumerate(zip(row_masks, sp_picks)):
            mc = (cm & win_mask).bit_count()
            m_sp = bool(is_power and sp_target and cand_sp == sp_target)
            hs = head_stats[min(r_i // 5, len(head_stats) - 1)]
            if mc == 6:
                m6_draws.add(idx)
                hs["m6_draws"].add(idx)
                latest_6_idx, latest_6_period, latest_6_date = idx, step["draw_period"], step["draw_date"]
                if in_rec:
                    recent_m6.add(idx)
                    hs["recent_m6"].add(idx)
            elif mc == 5:
                m5, jp2, hs["long_m5"] = m5 + 1, jp2 + (1 if m_sp else 0), hs["long_m5"] + 1
                m5_draws.add(idx)
                if in_rec:
                    recent_m5.add(idx)
                    hs["rec_m5"] += 1
            elif mc == 4:
                m4 += 1
                m4_draws.add(idx)
            elif mc == 3:
                m3 += 1
            if mc >= best_hit["match_count"]:
                best_hit = {
                    "match_count": mc, "matched_special": m_sp,
                    "draw_period": step["draw_period"], "draw_date": step["draw_date"],
                    "row": mask_to_nums(cm, max_num), "winning_numbers": step["win_nums"],
                }
        if include_traces:
            traces.append({"draw_period": step["draw_period"], "row_masks": row_masks, "sp_picks": sp_picks})

    win_6_cnt, rec_6_cnt = len(m6_draws), len(recent_m6)
    uniq_m5, uniq_rec_m5 = len(m5_draws - m6_draws), len(recent_m5 - recent_m6)
    m6_score = sum(5_000_000.0 * (1.0 + 3.0 * math.exp(-0.06 * (total_draws - 1 - d_i))) for d_i in m6_draws)
    ref_k = 20.0 if is_power else 18.0
    sharp = lambda pk: max(0.35, min(1.8, (ref_k / max(12, pk)) ** 2))
    funnel_6_pts = sum(18_000.0 * sharp(pk) for pk in recent_funnel_6.values()) + sum(6_000.0 * sharp(pk) for pk in funnel_6_best_k.values())
    bridge_5_pts = min(18_000.0, (uniq_rec_m5 * 2_500.0) + (uniq_m5 * 750.0))
    fitness = round(m6_score + funnel_6_pts + bridge_5_pts + (len(m4_draws) * 120.0) + (m3 * 5.0) + funnel_score, 2)
    return {
        "genome": genome, "fitness": fitness, "winning_draws": win_6_cnt, "draws_total": total_draws,
        "recent_6_draws": rec_6_cnt, "recent_total": recent_total, "latest_6_idx": latest_6_idx,
        "latest_6_period": latest_6_period, "latest_6_date": latest_6_date,
        "hit_frequency_pct": round(win_6_cnt / total_draws * 100.0, 2), "holdout_wins": rec_6_cnt,
        "holdout_total": recent_total, "holdout_frequency_pct": round(rec_6_cnt / recent_total * 100.0, 2),
        "max_drought": total_draws - win_6_cnt, "multi_hit_draws": 0, "match_6": win_6_cnt,
        "jackpot_2": jp2, "match_5": m5, "match_4": m4, "match_3": m3,
        "funnel_6_draws": len(funnel_6_best_k), "recent_funnel_6": len(recent_funnel_6),
        "unique_m5_draws": uniq_m5, "head_stats": head_stats, "holdout_score": rec_6_cnt,
        "best_hit": best_hit, "period_traces": traces,
    }
