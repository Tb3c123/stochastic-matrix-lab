import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from app.analytics.evo.evo_wheel import nums_to_mask, mask_to_nums, build_deterministic_rows

DATA_DIR = Path("/app/data")
PRESTIGE_PATH = (DATA_DIR / "live_arena_prestige.json") if DATA_DIR.exists() else Path("/tmp/live_arena_prestige.json")
PRESTIGE_REWARDS = {6: 15_000_000.0, 5: 1_500_000.0}


def _read_store() -> Dict[str, Any]:
    if PRESTIGE_PATH.exists():
        try:
            return json.loads(PRESTIGE_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _write_store(data: Dict[str, Any]) -> None:
    PRESTIGE_PATH.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def get_prestige_map(game_code: str) -> Dict[str, float]:
    return dict((_read_store().get(game_code) or {}).get("prestige_by_bot", {}))


def get_prestige_history(game_code: str) -> Dict[str, List[Dict[str, Any]]]:
    return dict((_read_store().get(game_code) or {}).get("history_by_bot", {}))


def attach_prestige_history(game_code: str, evo_info: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not evo_info:
        return evo_info
    hist_map = get_prestige_history(game_code)
    lb = evo_info.get("leaderboard") or []
    new_lb = [{**b, "live_history": list(reversed(hist_map.get(str(b.get("bot_id") or ""), [])[-5:]))} for b in lb]
    champ_hist = new_lb[0]["live_history"] if new_lb else []
    return {**evo_info, "leaderboard": new_lb, "live_history": champ_hist}


def snapshot_squad_for_upcoming_draw(
    game_code: str, target_period: str, population: List[Dict[str, Any]],
    step: Dict[str, Any], max_num: int, is_power: bool,
) -> None:
    """Snapshot strictly 1 unique entry per official tribe_id (no duplicate children or temporary scouts)."""
    store = _read_store()
    g_entry = store.setdefault(game_code, {"prestige_by_bot": {}, "snapshots": {}, "last_scored_period": ""})
    snaps: List[Dict[str, Any]] = []
    seen_tids: Set[str] = set()
    for bot in population:
        tid = str(bot.get("tribe_id") or bot.get("bot_id") or "")
        if not tid.startswith("tribe-") or tid in seen_tids:
            continue
        seen_tids.add(tid)
        masks, _ = build_deterministic_rows(bot["genome"], step, max_num, is_power=is_power, rows_per_draw=20)
        snaps.append({"bot_id": tid, "bot_name": bot["bot_name"], "row_masks": masks})
        if len(snaps) >= 20:
            break

    g_entry["snapshots"][target_period] = {"updated_at": datetime.utcnow().isoformat(), "entries": snaps}
    if len(g_entry["snapshots"]) > 4:
        for k in sorted(g_entry["snapshots"].keys())[:-4]:
            g_entry["snapshots"].pop(k, None)
    _write_store(store)


def score_squad_on_official_draw(
    game_code: str, official_period: str, winning_numbers: List[int], force_recompute: bool = False,
) -> Dict[str, Any]:
    """Score 5/6 & 6/6 live hits (+prestige, x0.85 decay) and record 3/6–6/6 trace history."""
    store = _read_store()
    g_entry = store.setdefault(game_code, {"prestige_by_bot": {}, "history_by_bot": {}, "snapshots": {}, "last_scored_period": ""})
    if not force_recompute and g_entry.get("last_scored_period") == official_period:
        return {"already_scored": True, "winners": 0, "recorded": 0, "details": [], "prestige_by_bot": g_entry.get("prestige_by_bot", {})}

    base_map = {} if force_recompute else (g_entry.get("prestige_by_bot") or {})
    prestige: Dict[str, float] = {
        k: round(float(v) * 0.85, 1)
        for k, v in base_map.items()
        if str(k).startswith("tribe-") and float(v) * 0.85 >= 1000.0
    }
    hist_by_bot: Dict[str, List[Dict[str, Any]]] = dict(g_entry.get("history_by_bot") or {})
    snap = (g_entry.get("snapshots") or {}).get(official_period)
    win_mask = nums_to_mask(winning_numbers)
    max_num = 55 if game_code == "power_6_55" else 45
    winners, best_live_match, details, winning_alerts, seen_bids = 0, 0, [], [], set()

    if snap:
        for item in snap.get("entries", []):
            bid = str(item.get("bot_id") or "")
            if not bid.startswith("tribe-") or bid in seen_bids:
                continue
            seen_bids.add(bid)
            hits = {6: 0, 5: 0, 4: 0, 3: 0}
            matched_rows: List[Dict[str, Any]] = []
            bonus = 0.0
            for m in item.get("row_masks", []):
                mc = (int(m) & win_mask).bit_count()
                if mc >= 3:
                    hits[mc] = hits.get(mc, 0) + 1
                    matched_rows.append({"match": mc, "nums": mask_to_nums(int(m), max_num)})
                if mc in PRESTIGE_REWARDS:
                    bonus += PRESTIGE_REWARDS[mc]
            if bonus > 0:
                winners += 1
                best_live_match = max(best_live_match, 6 if hits.get(6, 0) > 0 else 5)
                prestige[bid] = round(prestige.get(bid, 0.0) + bonus, 1)
            if matched_rows:
                matched_rows.sort(key=lambda r: r["match"], reverse=True)
                hits_out = {str(k): v for k, v in hits.items() if v > 0}
                rec = {
                    "period": official_period, "winning_numbers": list(winning_numbers),
                    "hits": hits_out, "bonus": round(bonus, 1), "scored": bonus > 0,
                    "total_after": round(prestige.get(bid, 0.0), 1), "matched_rows": matched_rows[:5],
                }
                prev = [x for x in hist_by_bot.get(bid, []) if x.get("period") != official_period]
                hist_by_bot[bid] = (prev + [rec])[-12:]
                h_txt = ", ".join(f"{v}×{k}/6" for k, v in hits_out.items())
                b_txt = f"+{int(bonus):,}" if bonus > 0 else "ghi nhận +0"
                details.append(f"{item.get('bot_name') or bid}: {h_txt} ({b_txt})")
                if bonus > 0:
                    top_r = " ".join(f"{x:02d}" for x in matched_rows[0]["nums"])
                    winning_alerts.append(f"• {item.get('bot_name') or bid}: {h_txt} (<code>{top_r}</code>)")

    g_entry["prestige_by_bot"] = prestige
    g_entry["history_by_bot"] = hist_by_bot
    g_entry["last_scored_period"] = official_period
    _write_store(store)
    return {"already_scored": False, "winners": winners, "best_live_match": best_live_match, "recorded": len(details), "details": details, "winning_alerts": winning_alerts, "prestige_by_bot": prestige}
