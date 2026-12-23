import numpy as np
import pytest

from zeta_checker import lehmer, turing


@pytest.fixture(scope="module")
def zeros():
    run, certs = turing.count_zeros(1e4)
    k = certs[0].count
    return run.lo[:k], run.hi[:k], certs[0].t0


def test_bound_shape():
    for gap, g in ((0.04, 4.9), (0.3, 5.0), (0.1, 70.0)):
        b = lehmer.lam(gap, g)
        assert -1 / (2 * g) < b < 0
        assert lehmer.lam(gap, g * 1.01) < b
    assert lehmer.lam(1e-4, 5.0) == pytest.approx(-0.5e-8, rel=1e-4)


def test_tail_is_an_upper_bound(zeros):
    lo, hi, T = zeros
    a, b = 500.0, 500.5
    inside = lo[(lo > 1000) & (lo <= T)]
    part = np.sum(1 / (inside - a) ** 2 + 1 / (inside - b) ** 2)
    n = int(np.sum(hi <= 1000))
    t1000 = lehmer.tail(a, b, 1000.0, n)
    assert part < t1000 < part + lehmer.tail(a, b, T, len(lo)) + 0.05 * part


def test_stopple_count_below_1000(zeros):
    lo, hi, T = zeros
    cut = (hi[699] + lo[700]) / 2
    found = [p for p in lehmer.pairs(lo[:700], hi[:700], cut) if p.lehmer]
    assert sum(1 for p in found if p.lo + p.gap < 1000) == 29


def test_lehmer_pair_6709(zeros):
    lo, hi, T = zeros
    p = next(p for p in lehmer.pairs(lo, hi, T) if p.k == 6709)
    assert p.lehmer
    assert p.lo == pytest.approx(7005.0628662, abs=3e-4)
    assert p.score == pytest.approx(0.00693, abs=2e-5)
    assert p.bound == pytest.approx(-7.11e-4, abs=1e-6)
