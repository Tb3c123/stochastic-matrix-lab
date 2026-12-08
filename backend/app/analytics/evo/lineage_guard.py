import random
from typing import Any, Dict, List, Optional, Set, Tuple

TRIBE_TITLES: List[str] = [
    "👑 Gia Tộc Vua 6/6",
    "⚔️ Gia Tộc Cận Vệ Sát Kỳ",
    "🔥 Gia Tộc Hỏa Long",
    "⏳ Gia Tộc Thợ Săn Gan",
    "🔗 Gia Tộc Bậc Thầy Markov",
    "🏛️ Gia Tộc Trường Kỳ",
    "🤝 Gia Tộc Chiến Thần Cặp",
    "🌪️ Gia Tộc Dị Nhân Ngược Dòng",
]


def head_block_sigs(genome: Dict[str, Any]) -> Set[Tuple[Any, ...]]:
    return {
        (round(float(h.get("wh", 0.25)), 2), round(float(h.get("wl", 0.30)), 2), round(float(h.get("wm", 0.24)), 2), int(h.get("pool_k", 20)), int(h.get("stride", 5)), int(h.get("offset", 0)))
        for h in (genome.get("heads") or [])
    }


def genome_signature(genome: Dict[str, Any]) -> Tuple[Any, ...]:
    heads = genome.get("heads") or []
    if not heads:
        return (round(float(genome.get("w_hot", 0.25)), 2), round(float(genome.get("w_lateness", 0.35)), 2))
    return tuple(sorted(head_block_sigs(genome)))


def tribe_label(tribe_idx: int) -> str:
    base = TRIBE_TITLES[tribe_idx % len(TRIBE_TITLES)]
    return base if tribe_idx < len(TRIBE_TITLES) else f"{base} #{tribe_idx // len(TRIBE_TITLES) + 1}"


def _bot_m6_set(bot: Dict[str, Any]) -> Set[int]:
    return set().union(*(s.get("m6_draws", set()) for s in (bot.get("eval") or {}).get("head_stats", [])))


def bot_merit_key(bot: Dict[str, Any], prestige_map: Optional[Dict[str, float]] = None) -> Tuple[int, int, int, int, float, int]:
    """6/6-First ranking: recent_6 -> total winning_draws -> live_prestige -> closest recent 6/6 -> fitness -> funnel_6."""
    ev = bot.get("eval") or {}
    pr = float((prestige_map or {}).get(str(bot.get("tribe_id") or ""), bot.get("live_prestige", 0.0)))
    rec_6 = int(ev.get("recent_6_draws", 0))
    latest_idx = int(ev["latest_6_idx"]) if ev.get("latest_6_idx") is not None else max(_bot_m6_set(bot), default=-1)
    return (rec_6, int(ev.get("winning_draws", 0)), round(pr), latest_idx if rec_6 > 0 else -1, float(ev.get("fitness", 0.0)) + pr, int(ev.get("funnel_6_draws", 0)))


def _niche_score(bot: Dict[str, Any], king_m6: Set[int], is_king: bool = False) -> float:
    novel = 0 if is_king else len(_bot_m6_set(bot) - king_m6)
    return float(bot["eval"]["fitness"]) + float(bot.get("live_prestige", 0.0)) + (novel * 2_500_000.0)


def _is_divergent_enough(cand_g: Dict[str, Any], chosen: List[Dict[str, Any]], max_shared_heads: int = 0) -> bool:
    cs = head_block_sigs(cand_g)
    if not cs:
        return True
    return all(len(cs & head_block_sigs(ex["genome"])) <= max_shared_heads for ex in chosen)


def _m6_under_cap(
    cand: Dict[str, Any], counts: Dict[frozenset, int], cap: int, replaced: Optional[Dict[str, Any]] = None,
) -> bool:
    mk = frozenset(_bot_m6_set(cand))
    if not mk:
        return True
    rep_mk = frozenset(_bot_m6_set(replaced)) if replaced is not None else frozenset()
    cur = counts.get(mk, 0) - (1 if rep_mk == mk else 0)
    return cur < cap


def select_diverse_dynasties(
    ranked: List[Dict[str, Any]], next_size: int, rng: random.Random,
    prestige_map: Optional[Dict[str, float]] = None,
) -> Tuple[List[Dict[str, Any]], int]:
    """Keep 6 (day) / 18 (night) strictly distinct mathematical dynasties (0 shared heads)."""
    survivor_cap = 6 if next_size <= 16 else min(18, next_size // 2)
    survivor_cap = min(survivor_cap, max(4, next_size - 4))
    pmap = prestige_map if prestige_map is not None else {}
    king_m6 = _bot_m6_set(ranked[0]) if ranked else set()

    tribe_ages: Dict[str, int] = {}
    for b in ranked:
        tid = str(b.get("tribe_id") or "")
        if tid.startswith("tribe-"):
            tribe_ages[tid] = max(tribe_ages.get(tid, 0), int(b.get("age", 1)))

    seen_sigs: Set[Tuple[Any, ...]] = set()
    chosen_by_tribe: Dict[str, Dict[str, Any]] = {}
    m6_bucket_counts: Dict[frozenset, int] = {}
    outsiders: List[Dict[str, Any]] = []
    max_same_m6 = max(2, survivor_cap // 4)

    for b in ranked:
        sig = genome_signature(b["genome"])
        if sig in seen_sigs:
            continue
        seen_sigs.add(sig)
        tid = str(b.get("tribe_id") or "")
        m6_key = frozenset(_bot_m6_set(b))
        if tid.startswith("tribe-") and tid not in chosen_by_tribe and _m6_under_cap(b, m6_bucket_counts, max_same_m6) and _is_divergent_enough(b["genome"], list(chosen_by_tribe.values()), 0):
            old_age = tribe_ages.get(tid, int(b.get("age", 1)))
            t_idx = int(tid.split("-")[1]) if tid.split("-")[1].isdigit() else 0
            auth_pr = float(pmap.get(tid, b.get("live_prestige", 0.0) if prestige_map is None else 0.0))
            chosen_by_tribe[tid] = {**b, "bot_id": tid, "tribe_id": tid, "bot_name": tribe_label(t_idx), "age": old_age + 1, "live_prestige": auth_pr}
            if m6_key:
                m6_bucket_counts[m6_key] = m6_bucket_counts.get(m6_key, 0) + 1
        else:
            outsiders.append({**b, "live_prestige": 0.0})

    king_sig = genome_signature(ranked[0]["genome"]) if ranked else ()
    dynasties = list(chosen_by_tribe.values())
    dynasties.sort(key=lambda x: (_niche_score(x, king_m6, is_king=(genome_signature(x["genome"]) == king_sig)), bot_merit_key(x)), reverse=True)
    outsiders.sort(key=lambda x: (_niche_score(x, king_m6), bot_merit_key(x)), reverse=True)

    for cand_out in list(outsiders):
        if len(dynasties) < survivor_cap:
            break
        weakest = dynasties[-1]
        if _niche_score(cand_out, king_m6) > _niche_score(weakest, king_m6) and _m6_under_cap(cand_out, m6_bucket_counts, max_same_m6, weakest) and _is_divergent_enough(cand_out["genome"], dynasties[:-1], 0):
            w_mk, c_mk = frozenset(_bot_m6_set(weakest)), frozenset(_bot_m6_set(cand_out))
            if w_mk:
                m6_bucket_counts[w_mk] = max(0, m6_bucket_counts.get(w_mk, 0) - 1)
            if c_mk:
                m6_bucket_counts[c_mk] = m6_bucket_counts.get(c_mk, 0) + 1
            tid = weakest["tribe_id"]
            t_idx = int(tid.split("-")[1]) if tid.split("-")[1].isdigit() else 0
            dynasties[-1] = {**cand_out, "bot_id": tid, "tribe_id": tid, "bot_name": tribe_label(t_idx), "age": 1, "live_prestige": float(pmap.get(tid, 0.0))}
            dynasties.sort(key=lambda x: (_niche_score(x, king_m6, is_king=(genome_signature(x["genome"]) == king_sig)), bot_merit_key(x)), reverse=True)
            outsiders.remove(cand_out)

    for enforce_cap in (True, False):
        for cap_shared in (0, 1, 2):
            while len(dynasties) < survivor_cap and outsiders:
                pick_idx = next((i for i, ob in enumerate(outsiders) if (not enforce_cap or _m6_under_cap(ob, m6_bucket_counts, max_same_m6)) and _is_divergent_enough(ob["genome"], dynasties, cap_shared)), None)
                if pick_idx is None:
                    break
                nb = outsiders.pop(pick_idx)
                n_mk = frozenset(_bot_m6_set(nb))
                if n_mk:
                    m6_bucket_counts[n_mk] = m6_bucket_counts.get(n_mk, 0) + 1
                orig_tid = str(nb.get("tribe_id") or "")
                keep_orig = orig_tid.startswith("tribe-") and not any(d.get("tribe_id") == orig_tid for d in dynasties)
                tid = orig_tid if keep_orig else f"tribe-{next(i for i in range(survivor_cap + 64) if not any(d.get('tribe_id') == f'tribe-{i}' for d in dynasties))}"
                t_idx = int(tid.split("-")[1]) if tid.split("-")[1].isdigit() else 0
                new_age = tribe_ages.get(tid, int(nb.get("age", 1))) + 1 if keep_orig else 1
                dynasties.append({**nb, "bot_id": tid, "tribe_id": tid, "bot_name": tribe_label(t_idx), "age": new_age, "live_prestige": float(pmap.get(tid, 0.0))})

    survivors = sorted(dynasties[:survivor_cap], key=bot_merit_key, reverse=True)
    return survivors, max(0, len(ranked) - len(survivors))
