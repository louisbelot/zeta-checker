const NS = "http://www.w3.org/2000/svg";

export function el(tag, attrs = {}, parent = null) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

export function chart(host, width, height) {
  host.replaceChildren();
  return el("svg", { viewBox: `0 0 ${width} ${height}`, class: "chart", role: "img" }, host);
}

export function xAxis(svg, sx, values, label, y, y0, fmt) {
  const g = el("g", { class: "axis" }, svg);
  for (const v of values) {
    const x = sx(v);
    el("line", { x1: x, x2: x, y1: y0, y2: y }, g);
    const t = el("text", { x, y: y + 16, "text-anchor": "middle" }, g);
    t.textContent = fmt(v);
  }
  const t = el("text", { x: (sx.range0 + sx.range1) / 2, y: y + 34, "text-anchor": "middle" }, g);
  t.textContent = label;
}

export function yAxis(svg, sy, values, label, x, x1, fmt) {
  const g = el("g", { class: "axis" }, svg);
  for (const v of values) {
    const y = sy(v);
    el("line", { x1: x, x2: x1, y1: y, y2: y }, g);
    const t = el("text", { x: x - 6, y: y + 4, "text-anchor": "end" }, g);
    t.textContent = fmt(v);
  }
  const mid = (sy.range0 + sy.range1) / 2;
  const t = el("text", { x: 14, y: mid, transform: `rotate(-90 14 ${mid})`, "text-anchor": "middle" }, g);
  t.textContent = label;
}

export function ranged(scale, r0, r1) {
  scale.range0 = r0;
  scale.range1 = r1;
  return scale;
}

export function superscript(k) {
  const digits = "⁰¹²³⁴⁵⁶⁷⁸⁹";
  return `10${String(k)
    .split("")
    .map((c) => (c === "-" ? "⁻" : digits[c]))
    .join("")}`;
}
