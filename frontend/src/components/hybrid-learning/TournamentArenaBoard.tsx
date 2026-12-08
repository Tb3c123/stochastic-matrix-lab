import React from "react";
import { Dna, Lock, Zap } from "lucide-react";
import { PrestigeTraceCell } from "./PrestigeTraceCell";
import { ArenaKpiStrip } from "./ArenaKpiStrip";
const MEDALS = ["🥇", "🥈", "🥉", "#4", "#5", "#6"];

export const TournamentArenaBoard: React.FC<{
  evo: any;
  isDrawLocked?: boolean;
  compactTop3?: boolean;
  onOpenDeepMode?: () => void;
}> = ({ evo, isDrawLocked = false, compactTop3 = false, onOpenDeepMode }) => {
  if (!evo || !evo.generation) return null;

  const rec6 = Number(evo.recent_6_draws || 0);
  const recTot = Number(evo.recent_total || 30);
  const win6Draws = Number(evo.winning_draws || 0);
  const totalDraws = Number(evo.draws_in_window || 117);
  const monthsLabel = `${Math.max(3, Math.round(Number(evo.days_back || 270) / 30))} Tháng`;
  const squadSz = Number(evo.squad_size || 12);
  const pctBar = Math.min(100, Math.round((win6Draws / Math.max(1, totalDraws)) * 100));
  const board: any[] = evo.leaderboard || [];
  const visibleBoard = compactTop3 ? board.slice(0, 3) : board;

  return (
    <div className="rounded-2xl bg-white border border-slate-200 p-5 md:p-6 space-y-5 shadow-sm">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 pb-4 border-b border-slate-200">
        <div>
          <div className="flex flex-wrap items-center gap-2 mb-1.5">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-sky-50 text-sky-900 border border-sky-200">
              <Dna className={`w-3.5 h-3.5 text-sky-600 ${evo.running ? "animate-spin" : ""}`} />
              {squadSz} Đấu Sĩ • Đời #{evo.generation?.toLocaleString()}
            </span>
            {!compactTop3 && (
              <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-700 border border-slate-200">
                Đã loại {Number(evo.total_culled || 0).toLocaleString()} cá thể
              </span>
            )}
            {isDrawLocked && (
              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
                <Lock className="w-3 h-3" />
                {evo.standby_phase === "final_buy_window" ? "Chốt 16:30 • Mua < 17:45" : "Nghỉ chờ xổ 18:35"}
              </span>
            )}
          </div>
          <h4 className="text-lg md:text-xl font-bold text-slate-900">
            {compactTop3 ? "Top 3 Gia Tộc Dẫn Đầu" : "Đấu Trường Gia Tộc & Hội Đồng 4 Nguồn"}
          </h4>
        </div>
        <div className="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2 font-mono">
          Nhịp:{" "}
          <b className="text-emerald-800">
            {evo.mode === "draw_standby" || isDrawLocked
              ? "⏸️ Tạm Nghỉ Chờ Xổ (0% CPU)"
              : evo.mode === "night_boost" || evo.mode === "night_cooldown"
                ? "🌙 48 Quân Đêm (00:30–07:00)"
                : "⚡ 20 Quân Ngày Tối Ưu (Nhịp 1.5s)"}
          </b>{" "}
          • Vua: <b className="text-amber-800">v{evo.champion_version || 1}</b>
        </div>
      </div>

      {!compactTop3 && (
        <ArenaKpiStrip
          evo={evo}
          monthsLabel={monthsLabel}
          win6Draws={win6Draws}
          totalDraws={totalDraws}
          pctBar={pctBar}
          rec6={rec6}
          recTot={recTot}
        />
      )}

      {visibleBoard.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase text-[11px] border-b border-slate-200">
              <tr>
                <th className="py-2.5 px-3">Hạng</th>
                <th className="py-2.5 px-3">Gia Tộc Đấu Sĩ</th>
                <th className="py-2.5 px-3">Tuổi</th>
                <th className="py-2.5 px-3">Gần Nhất</th>
                <th className="py-2.5 px-3">Tổng {monthsLabel}</th>
                <th className="py-2.5 px-3">Phễu 6/6 • 5/6</th>
                <th className="py-2.5 px-3" title="Chỉ cộng điểm 5/6 (+1.5M) & 6/6 (+15M) lúc 18:35; 3/6 & 4/6 chỉ ghi nhận lịch sử">Thực Chiến 18:35 ⓘ</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 font-mono">
              {visibleBoard.map((b: any, i: number) => (
                <tr key={i} className={b.recent_6_draws > 0 && i === 0 ? "bg-sky-50/60 text-slate-900 font-bold" : "text-slate-700 hover:bg-slate-50"}>
                  <td className="py-2.5 px-3">{MEDALS[i] || `#${b.rank}`}</td>
                  <td className="py-2.5 px-3 font-sans font-semibold text-slate-900 flex items-center gap-1.5">
                    <span>{b.bot_name}</span>
                    {b.live_prestige > 0 && (
                      <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-sky-50 text-sky-800 border border-sky-200 text-[10px] font-bold">
                        <Zap className="w-2.5 h-2.5" /> Thực chiến
                      </span>
                    )}
                  </td>
                  <td className="py-2.5 px-3 text-slate-800 font-semibold">{b.age} đời</td>
                  <td className="py-2.5 px-3 text-amber-800 font-bold">
                    <div>{b.recent_6_draws ?? 0} / {b.recent_total ?? 30} kỳ</div>
                    {b.latest_6_period && <div className="text-[10px] font-normal text-slate-500">#{b.latest_6_period} • {b.latest_6_date}</div>}
                  </td>
                  <td className="py-2.5 px-3 text-emerald-800 font-semibold">{b.winning_draws}/{b.draws_total} kỳ 6/6</td>
                  <td className="py-2.5 px-3 text-slate-700"><b className="text-amber-800">{b.funnel_6_draws ?? 0}</b> phễu 6 • {b.match_5 ?? 0} (5/6)</td>
                  <PrestigeTraceCell livePrestige={b.live_prestige} history={b.live_history} />
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {compactTop3 && board.length > 3 && onOpenDeepMode && (
        <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs text-slate-600">
          <span>Đang xem Top 3 / {board.length} gia tộc (Chế độ Gọn)</span>
          <button onClick={onOpenDeepMode} className="px-3 py-1.5 rounded-lg bg-sky-50 hover:bg-sky-100 text-sky-900 border border-sky-200 font-semibold cursor-pointer transition-colors">
            Mở Chế Độ Chuyên Sâu ({board.length} gia tộc &amp; 20 dòng vé) →
          </button>
        </div>
      )}
    </div>
  );
};
