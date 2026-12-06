export function tree(data) {
  const n = data.name.length;
  const kids = Array.from({ length: n }, () => []);
  const tops = [];
  data.parent.forEach((p, i) => (p < 0 ? tops : kids[p]).push(i));
  const users = Array.from({ length: n }, () => []);
  data.refs.forEach((out, i) => out.forEach((j) => users[j].push(i)));
  return { n, kids, tops, users };
}

export function layout(data, t, focus, width, depth, minWidth = 0.5) {
  const rects = [];
  let stack;
  if (focus < 0) {
    const total = t.tops.reduce((s, i) => s + data.lines[i], 0);
    stack = [{ list: t.tops, x: 0, scale: width / total, row: 0 }];
  } else {
    rects.push({ i: focus, x0: 0, x1: width, row: 0 });
    stack = [{ list: t.kids[focus], x: 0, scale: width / data.lines[focus], row: 1 }];
  }
  while (stack.length) {
    const { list, x, scale, row } = stack.pop();
    if (row >= depth) continue;
    let at = x;
    for (const i of list) {
      const w = data.lines[i] * scale;
      if (w < minWidth) break;
      rects.push({ i, x0: at, x1: at + w, row });
      stack.push({ list: t.kids[i], x: at, scale, row: row + 1 });
      at += w;
    }
  }
  return rects;
}

export function ancestors(parent, i) {
  const out = [];
  for (let v = i; v >= 0; v = parent[v]) out.push(v);
  return out.reverse();
}

export function search(names, query, limit = 20) {
  const q = query.trim().toLowerCase();
  if (!q) return [];
  const hits = [];
  names.forEach((name, i) => {
    const at = name.toLowerCase().indexOf(q);
    if (at >= 0) hits.push([at > 0, name.length, i]);
  });
  hits.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
  return hits.slice(0, limit).map((h) => h[2]);
}

export function hidden(data, t, i) {
  return data.lines[i] - data.size[i] - t.kids[i].reduce((s, j) => s + data.lines[j], 0);
}
