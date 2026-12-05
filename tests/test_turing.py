import math

import mpmath
import numpy as np
import pytest

from zeta_checker import turing, zeros


@pytest.fixture(scope="module")
def run():
    r = turing.gram_scan(1000.0, at=[1000.0])
    turing.refine(r)
    return r


def test_theta_matches_mpmath():
    t = np.array([200.0, 777.7, 5000.0, 12345.6])
    ref = [float(mpmath.siegeltheta(x)) for x in t]
    assert turing.theta(t) == pytest.approx(ref, abs=1e-10)


def test_gram_points_match_mpmath():
    n = np.array([50, 126, 1000, 5000])
    ref = [float(mpmath.grampoint(k)) for k in n]
    assert turing.gram(n) == pytest.approx(ref, rel=1e-13)


def test_c0_matches_the_quotient_and_is_smooth_at_its_poles():
    p = np.array([0.0, 0.1, 0.3, 0.5, 0.6, 0.9])
    direct = np.cos(2 * np.pi * (p**2 - p - 1 / 16)) / np.cos(2 * np.pi * p)
    assert turing.c0(p) == pytest.approx(direct, abs=1e-13)
    near = np.array([0.25 - 1e-9, 0.25, 0.25 + 1e-9, 0.75 - 1e-9, 0.75, 0.75 + 1e-9])
    assert turing.c0(near) == pytest.approx(0.5, abs=1e-8)


def test_c1_fit_matches_mpmath_derivative():
    p = [0.03, 0.25, 0.41, 0.75, 0.97]
    with mpmath.workdps(40):
        ref = [float(mpmath.diff(turing._psi, mpmath.mpf(x), 3)) for x in p]
    assert turing.c1(np.array(p)) == pytest.approx(-np.array(ref) / (96 * np.pi**2), abs=1e-13)


def test_riemann_siegel_within_gabcke_bound():
    t = np.concatenate((np.linspace(200, 330, 140), np.geomspace(330, 20000, 60)))
    z, err = turing.Z(t)
    ref = np.array([float(mpmath.siegelz(x)) for x in t])
    assert np.all(np.abs(z - ref) <= err)


def test_signs_drop_values_inside_the_error():
    s = turing.signs([14.134725141734693, 10.0, 15.0])
    assert list(s) == [0, -1, 1]


def test_gram_law_first_fails_at_126(run):
    assert run.bad_gram[0] == 126
    assert all(b.rosser for b in run.blocks)


def test_count_and_certificate_at_1000(run):
    c = turing.turing(run, 1000.0)
    assert c.count == run.count(1000.0) == 649
    assert c.certified
    lo, hi = zeros.count_bounds(1000.0)
    assert lo <= c.count <= hi


def test_brackets_hold_the_zeros(run):
    for k in (1, 2, 35, 79, 80, 300, 649):
        g = float(mpmath.zetazero(k).imag)
        assert run.lo[k - 1] <= g <= run.hi[k - 1]
    assert np.median(run.hi[:649] - run.lo[:649]) < 1e-4


def test_missing_pair_is_caught(run):
    t0 = float(run.g[run.good & (run.g > 800)][0])
    assert turing.turing(run, t0).certified
    k = run.count(t0) - 10
    lo, hi = np.delete(run.lo, [k, k + 1]), np.delete(run.hi, [k, k + 1])
    hidden = turing.Run(run.T, run.n, run.g, run.good, run.blocks, run.t, run.s, lo, hi)
    c = turing.turing(hidden, t0)
    assert c.count == run.count(t0) - 2
    assert not c.certified


def test_wrong_constant_term_is_not_certified(run):
    low = turing.Family(
        turing.theta, turing.gram, turing.signs, turing.trudgian, turing.TRUDGIAN_FROM, 0
    )
    c = turing.turing(run, 1000.0, fam=low)
    assert c.count == 649
    assert c.excess < 0
    assert not c.certified


def test_certificate_needs_height_and_a_sample(run):
    with pytest.raises(ValueError, match="is below 527.78"):
        turing.turing(run, 500.0)
    with pytest.raises(ValueError, match="sample point"):
        turing.turing(run, 900.123)


def test_theta_integral_is_an_upper_bound():
    a, b = 600.0, np.array([610.0, 650.0])
    exact = [float(mpmath.quad(mpmath.siegeltheta, [a, x])) for x in b]
    up = turing.theta_integral_upper(a, b)
    assert np.all(up >= exact)
    assert up == pytest.approx(exact, abs=5e-3)


def test_count_zeros_certifies_every_height():
    run, certs = turing.count_zeros(2000.0, every=500)
    assert [c.count for c in certs][-1] == 1517
    assert len(certs) == 4 and all(c.certified for c in certs)
    assert all(c.t0 > turing.TRUDGIAN_FROM for c in certs)


def test_jumps_stay_inside_trudgian(run):
    g, S = turing.jumps(run, 649)
    bound = np.array([float(zeros.trudgian(x)) for x in g])
    assert np.all(np.abs(S) < bound) and np.all(np.abs(S - 1) < bound)
    assert S[0] == pytest.approx(1 - float(mpmath.siegeltheta(g[0])) / math.pi - 1)


def test_tighten_keeps_each_zero_in_a_certified_bracket():
    r = turing.gram_scan(600.0, at=[600.0])
    turing.refine(r)
    idx = np.argsort(r.hi - r.lo)[-8:]
    turing.tighten(r, idx, width=1e-9)
    for k in idx:
        lo, hi = float(r.lo[k]), float(r.hi[k])
        assert hi - lo <= 1e-9
        with mpmath.workdps(20):
            assert mpmath.siegelz(lo) * mpmath.siegelz(hi) < 0
            assert lo < mpmath.zetazero(int(k) + 1).imag < hi
