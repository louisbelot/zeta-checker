import math

import mpmath
import numpy as np
import pytest

from zeta_checker import bounds

PI_OF_TEN = {2: 25, 3: 168, 4: 1229, 5: 9592, 6: 78498}


def naive_primes(n):
    return [p for p in range(2, n + 1) if all(p % d for d in range(2, math.isqrt(p) + 1))]


def test_segmented_sieve_matches_plain_sieve():
    base = bounds.primes_upto(1000)
    got = np.concatenate([bounds.segment_primes(lo, lo + 777, base) for lo in range(0, 10**5, 777)])
    assert np.array_equal(got[got <= 10**5], bounds.primes_upto(10**5))


def plain_segment(lo, hi):
    s = np.ones(hi - lo, dtype=bool)
    for p in bounds.primes_upto(math.isqrt(hi) + 1):
        p = int(p)
        s[max(p * p, -(-lo // p) * p) - lo :: p] = False
    s[: max(0, 2 - lo)] = False
    return np.flatnonzero(s) + lo


@pytest.mark.parametrize(
    "lo,hi",
    [(0, 1), (1, 2), (2, 3), (0, 30), (5, 14), (13, 18), (289, 290), (30029, 30031), (0, 200_000)],
)
def test_wheel_sieve_edges(lo, hi):
    base = bounds.primes_upto(math.isqrt(hi) + 1)
    assert np.array_equal(bounds.segment_primes(lo, hi, base), plain_segment(lo, hi))


def test_wheel_sieve_far_out():
    rng = np.random.default_rng(7)
    for lo, w in zip(rng.integers(10**9, 10**12, 12), rng.integers(1, 300_000, 12), strict=True):
        lo, hi = int(lo), int(lo + w)
        base = bounds.primes_upto(math.isqrt(hi) + 1)
        assert np.array_equal(bounds.segment_primes(lo, hi, base), plain_segment(lo, hi))


def test_wheel_sieve_hits_big_primes_once():
    p, q = 999_983, 999_979
    lo = p * q - 50
    got = bounds.segment_primes(lo, lo + 100, bounds.primes_upto(10**6))
    assert p * q not in got
    assert np.array_equal(got, plain_segment(lo, lo + 100))


@pytest.mark.parametrize("k", sorted(PI_OF_TEN))
def test_prime_counts_match_the_table(k):
    assert bounds.scan(10**k, seg=1 << 12).totals["pi"] == PI_OF_TEN[k]


def test_chebyshev_functions_against_trial_division():
    n = 20_000
    P = naive_primes(n)
    theta = math.fsum(math.log(p) for p in P)
    psi = math.fsum(math.log(p) * int(math.log(n) / math.log(p) + 1e-12) for p in P)
    totals = bounds.scan(n, seg=1000).totals
    assert totals["theta"] == pytest.approx(theta, abs=1e-8)
    assert totals["psi"] == pytest.approx(psi, abs=1e-8)


def test_segment_size_does_not_change_the_result():
    a, b = bounds.scan(300_000, seg=1 << 18), bounds.scan(300_000, seg=4099)
    for kind in a.totals:
        assert a.totals[kind] == pytest.approx(b.totals[kind], rel=1e-14)
    for name in a.tracks:
        assert a.tracks[name].ratio == pytest.approx(b.tracks[name].ratio, rel=1e-9)
        assert a.tracks[name].at == b.tracks[name].at


def test_li_steps_against_mpmath():
    q = bounds.primes_upto(10**4).astype(float)
    got = bounds.li_steps(q, float(mpmath.li(2)))
    idx = [1, 2, 10, 100, len(q) - 1]
    want = [float(mpmath.li(q[i])) for i in idx]
    assert np.allclose(got[idx], want, rtol=0, atol=1e-8)
    big = np.array([1e8 + 7, 1e8 + 37, 1e8 + 39])
    got = bounds.li_steps(big, float(mpmath.li(big[0])))
    assert abs(got[-1] - float(mpmath.li(big[-1]))) < 1e-9


def test_last_failures_match_the_stated_thresholds():
    last = {b.name: bounds.last_failure(b) for b in bounds.BOUNDS}
    assert last == {"theta": 599, "pi": 2657, "psi": 59, "psi-buthe": 11}


def test_bounds_hold_from_the_threshold_and_fail_below_it():
    s = bounds.scan(10**6)
    for tr in s.tracks.values():
        assert tr.ratio + tr.rounding / 10 < 1
    assert s.tracks["theta"].above < 0 and s.tracks["pi"].above < 0
    early = bounds.scan(1000, starts={"psi": 50, "theta": 500, "pi": 2000, "psi-buthe": 7})
    assert early.tracks["psi"].ratio >= 1 and early.tracks["theta"].ratio >= 1
    assert early.tracks["pi"].ratio == 0 and early.tracks["psi-buthe"].ratio >= 1


def test_curve_decreases_in_the_large():
    tr = bounds.scan(10**7).tracks["psi"]
    curve = dict(tr.curve())
    assert max(r for x, r in curve.items() if x > 1e6) < 0.1 < max(curve.values())
    assert tr.decades[6] < tr.decades[3] < tr.decades[2]
