"use client";

import React from "react";
import { Trophy, ChevronDown, ChevronUp } from "lucide-react";
import { TicketDateGroup } from "./groupTickets";
import { formatDate, formatVND } from "./ticketFormatters";
import { SavedTicketCard } from "./SavedTicketCard";

interface DateGroupAccordionProps {
  group: TicketDateGroup;
  isCollapsed: boolean;
  onToggleCollapse: () => void;
  expandedId: number | null;
  onToggleExpandTicket: (ticketId: number) => void;
  openRowAudits: Record<string, boolean>;
  onToggleRowAudit: (ticketId: number, rowIdx: number) => void;
}

export const DateGroupAccordion: React.FC<DateGroupAccordionProps> = ({
  group,
  isCollapsed,
  onToggleCollapse,
  expandedId,
  onToggleExpandTicket,
  openRowAudits,
  onToggleRowAudit,
}) => (
  <div className="border border-slate-200 rounded-2xl bg-white overflow-hidden shadow-sm">
    <div
      onClick={onToggleCollapse}
      className="px-3 py-2.5 sm:px-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between gap-2 cursor-pointer hover:bg-sky-50 transition-colors select-none"
    >
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
          <span className="font-bold text-slate-900">#{group.period}</span>
          <span className="text-slate-400">•</span>
          <span className="text-slate-700 font-medium">{formatDate(group.date)}</span>
          {group.goldenRowsCount > 0 ? (
            <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-amber-50 text-amber-900 border border-amber-300">
              8/8 DNA ({group.goldenRowsCount})
            </span>
          ) : (
            <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-slate-100 text-slate-500 border border-slate-200">
              0 DNA
            </span>
          )}
        </div>
        <div className="text-[11px] text-slate-500 truncate">
          {group.tickets.length} vé • {group.totalRows} dãy
        </div>
      </div>

      <div className="flex items-center gap-2 shrink-0">
        {group.winningTicketsCount > 0 ? (
          <span className="px-2 py-1 rounded-lg bg-emerald-50 border border-emerald-300 text-emerald-800 font-bold text-[11px] sm:text-xs flex items-center gap-1 whitespace-nowrap">
            <Trophy className="w-3.5 h-3.5 text-amber-600" />
            Trúng {group.winningTicketsCount} vé • {formatVND(group.totalPrize)}
          </span>
        ) : (
          <span className="text-xs text-slate-500 whitespace-nowrap">0 giải</span>
        )}
        <button
          type="button"
          className="p-1.5 rounded-lg text-slate-600 hover:text-slate-900 bg-white border border-slate-200 hover:bg-slate-100"
          title={isCollapsed ? "Mở rộng kỳ này" : "Thu gọn kỳ này"}
        >
          {isCollapsed ? <ChevronDown className="w-4 h-4" /> : <ChevronUp className="w-4 h-4" />}
        </button>
      </div>
    </div>

    {!isCollapsed && (
      <div className="p-4 sm:p-5 space-y-4 bg-[#fafbfc]">
        {group.tickets.map((ticket) => (
          <SavedTicketCard
            key={ticket.id}
            ticket={ticket}
            isExpanded={expandedId === ticket.id}
            onToggleExpand={() => onToggleExpandTicket(ticket.id)}
            openRowAudits={openRowAudits}
            onToggleRowAudit={onToggleRowAudit}
          />
        ))}
      </div>
    )}
  </div>
);
