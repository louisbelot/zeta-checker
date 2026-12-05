import numpy as np
import pytest
from scipy.integrate import quad
from scipy.special import loggamma

from zeta_checker import lfunc, lowzeros


@pytest.fixture(scope="module", params=[-163, 229])
def pair(request):
    d = request.param
    run, _ = lfunc.count_zeros(lfunc.Character(d), 60.0)
    return d, (run.lo + run.hi) / 2


def test_matches_certified_zeros(pair):
    d, ref = pair
    g = lowzeros.zeros(d)
    assert len(g) > 3
    assert np.abs(ref[: len(g)] - g).max() < 1e-8
    assert ref[len(g)] > g[-1]


def test_kernel_is_completed_L():
    for d in (-1555, 1001, -4):
        k, chi = lowzeros.kernel(d), lfunc.Character(d)
        t = np.array([0.7, 2.3, 5.1, 11.0])
        z, _ = chi.Z(t)
        scale = (chi.q / np.pi) ** ((0.5 + chi.a) / 2) * np.exp(
            loggamma((0.5 + chi.a + 1j * t) / 2).real
        )
        assert np.allclose(k.Lam(t), scale * z, rtol=1e-9, atol=0)


def test_unfolded_zeros_stay_below_xmax():
    x = lowzeros.unfold(-9995, lowzeros.zeros(-9995, xmax=4.0))
    assert np.all((x > 0) & (x < 4.0)) and np.all(np.diff(x) > 0)


def test_fejer_predictions():
    usp = quad(lambda x: lowzeros.fejer2(x) * lowzeros.W(x), -80, 80, limit=1000)[0]
    flat = quad(lowzeros.fejer2, -80, 80, limit=1000)[0]
    assert usp == pytest.approx(lowzeros.FEJER2_USP, abs=1e-6)
    assert flat == pytest.approx(lowzeros.FEJER2_FLAT, abs=1e-6)
