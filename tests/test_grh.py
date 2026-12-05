import mpmath
import pytest

from zeta_checker import chars, grh


def test_check_certifies_a_complex_character():
    chi = next(c for c in chars.primitive(13) if c.order == 12)
    c = grh.check(chi, 150.0)
    assert c.certified and c.label == chi.label
    assert abs(c.S) < 2
    lo, hi = c.first
    root = mpmath.findroot(chi.series().mp_Z, (lo + hi) / 2)
    assert lo <= float(root) <= hi
    assert c.central == pytest.approx(abs(complex(mpmath.dirichlet(0.5, list(chi.values)))))
    assert c.row()["certified"] is True


def test_constant_term_and_a_zero_near_the_real_axis():
    chi = next(c for c in chars.primitive(53) if c.label == "53.23")
    L = chi.series()
    assert L.offset == 1
    c = grh.check(chi, 100.0)
    assert c.offset == 1 and c.certified
    root = float(mpmath.findroot(L.mp_Z, 0.005))
    assert c.first[0] <= root <= c.first[1]
    assert root == pytest.approx(0.0064289, abs=1e-6)


def test_sweep_serial_and_parallel_agree():
    one = list(grh.sweep(8, 80.0, workers=1))
    two = list(grh.sweep(8, 80.0, workers=2))
    assert [c.label for c in one] == [c.label for c in two]
    assert [c.count for c in one] == [c.count for c in two]
    assert len(one) == sum(chars.count_primitive(q) for q in range(3, 9))
    assert all(c.certified for c in one)
    by = {c.label: c for c in one}
    for chi in (c for q in range(3, 9) for c in chars.primitive(q) if not c.real):
        assert by[chi.label].central == pytest.approx(by[chi.conj.label].central)


def test_close_pair_needs_fine_splitting():
    chi = next(c for c in chars.primitive(95) if c.label == "95.3.5")
    c = grh.check(chi, 360.0)
    assert c.certified
    L = chi.series()
    a, b = (float(mpmath.findroot(L.mp_Z, x)) for x in (357.5462, 357.5472))
    assert 0 < b - a < 2e-3
