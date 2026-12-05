from dataclasses import replace

import mpmath
import numpy as np
import pytest

from zeta_checker import realzeros
from zeta_checker.lfunc import Character


def test_incomplete_gamma_within_allowance():
    worst = 0.0
    for z in (0.0, 1e-9, 1e-4, 0.25, 0.5, 0.75, 1.0):
        x = np.geomspace(3e-5, 45, 40)
        got = realzeros.G(z, x)
        ref = [float(mpmath.gammainc(z, t) * mpmath.mpf(t) ** -z) for t in x]
        worst = max(worst, float(np.max(np.abs(got / ref - 1))))
    assert worst < realzeros.REL / 10


@pytest.mark.parametrize("d", [-3, -4, 5, 8, -163, 229, -1555])
def test_series_matches_dirichlet(d):
    sig = [0.5, 0.6, 0.8, 0.95]
    val, err = realzeros.L(d, sig)
    ref = [float(Character(d).mp_L(s)) for s in sig]
    assert np.all(np.abs(val - ref) <= err)
    assert err.max() < 1e-10


def test_series_matches_class_number_at_one():
    val, err = realzeros.L(-23, 1.0)
    assert abs(val[0] - 3 * np.pi / np.sqrt(23)) <= err[0]


def test_tail_bound_covers_dropped_terms():
    for d in (-1555, 229):
        short, full = realzeros.series(d, cut=3.0), realzeros.series(d, cut=60.0)
        dropped = full.x > short.x.max()
        for s in (0.5, 0.8, 1.0):
            g = full.terms(s)[dropped]
            assert 0 < g.sum() <= short.tail


def test_certified_with_positive_margin():
    for d in (-3, -4, 5, 8, -163, 229, -9995, 9997):
        c = realzeros.check(d)
        assert c.certified and 0 < c.margin <= c.half


def test_planted_zero_is_refused():
    S = realzeros.series(-163)
    g = S.terms(0.75)
    c = S.c.copy()
    c[0] = -(c[1:] @ g[1:]) / g[0]
    planted = replace(S, c=c)
    assert abs(planted.Lam(0.75)[0]) < 1e-9
    assert not realzeros.certify(planted).certified
    assert not realzeros.certify(replace(S, c=-S.c)).certified
