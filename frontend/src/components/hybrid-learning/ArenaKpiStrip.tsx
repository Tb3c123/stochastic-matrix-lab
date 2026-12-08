import React from "react";
import { Trophy, Crosshair, Flame } from "lucide-react";

export const ArenaKpiStrip: React.FC<{
  evo: any;
  monthsLabel: string;
  win6Draws: number;
  totalDraws: number;
  pctBar: number;
  rec6: number;
  recTot: number;
}> = ({ evo, monthsLabel, win6Draws, totalDraws, pctBar, rec6, recTot }) => (
  <div className="grid grid-cols-1 md:grid-cols-4 gap-3.5">
    <div className="md:col-span-2 rounded-xl bg-amber-50/50 border border-amber-200 p-4 space-y-2">
      <div className="flex items-center justify-between text-xs text-slate-600">
        <span className="font-bold flex items-center gap-1.5 text-amber-900">
          <Trophy className="w-4 h-4 text-amber-700" /> CÔNG PHÁ 6/6 TOÀN DẢI {monthsLabel.toUpperCase()}
        </span>
        <span className="font-mono font-bold text-emerald-800">
          Mới nhất: {evo.latest_6_date || "Đang khóa..."}
        </span>
      </div>
      <div className="flex items-baseline gap-3">
        <span className="text-3xl font-extrabold text-amber-900 font-mono">
          {win6Draws} / {totalDraws} KỲ 6/6
        </span>
        <span className="text-xs text-slate-600">
          Quán quân: <b className="text-slate-900">{evo.champion_name}</b>
        </span>
      </div>
      <div className="w-full h-2.5 rounded-full bg-amber-100 overflow-hidden">
        <div className="h-full bg-amber-600 transition-all duration-500" style={{ width: `${pctBar}%` }} />
      </div>
    </div>

    <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 flex flex-col justify-between">
      <span className="text-xs font-bold text-emerald-800 flex items-center gap-1">
        <Crosshair className="w-3.5 h-3.5" /> Mũi Nhọn {recTot} Kỳ Gần Nhất
      </span>
      <div className="text-2xl font-extrabold text-slate-900 font-mono">
        {rec6} / {recTot} <span className="text-xs text-slate-500 font-normal">kỳ gần</span>
      </div>
      <span className="text-[11px] text-slate-600">
        Tiệm cận sắp nổ thêm: <b className="text-slate-900">{evo.match_5 || 0} dãy 5/6</b>
      </span>
    </div>

    <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 flex flex-col justify-between">
      <span className="text-xs font-bold text-sky-800 flex items-center gap-1">
        <Flame className="w-3.5 h-3.5" /> Uy Tín Thắng Giờ Quay Thật
      </span>
      <div className="text-2xl font-extrabold text-sky-800 font-mono">
        +{Number(evo.live_prestige || 0).toLocaleString()}
      </div>
      <span className="text-[11px] text-slate-600">
        Chỉ cộng điểm 5/6 (+1.5M) &amp; 6/6 (+15M) lúc 18:35 (x0.85/kỳ); 3/6–4/6 chỉ ghi lịch sử
      </span>
    </div>
  </div>
);
