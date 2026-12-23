import math
from itertools import pairwise, permutations

import numpy as np
import pytest
from scipy.stats import multivariate_normal

from zeta_checker import bias, bounds, lfunc, multirace


@pytest.fixture(scope="module")
def game8():
    zeros = {}
    for d in multirace.MODULI[8]:
        run, certs = lfunc.count_zeros(lfunc.Character(d), 400.0)
        zeros[d] = run.ordinates[: certs[0].count]
    return multirace.game(8, zeros)


VAR = np.array([0.3, 0.5, 0.8])


def gaussian(q):
    return multirace.Game(q, tuple(multirace.Marginal(bias.Law(np.array([]), v)) for v in VAR))


@pytest.fixture(scope="module")
def normal8():
    return gaussian(8)


def test_square_root_counts():
    assert [multirace.c(8, a) for a in (1, 3, 5, 7)] == [3, -1, -1, -1]
    assert [multirace.c(12, a) for a in (1, 5, 7, 11)] == [3, -1, -1, -1]
    assert [multirace.c(5, a) for a in (1, 2, 3, 4)] == [1, -1, -1, 1]
    assert multirace.units(12) == [1, 5, 7, 11]


def test_names():
    assert multirace.name((3, 5, 7, 1)) == "3571"
    assert multirace.name((5, 11, 7)) == "5,11,7"


def test_marginal_spline_is_the_law():
    law = bias.Law(np.array([0.9, 0.4, 0.3]), 0.05)
    m = multirace.Marginal(law)
    y = np.linspace(-1.7, 2.3, 9)
    assert m.cdf(y) == pytest.approx(law.cdf(y), abs=1e-10)
    assert m.pdf(y) == pytest.approx(law.pdf(y), abs=1e-7)
    assert m.cdf([-50.0, 50.0]) == pytest.approx([0.0, 1.0], abs=1e-12)


@pytest.mark.parametrize("order", [(3, 5, 7), (5, 3, 1), (3, 5, 7, 1), (1, 7, 3, 5), (5, 1)])
def test_gaussian_orderings_match_the_normal_orthant(normal8, order):
    g = normal8
    A = np.array([g.values[:, a] - g.values[:, b] for a, b in pairwise(order)], float)
    mu = np.array([multirace.c(8, b) - multirace.c(8, a) for a, b in pairwise(order)], float)
    cov = A @ np.diag(VAR) @ A.T
    if len(mu) == 1:
        exact = 0.5 * math.erfc(-mu[0] / math.sqrt(2 * cov[0, 0]))
    else:
        zero = np.zeros(len(mu))
        exact = multivariate_normal.cdf(zero, -mu, cov, maxpts=10**7, abseps=1e-10, releps=1e-10)
    assert g.density(order) == pytest.approx(exact, abs=2e-8)


def test_gaussian_pair_is_the_normal_tail():
    g = gaussian(12)
    assert g.pair(7, 1) == pytest.approx(0.5 * math.erfc(-4 / math.sqrt(2 * 4 * 1.1)), abs=1e-10)


def test_pairs_and_triples_against_feuerverger_martin(game8):
    pub = multirace.PUBLISHED[8]
    for (a, b), want in ((k, v) for k, v in pub.items() if len(k) == 2):
        assert game8.pair(a, b) == pytest.approx(want, abs=1e-7)
    for order in ((5, 3, 1), (3, 5, 7), (3, 7, 5), (5, 3, 7), (1, 5, 7)):
        assert game8.density(order) == pytest.approx(pub[order], abs=1e-7)


def test_four_way_race_mod_8(game8):
    pub = multirace.PUBLISHED[8]
    dens = {o: game8.density(o) for o in permutations((1, 3, 5, 7))}
    assert sum(dens.values()) == pytest.approx(1.0, abs=1e-9)
    for o, d in dens.items():
        assert d == pytest.approx(pub[o], abs=2.5e-7)
    for a, b in ((3, 1), (5, 1), (7, 3)):
        part = sum(d for o, d in dens.items() if o.index(a) < o.index(b))
        assert part == pytest.approx(game8.pair(a, b), abs=1e-9)


def test_three_way_symmetry_mod_8(game8):
    assert game8.density((3, 5, 7)) == pytest.approx(game8.density((7, 5, 3)), abs=1e-10)
    assert game8.density((3, 5, 7)) != pytest.approx(1 / 6, abs=0.01)


def brute(q, limit):
    classes = multirace.units(q)
    p = bounds.primes_upto(limit)
    v = np.zeros(len(classes), dtype=int)
    log, first, k = {}, {}, 0
    for x in range(2, limit + 1):
        while k < len(p) and p[k] == x:
            if x % q in classes:
                v[classes.index(x % q)] += 1
            k += 1
        if len(set(v.tolist())) < len(v):
            key = None
        else:
            key = tuple(classes[i] for i in np.argsort(-v))
            first.setdefault(key, x)
        log[key] = log.get(key, 0.0) + math.log((x + 1) / x)
    return v, log, first


def test_scan_matches_brute_force():
    limit = 30_000
    v, log, first = brute(8, limit)
    for workers, seg in ((1, 1 << 22), (1, 999), (2, 4000), (2, 300)):
        s = multirace.scan(8, limit, seg=seg, workers=workers)
        assert s.counts == tuple(v.tolist())
        assert s.first == first
        assert s.ties == pytest.approx(log[None], abs=1e-9)
        for o in permutations((1, 3, 5, 7)):
            assert s.log[o] == pytest.approx(log.get(o, 0.0), abs=1e-9)


def test_settled_segments_skip_the_rescan():
    limit = 30_000
    s = multirace.scan(8, limit, seg=300, workers=2)
    assert 0 < s.rescanned < len(range(2, limit + 1, 300))
    assert multirace.scan(8, limit, seg=300).rescanned == 0


def test_first_time_class_1_is_not_last_mod_8():
    s = multirace.scan(8, 600_000_000, workers=4)
    late = {o: x for o, x in s.first.items() if o[-1] != 1}
    assert late == {(7, 3, 1, 5): 588_067_889}
