import math

import mpmath
import numpy as np
import pytest

from zeta_checker import explicit, turing


@pytest.fixture(scope="module")
def zs():
    run, (c,) = turing.count_zeros(2000.0)
    return run.lo[: c.count], run.hi[: c.count]


def lam(n):
    for p in range(2, n + 1):
        if n % p == 0:
            while n % p == 0:
                n //= p
            return math.log(p) if n == 1 else 0.0
    return 0.0


def test_psi0_halves_the_jumps():
    q, w = explicit.prime_powers(100)
    x = np.array([10.0, 11.0, 16.0, 50.5])
    want = [math.log(2520), math.log(2520) + math.log(11) / 2, 0.0, 0.0]
    want[2] = sum(lam(n) for n in range(2, 16)) + math.log(2) / 2
    want[3] = sum(lam(n) for n in range(2, 51))
    assert explicit.psi0(x, q, w) == pytest.approx(want, abs=1e-12)


def test_psi1_against_brute_force():
    q, w = explicit.prime_powers(1000)
    x = np.array([2.5, 100.5, 999.0])
    value, err = explicit.psi1(x, q, w)
    want = [sum(lam(n) * (v - n) for n in range(2, int(v) + 1)) for v in x]
    assert np.all(np.abs(value - want) <= err + 1e-9)


def test_constant_is_12_log_glaisher_minus_1():
    assert explicit.ZETA_LOG_DERIV_M1 == pytest.approx(12 * float(mpmath.log(mpmath.glaisher)) - 1)


def test_trivial_zero_sum_closed_form():
    x = np.array([1.5, 3.0, 40.0])
    want = [sum(v ** (1 - 2 * r) / (2 * r * (2 * r - 1)) for r in range(1, 400)) for v in x]
    assert explicit.trivial1(x) == pytest.approx(want, rel=1e-12)


def test_psi0_formula_converges(zs):
    lo, hi = zs
    g = (lo + hi) / 2
    q, w = explicit.prime_powers(200)
    x = np.array([30.5, 100.5])
    exact = explicit.psi0(x, q, w)
    few, many = (np.abs(explicit.psi0_formula(x, g[:k]) - exact) for k in (10, len(g)))
    assert np.all(many < 0.2) and np.all(many < few)


def test_inverse_square_tail_bounds_the_next_zeros(zs):
    lo, hi = zs
    run, (c,) = turing.count_zeros(6000.0)
    above = run.ordinates[: c.count][run.ordinates[: c.count] > 2000.0]
    tail = explicit.inverse_square_tail(2000.0, len(lo))
    assert np.sum(above**-2.0) < tail < 2 * math.log(2000 / (2 * math.pi)) / (2 * math.pi * 2000)


def test_psi1_formula_inside_both_tails(zs):
    lo, hi = zs
    chk = explicit.check_psi1(np.geomspace(2, 1e5, 400), lo, hi, 2000.0)
    assert chk.count == 1517
    assert chk.holds(0.5) and chk.holds(1.0)
    assert np.max(chk.ratio(0.5)) < 0.2


def test_dropping_the_first_zero_fails(zs):
    lo, hi = zs
    chk = explicit.check_psi1(np.geomspace(2, 1e5, 400), lo[1:], hi[1:], 2000.0)
    assert not chk.holds(1.0)
