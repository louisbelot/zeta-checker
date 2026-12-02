from __future__ import annotations

import math
from dataclasses import dataclass

import mpmath
import numpy as np

from zeta_checker import zeros
from zeta_checker.bounds import higher_powers, primes_upto

EPS = np.finfo(float).eps
LOG_2PI = math.log(2 * math.pi)
ZETA_LOG_DERIV_M1 = float(mpmath.zeta(-1, derivative=1) / mpmath.zeta(-1))


def prime_powers(n: int) -> tuple[np.ndarray, np.ndarray]:
    P = primes_upto(n)
    hq, hw = higher_powers(n)
    q = np.concatenate((P, hq)).astype(float)
    w = np.concatenate((np.log(P), hw))
    order = np.argsort(q)
    return q[order], w[order]


def psi0(x: np.ndarray, q: np.ndarray, w: np.ndarray) -> np.ndarray:
    cw = np.concatenate(([0.0], np.cumsum(w)))
    left = cw[np.searchsorted(q, x, side="left")]
    right = cw[np.searchsorted(q, x, side="right")]
    return (left + right) / 2


def psi1(x: np.ndarray, q: np.ndarray, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    cw = np.concatenate(([0.0], np.cumsum(w)))
    cqw = np.concatenate(([0.0], np.cumsum(q * w)))
    k = np.searchsorted(q, x, side="right")
    value = x * cw[k] - cqw[k]
    err = 2 * (k + 1) * EPS * (x * cw[k] + cqw[k])
    return value, err


def _powers(x: np.ndarray, gammas: np.ndarray, shift: float, chunk: int = 512) -> np.ndarray:
    out = np.zeros(len(x))
    rho = 0.5 + 1j * gammas
    den = rho if shift == 0 else rho * (rho + 1)
    for i in range(0, len(x), chunk):
        lx = np.log(x[i : i + chunk])[:, None]
        terms = np.exp((rho + shift) * lx) / den
        out[i : i + chunk] = 2 * terms.real.sum(axis=1)
    return out


def psi0_formula(x: np.ndarray, gammas: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    return x - _powers(x, gammas, 0.0) - LOG_2PI - 0.5 * np.log1p(-(x**-2.0))


def trivial1(x: np.ndarray) -> np.ndarray:
    return np.arctanh(1 / x) + x / 2 * np.log1p(-(x**-2.0))


def psi1_formula(x: np.ndarray, gammas: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    main = x * x / 2 - x * LOG_2PI + ZETA_LOG_DERIV_M1 - trivial1(x)
    return main - _powers(x, gammas, 1.0)


def inverse_square_tail(T: float, count: int) -> float:
    with mpmath.workdps(20):
        upper = mpmath.quad(lambda t: 2 * zeros.count_bounds(t)[1] / t**3, [T, mpmath.inf])
        return float(upper - mpmath.mpf(count) / T**2)


@dataclass
class Check:
    x: np.ndarray
    psi1: np.ndarray
    formula: np.ndarray
    residual: np.ndarray
    allowance: np.ndarray
    tail: float
    T: float
    count: int

    def ratio(self, beta: float) -> np.ndarray:
        bound = 2 * self.x ** (beta + 1) * self.tail + self.allowance
        return np.abs(self.residual) / bound

    def holds(self, beta: float) -> bool:
        return bool(np.all(self.ratio(beta) <= 1))


def check_psi1(x: np.ndarray, lo: np.ndarray, hi: np.ndarray, T: float) -> Check:
    x = np.asarray(x, dtype=float)
    q, w = prime_powers(int(x.max()) + 1)
    exact, sum_err = psi1(x, q, w)
    gammas = (lo + hi) / 2
    formula = psi1_formula(x, gammas)
    half = (hi - lo) / 2
    lx = np.log(x)
    drift = 2 * x**1.5 * (lx * np.sum(half / lo**2) + 2 * np.sum(half / lo**3))
    terms = 2 * x**1.5 * np.sum(1 / lo**2)
    rounding = 4 * len(lo) * EPS * terms + 64 * EPS * x * x
    tail = inverse_square_tail(T, len(lo))
    allowance = drift + rounding + sum_err
    return Check(x, exact, formula, exact - formula, allowance, tail, T, len(lo))
