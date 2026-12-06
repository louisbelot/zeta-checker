import math

import mpmath
import numpy as np
import pytest

from zeta_checker import bias, sharp, turing
from zeta_checker.criteria import LANDREAU_RICHARD


@pytest.fixture(scope="module")
def zeros():
    run, certs = turing.count_zeros(1e4)
    k = certs[0].count
    return run.ordinates[:k], (run.hi - run.lo)[:k], certs[0].t0


def test_li_matches_mpmath():
    x = np.array([2.5, 100.0, 1e6, 1e10])
    assert bias.li(x) == pytest.approx([float(mpmath.li(v)) for v in x], rel=1e-13)


def test_mobius_values():
    mu = bias.mobius(30)
    expected = [1, -1, -1, 0, -1, 1, -1, 0, 0, 1, -1, 0, -1, 1, 1, 0, -1, 0, -1, 0]
    assert list(mu[1:21]) == expected
    assert mu[30] == -1


def test_riemann_formula_recovers_pi(zeros):
    g = zeros[0]
    for x in (100.5, 1000.5, 10**4 + 0.5):
        p = sharp.prime_count(int(x))
        assert abs(bias.li(x) - p) > 5
        assert abs(bias.riemann_pi(x, g)[0] - p) < 0.05


def test_j_without_zeros_misses_by_the_oscillation(zeros):
    exact = sum(
        1 / k
        for q in range(2, 101)
        for k in range(1, 7)
        if round(q ** (1 / k)) ** k == q
        and all(round(q ** (1 / k)) % d for d in range(2, round(q ** (1 / k))))
    )
    assert bias.J(100.5, zeros[0])[0] == pytest.approx(exact, abs=0.02)
    assert abs(bias.J(100.5, [])[0] - exact) > 0.5


def test_gaussian_law_gives_the_normal_tail():
    law = bias.Law(np.array([]), 0.09)
    assert law.above() == pytest.approx(0.5 * math.erfc(1 / (0.3 * math.sqrt(2))), rel=1e-9)


def test_gaussian_cdf():
    law = bias.Law(np.array([]), 0.09)
    x = np.array([-0.7, -0.1, 0.0, 0.25, 1.0])
    exact = [0.5 * math.erfc(-v / (0.3 * math.sqrt(2))) for v in x]
    assert law.cdf(x) == pytest.approx(exact, abs=1e-12)


def test_cdf_is_one_minus_above():
    law = bias.Law(np.array([0.8, 0.5]), 0.01)
    for x in (-1.1, -0.3, 0.4):
        assert law.cdf(x)[0] == pytest.approx(1 - law.above(-x), abs=1e-12)


def test_density_matches_an_average_over_angles():
    law = bias.Law(np.array([0.8, 0.5]), 0.01)
    u = 2 * np.pi * np.arange(512) / 512
    s = 0.8 * np.cos(u)[:, None] + 0.5 * np.cos(u)[None, :]
    exact = np.mean([0.5 * math.erfc((1 - v) / (0.1 * math.sqrt(2))) for v in s.ravel()])
    assert law.above() == pytest.approx(exact, abs=1e-10)


def test_rubinstein_sarnak_density(zeros):
    d = bias.Law.of(zeros[0][:1000]).above()
    assert 2.55e-7 < d < 2.65e-7
    assert bias.Law.of(zeros[0]).above() == pytest.approx(d, rel=1e-3)


def test_variance_tail_closes_the_gap(zeros):
    g, _, T = zeros
    partial = float(np.sum(2 / np.abs(0.5 + 1j * g) ** 2))
    assert LANDREAU_RICHARD - partial == pytest.approx(bias.variance_tail(T), abs=1e-6)
    assert bias.Law.of(g).variance == pytest.approx(LANDREAU_RICHARD, rel=1e-14)


def test_allowance_covers_any_point_in_the_brackets(zeros):
    g, w, _ = zeros
    g, w = g[:500], w[:500]
    rng = np.random.default_rng(0)
    y = np.array([20.0, bias.BAYS_HUDSON])
    base = bias.zero_sum(y, g)
    a = bias.allowance(y, g, w)
    for _ in range(5):
        moved = bias.zero_sum(y, g + w * (rng.random(len(g)) - 0.5))
        assert np.all(np.abs(moved - base) <= a)


def test_peak_beats_a_fine_grid(zeros):
    g = zeros[0][:2000]
    lo, hi = bias.BAYS_HUDSON - 0.01, bias.BAYS_HUDSON + 0.01
    y, s = bias.peak(lo, hi, g)
    fine = bias.zero_sum(np.linspace(lo, hi, 200_001), g)
    assert lo <= y <= hi
    assert s >= fine.max() - 1e-12
    assert bias.zero_sum(y, g)[0] == pytest.approx(s, abs=1e-14)


def test_lehman_weights_fade_the_high_zeros(zeros):
    g = zeros[0]
    y = np.array([bias.BAYS_HUDSON])
    assert bias.zero_sum(y, g, bias.lehman(g, 1e30)) == pytest.approx(
        bias.zero_sum(y, g), abs=1e-12
    )
    low = g < 1000
    damped = bias.zero_sum(y, g, bias.lehman(g, 1e4))
    assert damped == pytest.approx(bias.zero_sum(y, g[low], bias.lehman(g[low], 1e4)), abs=1e-9)
