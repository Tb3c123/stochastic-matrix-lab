# System & Algorithm Audit Checklist (`stochastic-matrix-lab`)

## 1. Mathematical & Evolutionary Invariants (`6/6`-First)
- **Zero Rote Memorization:** No static `pats` or `locked_pats` arrays in `evo_wheel.py`, `evo_sniper_wheel.py`, `evo_engine.py`, `tournament_league.py`. Every head evolves ONLY `(wh, wf, wl, wm, wpr, pool_k, stride, offset)`.
- **Strict 6/6-First Dominance:** Ranking tuple MUST prioritize `(recent_6_draws, winning_draws, fitness + live_prestige, funnel_6_draws)`. Never allow additive `5/6` row farming to outscore a `6/6` draw.
- **Sniper 6/6 Closure:** Each head produces `3 Explore Core (ov<=3)` + `2 Sniper 6/6 Closure (ov<=5)` rows so hitting `4/6` or `5/6` NEVER mathematically blocks the `6/6` row.
- **No Rank Inversion:** `lineage_guard.select_diverse_dynasties` uses `_niche_score` for diversity survival, then MUST sort final `survivors` by `_merit_key` so Rank `#1` is strictly the strongest bot.
- **Anti-Stagnation:** `max_same_m6 = 3` caps identical `6/6`-set dynasties; when `stagnation >= 300`, `sigma` escalates to `0.15` with outcross archetypes.

## 2. Lifecycle, Checkpoint & Hardware Invariants
- **Draw-Day Lifecycle (`thermal_pacing.py` + `scheduler.py`):**
  - `16:30 VN`: Seal final 4 Council tickets (`live_real_time`) & pause Arena (`draw_standby`).
  - `18:32–21:30 VN`: Poll official Vietlott draw -> evaluate `pending` tickets (filtered by `game_id`!) -> score `live_prestige` -> wipe checkpoint & start fresh `Đời #0`.
  - No legacy `10:00 AM` job overwriting Council pending tickets.
- **Crash-Safe Checkpoint (`evo_checkpoint.py`):**
  - Atomic `.tmp -> replace` to `/app/data/evo_season_checkpoint.json` on record, every 150 gens, and `finally` shutdown.
  - Resume ONLY when `checkpoint.latest_period == db.latest_period`; wipe 100% fresh on new draw.
- **Hardware Safety:** `vietlot-backend` capped at `--cpus="0.35"`, `day_eco = 4.2s`, `night_boost = 0.26s (00:30–07:00)`. Backtest SQLite history rewritten ONLY on new `6/6` milestone or `16:30` seal.

## 3. Data & UI Consistency Invariants
- **Strict Live vs Backtest Separation:**
  - `live_real_time` tickets shown in `⚡ Thực Chiến (X/Y kỳ trúng)` tab; tier filter pills MUST NOT hijack user into `simulated_backtest` 30B VND view.
  - `🏆 Hồi Tố 6/6 (N)` badge computed independently from `simulated_backtest` `6/6` tickets.
  - `algorithms-performance` excludes `simulated_backtest` from real-world accuracy.
- **Accurate Labels:** `ChampionGenomeStrip` states `Xóa trắng mỗi kỳ mới • Lưu checkpoint chống sụp` and `3 Phễu + 2 Bắn Tỉa`.

## 4. Known Regression Traps to Watch
1. `x is ranked[0]` on copied dicts causing Rank `#1/#2` flip-flop.
2. `select(DrawResult)` missing `.where(DrawResult.game_id == g_obj.id)` during evaluation.
3. Using `docker rm -f` instead of `docker stop -t 10` on `vietlot-backend` (skips `finally` checkpoint flush).
4. Any file exceeding `150 lines` (verify via `pre_tool_guard.py --audit-repo .`).
