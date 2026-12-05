import math
from dataclasses import replace
from fractions import Fraction

import mpmath
import numpy as np
import pytest

from zeta_checker import lfunc, turing
from zeta_checker.lfunc import Character


@pytest.fixture(scope="module")
def chi4():
    c = Character(-4)
    run, certs = lfunc.count_zeros(c, 400.0)
    return c, run, certs[0]


def test_kronecker_tables():
    assert list(Character(-4).values) == [0, 1, 0, -1]
    assert list(Character(-3).values) == [0, 1, -1]
    assert list(Character(5).values) == [0, 1, -1, -1, 1]
    assert list(Character(8).values) == [0, 1, 0, -1, 0, -1, 0, 1]


def test_jacobi_is_euler_criterion():
    for p in (3, 5, 7, 11, 13, 101):
        for a in range(-30, 30):
            r = pow(a % p, (p - 1) // 2, p)
            assert lfunc.jacobi(a, p) == (0 if a % p == 0 else 1 if r == 1 else -1)


def test_vectorized_kronecker_matches_scalar():
    n = np.arange(0, 400)
    for d in (-3, -4, -8, -84, -23, 5, 8, 12, 24, 1001, -9995):
        assert list(lfunc.kroneckers(d, n)) == [lfunc.kronecker(d, int(k)) for k in n]


def test_jacobis_on_random_pairs():
    rng = np.random.default_rng(7)
    a = rng.integers(-(10**6), 10**6, 2000)
    m = 2 * rng.integers(0, 10**5, 2000) + 1
    assert list(lfunc.jacobis(a, m)) == [
        lfunc.jacobi(int(x), int(y)) for x, y in zip(a, m, strict=True)
    ]


def test_real_axis_against_closed_forms():
    val, err = Character(-4).real([1.0])
    assert abs(val[0] - math.pi / 4) <= err[0] < 1e-13
    val, err = Character(5).real([1.0])
    assert abs(val[0] - 2 * math.log((1 + math.sqrt(5)) / 2) / math.sqrt(5)) <= err[0]
    val, err = Character(-23).real([1.0])
    assert abs(val[0] - 3 * math.pi / math.sqrt(23)) <= err[0]


def test_real_axis_against_mpmath():
    for d in (-3, 8, -163, 229, -1555):
        chi = Character(d)
        sig = [0.25, 0.5, 0.75, 0.999]
        val, err = chi.real(sig)
        ref = [float(chi.mp_L(s)) for s in sig]
        assert np.all(np.abs(val - ref) <= err + 1e-15)
        assert err.max() < 1e-8


def test_fundamental_discriminants():
    found = [d for d in range(-30, 31) if lfunc.fundamental(d)]
    assert found == [-24, -23, -20, -19, -15, -11, -8, -7, -4, -3, 5, 8, 12, 13, 17, 21, 24, 28, 29]
    with pytest.raises(ValueError, match="fundamental"):
        Character(-12)


@pytest.mark.parametrize("d", [-3, -4, 5, 8, -8, -7, 12, -20, 13, -23])
def test_characters_are_real_primitive_and_multiplicative(d):
    c = Character(d)
    n = np.arange(1, 200)
    assert c(-1) == np.sign(d)
    for m in (2, 3, 7, 10):
        assert np.array_equal(c(m * n), c(m) * c(n))
    for p in (r for r in range(2, c.q + 1) if c.q % r == 0 and all(r % k for k in range(2, r))):
        m = c.q // p
        assert any(c(1 + m * k) != 1 for k in range(p) if math.gcd(1 + m * k, c.q) == 1)


def test_L_at_zero_is_minus_b1():
    assert Character(-4).L0() == Fraction(1, 2)
    assert Character(-3).L0() == Fraction(1, 3)
    assert Character(-7).L0() == 1
    assert Character(-23).L0() == 3
    assert float(Character(-20).L0()) == pytest.approx(float(Character(-20).mp_L(0).real))


@pytest.mark.parametrize("d", [-4, 5, -8, 12])
def test_Z_matches_mpmath_within_its_bound(d):
    c = Character(d)
    t = np.concatenate(([0.05, 1.0, 3.3], np.random.default_rng(d + 100).uniform(5, 1500, 12)))
    z, err = c.Z(t)
    with mpmath.workdps(30):
        ref = np.array([c.mp_Z(float(x)) for x in t])
    assert np.all(np.abs(z - ref) <= err)
    assert err.max() < 5e-10


def test_Z_is_real():
    c = Character(-7)
    t = np.linspace(1, 800, 101)
    val, err = c.L(t)
    rot = np.exp(1j * c.theta(t)) * val
    assert np.all(np.abs(rot.imag) < err + 1e-12)


def test_gram_points_solve_theta():
    c = Character(8)
    n = np.arange(c.first, c.first + 400)
    g = c.gram(n)
    assert g[0] > c.turn
    assert np.all(np.diff(g) > 0)
    assert c.theta(g) == pytest.approx(n * np.pi, abs=1e-9)


def test_first_zeros(chi4):
    c, run, _ = chi4
    assert run.ordinates[0] == pytest.approx(6.0209489046976, abs=1e-9)
    with mpmath.workdps(25):
        for g in run.ordinates[:4]:
            ref = mpmath.findroot(lambda t: c.mp_Z(float(t)), g)
            assert g == pytest.approx(float(ref), abs=1e-9)


@pytest.mark.parametrize("d", [-3, -4, 5, 8, -20])
def test_counts_are_certified_and_inside_bmor(d):
    c = Character(d)
    T = 300.0
    run, certs = lfunc.count_zeros(c, T)
    cert = certs[0]
    assert cert.certified
    S = cert.count - float(c.theta(T)) / math.pi
    assert abs(S) < 2
    smooth = T / math.pi * math.log(c.q * T / (2 * math.pi * math.e))
    x = math.log(c.q * T)
    assert abs(2 * cert.count - smooth) <= min(0.247 * x + 6.894, 0.298 * x + 4.358)


def test_hidden_zeros_break_the_certificate(chi4):
    c, run, cert = chi4
    k = cert.count // 2
    gone = replace(
        run,
        lo=np.delete(run.lo, [k, k + 1]),
        hi=np.delete(run.hi, [k, k + 1]),
    )
    bad = turing.turing(gone, cert.t0, fam=c.family)
    assert bad.count == cert.count - 2
    assert not bad.certified


def test_turing_needs_height_fifty(chi4):
    c, run, _ = chi4
    with pytest.raises(ValueError, match="below 50"):
        turing.turing(run, 40.0, fam=c.family)


def test_variance_closed_form_and_zero_sum(chi4):
    c, run, cert = chi4
    g = mpmath.euler
    lp = g + 2 * mpmath.log(2) + 3 * mpmath.log(mpmath.pi) - 4 * mpmath.loggamma(0.25)
    closed = float(mpmath.log(4 / mpmath.pi) - g + 2 * lp)
    assert c.variance() == pytest.approx(closed, abs=1e-12)
    gam = run.ordinates[: cert.count]
    partial = float(np.sum(2 / (0.25 + gam**2)))
    T = cert.t0
    tail = (math.log(c.q * T / (2 * math.pi)) + 1) / (math.pi * T)
    assert partial < c.variance()
    assert c.variance() - partial == pytest.approx(tail, rel=0.1)


def test_wrong_root_number_is_caught():
    values = np.array([0, 1, 1j, -1j, -1])
    with pytest.raises(ValueError, match="not real"):
        _ = lfunc.Periodic(5, 1, values, 0.0).offset
