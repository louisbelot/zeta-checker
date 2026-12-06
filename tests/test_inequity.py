import math
from fractions import Fraction

import numpy as np
import pytest
from scipy.special import j0

from zeta_checker import chars, inequity, lfunc, multirace


@pytest.fixture(scope="module")
def prims():
    return inequity.primitives(16, 150.0)


def synthetic(N, m=2):
    V = N / 2
    W = {k: float(N * abs(inequity.lam(k)) / V) for k in range(1, 7)}
    t = np.linspace(0, 40 / math.sqrt(V), 20001)[1:]
    return inequity.Race(0, 0, m, V, W, multirace.positive(m, t, j0(t) ** N))


def test_log_bessel_coefficients():
    assert [inequity.lam(k) for k in range(1, 5)] == [
        Fraction(-1, 4),
        Fraction(-1, 64),
        Fraction(-1, 576),
        Fraction(-11, 49152),
    ]


def test_series_coefficients():
    W = {2: 0.7, 3: 0.2}
    assert inequity.s(0, 0, W) == 1
    assert inequity.s(1, 1, W) == pytest.approx(-1 / 6)
    assert inequity.s(1, 0, W) == pytest.approx(-3 * 0.7)
    assert inequity.s(2, 2, W) == pytest.approx(3 / 120)
    assert inequity.s(2, 0, W) == pytest.approx(-15 * 0.2 + 105 / 2 * 0.7**2)


def test_series_error_shrinks_at_the_theorem_rate():
    small, big = synthetic(200), synthetic(400)
    for K in range(4):
        ratio = abs(small.series(K) - small.delta) / abs(big.series(K) - big.delta)
        assert ratio == pytest.approx(2 ** (K + 1.5), rel=0.02)
    assert abs(big.series(3) - big.delta) < 3e-11


def test_rho_and_nonsquares():
    assert [inequity.rho(q) for q in (3, 5, 8, 15, 16, 24)] == [2, 2, 4, 4, 4, 8]
    assert inequity.nonsquares(8) == [3, 5, 7]
    assert inequity.nonsquares(7) == [3, 5, 6]


def test_inducing_character():
    chi = next(c for c in chars.characters(12) if c.conductor == 4)
    psi = inequity.inducing(chi)
    assert psi.q == 4 and psi.primitive
    assert np.allclose(psi([1, 5, 7, 11]), chi([1, 5, 7, 11]))


@pytest.mark.parametrize("d", [-3, -4, 5, 8, -8])
def test_b_matches_the_real_character_variance(d):
    chi = next(
        c
        for c in chars.primitive(abs(d))
        if c.real and np.array_equal(c.values, lfunc.kroneckers(d, np.arange(abs(d))))
    )
    assert inequity.b(chi.q, chi.a, inequity.logderiv(chi)) == pytest.approx(
        lfunc.Character(d).variance(), abs=1e-12
    )


@pytest.mark.parametrize("q", [5, 7, 13])
def test_b_matches_the_zeros_for_complex_characters(q):
    T = 200.0
    for chi in chars.primitive(q):
        if chi.real:
            continue
        p, mate = inequity._prim((chi, T, 20)), inequity._prim((chi.conj, T, 20))
        assert p.certified and mate.certified
        assert 2 * p.b - p.P - mate.P == pytest.approx(inequity.tail(q, T), abs=1e-4)


def test_variance_matches_theorem_1_4(prims):
    for q in (5, 7, 8, 9, 12, 15, 16):
        mod = inequity.Modulus(q, prims)
        for r in inequity.nonsquares(q):
            assert mod.closed_V(r) == pytest.approx(mod.V(r), rel=1e-12)


def test_densities_against_table_8(prims):
    found = {}
    for q in range(3, 17):
        if q % 4 != 2:
            found |= {(q, rc.r): rc.delta for rc in inequity.Modulus(q, prims).races()}
    rows = [row for row in inequity.TABLE8 if row[0] <= 16]
    assert len(rows) == 17
    for q, a, ai, d in rows:
        assert found[(q, a)] == pytest.approx(d, abs=1.5e-6)
        assert found[(q, ai)] == pytest.approx(d, abs=1.5e-6)
    above = {k for k, v in found.items() if v > inequity.CUTOFF}
    assert above == {(q, x) for q, a, ai, _ in rows for x in (a, ai)}


def test_density_depends_on_the_ratio_only(prims):
    mod = inequity.Modulus(15, prims)
    assert mod.V(2) == pytest.approx(mod.V(8), rel=1e-12)
    assert mod.V(2) != pytest.approx(mod.V(7), rel=1e-3)


def test_series_improves_on_a_prime_modulus(prims):
    rc = next(r for r in inequity.Modulus(11, prims).races() if r.r == 2)
    errs = [abs(rc.series(K) - rc.delta) for K in range(4)]
    assert errs[0] > errs[1] > errs[2] > errs[3]
    assert errs[3] < 1e-4
