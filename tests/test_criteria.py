import math

import mpmath
import numpy as np
import pytest

from zeta_checker import criteria

A067698 = [2, 3, 4, 5, 6, 8, 9, 10, 12, 16, 18, 20, 24, 30, 36, 48, 60, 72, 84, 120, 180, 240, 360]
A067698 += [720, 840, 2520, 5040]
MU_30 = [1, -1, -1, 0, -1, 1, -1, 0, 0, 1, -1, 0, -1, 1, 1, 0, -1, 0, -1, 0]
MU_30 += [1, 1, -1, 0, 0, 1, 0, 0, -1, -1]


def test_sigma_small():
    assert criteria.sigma_table(12)[1:] == [1, 3, 4, 7, 6, 12, 8, 15, 13, 18, 12, 28]


def test_robin_exceptions_are_oeis_a067698():
    assert criteria.robin_exceptions(100_000) == A067698


def test_lagarias_holds_with_equality_only_at_one():
    lag = criteria.lagarias(20_000)
    assert lag.violations == [] and lag.equal == [1]
    assert 0 < lag.slack < 0.05


def integral(f, h, k, upto):
    parts = [1 / (h * k)]
    for m in range(1, upto):
        a, b = h * (m // h), k * (m // k)

        def F(u, a=a, b=b):
            return u - (a + b) * math.log(u) - a * b / u

        parts.append((F(m + 1) - F(m)) / (h * k))
    period = h * k // math.gcd(h, k)
    mean = sum(mpmath.quad(f, [m, m + 1]) for m in range(period)) / period
    return math.fsum(parts) + float(mean) / upto


@pytest.mark.parametrize("h, k", [(1, 1), (1, 2), (2, 3), (3, 5), (4, 6), (7, 4), (5, 12)])
def test_vasyunin_gram_against_integration(h, k):
    f = lambda u: mpmath.frac(u / h) * mpmath.frac(u / k)  # noqa: E731
    assert float(criteria.gram(h, k)) == pytest.approx(integral(f, h, k, 20_000), abs=1e-6)


def test_gram_diagonal_one():
    assert float(criteria.gram(1, 1)) == pytest.approx(math.log(2 * math.pi) - criteria.EULER)


def test_baez_duarte_first_and_decreasing():
    d = criteria.baez_duarte(30)
    g = criteria.EULER
    assert d[0] == pytest.approx(1 - (1 - g) ** 2 / (math.log(2 * math.pi) - g), abs=1e-12)
    assert all(0 < b <= a for a, b in zip(d, d[1:], strict=False))
    assert d[-1] * math.log(30) == pytest.approx(2 + g - math.log(4 * math.pi), rel=0.1)


def test_vasyunin_table_matches_direct_sums():
    V = criteria.vasyunin_table(40)
    for h, k in [(1, 2), (3, 7), (12, 5), (40, 39), (17, 40)]:
        assert V[h, k] == pytest.approx(float(criteria.vasyunin(h, k)), abs=1e-11)


def test_float_baez_duarte_matches_exact():
    fast = criteria.baez_duarte_float(30)
    assert fast == pytest.approx(criteria.baez_duarte(30), abs=1e-12)


def test_baez_duarte_1000_near_landreau_richard():
    d = criteria.baez_duarte_float(1000)
    assert all(0 < b <= a for a, b in zip(d, d[1:], strict=False))
    assert d[-1] * math.log(1000) == pytest.approx(criteria.LANDREAU_RICHARD, rel=0.05)


def piecewise_distance(c, periods=5000):
    k = range(1, len(c) + 1)
    s = sum(ck / kk for ck, kk in zip(c, k, strict=True))
    q, total = -s, s * s
    L = math.lcm(*k)
    M = L * periods
    for m in range(1, M):
        p = 1 + sum(ck * (m // kk) for ck, kk in zip(c, k, strict=True))
        total += p * p * (1 / m - 1 / (m + 1)) + 2 * p * q * math.log1p(1 / m) + q * q
    avg = 0.0
    for m in range(M, M + L):
        h0 = 1 + sum(ck * (m // kk) for ck, kk in zip(c, k, strict=True)) + q * m
        avg += h0 * h0 + h0 * q + q * q / 3
    return total + avg / L / M


@pytest.mark.parametrize("N", [3, 4])
def test_bcf_distance_by_integration(N):
    c = criteria.bcf_coefficients(N)
    got = criteria.distance(c, criteria.gram_matrix(N))
    assert got == pytest.approx(piecewise_distance(list(c)), abs=1e-6)


def test_bcf_coefficients():
    c = criteria.bcf_coefficients(6)
    assert c[0] == -1 and c[3] == 0 and c[5] == 0
    assert c[1] == pytest.approx(1 - math.log(2) / math.log(6))


def test_bcf_prefix_forms_match_direct():
    G = criteria.gram_matrix(40)
    d = criteria.baez_duarte_bcf(40, G)
    direct = [criteria.distance(criteria.bcf_coefficients(N), G) for N in range(2, 41)]
    assert d == pytest.approx(direct, abs=1e-12)


def test_least_squares_beats_bcf():
    G = criteria.gram_matrix(400)
    ls = criteria.baez_duarte_float(400, G)
    bcf = criteria.baez_duarte_bcf(400, G)
    assert (bcf >= ls[1:]).all() and (bcf > 0).all()
    assert bcf[-1] < bcf[100] < bcf[10]


def test_log_fit_recovers_parameters():
    N = np.arange(2, 3001)
    d = (0.05 + 3.5 / np.log(N)) / np.log(N)
    assert criteria.log_fit(d, 100) == pytest.approx((0.05, 3.5))


def test_mobius():
    mu = criteria.mobius(10_000)
    assert list(mu[1:31]) == MU_30
    assert mu[0] == 0
    assert int(mu[1:1001].sum()) == 2
    assert int(mu[1:10_001].sum()) == -23
