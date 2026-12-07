#!/usr/bin/env python3
"""Read-only 5-axis live system & algorithm auditor for stochastic-matrix-lab."""
import json
import subprocess
import sys

INNER_AUDIT = r"""
import json, os, sqlite3, urllib.request

flags = []
def flag(level, msg):
    flags.append(f"[{level}] {msg}")

conn = sqlite3.connect('/app/data/vietlot.db')
cur = conn.cursor()
games = dict(cur.execute('SELECT id, code FROM lottery_games').fetchall())
latest_db = {}
for gid, gcode in games.items():
    r = cur.execute(
        'SELECT draw_period, draw_date, winning_numbers, special_number FROM draw_results '
        'WHERE game_id=? ORDER BY draw_date DESC, draw_period DESC LIMIT 1', (gid,)
    ).fetchone()
    latest_db[gcode] = r
    print(f"DRAW {gcode}: period=#{r[0]} date={r[1]} nums={r[2]} sp={r[3]}")

untagged_pending = cur.execute(
    "SELECT game_code, COUNT(*) FROM saved_tickets WHERE status='pending' "
    "AND COALESCE(json_extract(predicted_analysis, '$.ticket_origin'), '') != 'live_real_time' GROUP BY 1"
).fetchall()
if untagged_pending:
    flag("FAIL", f"Untagged pending tickets found: {untagged_pending}")
else:
    flag("PASS", "All pending tickets properly tagged live_real_time")

for g in ['mega_6_45', 'power_6_55']:
    rows = cur.execute(
        "SELECT status, COALESCE(json_extract(predicted_analysis, '$.ticket_origin'), ''), COUNT(*), "
        "SUM(COALESCE(json_extract(matched_results, '$.total_prize_vnd'), 0)) "
        "FROM saved_tickets WHERE game_code=? GROUP BY 1, 2", (g,)
    ).fetchall()
    print(f"TICKETS {g}: {rows}")
conn.close()

ckpt = json.load(open('/app/data/evo_season_checkpoint.json')) if os.path.exists('/app/data/evo_season_checkpoint.json') else {}
prestige = json.load(open('/app/data/live_arena_prestige.json')) if os.path.exists('/app/data/live_arena_prestige.json') else {}

for g in ['mega_6_45', 'power_6_55']:
    st = json.loads(urllib.request.urlopen(f'http://127.0.0.1:8000/api/v1/auto-cycle/status?game_code={g}').read())['data']
    evo = st.get('evo_hunter') or {}
    lb = evo.get('leaderboard') or []
    gen = evo.get('generation') or 0
    print(
        f"EVO {g}: gen={gen} mode={evo.get('mode')} locked={st.get('is_draw_locked')} "
        f"period=#{evo.get('latest_period')} 6/6={evo.get('winning_draws')}(rec={evo.get('recent_6_draws')}) "
        f"5/6={evo.get('match_5')} 4/6={evo.get('match_4')} golden={len(st.get('playable_golden_rows') or [])}"
    )
    # 1. Anti-rote check
    heads = (evo.get('champion_weights') or {}).get('heads') or []
    if any('pats' in h or 'locked_pats' in h for h in heads):
        flag("FAIL", f"{g}: Memorized pats detected in champion genome!")
    else:
        flag("PASS", f"{g}: Anti-rote verified (0 memorized pats)")

    # 2. Leaderboard monotonicity check (Plan A: 6/6-first -> live_prestige -> recent period -> fitness)
    keys = [
        (
            b.get('recent_6_draws', 0),
            b.get('winning_draws', 0),
            round(float(b.get('live_prestige', 0))),
            b.get('latest_6_period', '') if b.get('recent_6_draws', 0) > 0 else '',
            round(float(b.get('fitness', 0)) + float(b.get('live_prestige', 0)), 2),
        )
        for b in lb
    ]
    if keys != sorted(keys, reverse=True):
        flag("FAIL", f"{g}: Leaderboard rank inversion detected! keys={keys}")
    elif lb:
        flag("PASS", f"{g}: Leaderboard monotonic (#1={lb[0]['bot_name']}, f6={lb[0].get('funnel_6_draws')})")

    # 3. Checkpoint sync check
    ck = ckpt.get(g) or {}
    db_p = latest_db.get(g, ('',))[0]
    if ck.get('latest_period') == db_p and ck.get('gen', 0) > 0:
        flag("PASS", f"{g}: Checkpoint active at gen={ck.get('gen')} (period #{db_p})")
    elif gen > 150:
        flag("WARN", f"{g}: Checkpoint missing or stale (ckpt={ck.get('latest_period')} vs db={db_p})")

    # 4. Live vs backtest isolation check
    wh_l = json.loads(urllib.request.urlopen(f'http://127.0.0.1:8000/api/v1/tickets/winning-history?game_code={g}&prize_tier=live_real_time').read())['data']['summary']
    wh_6 = json.loads(urllib.request.urlopen(f'http://127.0.0.1:8000/api/v1/tickets/winning-history?game_code={g}&prize_tier=jackpot_6').read())['data']['summary']
    print(f"KPI {g}: live_eval={wh_l['total_evaluated_tickets']}(wins={wh_l['total_winning_tickets']}, prize={wh_l['total_prize_vnd']}) | bt_6of6={wh_6['total_winning_tickets']}")
    pr_bots = (prestige.get(g) or {}).get('prestige_by_bot') or {}
    if pr_bots and wh_l['total_winning_tickets'] == 0:
        flag("WARN", f"{g}: Non-zero prestige_by_bot={pr_bots} while live_real_time wins=0 (verify snapshot)")

print("=== AUDIT FLAGS ===")
for f in flags:
    print(" ", f)
"""


def run(cmd):
    return subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)


def main():
    print("=== 1. CONTAINER HEALTH ===")
    st = run(["docker", "stats", "--no-stream", "--format", "{{.Name}} | CPU={{.CPUPerc}} | MEM={{.MemUsage}} | IO={{.BlockIO}}", "vietlot-backend", "vietlot-frontend"])
    print(st.stdout.strip() or st.stderr.strip())
    ins = run(["docker", "inspect", "--format", "{{.Name}} | Started={{.State.StartedAt}} | Restarts={{.RestartCount}} | OOM={{.State.OOMKilled}}", "vietlot-backend", "vietlot-frontend"])
    print(ins.stdout.strip())
    fe = run(["docker", "exec", "vietlot-frontend", "node", "-e", "fetch('http://127.0.0.1:3000/').then(r => console.log('FRONTEND_HTTP:', r.status))"])
    print(fe.stdout.strip() or f"[FAIL] Frontend check failed: {fe.stderr.strip()}")

    print("\n=== 2. DB, ALGO, CHECKPOINT & API AUDIT ===")
    be = run(["docker", "exec", "vietlot-backend", "python3", "-c", INNER_AUDIT])
    print(be.stdout.strip())
    if be.returncode != 0:
        print("[FAIL] Backend audit error:", be.stderr.strip())
        sys.exit(1)

    print("\n=== 3. REPO GUARDRAIL CHECK (<= 150 LINES) ===")
    gr = run(["python3", "/mnt/disk1/Workspace/shared/tools/guardrails/pre_tool_guard.py", "--audit-repo", "/mnt/disk1/Workspace/stochastic-matrix-lab"])
    print(gr.stdout.strip() or gr.stderr.strip())


if __name__ == "__main__":
    main()
