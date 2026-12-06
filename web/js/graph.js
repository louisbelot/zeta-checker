import { ancestors, hidden, layout, search, tree } from "./icicle.js";
import { grouped } from "./scale.js";
import { chart, el } from "./svg.js";

const ROW = 26;
const DEPTH = 12;
const $ = (id) => document.getElementById(id);
const dark = matchMedia("(prefers-color-scheme: dark)");

let data;
let t;
let focus = -1;
let picked = -1;

function folder(i) {
  const parts = data.at[i].split("/");
  return parts.length > 2 ? parts[1] : parts[0];
}

function color(i) {
  let h = 0;
  for (const c of folder(i)) h = (h * 31 + c.charCodeAt(0)) % 360;
  return dark.matches ? `hsl(${h} 32% 30%)` : `hsl(${h} 48% 80%)`;
}

function fit(name, width) {
  const room = Math.floor((width - 8) / 6.7);
  const short = name.split(".").pop();
  if (room < 4) return "";
  return short.length <= room ? short : `${short.slice(0, room - 1)}…`;
}

function source(i) {
  const [file, line] = data.at[i].split(":");
  return data.source ? `${data.source}/${file}#L${line}` : null;
}

function button(i, onClick) {
  const b = document.createElement("button");
  b.textContent = data.name[i];
  b.title = data.at[i];
  b.addEventListener("click", onClick);
  return b;
}

function list(title, items) {
  const frag = document.createDocumentFragment();
  const h = document.createElement("strong");
  h.textContent = `${title} (${grouped(items.length)})`;
  const ul = document.createElement("ul");
  for (const j of items.slice(0, 400)) {
    const li = document.createElement("li");
    li.appendChild(button(j, () => go(j)));
    ul.appendChild(li);
  }
  frag.append(h, ul);
  return frag;
}

function detail(i) {
  const box = $("detail");
  box.replaceChildren();
  if (i < 0) {
    const p = document.createElement("p");
    const total = t.tops.reduce((s, j) => s + data.lines[j], 0);
    p.textContent = `${grouped(data.name.length)} declarations, ${grouped(total)} lines. Click a box for its references.`;
    box.appendChild(p);
    return;
  }
  const h = document.createElement("h3");
  h.textContent = data.name[i];
  const where = document.createElement("p");
  const url = source(i);
  if (url) {
    const a = document.createElement("a");
    a.href = url;
    a.textContent = data.at[i];
    where.append(`${data.kind[i]} at `, a);
  } else {
    where.textContent = `${data.kind[i]} at ${data.at[i]}`;
  }
  const sizes = document.createElement("p");
  const rest = hidden(data, t, i);
  sizes.textContent =
    `${grouped(data.size[i])} lines of its own; dominates ${grouped(data.decls[i])} declarations, ` +
    `${grouped(data.lines[i])} lines` +
    (rest > 0 ? ` (${grouped(rest)} in subtrees too small to export)` : "") +
    ".";
  const users = t.users[i].slice().sort((a, b) => data.lines[b] - data.lines[a]);
  const refs = data.refs[i].slice().sort((a, b) => data.lines[b] - data.lines[a]);
  box.append(h, where, sizes, list("uses", refs), list("used by", users));
}

function crumbs() {
  const host = $("crumbs");
  const all = document.createElement("button");
  all.textContent = "all roots";
  all.addEventListener("click", () => go(-1));
  host.replaceChildren(all);
  if (focus >= 0) {
    for (const i of ancestors(data.parent, focus)) {
      host.append(" / ", button(i, () => go(i)));
    }
  }
}

function render() {
  const host = $("icicle");
  const W = Math.max(320, Math.round(host.clientWidth));
  const rects = layout(data, t, focus, W, DEPTH, 1);
  const rows = rects.reduce((m, r) => Math.max(m, r.row + 1), 1);
  const svg = chart(host, W, rows * ROW);
  svg.id = "icicle-svg";
  const fg = getComputedStyle(document.body).color;
  for (const r of rects) {
    const w = r.x1 - r.x0;
    const g = el("g", {}, svg);
    const rect = el("rect", { x: r.x0, y: r.row * ROW, width: w, height: ROW - 1, fill: color(r.i) }, g);
    if (r.i === picked) rect.setAttribute("stroke", fg);
    const title = el("title", {}, g);
    title.textContent = `${data.name[r.i]}\n${grouped(data.lines[r.i])} lines, ${grouped(data.decls[r.i])} declarations`;
    const label = fit(data.name[r.i], w);
    if (label) {
      const text = el("text", { x: r.x0 + 4, y: r.row * ROW + 17, fill: fg }, g);
      text.textContent = label;
    }
    g.addEventListener("click", () => go(r.i === focus ? data.parent[r.i] : r.i));
  }
}

function go(i) {
  focus = i;
  picked = i;
  crumbs();
  render();
  detail(i);
  history.replaceState(null, "", i < 0 ? location.pathname : `#${encodeURIComponent(data.name[i])}`);
}

function wireSearch() {
  const input = $("q");
  const hits = $("hits");
  input.addEventListener("input", () => {
    hits.replaceChildren(
      ...search(data.name, input.value).map((i) => {
        const li = document.createElement("li");
        li.textContent = data.name[i];
        li.addEventListener("click", () => {
          input.value = "";
          hits.replaceChildren();
          go(i);
        });
        return li;
      }),
    );
  });
}

async function main() {
  const res = await fetch("data/graph.json");
  if (!res.ok) throw new Error(`graph.json: ${res.status}`);
  data = await res.json();
  t = tree(data);
  $("intro").textContent =
    `${grouped(data.name.length)} declarations reached by name from ${data.roots.join(", ")}` +
    (data.label ? ` in ${data.label}` : "") +
    ", split by dominance.";
  wireSearch();
  const start = data.name.indexOf(decodeURIComponent(location.hash.slice(1)));
  go(start);
  let pending = 0;
  addEventListener("resize", () => {
    cancelAnimationFrame(pending);
    pending = requestAnimationFrame(render);
  });
  dark.addEventListener("change", render);
}

main().catch((err) => {
  $("intro").textContent = `Could not load the graph: ${err.message}`;
});
