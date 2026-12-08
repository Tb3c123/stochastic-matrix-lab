from typing import Any, Dict, List, Optional, Tuple

try:
    import astral_evo_rs
    RUST_EVO_AVAILABLE = True
except ImportError:
    astral_evo_rs = None
    RUST_EVO_AVAILABLE = False

_WINDOW_CACHE: Dict[Tuple[Any, ...], Any] = {}


def _get_compiled_window(tensors: List[Dict[str, Any]], max_num: int, is_power: bool):
    if not RUST_EVO_AVAILABLE or not tensors:
        return None
    key = (id(tensors), len(tensors), tensors[0].get("draw_period"), tensors[-1].get("draw_period"), max_num, is_power)
    win = _WINDOW_CACHE.get(key)
    if win is None:
        if len(_WINDOW_CACHE) >= 6:
            _WINDOW_CACHE.clear()
        prepared = tensors
        if is_power and any("sp_ranked" not in t for t in tensors):
            prepared = [
                t if "sp_ranked" in t else {
                    **t,
                    "sp_ranked": sorted(range(1, 56), key=lambda n: ((t.get("sp_scores") or {}).get(n, 0.5), -n), reverse=True),
                }
                for t in tensors
            ]
        win = astral_evo_rs.CompiledWindow(prepared, int(max_num), bool(is_power))
        _WINDOW_CACHE[key] = win
    return win


def _pack_genome_heads(genome: Dict[str, Any]) -> Tuple[List[Tuple[Any, ...]], bool]:
    raw_heads = genome.get("heads") or []
    raw_empty = len(raw_heads) == 0
    heads = raw_heads if not raw_empty else [{
        "wh": genome.get("w_hot", 0.25), "wf": genome.get("w_hot_fast", 0.18),
        "wl": genome.get("w_lateness", 0.35), "wm": genome.get("w_markov", 0.22),
        "wpr": genome.get("w_pair", 0.16), "pool_k": 20, "stride": 5, "offset": 0,
    }]
    packed = [
        (
            float(h.get("wh", 0.25)), float(h.get("wf", 0.18)), float(h.get("wl", 0.32)),
            float(h.get("wm", 0.24)), float(h.get("wpr", 0.16)),
            int(h.get("pool_k", 20)), int(h.get("stride", 5)), int(h.get("offset", h_idx * 2)),
        )
        for h_idx, h in enumerate(heads)
    ]
    return packed, raw_empty


def evaluate_batch_rust(
    genomes: List[Dict[str, Any]], tensors: List[Dict[str, Any]], max_num: int,
    is_power: bool = False, rows_per_draw: int = 20, include_traces: bool = False,
) -> Optional[List[Dict[str, Any]]]:
    win = _get_compiled_window(tensors, max_num, is_power)
    if win is None or not genomes:
        return None
    batch = [_pack_genome_heads(g) for g in genomes]
    results = win.evaluate_batch(batch, int(rows_per_draw), bool(include_traces))
    for g, res in zip(genomes, results):
        res["genome"] = g
    return results


def build_period_traces(
    genome: Dict[str, Any], tensors: List[Dict[str, Any]], max_num: int,
    is_power: bool = False, rows_per_draw: int = 20,
) -> List[Dict[str, Any]]:
    if not tensors:
        return []
    win = _get_compiled_window(tensors, max_num, is_power)
    if win is not None:
        res = win.evaluate_batch([_pack_genome_heads(genome)], int(rows_per_draw), True)
        return res[0].get("period_traces") or []
    from app.analytics.evo.evo_wheel import build_deterministic_rows
    traces: List[Dict[str, Any]] = []
    for step in tensors:
        row_masks, sp_picks = build_deterministic_rows(genome, step, max_num, is_power, rows_per_draw)
        traces.append({"draw_period": step["draw_period"], "row_masks": row_masks, "sp_picks": sp_picks})
    return traces
