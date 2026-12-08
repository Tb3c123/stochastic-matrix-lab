"use client";

import React, { useState, useEffect, useRef } from "react";
import { API_BASE_URL } from "@/config/api";
import { getClientCache, setClientCache } from "@/lib/clientCache";
import { GoldenSignalHeroBanner } from "./GoldenSignalHeroBanner";
import { TournamentArenaBoard } from "./hybrid-learning/TournamentArenaBoard";
import { ChampionGenomeStrip } from "./hybrid-learning/ChampionGenomeStrip";
import { AiTicketRowsPanel } from "./hybrid-learning/AiTicketRowsPanel";
import { MyNumbersChecker } from "./home/MyNumbersChecker";

interface HybridLearningProps {
  gameCode: string;
  latestDraw?: any;
  refreshTrigger?: number;
  onChampionUpgraded?: () => void;
  onOpenArenaLogs?: () => void;
}

export const HybridLearningDashboard: React.FC<HybridLearningProps> = ({
  gameCode,
  latestDraw,
  refreshTrigger = 0,
  onChampionUpgraded,
  onOpenArenaLogs,
}) => {
  const [statusData, setStatusData] = useState<any>(() => getClientCache(`status:${gameCode}`) || null);
  const [activeTicketIdx, setActiveTicketIdx] = useState<number>(0);
  const [deepMode, setDeepMode] = useState<boolean>(false);
  const champVerRef = useRef<number | null>(null);

  useEffect(() => {
    let mounted = true;
    const cached = getClientCache(`status:${gameCode}`);
    if (cached) {
      setStatusData(cached);
      setActiveTicketIdx(0);
    }
    champVerRef.current = null;

    const fetchStatus = async (initial = false) => {
      if (!initial && typeof document !== "undefined" && document.hidden) return;
      try {
        const res = await fetch(
          `${API_BASE_URL}/api/v1/auto-cycle/status?game_code=${gameCode}`
        );
        const json = await res.json();
        if (mounted && json.success && json.data) {
          setClientCache(`status:${gameCode}`, json.data);
          setStatusData(json.data);
          const newVer = Number(json.data.champion_version || 0);
          if (champVerRef.current !== null && newVer > champVerRef.current) {
            onChampionUpgraded?.();
          }
          champVerRef.current = newVer;
          if (initial && !cached) {
            const batch: any[] = json.data.latest_ai_tickets || [];
            const bestIdx = batch.findIndex((t: any) => t.is_best_ai_ticket);
            setActiveTicketIdx(bestIdx >= 0 ? bestIdx : 0);
          }
        }
      } catch (e) {
        console.error("Fetch auto cycle status failed:", e);
      }
    };

    fetchStatus(true);
    const timer = setInterval(() => fetchStatus(false), 5000);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, [gameCode, refreshTrigger, onChampionUpgraded]);

  if (!statusData) {
    return <div className="h-72 rounded-2xl bg-white border border-slate-200 animate-pulse" />;
  }

  const latestAiTickets: any[] =
    statusData.latest_ai_tickets?.length > 0
      ? statusData.latest_ai_tickets
      : statusData.latest_ai_ticket
        ? [statusData.latest_ai_ticket]
        : [];
  const selectedTicket =
    latestAiTickets[activeTicketIdx] || latestAiTickets[0] || null;
  const aiPoolNums: number[] = Array.from(
    new Set([
      ...(statusData.playable_golden_rows || []).flatMap((r: any) => r.numbers || []),
      ...latestAiTickets.flatMap((t: any) => (t.row_forecasts || []).flatMap((fc: any) => fc.numbers || [])),
    ])
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-slate-200 rounded-2xl px-4 py-2.5 shadow-sm">
        <span className="text-xs font-medium text-slate-600">
          {deepMode ? "Chế độ Chuyên sâu: hiện đủ Đấu Trường, Gen Vô Địch & 20 dòng vé" : "Chế độ Gọn: ưu tiên Số Chốt Hôm Nay & Top 3 Gia Tộc"}
        </span>
        <div className="flex items-center bg-slate-100 p-1 rounded-xl border border-slate-200 text-xs font-bold">
          <button onClick={() => setDeepMode(false)} className={`px-3 py-1 rounded-lg cursor-pointer transition-colors ${!deepMode ? "bg-slate-900 text-white shadow-sm" : "text-slate-600 hover:text-slate-900"}`}>
            Gọn
          </button>
          <button onClick={() => setDeepMode(true)} className={`px-3 py-1 rounded-lg cursor-pointer transition-colors ${deepMode ? "bg-sky-600 text-white shadow-sm" : "text-slate-600 hover:text-slate-900"}`}>
            Chuyên sâu
          </button>
        </div>
      </div>

      <GoldenSignalHeroBanner gameCode={gameCode} statusData={statusData} latestDraw={latestDraw} />

      <MyNumbersChecker gameCode={gameCode} latestDraw={latestDraw} aiPoolNums={aiPoolNums} />

      <TournamentArenaBoard
        evo={statusData.evo_hunter}
        isDrawLocked={!!statusData.is_draw_locked}
        compactTop3={!deepMode}
        onOpenDeepMode={() => setDeepMode(true)}
      />

      {deepMode && (
        <>
          <ChampionGenomeStrip evo={statusData.evo_hunter} />

          {selectedTicket && (
            <AiTicketRowsPanel
              latestAiTickets={latestAiTickets}
              selectedTicket={selectedTicket}
              activeTicketIdx={activeTicketIdx}
              onSelectTicketIdx={setActiveTicketIdx}
            />
          )}

          <div className="flex items-center justify-between bg-white border border-slate-200 rounded-xl px-4 py-3 text-xs">
            <span className="text-slate-600">Nhật ký tự học &amp; kết quả từng nhịp thi đấu được ghi liên tục tại trang chuyên biệt:</span>
            <button onClick={onOpenArenaLogs} className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white font-bold cursor-pointer transition-colors">
              📜 Xem Trang Nhật Ký Thi Đấu →
            </button>
          </div>
        </>
      )}
    </div>
  );
};
