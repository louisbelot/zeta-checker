export function linear(d0, d1, r0, r1) {
  const k = (r1 - r0) / (d1 - d0);
  const f = (v) => r0 + (v - d0) * k;
  f.invert = (p) => d0 + (p - r0) / k;
  return f;
}

export function log10(d0, d1, r0, r1) {
  const s = linear(Math.log10(d0), Math.log10(d1), r0, r1);
  const f = (v) => s(Math.log10(v));
  f.invert = (p) => 10 ** s.invert(p);
  return f;
}

export function ticks(lo, hi, n = 6) {
  const raw = (hi - lo) / n;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => (hi - lo) / s <= n);
  const digits = Math.max(0, -Math.floor(Math.log10(step)));
  const out = [];
  for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + step * 1e-9; v += step) {
    out.push(Number(v.toFixed(digits)));
  }
  return out;
}

export function decades(lo, hi) {
  const out = [];
  for (let k = Math.ceil(Math.log10(lo) - 1e-12); 10 ** k <= hi * (1 + 1e-12); k++) out.push(k);
  return out;
}

export function path(xs, ys, sx, sy) {
  let d = "";
  for (let i = 0; i < xs.length; i++) {
    d += `${i ? "L" : "M"}${sx(xs[i]).toFixed(1)},${sy(ys[i]).toFixed(1)}`;
  }
  return d;
}

export function bisect(sorted, v) {
  let lo = 0;
  let hi = sorted.length - 1;
  if (v < sorted[0]) return -1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (sorted[mid] <= v) lo = mid;
    else hi = mid - 1;
  }
  return lo;
}

export function histogram(values, lo, hi, bins) {
  const counts = new Array(bins).fill(0);
  const w = (hi - lo) / bins;
  for (const v of values) {
    if (v < lo || v > hi) continue;
    counts[Math.min(bins - 1, Math.floor((v - lo) / w))]++;
  }
  return counts.map((c) => c / (values.length * w));
}

export function grouped(n) {
  return Math.round(n).toLocaleString("en-US");
}
