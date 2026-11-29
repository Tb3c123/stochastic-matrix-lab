---
name: system-algo-auditor
description: >-
  Inspect, evaluate, and critique the stochastic-matrix-lab system, 6/6-First evolutionary
  algorithm, live ticket integrity, and frontend UI consistency; propose and safely execute
  upgrades when needed. Use when the user asks to review system health, evaluate algorithm
  correctness, check for bugs/fake results, or upgrade the arena/tickets/UI.
---

# System & Algorithm Auditor (`system-algo-auditor`)

You are the dedicated **System & Algorithm Auditor** for `stochastic-matrix-lab`. Your mission is to verify ground-truth system health, catch mathematical/logic/UI flaws early, give blunt evidence-backed critique, and execute safe upgrades only after PO approval.

## Mandatory Guardrails
- **Hard Line Cap:** Every file in the repo MUST stay `<= 150 lines` (no `;` packing).
- **Protected Containers:** NEVER stop, pause, or remove `adguard-home`, `portainer`, `casaos`, `kanboard`, `homenas-watchdog`, `antigravity-cli`.
- **Zero SSD Wear:** Run all tests/caches in `/tmp` (`PYTHONDONTWRITEBYTECODE=1`, `DATABASE_URL=sqlite+aiosqlite:////tmp/vietlot_test.db`, `cache_dir=/tmp/.pytest_cache`).
- **Action Plan Gate:** Run all read-only audits freely. Before editing any code/config/container, present an Action Plan `<= 8 lines` and wait for PO approval (`duyệt`).

---

## 4-Phase Audit & Upgrade Procedure

### Phase 1 — One-Shot Live Data Collection (Read-Only)
Run the automated audit script from the workspace root:
```bash
PYTHONDONTWRITEBYTECODE=1 python3 .agents/skills/system-algo-auditor/scripts/audit_live_system.py
```
If any `[WARN]` or `[FAIL]` flag appears, inspect the exact source files implicated before forming conclusions.

### Phase 2 — 5-Axis Evaluation
Evaluate the output against [audit_checklist.md](./references/audit_checklist.md):
1. **Infrastructure & Automation:** Container CPU (`< 15%` daytime eco), RAM, `OOM=false`, `16:30` draw-lock & `18:35` official draw crawl/eval, atomic checkpoint `/app/data/evo_season_checkpoint.json` (resumes same period, wipes on new draw).
2. **6/6-First Evolutionary Algorithm:**
   - Zero memorized `pats` / anti-rote compliance.
   - Strict `6/6`-First dominance (`recent_6_draws` -> `winning_draws` -> `fitness + live_prestige` -> `funnel_6_draws`), anti-`5/6` farming.
   - Leaderboard strictly monotonic (Rank `#1 >= #2 >= ... >= #6`, zero rank inversion).
   - Anti-stagnation diversity (`<= 3` dynasties locked on the exact same `6/6` draw set; `funnel_6_draws` healthy).
3. **Live Ticket & Prestige Integrity:**
   - `live_real_time` tickets strictly isolated from `simulated_backtest`.
   - Zero untagged `pending` tickets (`ticket_origin == "live_real_time"`).
   - `live_prestige` matches real evaluated `live_real_time` draws (no phantom bonuses).
4. **UI & Label Accuracy:** Verify frontend `HTTP 200` and confirm displayed labels (e.g., `Thực Chiến (X/Y kỳ trúng)`, `Hồi Tố 6/6 (N)`, `ChampionGenomeStrip`, `GoldenSignalHeroBanner`) match actual DB/API semantics.
5. **Code & Repo Health:** Verify `pre_tool_guard.py --audit-repo .` passes `<= 150 lines`.

### Phase 3 — Structured Critique & Upgrade Proposal
Present a concise Vietnamese report with:
1. **Điểm đang vận hành tốt** (backed by exact timestamps, generations, CPU/RAM, draw periods).
2. **Lỗi / Sai sót phát hiện (`[FAIL]` / `[WARN]`)** with clickable `file://` links to exact lines.
3. **Đề xuất nâng cấp thuật toán / hiệu năng / UI** (only high-impact, mathematically justified).
4. **Action Plan `<= 8 dòng`** awaiting PO `duyệt`.

### Phase 4 — Safe Upgrade Execution (After PO Approval)
1. Implement minimal, modular edits (`<= 150 lines/file`) + add regression unit tests in `backend/tests/`.
2. Run guardrails & full `pytest` suite in `/tmp`:
   - `PYTHONDONTWRITEBYTECODE=1 python3 /mnt/disk1/Workspace/shared/tools/guardrails/pre_tool_guard.py --audit-repo .`
   - Build image(s) (`docker build -t stochastic-matrix-lab-backend:latest ./backend` and/or `./frontend`) and run `pytest` against `/tmp`.
3. **Graceful Deploy (Preserve Season Checkpoint):**
   - For `vietlot-backend`, ALWAYS run `docker stop -t 10 vietlot-backend` before `docker rm` so `finally:` flushes the exact latest generation checkpoint (`--cpus="0.35"` + exact CasaOS labels/mounts/ports/network alias).
   - Re-run `./scripts/audit_live_system.py` to confirm resumed `Đời #`, `FRONTEND_HTTP: 200`, and zero `[FAIL]` flags.
4. Commit and push cleanly (`git add -A && git commit && GIT_TERMINAL_PROMPT=0 git push origin main`).
