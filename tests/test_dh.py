import mpmath
import pytest

from zeta_checker import argument, chars, dh, lfunc, turing


def test_kappa():
    k = dh.kappa()
    assert float(mpmath.mpf(k.delta)) < 1e-14
    assert dh.KAPPA == pytest.approx(0.284079, abs=1e-6)


def test_f_is_the_davenport_heilbronn_combination():
    chi = next(c for c in chars.primitive(5) if c(2) == 1j)
    s = mpmath.mpc(0.7, 31.3)
    L = chi.series().mp_L(s)
    Lbar = chi.conj.series().mp_L(s)
    k = dh.KAPPA
    combo = (1 - 1j * k) / 2 * L + (1 + 1j * k) / 2 * Lbar
    assert complex(dh.mp_f(s)) == pytest.approx(complex(combo), rel=1e-12)


def test_functional_equation():
    for s in (mpmath.mpc(0.3, 7.1), mpmath.mpc(-0.4, 52.0), mpmath.mpc(0.9, 0.2)):
        assert complex(dh.completed(s)) == pytest.approx(complex(dh.completed(1 - s)), rel=1e-12)


def test_spira_zero_and_its_mirror_are_certified():
    enc = dh.enclosure()
    assert argument.winding(enc, 0.80, 0.82, 85.69, 85.71).count == 1
    assert argument.winding(enc, 0.18, 0.20, 85.69, 85.71).count == 1
    z = dh.refine(dh.SPIRA)
    assert abs(z - dh.SPIRA) < 1e-6
    assert abs(complex(dh.mp_f(dh.mirror(z)))) < 1e-12


def test_turing_loses_two_zeros_per_pair():
    run, certs = lfunc.count_zeros(dh.series(), 120.0, every=2.0)
    before = [c for c in certs if c.t0 < 80]
    after = [c for c in certs if 88 < c.t0 < 112]
    assert all(c.certified for c in before)
    assert all(2 <= c.excess < 3 for c in after)
    assert certs[-1].excess >= 4
    assert not certs[-1].certified


def cert(t0, excess):
    return turing.Certificate(t0, 0, excess, 1.0)


def test_windows_merge_neighbouring_jumps():
    steps = [0.1, 0.6, 2.1, 2.2, 2.3, 2.4, 4.1, 4.2, 5.5, 6.3]
    certs = [cert(t, e) for t, e in enumerate(steps, start=1)]
    assert dh.windows(certs) == [(2, 4), (6, 10)]
    assert dh.windows(certs[:2]) == []
