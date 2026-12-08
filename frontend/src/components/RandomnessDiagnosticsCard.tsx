"use client";

import React, { useEffect, useState } from "react";
import { ShieldCheck, Activity, AlertTriangle, Sparkles } from "lucide-react";
import { API_BASE_URL } from "@/config/api";

interface RandomnessProps {
  gameCode: string;
}

export const RandomnessDiagnosticsCard: React.FC<RandomnessProps> = ({ gameCode }) => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetch(`${API_BASE_URL}/api/v1/analytics/randomness?game_code=${gameCode}&window_size=500`)
      .then((r) => r.json())
      .then((j) => { if (active && j.success && j.data) setData(j.data); })
      .catch((e) => console.error("Fetch randomness failed:", e))
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [gameCode]);

  if (loading && !data) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-6 text-sm text-slate-500 animate-pulse">
        Đang chạy kiểm định Chi-Square, Entropy, ACF &amp; Random Baseline...
      </div>
    );
  }
  if (!data) return null;

  const chi = data.chi_square || {};
  const ent = data.shannon_entropy || {};
  const acf = data.autocorrelation || {};
  const base = data.random_baseline || {};
  const pairs: any[] = data.top_pair_lift || [];
  const anom = data.anomaly_scan || {};

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 md:p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-indigo-700">
            <ShieldCheck className="w-4 h-4" /> Kiểm Định Tính Ngẫu Nhiên &amp; Random Baseline
          </div>
          <h3 className="text-lg font-bold text-slate-900 mt-0.5">
            Chẩn Đoán Thống Kê ({data.total_draws_analyzed} kỳ gần nhất)
          </h3>
        </div>
        <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${chi.verdict === "uniform_pass" ? "bg-emerald-50 text-emerald-700 border border-emerald-200" : "bg-amber-50 text-amber-700 border border-amber-200"}`}>
          {chi.verdict === "uniform_pass" ? "Phân phối đều (p ≥ 0.05)" : "Có độ lệch cục bộ"}
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3.5">
          <div className="text-xs font-medium text-slate-500">Chi-Square (χ² Uniformity)</div>
          <div className="text-xl font-bold text-slate-900 tabular-nums mt-1">p = {chi.p_value}</div>
          <div className="text-xs text-slate-600 tabular-nums mt-0.5">
            χ² = {chi.chi2_stat} (df={chi.df}) · V={chi.cramers_v}
          </div>
        </div>

        <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3.5">
          <div className="text-xs font-medium text-slate-500">Shannon Entropy</div>
          <div className="text-xl font-bold text-slate-900 tabular-nums mt-1">
            {((ent.normalized || 0) * 100).toFixed(2)}%
          </div>
          <div className="text-xs text-slate-600 tabular-nums mt-0.5">
            {ent.entropy_bits} / {ent.max_bits} bits
          </div>
        </div>

        <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3.5">
          <div className="text-xs font-medium text-slate-500">Tự Tương Quan Lag-1 (ACF)</div>
          <div className="text-xl font-bold text-slate-900 tabular-nums mt-1">
            {acf.sum_acf_lag1 >= 0 ? `+${acf.sum_acf_lag1}` : acf.sum_acf_lag1}
          </div>
          <div className="text-xs text-slate-600 tabular-nums mt-0.5">
            Biên 95%: ±{acf.ci95_bound} · Trùng: {acf.mean_overlap}/{acf.expected_overlap}
          </div>
        </div>

        <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3.5">
          <div className="text-xs font-medium text-slate-500">Random Baseline (20 dòng/kỳ)</div>
          <div className="text-sm font-bold text-slate-900 tabular-nums mt-1">
            3/6: {base.expected_hits_per_20_rows?.["3"]} · 4/6: {base.expected_hits_per_20_rows?.["4"]}
          </div>
          <div className="text-xs text-slate-600 tabular-nums mt-1">
            Tổng thực: {base.actual_sum_mean}±{base.actual_sum_std} | MC: {base.mc_sum_mean}±{base.mc_sum_std}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-slate-200 p-4">
          <div className="flex items-center gap-1.5 text-sm font-bold text-slate-800 mb-3">
            <Sparkles className="w-4 h-4 text-indigo-600" /> Top Cặp Số Đồng Xuất Hiện (Empirical Lift)
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            {pairs.slice(0, 9).map((p: any) => (
              <div key={p.pair.join("-")} className="flex items-center justify-between px-2.5 py-1.5 rounded-lg bg-indigo-50/70 border border-indigo-100 text-xs tabular-nums">
                <span className="font-bold text-indigo-950">{String(p.pair[0]).padStart(2, "0")}-{String(p.pair[1]).padStart(2, "0")}</span>
                <span className="text-indigo-700 font-semibold">×{p.lift}</span>
                <span className="text-slate-500">({p.count})</span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 p-4">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-1.5 text-sm font-bold text-slate-800">
              <AlertTriangle className="w-4 h-4 text-amber-600" /> Kỳ Quay Bất Thường (Z ≥ {anom.threshold_z})
            </div>
            <span className="text-xs text-slate-500 tabular-nums">
              {anom.flagged_count || 0}/{anom.total_checked || 0} ({anom.anomaly_rate_pct || 0}%)
            </span>
          </div>
          <div className="space-y-2 max-h-44 overflow-y-auto pr-1">
            {(anom.anomalies || []).slice(0, 5).map((a: any) => (
              <div key={a.draw_period} className="flex flex-wrap items-center justify-between gap-2 text-xs bg-amber-50/50 border border-amber-100 rounded-lg px-2.5 py-1.5">
                <div className="font-semibold text-slate-800 tabular-nums">
                  #{a.draw_period}: {a.winning_numbers.map((n: number) => String(n).padStart(2, "0")).join(" ")}
                </div>
                <div className="flex items-center gap-1.5 text-amber-800">
                  <Activity className="w-3 h-3" />
                  <span className="font-bold tabular-nums">z={a.anomaly_score}</span>
                  <span className="text-slate-600">{a.reasons?.[0]}</span>
                </div>
              </div>
            ))}
            {(!anom.anomalies || anom.anomalies.length === 0) && (
              <div className="text-xs text-slate-500">Không phát hiện kỳ quay vượt ngưỡng bất thường.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
