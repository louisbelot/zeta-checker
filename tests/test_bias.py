import mpmath
import numpy as np
import pytest

from zeta_checker import bias, sharp, turing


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
