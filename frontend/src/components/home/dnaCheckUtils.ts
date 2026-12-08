const PRIMES = new Set([2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53]);

export interface DnaGateItem {
  key: string;
  label: string;
  ok: boolean;
  detail: string;
}

export interface DnaEvalResult {
  passedCount: number;
  total: number;
  sum: number;
  acVal: number;
  evenCnt: number;
  lowCnt: number;
  span: number;
  primesCnt: number;
  distinctTails: number;
  gates: DnaGateItem[];
}

export function parseSixNumbers(raw: string, maxNum: number): number[] | null {
  const matches = raw.match(/\d+/g);
  if (!matches) return null;
  const nums = matches.map((s) => Number(s)).filter((n) => Number.isInteger(n) && n >= 1 && n <= maxNum);
  const uniq = Array.from(new Set(nums));
  return uniq.length === 6 ? uniq.sort((a, b) => a - b) : null;
}

export function evaluateDna8Gates(gameCode: string, numbers: number[]): DnaEvalResult {
  const isPower = gameCode === "power_6_55";
  const nums = [...numbers].sort((a, b) => a - b);
  const sum = nums.reduce((acc, n) => acc + n, 0);
  const [gMin, gMax] = isPower ? [128, 208] : [104, 172];
  const evenCnt = nums.filter((n) => n % 2 === 0).length;

  const diffs = new Set<number>();
  for (let i = 0; i < nums.length; i++) {
    for (let j = i + 1; j < nums.length; j++) diffs.add(nums[j] - nums[i]);
  }
  const acVal = Math.max(0, diffs.size - 5);
  const primesCnt = nums.filter((n) => PRIMES.has(n)).length;
  const distinctTails = new Set(nums.map((n) => n % 10)).size;
  const lowCnt = nums.filter((n) => n <= (isPower ? 28 : 22)).length;

  const decades = nums.map((n) => Math.floor(n / 10));
  const decMap = new Map<number, number>();
  decades.forEach((d) => decMap.set(d, (decMap.get(d) || 0) + 1));
  const maxPerDec = Math.max(...Array.from(decMap.values()));
  const hasTriplet = nums.some((_, i) => i < 4 && nums[i + 1] - nums[i] === 1 && nums[i + 2] - nums[i + 1] === 1);

  const antiCrowd = nums.filter((n) => n > 31).length;
  const span = nums[5] - nums[0];
  const minSpan = isPower ? 26 : 20;

  const gates: DnaGateItem[] = [
    { key: "gauss_sum", label: "Tổng Gauss", ok: sum >= gMin && sum <= gMax, detail: `${sum} (${gMin}–${gMax})` },
    { key: "parity", label: "Chẵn/Lẻ", ok: evenCnt >= 2 && evenCnt <= 4, detail: `${evenCnt}C:${6 - evenCnt}L` },
    { key: "ac_value", label: "AC ≥ 7", ok: acVal >= 7, detail: `AC=${acVal}/10` },
    { key: "primes", label: "Nguyên tố", ok: primesCnt >= 1 && primesCnt <= 4, detail: `${primesCnt} số` },
    { key: "last_digits", label: "Đuôi số", ok: distinctTails >= 4, detail: `${distinctTails}/6 đuôi` },
    { key: "low_high", label: "Thấp/Cao", ok: lowCnt >= 2 && lowCnt <= 4, detail: `${lowCnt}T:${6 - lowCnt}C` },
    { key: "spread_no_triplet", label: "Phân bố đầu", ok: decMap.size >= 3 && maxPerDec <= 3 && !hasTriplet, detail: `${decMap.size} đầu` },
    { key: "anti_crowd_span", label: "Biên độ & >31", ok: antiCrowd >= 1 && span >= minSpan, detail: `Δ${span}, >31:${antiCrowd}` },
  ];
  return { passedCount: gates.filter((g) => g.ok).length, total: 8, sum, acVal, evenCnt, lowCnt, span, primesCnt, distinctTails, gates };
}

export function storageBoughtKey(gameCode: string, period: string): string {
  return `astral_bought:${gameCode}:${period || "current"}`;
}

export function readBoughtSet(key: string): Set<string> {
  if (typeof window === "undefined") return new Set();
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? new Set(JSON.parse(raw)) : new Set();
  } catch {
    return new Set();
  }
}

export function writeBoughtSet(key: string, set: Set<string>): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(key, JSON.stringify(Array.from(set)));
  } catch {
    // ignore storage quota errors
  }
}
