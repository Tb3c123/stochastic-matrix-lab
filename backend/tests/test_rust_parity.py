import random
from app.analytics.evo.evo_wheel import build_feature_step, nums_to_mask
from app.analytics.evo.evo_engine import (
    evaluate_genome_py,
    evaluate_genome_fast,
    evaluate_population_fast,
    mutate_genome,
)
from app.analytics.evo.rust_bridge import RUST_EVO_AVAILABLE

PARITY_KEYS = (
    "fitness", "winning_draws", "draws_total", "recent_6_draws", "recent_total",
    "latest_6_idx", "latest_6_period", "latest_6_date", "hit_frequency_pct",
    "holdout_wins", "holdout_total", "holdout_frequency_pct", "max_drought",
    "multi_hit_draws", "match_6", "jackpot_2", "match_5", "match_4", "match_3",
    "funnel_6_draws", "recent_funnel_6", "unique_m5_draws", "holdout_score", "best_hit",
)


def _synth_tensors(max_num: int, is_power: bool, seed: int):
    rng = random.Random(seed)
    draws = [
        {
            "winning_numbers": sorted(rng.sample(range(1, max_num + 1), 6)),
            "special_number": rng.randint(1, 55) if is_power else None,
        }
        for _ in range(90)
    ]
    return [
        {
            "draw_period": f"{1000 + i}",
            "draw_date": f"2026-01-{(i % 28) + 1:02d}",
            "win_mask": nums_to_mask(draws[i]["winning_numbers"]),
            "win_nums": draws[i]["winning_numbers"],
            "special_num": draws[i]["special_number"] if is_power else None,
            **build_feature_step(draws[i - 50:i], max_num, is_power),
        }
        for i in range(50, 90)
    ]


def _assert_parity(genome, tensors, max_num: int, is_power: bool):
    py_res = evaluate_genome_py(genome, tensors, max_num=max_num, is_power=is_power, include_traces=True)
    rs_res = evaluate_genome_fast(genome, tensors, max_num=max_num, is_power=is_power, include_traces=True)
    for k in PARITY_KEYS:
        assert rs_res[k] == py_res[k], f"Mismatch on {k} (max={max_num}): {rs_res[k]} != {py_res[k]}"
    assert rs_res["head_stats"] == py_res["head_stats"]
    assert rs_res["period_traces"] == py_res["period_traces"]


def test_rust_parity_mega_and_power():
    rng = random.Random(101)
    base = {"w_hot": 0.30, "w_lateness": 0.30, "w_gauss_sum": 0.24, "w_parity": 0.16}
    for max_num, is_power in ((45, False), (55, True)):
        tensors = _synth_tensors(max_num, is_power, seed=max_num)
        # Headless legacy genome + 4-head evolved genomes
        _assert_parity(base, tensors, max_num, is_power)
        for _ in range(4):
            g = mutate_genome(base, sigma=0.09, max_num=max_num, rng=rng)
            _assert_parity(g, tensors, max_num, is_power)


def test_rust_batch_population_parity():
    rng = random.Random(202)
    tensors = _synth_tensors(45, False, seed=77)
    base = {"w_hot": 0.28, "w_lateness": 0.32, "w_gauss_sum": 0.25, "w_parity": 0.15}
    bots = [{"genome": mutate_genome(base, max_num=45, rng=rng), "eval": None} for _ in range(6)]
    evaluate_population_fast(bots, tensors, max_num=45, is_power=False, include_traces=False)
    for b in bots:
        py_res = evaluate_genome_py(b["genome"], tensors, max_num=45, is_power=False, include_traces=False)
        for k in PARITY_KEYS:
            assert b["eval"][k] == py_res[k]
        assert b["eval"]["period_traces"] == []
    assert isinstance(RUST_EVO_AVAILABLE, bool)
