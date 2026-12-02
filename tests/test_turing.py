import mpmath
import numpy as np
import pytest

from zeta_checker import turing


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

