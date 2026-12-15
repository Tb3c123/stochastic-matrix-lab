"use client";

import React from "react";
import { Search, ChevronsUp } from "lucide-react";

export type TicketGroupFilter = "all" | "won" | "dna8";

export interface TicketsFilterBarProps {
  query: string;
  onQueryChange: (q: string) => void;
  filter: TicketGroupFilter;
  onFilterChange: (f: TicketGroupFilter) => void;
  page: number;
  totalPages: number;
  totalCount: number;
  onPageChange: (p: number) => void;
  onCollapseAll: () => void;
}

const FILTERS: { key: TicketGroupFilter; label: string }[] = [
  { key: "all", label: "Tất cả" },
  { key: "won", label: "Có giải" },
  { key: "dna8", label: "Có 8/8 DNA" },
];

const pagerBtn =
  "px-2.5 py-1 rounded-lg border border-sky-200 bg-white text-slate-700 hover:bg-sky-50 disabled:opacity-40 disabled:cursor-not-allowed";

export const TicketsFilterBar: React.FC<TicketsFilterBarProps> = ({
  query, onQueryChange, filter, onFilterChange,
  page, totalPages, totalCount, onPageChange, onCollapseAll,
}) => {
  const safeTotal = Math.max(1, totalPages);
  return (
    <div className="flex flex-col gap-2 p-3 rounded-2xl border border-sky-200 bg-sky-50/60">
      <div className="flex flex-wrap items-center gap-2">
        <label className="relative flex-1 min-w-[180px]">
          <Search className="w-4 h-4 absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => onQueryChange(e.target.value)}
            placeholder="Tìm kỳ # hoặc ngày..."
            className="w-full pl-8 pr-3 py-1.5 text-sm rounded-xl border border-sky-200 bg-white text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-sky-200"
          />
        </label>
        <div className="flex items-center gap-1">
          {FILTERS.map(({ key, label }) => (
            <button
              key={key}
              type="button"
              onClick={() => onFilterChange(key)}
              className={`px-2.5 py-1 text-xs font-semibold rounded-lg border transition-colors ${
                filter === key
                  ? key === "won"
                    ? "bg-emerald-50 border-emerald-300 text-emerald-800"
                    : "bg-slate-900 border-slate-900 text-sky-50"
                  : "bg-white border-sky-200 text-slate-600 hover:bg-sky-50"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <button
          type="button"
          onClick={onCollapseAll}
          className="px-2.5 py-1 text-xs font-semibold rounded-lg border border-sky-200 bg-white text-slate-700 hover:bg-sky-50 flex items-center gap-1"
        >
          <ChevronsUp className="w-3.5 h-3.5" /> Thu gọn hết
        </button>
      </div>
      <div className="flex items-center justify-between gap-2 text-xs">
        <button type="button" className={pagerBtn} disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
          « Trước
        </button>
        <span className="text-slate-700 font-semibold truncate">
          Trang {page}/{safeTotal} ({totalCount} kỳ)
        </span>
        <button type="button" className={pagerBtn} disabled={page >= safeTotal} onClick={() => onPageChange(page + 1)}>
          Sau »
        </button>
      </div>
    </div>
  );
};
