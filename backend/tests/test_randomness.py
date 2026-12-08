import numpy as np
from app.analytics.randomness import (
    analyze_randomness,
    compute_chi_square_uniformity,
    compute_shannon_entropy,
    compute_lag1_acf,
    compute_random_baseline,
    compute_top_pair_lift,
    detect_anomalous_draws,
)


def _make_uniform_draws(n: int = 240, max_num: int = 45, seed: int = 7):
    rng = np.random.default_rng(seed)
    return [
        {
            "draw_period": f"{1000 + i:05d}",
            "winning_numbers": sorted(int(x) for x in (rng.choice(max_num, size=6, replace=False) + 1)),
        }
        for i in range(n)
    ]


def test_uniform_draws_pass_chi_square_entropy_and_acf():
    draws = _make_uniform_draws(300, max_num=45, seed=123)
    chi = compute_chi_square_uniformity(draws, max_num=45)
    ent = compute_shannon_entropy(draws, max_num=45)
    acf = compute_lag1_acf(draws, max_num=45)

    assert chi["df"] == 44
    assert 0.0 <= chi["p_value"] <= 1.0
    assert chi["verdict"] == "uniform_pass"
    assert ent["normalized"] > 0.97
    assert acf["independent_pass"] is True


def test_biased_draws_fail_uniformity_and_trigger_anomaly():
    draws = _make_uniform_draws(100, max_num=45, seed=99)
    # Inject extreme outlier draw (1,2,3,4,5,6) and heavy bias
    draws.append({"draw_period": "99999", "winning_numbers": [1, 2, 3, 4, 5, 6]})
    anom = detect_anomalous_draws(draws, max_num=45, z_threshold=2.0, limit=5)
    flagged_periods = [a["draw_period"] for a in anom["anomalies"]]
    assert "99999" in flagged_periods

    skewed = [{"draw_period": f"S{i}", "winning_numbers": [1, 2, 3, 4, 5, 6]} for i in range(60)]
    chi_skew = compute_chi_square_uniformity(skewed, max_num=45)
    assert chi_skew["verdict"] == "deviation_detected"
    assert chi_skew["p_value"] < 0.001


def test_random_baseline_and_pair_lift_contract():
    draws = _make_uniform_draws(200, max_num=55, seed=11)
    res = analyze_randomness(draws, max_num=55)
    base = res["random_baseline"]
    assert base["total_combinations"] == 28_989_675
    assert base["theoretical_probs"]["6"] == round(1 / 28_989_675, 8)
    assert base["mc_trials"] == 1500
    pairs = compute_top_pair_lift(draws, max_num=55, top_k=5)
    assert len(pairs) <= 5
    if pairs:
        assert pairs[0]["lift"] > 0
