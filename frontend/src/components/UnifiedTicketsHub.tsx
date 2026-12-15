"use client";

import { type FC, useEffect, useState } from "react";
import { Trophy, Clock, ListChecks, Zap, CheckCircle2 } from "lucide-react";
import { useUnifiedTickets } from "./winning-history/useUnifiedTickets";
import { WinningKpiGrid } from "./winning-history/WinningKpiGrid";
import { WinningTicketCard } from "./winning-history/WinningTicketCard";
import { SavedTicketCard } from "./saved-tickets/SavedTicketCard";
import { DateGroupAccordion } from "./saved-tickets/DateGroupAccordion";
import { TicketsFilterBar, type TicketGroupFilter } from "./winning-history/TicketsFilterBar";

const PAGE_SIZE = 15;

type LatestDraw = { draw_period?: string | number; draw_date?: string };
export const UnifiedTicketsHub: FC<{ gameCode: string; latestDraw?: LatestDraw | null; refreshTrigger: number }> = ({
  gameCode, latestDraw, refreshTrigger,
}) => {
  const [viewMode, setViewMode] = useState<"live" | "winning" | "pending" | "all">("live");
  const [tierFilter, setTierFilter] = useState<string>("jackpot_6");
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [expandedPeriods, setExpandedPeriods] = useState<Record<string, boolean>>({});
  const [openRowAudits, setOpenRowAudits] = useState<Record<string, boolean>>({});

  const [groupQuery, setGroupQuery] = useState("");
  const [groupFilter, setGroupFilter] = useState<TicketGroupFilter>("all");
  const [page, setPage] = useState(1);
  // biome-ignore lint/correctness/useExhaustiveDependencies: Reset pagination whenever the list criteria change.
  useEffect(() => setPage(1), [viewMode, gameCode, groupQuery, groupFilter]);

  const isLive = viewMode === "live";
  const effectiveTier = isLive ? "live_real_time" : tierFilter;
  const { loading, summary, winningTickets, totalWinningRowsCount, backtestJackpotCount, pendingTickets, liveEvaluatedGroups, evaluatedGroups } =
    useUnifiedTickets(gameCode, effectiveTier, refreshTrigger);
  const toggleRowAudit = (ticketId: number, rowIdx: number) =>
    setOpenRowAudits((p) => ({ ...p, [`${ticketId}-${rowIdx}`]: !p[`${ticketId}-${rowIdx}`] }));

  if (loading && winningTickets.length === 0 && pendingTickets.length === 0) {
    return <div className="h-64 rounded-2xl bg-white border border-slate-200 animate-pulse" />;
  }

  const liveWinDraws = liveEvaluatedGroups.filter(([, g]) => g.winningTicketsCount > 0).length;
  const modeTabs = [
    { id: "live" as const, icon: Zap, label: `Thực Chiến (${liveWinDraws}/${liveEvaluatedGroups.length})` },
    { id: "pending" as const, icon: Clock, label: `Chờ Quay (${pendingTickets.length})` },
    { id: "winning" as const, icon: Trophy, label: `Hồi Tố 6/6 (${backtestJackpotCount})` },
    { id: "all" as const, icon: ListChecks, label: `Lịch Sử (${evaluatedGroups.length} kỳ)` },
  ];

  const groups = isLive ? liveEvaluatedGroups : evaluatedGroups;
  const showFilters = viewMode === "all" || (isLive && groups.length > 5);
  const query = groupQuery.trim().replace(/^#/, "");
  const filtered = showFilters ? groups.filter(([, g]) => {
    if (!String(g.period).includes(query) && !g.date.includes(query)) return false;
    if (groupFilter === "won") return g.winningTicketsCount > 0;
    return groupFilter !== "dna8" || g.goldenRowsCount > 0;
  }) : groups;
  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const currentPage = Math.min(page, totalPages);
  const start = (currentPage - 1) * PAGE_SIZE;
  const periodKey = (key: string) => `${gameCode}-${viewMode}-${key}`;
  const collapseAll = () => setExpandedPeriods(prev => ({
    ...prev, ...Object.fromEntries(groups.map(([key]) => [periodKey(key), false])),
  }));
  const toggleTicket = (id: number) => setExpandedId(prev => prev === id ? null : id);
  const emptyStyle = "rounded-2xl bg-white border border-slate-200 p-8 text-center text-sm text-slate-500";

  return (
    <section className="space-y-6">
      <div className="bg-white border border-slate-200 rounded-2xl p-5 md:p-6 shadow-sm space-y-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b border-slate-200">
          <div>
            <h2 className="text-xl md:text-2xl font-bold text-slate-900 flex items-center gap-2">
              <Trophy className="w-6 h-6 text-amber-700" />
              Sổ Vé & Lịch Sử Trúng ({gameCode === "power_6_55" ? "Power 6/55" : "Mega 6/45"})
            </h2>
            <p className="text-xs text-slate-600 mt-1 flex flex-wrap items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-700" />
              <span>
                Đã đồng bộ kết quả chính thức mới nhất:{" "}
                <b className="text-slate-900">
                  Kỳ #{latestDraw?.draw_period || "..."} ({latestDraw?.draw_date || "..."})
                </b>{" "}
                • Vé chốt thực chiến được bảo toàn vĩnh viễn.
              </span>
            </p>
          </div>

          <div className="flex flex-wrap items-center bg-slate-100 p-1 rounded-xl border border-slate-200 gap-1 text-xs font-semibold">
            {modeTabs.map(({ id, icon: Icon, label }) => (
              <button type="button" key={id} onClick={() => {
                setViewMode(id);
                if (id === "winning" && tierFilter === "live_real_time") setTierFilter("jackpot_6");
              }} className={`px-3 py-2 rounded-lg flex items-center gap-1.5 transition-colors cursor-pointer ${
                viewMode === id ? "bg-slate-900 text-white font-bold" : "text-slate-600 hover:text-slate-900"
              }`}>
                <Icon className="w-3.5 h-3.5" /> {label}
              </button>
            ))}
          </div>
        </div>

        <WinningKpiGrid summary={summary} totalWinningRowsCount={totalWinningRowsCount}
          selectedTierFilter={effectiveTier} isLiveMode={isLive}
          onSelectTierFilter={(t) => {
            setTierFilter(t);
            if (!isLive) setViewMode("winning");
          }}
        />
      </div>

      <div className={viewMode === "all" ? "space-y-5" : "space-y-4"}>
        {(isLive || viewMode === "winning") && winningTickets.map(t => (
          <WinningTicketCard key={t.id} ticket={t} isExpanded={expandedId === t.id} onToggleExpand={() => toggleTicket(t.id)} />
        ))}
        {viewMode === "winning" && !winningTickets.length && (
          <div className={emptyStyle}>Đang công phá các kỳ Độc Đắc 6/6 sát hiện tại...</div>
        )}
        {viewMode === "pending" && pendingTickets.map(t => (
          <SavedTicketCard key={t.id} ticket={t} isExpanded={expandedId === t.id}
            onToggleExpand={() => toggleTicket(t.id)} openRowAudits={openRowAudits} onToggleRowAudit={toggleRowAudit} />
        ))}
        {showFilters && (
          <TicketsFilterBar query={groupQuery} onQueryChange={setGroupQuery}
            filter={groupFilter} onFilterChange={setGroupFilter} onCollapseAll={collapseAll}
            page={currentPage} totalPages={totalPages} totalCount={filtered.length} onPageChange={setPage} />
        )}
        {(isLive || viewMode === "all") && !filtered.length && (
          <div className={emptyStyle}>{isLive && !groups.length
            ? "Chưa có kỳ quay thật nào được đối soát (hệ thống sẽ tự lưu vĩnh viễn ngay từ kỳ mở thưởng tiếp theo)."
            : "Không có kỳ quay phù hợp."}</div>
        )}
        {(isLive || viewMode === "all") && filtered.slice(start, start + PAGE_SIZE).map(([id, group], idx) => {
          const key = periodKey(id);
          const expanded = expandedPeriods[key] ?? (isLive && idx === 0);
          return (
            <DateGroupAccordion key={key} group={group} isCollapsed={!expanded}
              onToggleCollapse={() => setExpandedPeriods(prev => ({ ...prev, [key]: !expanded }))}
              expandedId={expandedId} onToggleExpandTicket={toggleTicket}
              openRowAudits={openRowAudits} onToggleRowAudit={toggleRowAudit} />
          );
        })}
      </div>
    </section>
  );
};
