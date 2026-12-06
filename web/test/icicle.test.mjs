import assert from "node:assert/strict";
import { test } from "node:test";

import { ancestors, hidden, layout, search, tree } from "../js/icicle.js";

const data = {
  name: ["main", "big", "leaf", "small", "other"],
  size: [2, 10, 20, 4, 4],
  lines: [36, 30, 20, 4, 4],
  parent: [-1, 0, 1, 0, -1],
  refs: [[1, 3], [2], [], [], [2]],
};

test("tree builds children, tops and reverse references", () => {
  const t = tree(data);
  assert.deepEqual(t.tops, [0, 4]);
  assert.deepEqual(t.kids[0], [1, 3]);
  assert.deepEqual(t.users[2], [1, 4]);
});

test("layout at the root shares the width by lines", () => {
  const t = tree(data);
  const rects = layout(data, t, -1, 400, 10);
  const at = Object.fromEntries(rects.map((r) => [r.i, r]));
  assert.equal(at[0].x1, 360);
  assert.equal(at[4].x0, 360);
  assert.equal(at[1].row, 1);
  assert.equal(at[1].x1 - at[1].x0, 300);
  assert.equal(at[3].x0, 300);
  assert.equal(at[2].row, 2);
  assert.equal(rects.length, 5);
});

test("focus fills the width and children stay inside it", () => {
  const t = tree(data);
  const rects = layout(data, t, 1, 300, 10);
  assert.deepEqual(rects, [
    { i: 1, x0: 0, x1: 300, row: 0 },
    { i: 2, x0: 0, x1: 200, row: 1 },
  ]);
});

test("depth and minimum width cut the layout", () => {
  const t = tree(data);
  assert.equal(layout(data, t, -1, 400, 1).length, 2);
  const thin = layout(data, t, -1, 36, 10, 5);
  assert.deepEqual(
    thin.map((r) => r.i),
    [0, 1, 2],
  );
});

test("ancestors run from the top", () => {
  assert.deepEqual(ancestors(data.parent, 2), [0, 1, 2]);
});

test("search prefers prefixes, then short names", () => {
  assert.deepEqual(search(["xmain", "main.long", "main"], "MAIN"), [2, 1, 0]);
  assert.deepEqual(search(data.name, "  "), []);
});

test("hidden counts lines of pruned children", () => {
  const t = tree(data);
  assert.equal(hidden(data, t, 0), 36 - 2 - 30 - 4);
  assert.equal(hidden({ ...data, lines: [40, 30, 20, 4, 4] }, t, 0), 4);
});
