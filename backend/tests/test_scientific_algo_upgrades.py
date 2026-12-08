import random
from app.analytics.audit.dna_gates import evaluate_jackpot_dna_gates
from app.analytics.evo.evo_engine import evaluate_genome_fast
from app.analytics.evo.evo_sniper_wheel import covering_outer_row
from app.analytics.evo.evo_wheel import compute_pair_affinity_scores, nums_to_mask
from app.analytics.evo.lineage_guard import select_diverse_dynasties
from app.analytics.markov_features import compute_lag1_markov_scores


def test_calibrated_dna_gates_accept_natural_draws_reject_extreme():
    # Sum=112, 2T:4C (low<=22: 2, 16), AC=7, 2 primes (2,19), 5 tails, 4 decades, span=38
    natural = evaluate_jackpot_dna_gates("mega_6_45", [2, 16, 19, 25, 30, 40])
    extreme = evaluate_jackpot_dna_gates("mega_6_45", [1, 2, 3, 4, 5, 6])
    assert natural["passed_count"] == 8
    assert extreme["passed_count"] <= 3


def test_markov_dirichlet_smoothing_prior_and_decay():
    # Early transition 1->20 (draw 1) vs recent transitions 1->25 (draws 6..9) and unseen 44
    draws = [{"winning_numbers": [1, 2, 3, 4, 5, 6]} for _ in range(11)]
    draws[1]["winning_numbers"] = [1, 20, 26, 27, 28, 29]
    for t in range(6, 10):
        draws[t]["winning_numbers"] = [1, 25, 26, 27, 28, 29]
    draws[10]["winning_numbers"] = [1, 30, 31, 32, 33, 34]
    mkv = compute_lag1_markov_scores(draws, max_num=45)
    assert mkv[25] > mkv[20] > mkv[44]
    # Time decay: 1 recent transition to 27 outweighs 1 stale transition to 20 when both appeared once
    draws_td = [{"winning_numbers": [1, 2, 3, 4, 5, 6]} for _ in range(10)]
    draws_td[1]["winning_numbers"] = [1, 20, 11, 12, 13, 14]
    draws_td[8]["winning_numbers"] = [1, 27, 15, 16, 17, 18]
    draws_td[9]["winning_numbers"] = [1, 30, 31, 32, 33, 34]
    mkv_td = compute_lag1_markov_scores(draws_td, max_num=45)
    assert mkv_td[27] > mkv_td[20] > mkv_td[44]


def test_pair_affinity_lift_breaks_hot_collinearity():
    # Ball 40 appears in every non-anchor draw; ball 25 appears exclusively with recent anchors {1, 2}
    draws = []
    for i in range(12):
        draws.append({"winning_numbers": [1, 25, 11, 12, 13, 14]} if i % 2 == 0 else {"winning_numbers": [30, 31, 32, 33, 34, 40]})
    draws.append({"winning_numbers": [1, 2, 15, 16, 17, 18]})
    draws.append({"winning_numbers": [2, 19, 20, 21, 22, 23]})
    pair = compute_pair_affinity_scores(draws, max_num=45)
    assert pair[25] > pair[40]


def test_covering_outer_row_bridges_outer_band():
    full_ranked = list(range(1, 46))
    funnel = full_ranked[:18]
    outer_band = set(full_ranked[18:32])
    row_m = covering_outer_row(funnel, full_ranked, [], stride=5, offset=2)
    assert row_m.bit_count() == 6
    picked = {n for n in range(1, 46) if (row_m >> n) & 1}
    assert len(picked & outer_band) >= 2


def test_bridge_5_capped_below_funnel_6_and_m6():
    scores = {n: 1.0 - n / 100.0 for n in range(1, 46)}
    # Make a 5/6 draw that misses ball 40 so m5 hits on every step, vs a 6/6 draw
    step_template = lambda wn: {
        "draw_period": "01590", "draw_date": "2026-11-20", "win_mask": nums_to_mask(wn),
        "win_nums": wn, "special_num": None, "ewma": scores, "ewma_fast": scores,
        "hazard": scores, "markov": scores, "pair": scores, "sp_scores": {},
    }
    base_h = {"wh": 0.25, "wf": 0.2, "wl": 0.3, "wm": 0.2, "wpr": 0.15, "pool_k": 18, "stride": 5, "offset": 0}
    m5_steps = [step_template([1, 3, 6, 8, 11, 40]) for _ in range(12)]
    m6_steps = [step_template([1, 3, 6, 8, 11, 16])] + [step_template([35, 36, 37, 38, 39, 41]) for _ in range(11)]
    r_m5 = evaluate_genome_fast({"heads": [base_h]}, m5_steps, max_num=45)
    r_m6 = evaluate_genome_fast({"heads": [base_h]}, m6_steps, max_num=45)
    assert r_m6["winning_draws"] >= 1
    assert r_m6["fitness"] > r_m5["fitness"]


def test_lineage_guard_caps_same_m6_to_2_with_diverse_tribes():
    def mk(tid, fit, m6, off):
        return {
            "bot_id": tid, "tribe_id": tid, "bot_name": tid, "age": 10, "live_prestige": 0.0,
            "genome": {"heads": [{"wh": 0.25, "wf": 0.2, "wl": 0.3, "wm": 0.2, "wpr": 0.15, "pool_k": 18, "stride": 5, "offset": off}]},
            "eval": {"fitness": fit, "recent_6_draws": 1 if m6 else 0, "winning_draws": len(m6), "funnel_6_draws": 5, "head_stats": [{"m6_draws": m6}]},
        }
    same_m6 = [mk(f"tribe-{i}", 10_000_000.0 - i * 1000, {99}, i) for i in range(5)]
    diverse = [mk(f"tribe-{i + 5}", 5_000_000.0 - i * 1000, {50 + i}, i + 6) for i in range(5)]
    survivors, _ = select_diverse_dynasties(same_m6 + diverse, next_size=12, rng=random.Random(11))
    assert sum(1 for s in survivors if s["eval"]["head_stats"][0]["m6_draws"] == {99}) <= 2
