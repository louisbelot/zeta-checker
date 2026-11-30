import mpmath
import pytest

from zeta_checker import criteria, riesz


@pytest.fixture(scope="module")
def mu():
    return criteria.mobius(200_000)


@pytest.fixture(scope="module")
def zs():
    return riesz.zeros(30)


@pytest.mark.parametrize("m", range(1, 7))
def test_trivial_zero_derivative(m):
    assert mpmath.almosteq(riesz.zeta_prime_trivial(m), mpmath.zeta(-2 * m, derivative=1), 1e-12)


@pytest.mark.parametrize("x", [0.5, 5, 30, 100])
def test_riesz_three_ways(x, mu, zs):
    series = riesz.riesz_series(x)
    assert riesz.riesz(x, mu, 20_000).value == pytest.approx(float(series), rel=1e-10, abs=1e-13)
    assert mpmath.almosteq(riesz.riesz_explicit(x, zs), series, 1e-12)


@pytest.mark.parametrize("x", [0.5, 5, 30, 100])
def test_hardy_littlewood_three_ways(x, mu, zs):
    series = riesz.hardy_littlewood_series(x)
    got = riesz.hardy_littlewood(x, mu).value
    assert got == pytest.approx(float(series), rel=1e-10, abs=1e-13)
    assert mpmath.almosteq(riesz.hardy_littlewood_explicit(x, zs), series, 1e-12)


def test_series_signs():
    x = 1e-3
    z2, z3, z4, z5 = (float(mpmath.zeta(s)) for s in (2, 3, 4, 5))
    assert riesz.riesz_series(x) == pytest.approx(x / z2 - x * x / z4, rel=1e-5)
    assert riesz.hardy_littlewood_series(x) == pytest.approx(-x / z3 + x * x / (2 * z5), rel=1e-5)


@pytest.mark.parametrize("x", [1e3, 1e5])
def test_truncation_bounds_hold(x, mu):
    for f in (riesz.riesz, riesz.hardy_littlewood):
        full = f(x, mu)
        for K in (500, 3000):
            short = f(x, mu, K)
            assert abs(short.value - full.value) <= short.bound + full.bound


@pytest.mark.parametrize("x", [1e5, 1e7])
def test_moebius_sum_matches_zeros(x, mu, zs):
    for f, g in (
        (riesz.riesz, riesz.riesz_explicit),
        (riesz.hardy_littlewood, riesz.hardy_littlewood_explicit),
    ):
        v = f(x, mu)
        assert abs(v.value - float(g(x, zs))) <= v.bound


def test_cutoffs_meet_tolerance():
    for x in (10.0, 1e4, 1e8):
        kr, kh = riesz.cutoffs(x, 1e-6, 1e-9, 10**12)
        assert 15 / 7 * x * x * kr**-3.5 <= 1e-6
        assert 11 / 5 * x * kh**-2.5 <= 1e-9
    assert riesz.cutoffs(1e8, 1e-12, 1e-12, 1000) == (1000, 1000)


def test_first_zero_dominates(zs):
    ar, ah = riesz.amplitudes(zs)
    r1, h1 = riesz.amplitudes(zs[:1])
    assert 0.99 < r1 / ar < 1 and 0.99 < h1 / ah < 1
    assert ar == pytest.approx(7.8029e-5, rel=1e-4)


def test_scan_small(zs):
    s = riesz.scan(1e4, 12, 50_000, n_zeros=10)
    for vals, wave in ((s.riesz, s.riesz_wave), (s.hl, s.hl_wave)):
        assert all(abs(v.value - w) <= v.bound for v, w in zip(vals, wave, strict=True))
