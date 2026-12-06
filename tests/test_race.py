import math

import numpy as np
import pytest
from scipy.integrate import quad

from zeta_checker import bias, bounds, lfunc, race
from zeta_checker.lfunc import Character


@pytest.fixture(scope="module")
def zeros4():
    c = Character(-4)
    run, certs = lfunc.count_zeros(c, 1000.0)
    return c, run.ordinates[: certs[0].count]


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
    primes = bounds.primes_upto(limit)
    xs = [10, 999, 26861, 100_000, limit]
    for workers, seg in ((1, 1 << 22), (1, 777), (2, 5000)):
        r = race.scan(q, a, b, limit, samples=xs, seg=seg, workers=workers)
        assert r.below == ref["below"]
        assert r.ties == ref["ties"]
        assert r.regions == ref["regions"]
        assert r.ranks == [int(np.searchsorted(primes, s0)) + 1 for s0, _ in r.regions]
        assert r.primes == len(primes)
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


A306891 = [
    608981813029,
    608981813137,
    608981813191,
    608981813261,
    608981813269,
    608981813273,
    608981813311,
    608981813347,
    608981813357,
    608981813449,
    608981813459,
    608981813683,
    608981813701,
    608981813707,
    608981813711,
    608981813717,
    608981813719,
    608981813777,
    608981813779,
]


def test_leaders_after_the_bays_hudson_crossing():
    lo = A306891[0]
    got = race.leaders(3, 1, 2, lo, A306891[-1] + 1, 0)
    assert got.tolist() == A306891


def test_leaders_needs_the_right_offset():
    lo = A306891[0]
    assert race.leaders(3, 1, 2, lo, A306891[-1] + 1, 1).size < len(A306891)
    assert race.leaders(3, 1, 2, lo, A306891[-1] + 1, -1).size > len(A306891)


def test_single_pass_matches_one_segment():
    whole = race.scan(4, 1, 3, 3_000_000, seg=1 << 23)
    for workers, seg in ((1, 65_536), (3, 100_003)):
        r = race.scan(4, 1, 3, 3_000_000, seg=seg, workers=workers)
        assert (r.regions, r.ranks, r.below, r.ties) == (
            whole.regions,
            whole.ranks,
            whole.below,
            whole.ties,
        )
        assert (r.top, r.bottom, r.e_top, r.e_bottom) == (
            whole.top,
            whole.bottom,
            whole.e_top,
            whole.e_bottom,
        )
        assert r.log_below == pytest.approx(whole.log_below, rel=1e-12)


def test_envelope_and_net_match_brute_force():
    _, vals = brute(4, 1, 3, 60_000)
    lo, hi = 20_011, 60_000
    assert race.net(4, 1, 3, lo, hi, seg=999) == vals[hi - 1] - vals[lo - 1]
    for bins, seg in ((40, 999), (7, 1 << 20), (39_989, 5000)):
        edges, low, high = race.envelope(4, 1, 3, lo, hi, int(vals[lo - 1]), bins, seg=seg)
        assert edges[0] == lo and edges[-1] == hi
        for i in range(len(low)):
            chunk = vals[edges[i] : edges[i + 1]]
            assert (low[i], high[i]) == (chunk.min(), chunk.max())


def test_exact_Pi_is_the_prime_power_sum():
    c = Character(-3)
    x = 5000
    p = [int(q) for q in bounds.primes_upto(x)]
    ref = sum(int(c(q)) ** k / k for q in p for k in range(1, 14) if q**k <= x)
    r = race.scan(3, 1, 2, x)
    assert race.exact_Pi(x, r.count_a - r.count_b, c) == pytest.approx(ref, abs=1e-12)


def test_trivial_zero_term_is_the_integral():
    for x in (2.5, 10.0, 1000.0):
        ref = quad(lambda t: 1 / ((t * t - 1) * math.log(t)), x, np.inf, limit=200)[0]
        assert race.trivial(x) == pytest.approx(ref, rel=1e-7)


def test_explicit_formula_inside_prime_gaps(zeros4):
    c, g = zeros4
    for x0, tol in ((1000, 0.05), (10_000, 0.35)):
        x = race.gap_middle(x0)
        r = race.scan(4, 1, 3, x)
        exact = race.exact_Pi(x, r.count_a - r.count_b, c)
        assert float(race.explicit_Pi(x, g, c)[0]) == pytest.approx(exact, abs=tol)
    assert race.gap_middle(1000) == 1344


def test_explicit_formula_needs_the_constant(zeros4):
    c, g = zeros4
    x = race.gap_middle(1000)
    r = race.scan(4, 1, 3, x)
    exact = race.exact_Pi(x, r.count_a - r.count_b, c)
    off = float(race.explicit_Pi(x, g, c)[0]) - math.log(float(c.L0())) - exact
    assert abs(off) > 0.5


def test_rubinstein_sarnak_densities(zeros4):
    c, g = zeros4
    d4 = bias.Law.of(g, c.variance()).above(1.0)
    assert round(d4, 4) == 0.9959
    c3 = Character(-3)
    run, certs = lfunc.count_zeros(c3, 1000.0)
    d3 = bias.Law.of(run.ordinates[: certs[0].count], c3.variance()).above(1.0)
    assert 0.9990 <= d3 < 0.9991


def test_law_pdf_is_a_density(zeros4):
    c, g = zeros4
    law = bias.Law.of(g, c.variance())
    u = np.linspace(-2.0, 4.0, 3001)
    f = law.pdf(u, 1.0)
    h = u[1] - u[0]
    w = np.full(len(u), h)
    w[[0, -1]] = h / 2
    assert np.sum(w * f) == pytest.approx(1, abs=1e-9)
    assert np.sum(w * f * u) == pytest.approx(1, abs=1e-9)
    assert np.sum(w * f * (u - 1) ** 2) == pytest.approx(c.variance(), abs=1e-9)
    neg = u <= 0
    assert np.sum(w[neg] * f[neg]) - h / 2 * f[u == 0][0] == pytest.approx(
        1 - law.above(1.0), abs=1e-5
    )


def test_zero_sum_tracks_the_race(zeros4):
    c, g = zeros4
    xs = np.geomspace(1e4, 1e7, 200).astype(np.int64)
    r = race.scan(4, 1, 3, int(xs[-1]), samples=xs)
    e = np.array([r.samples[int(x)] for x in xs]) * np.log(xs) / np.sqrt(xs)
    pred = -bias.zero_sum(np.log(xs.astype(float)), g)
    assert np.corrcoef(e, pred)[0, 1] > 0.95
    assert abs(np.mean(e - pred)) < 0.3
