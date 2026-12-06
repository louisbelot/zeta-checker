import json
import math
from pathlib import Path

import numpy as np
import pytest

from zeta_checker import inequity, pages, race

DATA = Path(__file__).resolve().parents[1] / "web" / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_offset_recovers_a_fit():
    x = np.geomspace(1e3, 1e9, 500)
    pred = np.sin(np.log(x))
    assert pages.offset(x, pred + 2 / np.log(x) + 0.03, pred) == [2.0, 0.03]


def test_thin_keeps_ends():
    assert pages.thin(list(range(10)), 4) == [0, 3, 6, 9]
    assert pages.thin([1, 2], 5) == [1, 2]


@pytest.mark.parametrize("q", [3, 4])
def test_published_race(q):
    r = load(f"race{q}.json")
    a, b, total = r["counts"]
    assert r["limit"] == 10**12 and total == 37_607_912_018
    assert (a, b) == (race.CLASS_COUNTS[q, 1][12], race.CLASS_COUNTS[q, q - 1][12])
    assert 0 <= r["excess"] < 1
    x, E = np.array(r["curve"]["x"], dtype=float), np.array(r["curve"]["E"])
    assert np.all(np.diff(x) > 0) and x[-1] == r["limit"]
    assert E[-1] == pytest.approx((b - a) * math.log(x[-1]) / math.sqrt(x[-1]), abs=1e-4)
    u, pdf = np.array(r["law"]["u"]), np.array(r["law"]["pdf"])
    mass = float(np.sum((pdf[1:] + pdf[:-1]) * np.diff(u)) / 2)
    assert mass == pytest.approx(1, abs=2e-3)
    assert 1.5 < r["offset"][0] < 2.5 and abs(r["offset"][1]) < 0.1
    assert sum(c[2] for c in r["clusters"]) == r["regions"]
    assert sum(c[3] for c in r["clusters"]) == r["below"]
    if q in race.FIRST_LEAD:
        assert tuple(r["first"]) == race.FIRST_LEAD[q]


def test_published_inequity():
    d = load("inequity.json")
    rows = [(m["q"], row) for m in d["moduli"] for row in m["races"]]
    assert all(0.5 < row[2] < 1 for _, row in rows)
    assert all(math.gcd(q, row[0]) == 1 for q, row in rows)
    delta = {(q, row[0]): row[2] for q, row in rows}
    assert len(delta) == 382 and max(delta, key=delta.get) == (24, 5)
    for q, a, _, published in inequity.TABLE8:
        if q <= 50:
            assert delta[q, a] == pytest.approx(published, abs=1.5e-6)


def test_published_graph():
    g = load("graph.json")
    n = len(g["name"])
    assert all(len(g[k]) == n for k in ("kind", "at", "size", "lines", "decls", "parent", "refs"))
    kids = [0] * n
    for i, p in enumerate(g["parent"]):
        assert p < i
        if p >= 0:
            kids[p] += g["lines"][i]
    assert all(g["lines"][i] >= g["size"][i] + kids[i] for i in range(n))
    assert all(0 <= j < n for out in g["refs"] for j in out)
    assert set(g["roots"]) <= set(g["name"])
