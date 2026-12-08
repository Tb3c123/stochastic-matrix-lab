"use client";

import React, { useState } from "react";
import { FlaskConical, Shuffle, CheckCircle2, XCircle, ChevronDown, ChevronUp } from "lucide-react";
import { DnaEvalResult, evaluateDna8Gates, parseSixNumbers } from "./dnaCheckUtils";

const fmtBall = (n: number) => (n < 10 ? `0${n}` : `${n}`);

export const MyNumbersChecker: React.FC<{
  gameCode: string;
  latestDraw?: any;
  aiPoolNums?: number[];
}> = ({ gameCode, latestDraw, aiPoolNums = [] }) => {
  const [open, setOpen] = useState(false);
  const [raw, setRaw] = useState("");
  const [picked, setPicked] = useState<number[] | null>(null);
  const [result, setResult] = useState<DnaEvalResult | null>(null);
  const [err, setErr] = useState("");
  const maxNum = gameCode === "power_6_55" ? 55 : 45;

  const runCheck = (inputStr: string) => {
    const nums = parseSixNumbers(inputStr, maxNum);
    if (!nums) {
      setErr(`Vui lòng nhập đúng 6 số khác nhau từ 01 đến ${maxNum}.`);
      setPicked(null);
      setResult(null);
      return;
    }
    setErr("");
    setPicked(nums);
    setResult(evaluateDna8Gates(gameCode, nums));
  };

  const handleRandomPick = () => {
    const bag = Array.from({ length: maxNum }, (_, i) => i + 1);
    for (let i = bag.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [bag[i], bag[j]] = [bag[j], bag[i]];
    }
    const sample = bag.slice(0, 6).sort((a, b) => a - b);
    const text = sample.map(fmtBall).join(" ");
    setRaw(text);
    runCheck(text);
  };

  const winSet = new Set<number>(latestDraw?.winning_numbers || []);
  const aiSet = new Set<number>(aiPoolNums);
  const drawHits = picked ? picked.filter((n) => winSet.has(n)).length : 0;
  const aiOverlap = picked ? picked.filter((n) => aiSet.has(n)).length : 0;
  const badgeTone = !result
    ? ""
    : result.passedCount === 8
      ? "bg-emerald-50 text-emerald-800 border-emerald-300"
      : result.passedCount >= 6
        ? "bg-sky-50 text-sky-900 border-sky-200"
        : "bg-amber-50 text-amber-800 border-amber-200";

  return (
    <div className="rounded-2xl bg-white border border-slate-200 px-4 py-3.5 md:px-5 shadow-sm space-y-3.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
          <FlaskConical className="w-4 h-4 text-sky-600" />
          <span>Kiểm tra 6 số tự chọn theo 8-Gate DNA</span>
        </div>
        <button
          onClick={() => setOpen((v) => !v)}
          className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-sky-50 hover:bg-sky-100 text-sky-900 border border-sky-200 flex items-center gap-1 cursor-pointer transition-colors"
        >
          {open ? "Thu gọn" : "Mở kiểm tra"}
          {open ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        </button>
      </div>

      {open && (
        <div className="pt-2 border-t border-slate-100 space-y-3.5">
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              value={raw}
              onChange={(e) => setRaw(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && runCheck(raw)}
              placeholder={`Nhập 6 số (01–${maxNum}), vd: 05 12 19 27 34 41`}
              className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-sky-500"
            />
            <div className="flex items-center gap-2">
              <button
                onClick={() => runCheck(raw)}
                className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold cursor-pointer transition-colors"
              >
                Kiểm tra
              </button>
              <button
                onClick={handleRandomPick}
                className="px-3 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold border border-slate-200 flex items-center gap-1 cursor-pointer transition-colors"
              >
                <Shuffle className="w-3.5 h-3.5" /> Gợi ý ngẫu nhiên
              </button>
            </div>
          </div>

          {err && <p className="text-xs font-medium text-amber-700">{err}</p>}

          {picked && result && (
            <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-2">
                  {picked.map((n) => (
                    <span
                      key={n}
                      className={`w-9 h-9 rounded-full font-bold text-sm flex items-center justify-center font-mono border ${
                        winSet.has(n)
                          ? "bg-emerald-600 text-white border-emerald-700 ring-2 ring-emerald-300"
                          : "bg-white text-slate-900 border-slate-300"
                      }`}
                    >
                      {fmtBall(n)}
                    </span>
                  ))}
                </div>
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className={`px-2.5 py-1 rounded-lg font-bold border ${badgeTone}`}>
                    {result.passedCount}/8 DNA
                  </span>
                  {latestDraw?.draw_period && (
                    <span className="px-2.5 py-1 rounded-lg bg-white border border-slate-200 font-semibold text-slate-700">
                      Trùng {drawHits}/6 kỳ #{latestDraw.draw_period}
                    </span>
                  )}
                  {aiPoolNums.length > 0 && (
                    <span className="px-2.5 py-1 rounded-lg bg-sky-50 border border-sky-200 font-semibold text-sky-900">
                      Trùng {aiOverlap} số với bộ AI
                    </span>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {result.gates.map((g) => (
                  <div key={g.key} className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-xs ${g.ok ? "bg-emerald-50/70 border-emerald-200 text-emerald-900" : "bg-white border-slate-200 text-slate-500"}`}>
                    {g.ok ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" /> : <XCircle className="w-3.5 h-3.5 text-slate-400 shrink-0" />}
                    <div className="truncate"><span className="font-semibold">{g.label}:</span> <span className="font-mono text-[11px]">{g.detail}</span></div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
