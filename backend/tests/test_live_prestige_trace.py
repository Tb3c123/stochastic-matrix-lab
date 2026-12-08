from pathlib import Path
from app.analytics.evo.evo_wheel import nums_to_mask
from app.services import live_arena_scorer as las


def test_live_scorer_only_points_5_and_6_but_traces_3_and_4(tmp_path: Path):
    orig = las.PRESTIGE_PATH
    las.PRESTIGE_PATH = tmp_path / "prestige.json"
    try:
        snaps = {
            "99001": {
                "entries": [
                    {
                        "bot_id": "tribe-0",
                        "bot_name": "👑 Gia Tộc Vua 6/6",
                        "row_masks": [nums_to_mask([1, 2, 3, 4, 20, 21]), nums_to_mask([1, 2, 3, 22, 23, 24])],
                    },
                    {
                        "bot_id": "tribe-1",
                        "bot_name": "⚔️ Gia Tộc Cận Vệ Sát Kỳ",
                        "row_masks": [nums_to_mask([1, 2, 3, 4, 5, 30])],
                    },
                ]
            }
        }
        las._write_store({"mega_6_45": {"prestige_by_bot": {}, "history_by_bot": {}, "snapshots": snaps, "last_scored_period": ""}})
        sc = las.score_squad_on_official_draw("mega_6_45", "99001", [1, 2, 3, 4, 5, 6])
        assert sc["already_scored"] is False
        assert sc["winners"] == 1
        assert sc["recorded"] == 2
        assert "tribe-0" not in sc["prestige_by_bot"]
        assert sc["prestige_by_bot"]["tribe-1"] == 1_500_000.0

        hist = las.get_prestige_history("mega_6_45")
        assert hist["tribe-0"][0]["hits"] == {"4": 1, "3": 1}
        assert hist["tribe-0"][0]["bonus"] == 0.0
        assert hist["tribe-0"][0]["scored"] is False
        assert len(hist["tribe-0"][0]["matched_rows"]) == 2
        assert hist["tribe-1"][0]["hits"] == {"5": 1}
        assert hist["tribe-1"][0]["bonus"] == 1_500_000.0
        assert hist["tribe-1"][0]["scored"] is True

        evo = las.attach_prestige_history("mega_6_45", {"leaderboard": [{"bot_id": "tribe-0"}, {"bot_id": "tribe-1"}]})
        assert len(evo["leaderboard"][0]["live_history"]) == 1
        assert evo["leaderboard"][1]["live_history"][0]["bonus"] == 1_500_000.0
    finally:
        las.PRESTIGE_PATH = orig
