import React, { useState } from "react";

export interface LiveHitRow {
  match: number;
  nums: number[];
}

export interface LivePrestigeRecord {
  period: string;
  winning_numbers?: number[];
  hits?: Record<string, number>;
  bonus: number;
  scored: boolean;
  total_after?: number;
  matched_rows?: LiveHitRow[];
}

const fmtHits = (hits?: Record<string, number>): string => {
  if (!hits) return "";
  return ["6", "5", "4", "3"]
    .filter((k) => Number(hits[k] || 0) > 0)
    .map((k) => `${hits[k]}×${k}/6`)
    .join(", ");
};

export const PrestigeTraceCell: React.FC<{
  livePrestige?: number;
  history?: LivePrestigeRecord[];
}> = ({ livePrestige = 0, history = [] }) => {
  const [open, setOpen] = useState(false);
  const pts = Number(livePrestige || 0);
  const items = Array.isArray(history) ? history : [];
  const latest = items[0];

  const tooltip = items.length > 0
    ? items
        .map((r) => `#${r.period}: ${fmtHits(r.hits)} (${r.bonus > 0 ? `+${Number(r.bonus).toLocaleString()}` : "ghi nhận +0"})`)
        .join("\n")
    : pts > 0
      ? "Điểm tích lũy trước bản nâng cấp trace (tự giảm x0.85/kỳ)"
      : "Chưa có kỳ thực chiến nào chạm >=3/6";

  return (
    <td className="py-2.5 px-3 align-top" title={tooltip}>
      <div className={pts > 0 ? "text-blue-800 font-semibold" : "text-slate-500 font-semibold"}>
        +{pts.toLocaleString()}
      </div>
      {latest ? (
        <div className="mt-0.5 space-y-1 font-sans">
          <div className="flex flex-wrap items-center gap-1 text-[10px]">
            <span className={latest.scored ? "text-emerald-800 font-bold" : "text-slate-600"}>
              #{latest.period}: {fmtHits(latest.hits)} {latest.bonus > 0 ? `(+${Number(latest.bonus).toLocaleString()})` : "(+0đ)"}
            </span>
            <button
              type="button"
              onClick={() => setOpen((v) => !v)}
              className="text-blue-700 hover:underline font-semibold cursor-pointer"
            >
              {open ? "Ẩn" : `Trace (${items.length})`}
            </button>
          </div>
          {open && (
            <div className="mt-1 p-2 rounded-lg bg-slate-50 border border-slate-200 space-y-1.5 text-[10px] text-slate-700 max-w-[260px]">
              {items.map((r, idx) => (
                <div key={`${r.period}-${idx}`} className="border-b last:border-b-0 border-slate-200 pb-1 last:pb-0">
                  <div className="font-mono font-bold text-slate-800">
                    #{r.period} • {fmtHits(r.hits)}{" "}
                    <span className={r.bonus > 0 ? "text-emerald-700" : "text-slate-500"}>
                      {r.bonus > 0 ? `+${Number(r.bonus).toLocaleString()}` : "(ghi nhận +0đ)"}
                    </span>
                  </div>
                  {(r.matched_rows || []).slice(0, 3).map((mr, mi) => (
                    <div key={mi} className="font-mono text-[10px] text-slate-600">
                      • {mr.match}/6: [{mr.nums.map((n) => String(n).padStart(2, "0")).join("-")}]
                    </div>
                  ))}
                </div>
              ))}
            </div>
          )}
        </div>
      ) : pts > 0 ? (
        <div className="text-[10px] font-sans text-slate-400">Điểm cũ trước trace (x0.85/kỳ)</div>
      ) : null}
    </td>
  );
};
