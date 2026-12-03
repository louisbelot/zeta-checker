import math

import mpmath
import numpy as np
import pytest

from zeta_checker import bounds, nicolas, turing


def test_constants_match_nicolas_2012():
    assert nicolas.BETA == pytest.approx(0.0461914179, abs=1e-10)
    assert nicolas.LIMSUP == pytest.approx(3.6444150964, abs=1e-10)


def test_beta_is_the_sum_over_the_zeros():
    T = 2000.0
    run, _ = turing.count_zeros(T)
    g = (run.lo + run.hi) / 2
    g = g[g <= T]
    tail = (math.log(T / (2 * math.pi)) + 1) / (math.pi * T)
    assert 2 * np.sum(1 / (0.25 + g**2)) + tail == pytest.approx(nicolas.BETA, abs=1e-7)


def c_exact(p_max):
    out, N, phi = {}, mpmath.mpf(1), mpmath.mpf(1)
    with mpmath.workdps(40):
        for p in bounds.primes_upto(p_max):
            N, phi = N * int(p), phi * (int(p) - 1)
            L = mpmath.log(N)
            out[int(p)] = (N / phi - mpmath.exp(mpmath.euler) * mpmath.log(L)) * mpmath.sqrt(L)
    return out


def test_largest_c_against_exact_primorials():
    c = c_exact(2000)
    s = nicolas.scan(2000)
    p = max(c, key=c.get)
    assert p == s.cmax_at == 317
    assert s.cmax == pytest.approx(float(c[p]), rel=1e-12)
    assert all(v > 0 for k, v in c.items() if k > 2)


def test_inequality_holds_with_a_certified_margin():
    s = nicolas.scan(10**6, seg=1 << 16)
    assert s.holds and s.count == 78498 and s.margin_at == 999983
    assert s.error < 1e-9 < s.margin


def test_last_primorial_above_the_limsup():
    s = nicolas.scan(10**7)
    assert s.last_above == 1591873
    S, last = 0.0, 0
    P = bounds.primes_upto(10**7)
    T = np.cumsum(np.log(P.astype(float)))
    for p, t in zip(P, T, strict=True):
        S += -math.log1p(-1 / p)
        if t > 1:
            L = math.log(t)
            m = S - nicolas.GAMMA - math.log(L)
            if math.exp(nicolas.GAMMA) * L * math.expm1(m) * math.sqrt(t) > nicolas.LIMSUP:
                last = int(p)
    assert last == s.last_above


def test_segments_agree():
    a, b = nicolas.scan(300_000), nicolas.scan(300_000, seg=4099)
    assert a.cmax == pytest.approx(b.cmax, rel=1e-12) and a.last_above == b.last_above
    assert a.margin == pytest.approx(b.margin, rel=1e-9) and a.margin_at == b.margin_at
