import math

import mpmath
import numpy as np
import pytest

from zeta_checker import chars, lfunc


def test_factor_and_totient():
    assert chars.factor(360) == {2: 3, 3: 2, 5: 1}
    assert [chars.totient(n) for n in (1, 2, 9, 12, 97, 100)] == [1, 1, 6, 4, 96, 40]


@pytest.mark.parametrize("p", [3, 5, 7, 11, 13, 29, 97])
def test_primitive_roots_generate(p):
    g = chars.primitive_root(p)
    assert len({pow(g, k, p * p) for k in range(p * (p - 1))}) == p * (p - 1)


@pytest.mark.parametrize("q", [8, 9, 12, 16, 15, 24, 63, 64, 100])
def test_characters_form_the_dual_group(q):
    cs = chars.characters(q)
    assert len(cs) == chars.totient(q)
    n = np.arange(q)
    units = np.gcd(n, q) == 1
    total = sum(c.values for c in cs)
    assert np.allclose(total, np.where(n == 1 % q, len(cs), 0))
    for c in cs[:8]:
        assert np.allclose(np.abs(c.values), units)
        for m in (2, 5, 7, 11):
            assert np.allclose(c(m * n), c(m) * c(n))


def test_primitive_counts_match_the_formula_and_sum_to_phi():
    for q in range(1, 101):
        assert len(chars.primitive(q)) == chars.count_primitive(q)
        divisors = [d for d in range(1, q + 1) if q % d == 0]
        assert sum(chars.count_primitive(d) for d in divisors) == chars.totient(q)
    assert sum(len(chars.primitive(q)) for q in range(3, 101)) == 1815


def test_conductor_of_induced_characters():
    by = {}
    for c in chars.characters(60):
        by[c.conductor] = by.get(c.conductor, 0) + 1
    assert by == {d: chars.count_primitive(d) for d in (1, 3, 4, 5, 12, 15, 20, 60)}


def test_real_primitive_characters_are_kronecker_symbols():
    for q in range(3, 101):
        real = [c for c in chars.primitive(q) if c.real]
        expect = [d for d in (-q, q) if lfunc.fundamental(d)]
        assert len(real) == len(expect)
        for c in real:
            d = -q if c.a else q
            assert list(c.values) == list(lfunc.Character(d).values)


@pytest.mark.parametrize("q", [5, 7, 13, 16, 21, 45, 97, 100])
def test_gauss_sums(q):
    for c in chars.primitive(q):
        tau, bar = c.gauss(), c.conj.gauss()
        assert abs(tau) ** 2 == pytest.approx(q)
        assert tau * bar == pytest.approx((-1) ** c.a * q)
        assert abs(c.eps) == pytest.approx(1)
        if c.real:
            assert c.eps == pytest.approx(1)


def test_mod_five_quartic_character():
    c = next(c for c in chars.primitive(5) if c(2) == 1j)
    assert list(c.values) == [0, 1, 1j, -1j, -1]
    assert c.order == 4 and c.a == 1 and not c.real
    assert c.conj(2) == -1j


@pytest.mark.parametrize("label", ["5.1", "7.1", "13.5", "16.0.1", "45.2.3", "97.40"])
def test_functional_equation_fixes_the_root_number(label):
    c = next(c for c in chars.characters(int(label.split(".")[0])) if c.label == label)
    assert c.primitive

    def completed(chi, s):
        vals = [v.item() for v in chi.values]
        g = (chi.q / mpmath.pi) ** ((s + chi.a) / 2) * mpmath.gamma((s + chi.a) / 2)
        return g * mpmath.dirichlet(s, vals)

    s = mpmath.mpc(0.3, 4.7)
    lhs = completed(c, s)
    rhs = c.eps * completed(c.conj, 1 - s)
    assert complex(lhs) == pytest.approx(complex(rhs), rel=1e-12)


def test_imprimitive_series_is_refused():
    c = next(c for c in chars.characters(15) if c.conductor == 5)
    with pytest.raises(ValueError, match="conductor 5"):
        c.series()


def test_Z_is_real_and_conjugate_symmetric():
    c = next(c for c in chars.primitive(13) if c.order == 12)
    L, Lbar = c.series(), c.conj.series()
    t = np.array([3.0, 17.5, 60.25, 140.0])
    z, err = L.Z(t)
    for x, v, e in zip(t, z, err, strict=True):
        assert v == pytest.approx(L.mp_Z(x), abs=e + 1e-12)
        assert v == pytest.approx(Lbar.mp_Z(-x), abs=e + 1e-12)
    s = mpmath.mpc(0.5, 17.5)
    w = mpmath.expj(float(L.theta(17.5))) * L.mp_L(s)
    assert abs(w.imag) < 1e-12


def test_first_zeros_of_a_complex_L_function():
    c = next(c for c in chars.primitive(5) if c(2) == 1j)
    L = c.series()
    assert L.offset == 0
    run, certs = lfunc.count_zeros(L, 120.0)
    assert certs[0].certified
    for g in run.ordinates[:5]:
        ref = mpmath.findroot(L.mp_Z, g)
        assert g == pytest.approx(float(ref), abs=1e-9)
    assert run.ordinates[0] == pytest.approx(6.18357819545, abs=1e-9)


@pytest.mark.parametrize("q", [7, 11, 24])
def test_pairs_cover_both_half_lines(q):
    T = 150.0
    for c in chars.primitive(q):
        if c.real:
            continue
        both = sum(lfunc.count_zeros(x.series(), T)[1][0].count for x in (c, c.conj))
        x = math.log(q * T)
        smooth = T / math.pi * math.log(q * T / (2 * math.pi * math.e))
        assert abs(both - smooth) <= min(0.247 * x + 6.894, 0.298 * x + 4.358)
