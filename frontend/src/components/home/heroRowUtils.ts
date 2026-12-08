export const fmtBall = (n: number) => (n < 10 ? `0${n}` : `${n}`);

const COUNCIL_SLOTS = [
  { src: "king", prefOrigin: "raw_genome" },
  { src: "runner_up", prefOrigin: "raw_genome" },
  { src: "consensus", prefOrigin: "dna_golden" },
  { src: "maverick", prefOrigin: "dna_golden" },
];

export function selectDiverseTopRows(goldenRows: any[], tickets: any[]): any[] {
  const pool: any[] = [
    ...tickets.flatMap((t: any, tIdx: number) =>
      (t.row_forecasts || []).map((fc: any, rIdx: number) => ({
        ...fc,
        ticket_id: t.id || tIdx,
        council_source: fc.council_source || t.council_source || "",
        council_badge: fc.council_badge || t.council_badge || "",
        row_origin: fc.row_origin || "dna_golden",
        origin_badge:
          fc.origin_badge ||
          (fc.row_origin === "raw_genome" ? "🧬 Nguyên Bản Gia Tộc" : "✨ Chuẩn Vàng 8/8 DNA"),
        row_label: `Vé #${tIdx + 1} • Dãy ${String.fromCharCode(65 + rIdx)}`,
        variant_name: t.variant_name,
        target_draw_period: t.target_draw_period,
        target_draw_date: t.target_draw_date,
        sum: (fc.numbers || []).reduce((a: number, b: number) => a + b, 0),
      }))
    ),
    ...goldenRows,
  ];

  const selected: any[] = [];
  const canAdd = (nums: number[], cap: number) =>
    nums.length === 6 &&
    !selected.some((ex) => {
      const exSet = new Set(ex.numbers || []);
      return nums.filter((n) => exSet.has(n)).length > cap;
    });

  for (const { src, prefOrigin } of COUNCIL_SLOTS) {
    const cands = pool
      .filter((c) => c.council_source === src)
      .sort(
        (a, b) =>
          (a.row_origin === prefOrigin ? -1 : 1) - (b.row_origin === prefOrigin ? -1 : 1) ||
          (b.jackpot_gates_passed ?? 0) - (a.jackpot_gates_passed ?? 0) ||
          (b.row_beauty_score ?? 0) - (a.row_beauty_score ?? 0)
      );
    const pick = cands.find((c) => canAdd(c.numbers || [], 2)) || cands.find((c) => canAdd(c.numbers || [], 3));
    if (pick) selected.push(pick);
  }

  for (const maxShared of [2, 3]) {
    for (const cand of pool) {
      if (selected.length >= 4) break;
      if (!selected.includes(cand) && canAdd(cand.numbers || [], maxShared)) {
        selected.push(cand);
      }
    }
  }
  return selected;
}
