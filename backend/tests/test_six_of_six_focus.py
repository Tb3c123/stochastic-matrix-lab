import random
from types import SimpleNamespace
from datetime import datetime
from app.analytics.evo.evo_wheel import nums_to_mask
from app.analytics.evo.evo_sniper_wheel import sniper_closure_row
from app.analytics.evo.lineage_guard import select_diverse_dynasties
from app.services.tickets.history import build_winning_history


def _make_bot(tid: str, fitness: float, m6_idx: set, rec_6: int = 0, m5: int = 0, f6: int = 0, offset: int = 0):
    return {
        "bot_id": tid,
        "tribe_id": tid,
        "bot_name": tid,
        "age": 10,
        "live_prestige": 0.0,
        "genome": {"heads": [{"wh": 0.25, "wf": 0.2, "wl": 0.3, "wm": 0.2, "wpr": 0.15, "pool_k": 18, "stride": 5, "offset": offset}]},
        "eval": {
            "fitness": fitness,
            "recent_6_draws": rec_6,
            "winning_draws": len(m6_idx),
            "match_5": m5,
            "funnel_6_draws": f6,
            "head_stats": [{"m6_draws": m6_idx}],
        },
    }


def test_lineage_guard_never_inverts_rank1_and_rank2():
    """Stronger 6/6 bot MUST stay Rank #1 even when Rank #2 hit a novel 6/6 draw."""
    king = _make_bot("tribe-4", fitness=5_294_016.0, m6_idx={10}, rec_6=0, m5=0, f6=5, offset=1)
    runner = _make_bot("tribe-1", fitness=5_255_016.0, m6_idx={20}, rec_6=0, m5=0, f6=2, offset=2)
    m5_farmer = _make_bot("tribe-2", fitness=95_000.0, m6_idx=set(), rec_6=0, m5=25, f6=1, offset=3)
    survivors, _ = select_diverse_dynasties([king, runner, m5_farmer], next_size=12, rng=random.Random(42))
    assert survivors[0]["tribe_id"] == "tribe-4"
    assert survivors[1]["tribe_id"] == "tribe-1"
    assert survivors[2]["tribe_id"] == "tribe-2"


def test_lineage_guard_caps_same_m6_local_optimum():
    """At most 3/6 dynasties may lock onto the exact same 6/6 draw (no outsider usurp bypass or age=1 ping-pong)."""
    same_m6 = [_make_bot(f"tribe-{i}", 10_200_000.0 - i * 1000, {99}, rec_6=1, f6=10, offset=i) for i in range(5)]
    novel_hunters = [
        _make_bot("tribe-5", 160_000.0, set(), rec_6=0, f6=22, offset=9),
        _make_bot("tribe-6", 150_000.0, {77}, rec_6=1, f6=14, offset=10),
        _make_bot("tribe-7", 140_000.0, {55}, rec_6=0, f6=12, offset=11),
    ]
    survivors, _ = select_diverse_dynasties(same_m6 + novel_hunters, next_size=12, rng=random.Random(7))
    assert survivors[0]["tribe_id"] == "tribe-0"
    assert sum(1 for s in survivors if s["eval"]["head_stats"][0]["m6_draws"] == {99}) <= 3
    assert any(s["eval"]["funnel_6_draws"] == 22 for s in survivors)
    assert all(s["age"] == 11 for s in survivors)


def test_sharp_funnel_scores_higher_than_bloated_funnel():
    """A tight pool_k=14 funnel capturing 6/6 must earn strictly higher funnel fitness than a bloated pool_k=26 funnel."""
    from app.analytics.evo.evo_engine import evaluate_genome_fast
    win = [1, 2, 3, 4, 5, 6]
    scores = {n: 1.0 - (n / 100.0) for n in range(1, 46)}
    step = {
        "draw_period": "01594", "draw_date": "2026-11-27", "win_mask": nums_to_mask(win),
        "win_nums": win, "special_num": None, "ewma": scores, "ewma_fast": scores,
        "hazard": scores, "markov": scores, "pair": scores, "sp_scores": {},
    }
    base_h = {"wh": 0.25, "wf": 0.2, "wl": 0.3, "wm": 0.2, "wpr": 0.15, "stride": 7, "offset": 3}
    tight = evaluate_genome_fast({"heads": [{**base_h, "pool_k": 14}]}, [step], max_num=45, is_power=False)
    bloated = evaluate_genome_fast({"heads": [{**base_h, "pool_k": 26}]}, [step], max_num=45, is_power=False)
    assert tight["funnel_6_draws"] == bloated["funnel_6_draws"] == 1
    assert tight["fitness"] > bloated["fitness"]


def test_sniper_closure_row_allows_closing_sixth_ball_over_5of6():
    """Sniper closure must allow overlap <= 5 so a 5/6 row never blocks the 6/6 row."""
    funnel = list(range(1, 17))
    full_ranked = list(range(1, 46))
    near_miss_mask = nums_to_mask([1, 2, 3, 4, 5, 16])
    row = sniper_closure_row(funnel, full_ranked, [near_miss_mask], slot=0, stride=5, offset=0)
    assert row.bit_count() == 6
    assert row != near_miss_mask
    assert (row & near_miss_mask).bit_count() >= 4


from pathlib import Path
from app.services.evo_checkpoint import save_season_checkpoint, load_season_checkpoint, clear_season_checkpoint


def test_season_checkpoint_resumes_same_period_and_resets_on_new_draw(tmp_path: Path):
    ckpt_file = tmp_path / "evo_season_checkpoint.json"
    pop = [_make_bot(f"tribe-{i}", 100.0, set(), offset=i) for i in range(6)]
    save_season_checkpoint(
        "mega_6_45", "01594", "2026-11-27", gen=2450, champ_version=9,
        saved_hist_cnt=464, stagnation=12, total_culled=9800,
        best_sig=(1, 2, 10_500_000.0, 14), best_m6=(1, 2), population=pop, path=ckpt_file,
    )
    resumed = load_season_checkpoint("mega_6_45", "01594", {"tribe-0": 25000.0}, path=ckpt_file)
    assert resumed is not None
    assert resumed["gen"] == 2450
    assert resumed["champ_version"] == 9
    assert resumed["best_m6"] == (1, 2)
    assert len(resumed["population"]) == 6
    assert resumed["population"][0]["live_prestige"] == 25000.0

    # Brand-new official draw -> MUST NOT resume (100% fresh anti-rote season!)
    assert load_season_checkpoint("mega_6_45", "01595", {}, path=ckpt_file) is None
    clear_season_checkpoint("mega_6_45", path=ckpt_file)
    assert load_season_checkpoint("mega_6_45", "01594", {}, path=ckpt_file) is None


def test_winning_history_strictly_separates_live_and_backtest():
    live_t = SimpleNamespace(
        id=1, game_code="mega_6_45", strategy="hybrid_ai_learned", target_draw_period="01593",
        target_draw_date="2026-11-25", rows_data=[[1, 2, 3, 4, 5, 6]], created_at=datetime.utcnow(),
        predicted_analysis={"ticket_origin": "live_real_time"},
        matched_results={"rows_evaluation": [{"match_count": 2, "prize_amount": 0, "prize_name": "Không trúng"}]},
    )
    bt_t = SimpleNamespace(
        id=2, game_code="mega_6_45", strategy="hybrid_ai_learned", target_draw_period="01552",
        target_draw_date="2026-08-21", rows_data=[[7, 26, 31, 38, 43, 45]], created_at=datetime.utcnow(),
        predicted_analysis={"ticket_origin": "simulated_backtest"},
        matched_results={"rows_evaluation": [{"match_count": 6, "prize_amount": 12_000_000_000, "prize_name": "Jackpot 1"}]},
    )
    live_out = build_winning_history([live_t, bt_t], prize_tier="live_real_time")
    bt_out = build_winning_history([live_t, bt_t], prize_tier="jackpot_6")
    assert live_out["summary"]["total_evaluated_tickets"] == 1
    assert live_out["summary"]["total_prize_vnd"] == 0
    assert bt_out["summary"]["total_evaluated_tickets"] == 1
    assert bt_out["summary"]["total_prize_vnd"] == 12_000_000_000


def test_plan_a_ranks_live_prestige_and_closer_recent_6_above_funnel_fitness():
    live_closer = {**_make_bot("tribe-1", 15_000_000.0, {115}, rec_6=1, f6=2, offset=1), "live_prestige": 400_000.0}
    closer_zero_pr = _make_bot("tribe-2", 15_500_000.0, {116}, rec_6=1, f6=3, offset=2)
    funnel_heavy = _make_bot("tribe-3", 19_000_000.0, {90}, rec_6=1, f6=40, offset=3)
    survivors, _ = select_diverse_dynasties([funnel_heavy, closer_zero_pr, live_closer], next_size=12, rng=random.Random(9))
    assert [s["tribe_id"] for s in survivors[:3]] == ["tribe-1", "tribe-2", "tribe-3"]
