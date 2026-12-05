import math

import numpy as np
import pytest

from zeta_checker import bounds, race


def brute(q, a, b, limit):
    p = bounds.primes_upto(limit)
    v = 0
    regions, below, ties, logb = [], 0, 0, 0.0
    vals = np.zeros(limit + 2, dtype=int)
    k = 0
    for x in range(2, limit + 1):
        while k < len(p) and p[k] == x:
            v += (x % q == b) - (x % q == a)
            k += 1
        vals[x] = v
    for x in range(2, limit + 1):
        if vals[x] < 0:
            below += 1
            logb += math.log((x + 1) / x)
            if vals[x - 1] >= 0:
                regions.append([x, None])
        elif regions and regions[-1][1] is None:
            regions[-1][1] = x
        ties += vals[x] == 0
    if regions and regions[-1][1] is None:
        regions[-1][1] = limit + 1
    out = dict(below=below, ties=ties, log_below=logb, regions=[tuple(r) for r in regions])
    return out, vals


@pytest.mark.parametrize("q,a,b", [(4, 1, 3), (3, 1, 2), (8, 3, 5)])
def test_scan_matches_brute_force(q, a, b):
    limit = 120_000
    ref, vals = brute(q, a, b, limit)
    xs = [10, 999, 26861, 100_000, limit]
    for workers, seg in ((1, 1 << 22), (1, 777), (2, 5000)):
        r = race.scan(q, a, b, limit, samples=xs, seg=seg, workers=workers)
        assert r.below == ref["below"]
        assert r.ties == ref["ties"]
        assert r.regions == ref["regions"]
        assert r.log_below == pytest.approx(ref["log_below"], abs=1e-9)
        assert r.samples == {x: int(vals[x]) for x in xs}
        assert r.top[0] == vals.max()
        assert r.bottom[0] == vals[2 : limit + 1].min()
        assert vals[r.bottom[1]] == r.bottom[0]
        x = np.arange(race.E_FROM, limit + 1)
        e = vals[x] * np.log(x) / np.sqrt(x)
        assert r.e_top == (pytest.approx(e.max()), int(x[np.argmax(e)]))
        assert r.e_bottom == (pytest.approx(e.min()), int(x[np.argmin(e)]))


def test_leech_and_the_first_clusters():
    r = race.scan(4, 1, 3, 20_000_000, workers=2)
    assert r.regions[0] == (26861, 26863)
    assert [c[0] for c in race.clusters(r.regions)] == [26861, 616841, 12306137]
    assert race.scan(3, 1, 2, 20_000_000).regions == []
