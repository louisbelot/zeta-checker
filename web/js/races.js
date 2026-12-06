import { bisect, decades, grouped, histogram, linear, log10, path, ticks } from "./scale.js";
import { chart, el, ranged, superscript, xAxis, yAxis } from "./svg.js";

const W = 900;
const M = { l: 58, r: 16, t: 12, b: 48 };
const $ = (id) => document.getElementById(id);

async function load(name) {
  const res = await fetch(`data/${name}`);
  if (!res.ok) throw new Error(`${name}: ${res.status}`);
  return res.json();
}

function legend(host, items) {
  host.replaceChildren(
    ...items.map(([text, color]) => {
      const s = document.createElement("span");
      s.style.setProperty("--c", color);
      s.textContent = text;
      return s;
    }),
  );
}

function css(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function sci(x) {
  const k = Math.floor(Math.log10(x) + 1e-12);
  const m = x / 10 ** k;
  return Math.abs(m - 1) < 1e-9 ? superscript(k) : `${m.toFixed(2)}·${superscript(k)}`;
}

function drawE(r) {
  const H = 380;
  const { x, E, pred } = r.curve;
  const lo = Math.min(-0.6, ...E, r.e_bottom[0]);
  const hi = Math.max(3.1, ...E);
  const sx = ranged(log10(x[0], r.limit, M.l, W - M.r), M.l, W - M.r);
  const sy = ranged(linear(lo, hi, H - M.b, M.t), H - M.b, M.t);
  const svg = chart($("chart-e"), W, H);
  const clip = el("clipPath", { id: "plot-e" }, el("defs", {}, svg));
  el("rect", { x: M.l, y: M.t, width: W - M.l - M.r, height: H - M.t - M.b }, clip);

  const sk = ranged((k) => sx(10 ** k), M.l, W - M.r);
  xAxis(svg, sk, decades(x[0], r.limit), "x", H - M.b, M.t, superscript);
  yAxis(svg, sy, ticks(lo, hi, 8), "E(x)", M.l, W - M.r, (v) => v.toFixed(1));

  const plot = el("g", { "clip-path": "url(#plot-e)" }, svg);
  for (const [s, e] of r.clusters) {
    const x0 = sx(s);
    el("rect", { x: x0, y: M.t, width: Math.max(2, sx(e) - x0), height: H - M.t - M.b, fill: css("--warn-soft") }, plot);
  }
  el("line", { x1: M.l, x2: W - M.r, y1: sy(1), y2: sy(1), stroke: css("--muted"), "stroke-dasharray": "5 4" }, plot);
  el("line", { x1: M.l, x2: W - M.r, y1: sy(0), y2: sy(0), stroke: css("--warn") }, plot);
  el("path", { d: path(x, pred, sx, sy), fill: "none", stroke: css("--accent"), "stroke-width": 0.8 }, plot);
  el("path", { d: path(x, E, sx, sy), fill: "none", stroke: css("--exact"), "stroke-width": 1 }, plot);
  el("circle", { cx: sx(r.e_bottom[1]), cy: sy(r.e_bottom[0]), r: 4, fill: css("--warn") }, plot);

  const cursor = el("g", { visibility: "hidden" }, svg);
  const vline = el("line", { y1: M.t, y2: H - M.b, stroke: css("--muted") }, cursor);
  const dotE = el("circle", { r: 3, fill: css("--exact") }, cursor);
  const dotP = el("circle", { r: 3, fill: css("--accent") }, cursor);
  const out = $("readout");
  const idle = `lowest E: ${r.e_bottom[0].toFixed(4)} at x = ${grouped(r.e_bottom[1])} (red dot)`;
  out.textContent = idle;
  svg.addEventListener("pointermove", (ev) => {
    const box = svg.getBoundingClientRect();
    const px = ((ev.clientX - box.left) * W) / box.width;
    const i = bisect(x, sx.invert(px));
    if (px < M.l || px > W - M.r || i < 0) {
      cursor.setAttribute("visibility", "hidden");
      out.textContent = idle;
      return;
    }
    const cx = sx(x[i]);
    vline.setAttribute("x1", cx);
    vline.setAttribute("x2", cx);
    dotE.setAttribute("cx", cx);
    dotE.setAttribute("cy", sy(E[i]));
    dotP.setAttribute("cx", cx);
    dotP.setAttribute("cy", sy(pred[i]));
    cursor.setAttribute("visibility", "visible");
    out.textContent = `x = ${grouped(x[i])}   E(x) = ${E[i].toFixed(4)}   zeros give ${pred[i].toFixed(4)}`;
  });
  svg.addEventListener("pointerleave", () => {
    cursor.setAttribute("visibility", "hidden");
    out.textContent = idle;
  });

  legend($("legend-e"), [
    ["exact count, segmented sieve", css("--exact")],
    [`1 + 2 Re Σ x^(iγ)/ρ over ${grouped(r.zeros)} zeros`, css("--accent")],
    ["mean 1 under GRH", css("--muted")],
    [`stretches where class ${r.a} leads`, css("--warn-soft")],
  ]);
}

function drawLaw(r) {
  const H = 300;
  const { u, pdf } = r.law;
  const bins = histogram(r.curve.E, u[0], u[u.length - 1], 80);
  const top = Math.max(...pdf, ...bins) * 1.08;
  const sx = ranged(linear(u[0], u[u.length - 1], M.l, W - M.r), M.l, W - M.r);
  const sy = ranged(linear(0, top, H - M.b, M.t), H - M.b, M.t);
  const svg = chart($("chart-law"), W, H);
  xAxis(svg, sx, ticks(u[0], u[u.length - 1], 9), "E(x)", H - M.b, M.t, (v) => v.toFixed(1));
  yAxis(svg, sy, ticks(0, top, 5), "density", M.l, W - M.r, (v) => v.toFixed(1));
  const w = (u[u.length - 1] - u[0]) / bins.length;
  bins.forEach((h, k) => {
    const x0 = sx(u[0] + k * w);
    el("rect", { x: x0, y: sy(h), width: sx(u[0] + (k + 1) * w) - x0 - 1, height: sy(0) - sy(h), fill: css("--bar") }, svg);
  });
  const neg = u.map((v, i) => [v, pdf[i]]).filter(([v]) => v <= 0);
  const area = `${path(neg.map((p) => p[0]), neg.map((p) => p[1]), sx, sy)}L${sx(neg[neg.length - 1][0]).toFixed(1)},${sy(0)}L${sx(neg[0][0]).toFixed(1)},${sy(0)}Z`;
  el("path", { d: area, fill: css("--warn") }, svg);
  el("path", { d: path(u, pdf, sx, sy), fill: "none", stroke: css("--accent"), "stroke-width": 1.6 }, svg);
  el("line", { x1: sx(0), x2: sx(0), y1: M.t, y2: H - M.b, stroke: css("--warn") }, svg);
  legend($("legend-law"), [
    [`E(x) at ${grouped(r.curve.x.length)} points spaced evenly in log x`, css("--bar")],
    ["law from the zeros", css("--accent")],
    [`mass below 0: ${(1 - r.density).toExponential(3)}`, css("--warn")],
  ]);
}

function facts(r) {
  const [na, nb, total] = r.counts;
  const rows = [
    [`π(${sci(r.limit)}; ${r.q}, ${r.a})`, grouped(na)],
    [`π(${sci(r.limit)}; ${r.q}, ${r.b})`, grouped(nb)],
    [`π(${sci(r.limit)})`, grouped(total)],
    [`sieve time, ${r.workers} workers`, `${r.seconds} s`],
    [`zeros of L(s, χ) to height ${r.height}`, grouped(r.zeros)],
    ["Turing excess (certified below 1)", r.excess.toFixed(3)],
    [`δ(${r.q}; ${r.b}, ${r.a}) under GRH and LI`, r.density.toFixed(6)],
    [`log share of [2, ${sci(r.limit)}] with ${r.b} ahead or level`, r.log_density.toFixed(6)],
    [`stretches where ${r.a} leads`, grouped(r.regions)],
    ["integers inside them", grouped(r.below)],
    ["integers with a tie", grouped(r.ties)],
    ["largest E(x)", `${r.e_top[0].toFixed(4)} at ${grouped(r.e_top[1])}`],
  ];
  if (r.first) rows.splice(8, 0, ["first lead change", `${grouped(r.first[0])} (prime #${grouped(r.first[1])})`]);
  $("facts").replaceChildren(
    ...rows.map(([k, v]) => {
      const d = document.createElement("div");
      const dt = document.createElement("dt");
      const dd = document.createElement("dd");
      dt.textContent = k;
      dd.textContent = v;
      d.append(dt, dd);
      return d;
    }),
  );
}

function table(host, head, rows) {
  const tr = (cells, tag) => {
    const row = document.createElement("tr");
    for (const c of cells) {
      const td = document.createElement(tag);
      td.textContent = c;
      row.appendChild(td);
    }
    return row;
  };
  host.replaceChildren(tr(head, "th"), ...rows.map((r) => tr(r, "td")));
}

function show(r) {
  $("race-title").textContent = `The race mod ${r.q}: class ${r.b} against class ${r.a}`;
  $("race-text").textContent =
    `E(x) = (π(x;${r.q},${r.b}) - π(x;${r.q},${r.a})) log x / √x, sampled at ${grouped(r.curve.x.length)} points from ` +
    `10³ to ${sci(r.limit)}. Class ${r.a} (the squares) leads only where E(x) drops below the red line. ` +
    `Under GRH the explicit formula turns E(x) into 1 plus a sum over the zeros, drawn in blue.`;
  $("law-text").textContent =
    `Rubinstein and Sarnak (1994) showed that under GRH and linear independence of the zeros, E(x) ` +
    `has a limiting distribution in log x. Its characteristic function is a product of Bessel functions ` +
    `J0(2t/|ρ|) over the zeros, inverted here numerically, with the zeros above ${r.height} replaced by a ` +
    `Gaussian of the right variance. The grey histogram is the exact E(x) from the sieve. It sits to the ` +
    `right of the law because the law is a limit: the prime squares add ½π(√x) log x / √x = 1 + 2/log x + ` +
    `8/log²x + ..., and only the 1 survives. A least-squares fit of exact minus zero sum over the samples ` +
    `gives ${r.offset[0].toFixed(2)}/log x ${r.offset[1] < 0 ? "-" : "+"} ${Math.abs(r.offset[1]).toFixed(3)}.`;
  $("cluster-text").textContent = r.regions
    ? `${grouped(r.regions)} stretches where class ${r.a} is ahead, grouped into clusters (a stretch that ` +
      `starts before twice the end of the previous one joins it). Longest single stretch: ` +
      `${grouped(r.longest[0])} to ${grouped(r.longest[1])}.`
    : `Class ${r.a} never leads up to ${sci(r.limit)}.`;
  table(
    $("clusters"),
    ["first x", "last x", "stretches", "integers"],
    r.clusters.map((c) => c.map(grouped)),
  );
  drawE(r);
  drawLaw(r);
  facts(r);
}

function inequity(data) {
  const H = 320;
  const all = data.moduli.flatMap((m) => m.races.map((row) => [m.q, ...row]));
  const qs = data.moduli.map((m) => m.q);
  const lo = Math.min(...all.map((r) => r[3]));
  const sx = ranged(linear(0, Math.max(...qs) + 1, M.l, W - M.r), M.l, W - M.r);
  const sy = ranged(linear(0.5, 1, H - M.b, M.t), H - M.b, M.t);
  $("ineq-text").textContent =
    `${grouped(all.length)} races δ(q;a,1) with a a nonsquare mod q, computed exactly from ${grouped(data.characters)} ` +
    `primitive characters whose zeros were certified to height ${data.height}, next to the asymptotic series of ` +
    `Fiorilli and Martin (2013) truncated at K = 0 to 3. Click a point or pick a modulus. The smallest density ` +
    `here is ${lo.toFixed(4)}.`;
  const svg = chart($("chart-ineq"), W, H);
  xAxis(svg, sx, ticks(0, Math.max(...qs), 10), "q", H - M.b, M.t, String);
  yAxis(svg, sy, ticks(0.5, 1, 5), "δ(q;a,1)", M.l, W - M.r, (v) => v.toFixed(1));
  const dots = all.map(([q, , , delta]) =>
    el("circle", { cx: sx(q), cy: sy(delta), r: 3.2, fill: css("--bar"), "data-q": q }, svg),
  );
  const select = $("pick-q");
  select.replaceChildren(
    ...qs.map((q) => {
      const o = document.createElement("option");
      o.value = q;
      o.textContent = q;
      return o;
    }),
  );
  const pick = (q) => {
    select.value = q;
    dots.forEach((d) => {
      const on = Number(d.dataset.q) === q;
      d.setAttribute("fill", on ? css("--accent") : css("--bar"));
      d.setAttribute("r", on ? 4.5 : 3.2);
    });
    const m = data.moduli.find((x) => x.q === q);
    table(
      $("ineq-table"),
      ["a", "V", "δ(q;a,1)", "K = 0", "K = 1", "K = 2", "K = 3"],
      m.races.map(([a, V, delta, ...series]) => [
        a,
        V.toFixed(4),
        delta.toFixed(7),
        ...series.map((s) => (s - delta >= 0 ? "+" : "") + (s - delta).toExponential(1)),
      ]),
    );
  };
  svg.addEventListener("click", (ev) => {
    const box = svg.getBoundingClientRect();
    const q = Math.round(sx.invert(((ev.clientX - box.left) * W) / box.width));
    if (qs.includes(q)) pick(q);
  });
  select.addEventListener("change", () => pick(Number(select.value)));
  pick(qs.includes(8) ? 8 : qs[0]);
}

async function main() {
  const races = await Promise.all([load("race3.json"), load("race4.json")]);
  const tabs = $("tabs");
  const buttons = races.map((r) => {
    const b = document.createElement("button");
    b.textContent = `mod ${r.q}`;
    b.addEventListener("click", () => {
      buttons.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      show(r);
      history.replaceState(null, "", `#mod${r.q}`);
    });
    return b;
  });
  tabs.replaceChildren(...buttons);
  const start = races.findIndex((r) => location.hash === `#mod${r.q}`);
  buttons[Math.max(0, start)].click();
}

main().catch((err) => {
  $("race-title").textContent = `Could not load the race data: ${err.message}`;
});
load("inequity.json")
  .then(inequity)
  .catch((err) => {
    $("ineq-text").textContent = `Could not load inequity.json: ${err.message}`;
  });
