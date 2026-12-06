import assert from "node:assert/strict";
import { test } from "node:test";

import { bisect, decades, histogram, linear, log10, path, ticks } from "../js/scale.js";

test("linear maps and inverts", () => {
  const s = linear(-1, 3, 0, 400);
  assert.equal(s(-1), 0);
  assert.equal(s(3), 400);
  assert.equal(s.invert(100), 0);
});

test("log scale puts decades evenly", () => {
  const s = log10(1e3, 1e12, 0, 900);
  assert.ok(Math.abs(s(1e4) - 100) < 1e-9);
  assert.ok(Math.abs(s.invert(450) / 10 ** 7.5 - 1) < 1e-12);
});

test("ticks are round and cover the range", () => {
  assert.deepEqual(ticks(-0.6, 3.1, 8), [-0.5, 0, 0.5, 1, 1.5, 2, 2.5, 3]);
  assert.deepEqual(ticks(0, 1, 5), [0, 0.2, 0.4, 0.6, 0.8, 1]);
  assert.deepEqual(ticks(0.4, 0.6, 4), [0.4, 0.45, 0.5, 0.55, 0.6]);
});

test("decades inside a range", () => {
  assert.deepEqual(decades(1000, 1e12), [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
  assert.deepEqual(decades(1500, 99999), [4]);
});

test("path rounds to a tenth", () => {
  const id = (v) => v;
  assert.equal(path([0, 1.04], [2, 3.06], id, id), "M0.0,2.0L1.0,3.1");
});

test("bisect finds the last point at or before v", () => {
  const xs = [1, 3, 3, 7];
  assert.equal(bisect(xs, 0), -1);
  assert.equal(bisect(xs, 3), 2);
  assert.equal(bisect(xs, 6), 2);
  assert.equal(bisect(xs, 99), 3);
});

test("histogram is a density", () => {
  const h = histogram([0.1, 0.2, 0.7, 5], 0, 1, 2);
  assert.deepEqual(h, [2 / 4 / 0.5, 1 / 4 / 0.5]);
});
