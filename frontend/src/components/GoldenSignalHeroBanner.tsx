"use client";

import React, { useState, useEffect } from "react";
import { Sparkles, Copy, Check, Dna, Lock, BookmarkCheck } from "lucide-react";
import { GoldenSignalRowCard } from "./home/GoldenSignalRowCard";
import { storageBoughtKey, readBoughtSet, writeBoughtSet } from "./home/dnaCheckUtils";
import { fmtBall, selectDiverseTopRows } from "./home/heroRowUtils";

export const GoldenSignalHeroBanner: React.FC<{
  gameCode: string;
  statusData: any;
  latestDraw?: any;
}> = ({ gameCode, statusData, latestDraw }) => {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [boughtKeys, setBoughtKeys] = useState<Set<string>>(new Set());

  const evo = statusData?.evo_hunter;
  const goldenRows: any[] = statusData?.playable_golden_rows || [];
  const tickets: any[] = statusData?.latest_ai_tickets || [];
  const topRows = statusData ? selectDiverseTopRows(goldenRows, tickets) : [];
  const period = topRows[0]?.target_draw_period || statusData?.latest_ai_ticket?.target_draw_period || "";
  const storeKey = storageBoughtKey(gameCode, period);

  useEffect(() => {
    setBoughtKeys(readBoughtSet(storeKey));
  }, [storeKey]);

  if (!statusData || topRows.length === 0) return null;

  const toggleBought = (rowKey: string) => {
    setBoughtKeys((prev) => {
      const next = new Set(prev);
      if (next.has(rowKey)) next.delete(rowKey);
      else next.add(rowKey);
      writeBoughtSet(storeKey, next);
      return next;
    });
  };

  const rawCnt = topRows.filter((r) => r.row_origin === "raw_genome").length;
  const drawDate = topRows[0]?.target_draw_date || statusData.latest_ai_ticket?.target_draw_date || "";

  const copyText = (key: string, text: string) => {
    navigator.clipboard?.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1800);
  };

  const handleCopyAll = () => {
    const allText = topRows
      .map((r: any, i: number) => `#${i + 1} [${r.council_badge || r.row_label} • ${r.origin_badge || ""}]: ${(r.numbers || []).map(fmtBall).join(" ")}${r.special_number ? ` + ĐB:${fmtBall(r.special_number)}` : ""}`)
      .join("\n");
    copyText("ALL", allText);
  };

  return (
    <div className="rounded-2xl bg-white border border-slate-200 p-5 md:p-6 shadow-sm space-y-5">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b border-slate-200">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-sky-50 text-sky-900 border border-sky-200">
              <Sparkles className="w-3.5 h-3.5 text-sky-600" />
              {`${topRows.length} Bộ Số Chốt (${rawCnt} Gia Tộc + ${topRows.length - rawCnt} DNA)`}
            </span>
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">
              Kỳ #{period} • {drawDate}
            </span>
            {evo?.generation && (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-slate-50 text-slate-700 border border-slate-200">
                <Dna className={`w-3.5 h-3.5 text-sky-600 ${evo.running ? "animate-spin" : ""}`} />
                Đời #{evo.generation.toLocaleString()} • {evo.winning_draws ?? 0}/{evo.draws_in_window || 116} kỳ 6/6
              </span>
            )}
            {statusData.is_draw_locked && (
              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
                <Lock className="w-3 h-3" />
                {statusData.standby_phase === "final_buy_window" ? "Chốt vé 16:30 • Mua trước 17:45" : "Đã đóng vé • Chờ 18:35"}
              </span>
            )}
            {boughtKeys.size > 0 && (
              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
                <BookmarkCheck className="w-3 h-3" /> Đã mua: {boughtKeys.size}/{topRows.length}
              </span>
            )}
          </div>
          <h3 className="text-xl md:text-2xl font-bold text-slate-900">
            Bộ Dãy Số Đẹp Kỳ Sắp Tới ({gameCode === "power_6_55" ? "Power 6/55" : "Mega 6/45"})
          </h3>
        </div>

        <button
          onClick={handleCopyAll}
          className="px-4 py-2.5 rounded-xl text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white flex items-center gap-1.5 cursor-pointer transition-colors shrink-0 self-start lg:self-center"
        >
          {copiedKey === "ALL" ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
          {copiedKey === "ALL" ? "Đã Sao Chép Trọn Bộ!" : "Sao Chép Nguyên Bộ Hội Đồng"}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {topRows.map((gr: any, idx: number) => {
          const rowKey = `${gr.ticket_id || idx}-${gr.row_label}`;
          return (
            <GoldenSignalRowCard
              key={`${rowKey}-${idx}`}
              gr={gr}
              idx={idx}
              copiedKey={copiedKey}
              onCopy={copyText}
              isBought={boughtKeys.has(rowKey)}
              onToggleBought={() => toggleBought(rowKey)}
              latestWinningNums={latestDraw?.winning_numbers}
              latestPeriod={latestDraw?.draw_period}
            />
          );
        })}
      </div>
    </div>
  );
};
