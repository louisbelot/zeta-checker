from __future__ import annotations

import math
from dataclasses import dataclass

import mpmath
import numpy as np

from zeta_checker.criteria import mobius

INV_ZETA2 = 6 / math.pi**2


def riesz_series(x, dps: int | None = None):
    x = mpmath.mpf(x)
    with mpmath.workdps(dps or int(x / 2.3) + 30):
        total, k = mpmath.mpf(0), 1
        while True:
            term = x**k / (mpmath.factorial(k - 1) * mpmath.zeta(2 * k))
            total += term if k % 2 else -term
            if k > x and term < mpmath.eps * (1 + abs(total)):
                return +total
            k += 1


def hardy_littlewood_series(x, dps: int | None = None):
    x = mpmath.mpf(x)
    with mpmath.workdps(dps or int(x / 2.3) + 30):
        total, k = mpmath.mpf(0), 1
        while True:
            term = x**k / (mpmath.factorial(k) * mpmath.zeta(2 * k + 1))
            total += -term if k % 2 else term
            if k > x and term < mpmath.eps * (1 + abs(total)):
                return +total
            k += 1


@dataclass(frozen=True)
class Value:
    x: float
    value: float
    bound: float
    terms: int


MERTENS_RANGE = 10**16
EPS = np.finfo(float).eps


def _rounding(t: np.ndarray) -> float:
    return (len(t).bit_length() + 5) * EPS * float(np.sum(np.abs(t)))


def riesz(x: float, mu: np.ndarray, K: int | None = None) -> Value:
    K = len(mu) - 1 if K is None else K
    n = np.arange(1, K + 1, dtype=float)
    t = mu[1 : K + 1] / n**2 * np.expm1(-x / n**2)
    N = MERTENS_RANGE
    tail = x * x * (15 / 7 * K**-3.5 + N**-3.5) + x * x / (3 * N**3)
    return Value(x, x * (INV_ZETA2 + float(np.sum(t))), tail + x * _rounding(t), K)


def hardy_littlewood(x: float, mu: np.ndarray, K: int | None = None) -> Value:
    K = len(mu) - 1 if K is None else K
    n = np.arange(1, K + 1, dtype=float)
    t = mu[1 : K + 1] / n * np.expm1(-x / n**2)
    N = MERTENS_RANGE
    tail = x * (11 / 5 * K**-2.5 + N**-2.5) + x / (2 * N**2)
    return Value(x, float(np.sum(t)), tail + _rounding(t), K)


def cutoffs(x: float, tol_r: float, tol_h: float, kmax: int) -> tuple[int, int]:
    kr = math.ceil((15 / 7 * x * x / tol_r) ** (1 / 3.5))
    kh = math.ceil((11 / 5 * x / tol_h) ** (1 / 2.5))
    return max(2, min(kr, kmax)), max(2, min(kh, kmax))


def zeta_prime_trivial(m: int):
    return (
        (-1) ** m
        * mpmath.factorial(2 * m)
        * mpmath.zeta(2 * m + 1)
        / (2 * (2 * mpmath.pi) ** (2 * m))
    )


@dataclass(frozen=True)
class Zero:
    rho: mpmath.mpc
    dzeta: mpmath.mpc


def zeros(k: int, dps: int = 30) -> list[Zero]:
    with mpmath.workdps(dps):
        out = []
        for j in range(1, k + 1):
            rho = mpmath.zetazero(j)
            out.append(Zero(rho, mpmath.zeta(rho, derivative=1)))
        return out


def _trivial(x, f):
    total, m = mpmath.mpf(0), 1
    while True:
        term = f(m) / (2 * zeta_prime_trivial(m))
        total += term
        if abs(term) < mpmath.eps * (1 + abs(total)):
            return total
        m += 1


def riesz_explicit(x, zs: list[Zero], dps: int = 30):
    with mpmath.workdps(dps):
        return +_riesz_explicit(mpmath.mpf(x), zs)


def _riesz_explicit(x, zs):
    wave = sum(
        2 * mpmath.re(mpmath.gamma(1 - z.rho / 2) * x ** (z.rho / 2) / (2 * z.dzeta)) for z in zs
    )
    return wave + _trivial(x, lambda m: mpmath.factorial(m) * x**-m)


def hardy_littlewood_explicit(x, zs: list[Zero], dps: int = 30):
    with mpmath.workdps(dps):
        return +_hardy_littlewood_explicit(mpmath.mpf(x), zs)


def _hardy_littlewood_explicit(x, zs):
    wave = sum(
        2 * mpmath.re(mpmath.gamma((1 - z.rho) / 2) * x ** ((z.rho - 1) / 2) / (2 * z.dzeta))
        for z in zs
    )
    return wave + _trivial(x, lambda m: mpmath.gamma(m + 0.5) * x ** (-m - 0.5))


def amplitudes(zs: list[Zero]) -> tuple[float, float]:
    r = sum(abs(mpmath.gamma(1 - z.rho / 2) / z.dzeta) for z in zs)
    h = sum(abs(mpmath.gamma((1 - z.rho) / 2) / z.dzeta) for z in zs)
    return float(r), float(h)


@dataclass(frozen=True)
class Scan:
    x: np.ndarray
    riesz: list[Value]
    hl: list[Value]
    riesz_wave: np.ndarray
    hl_wave: np.ndarray


def scan(xmax: float, points: int, kmax: int, n_zeros: int = 30, rel: float = 1e-2) -> Scan:
    mu = mobius(kmax)
    zs = zeros(n_zeros)
    ar, ah = amplitudes(zs)
    xs = np.geomspace(1.0, xmax, points)
    R, H = [], []
    for x in xs:
        kr, kh = cutoffs(x, rel * ar * x**0.25, rel * ah * x**-0.25, kmax)
        R.append(riesz(x, mu, kr))
        H.append(hardy_littlewood(x, mu, kh))
    rw = np.array([float(riesz_explicit(x, zs)) for x in xs])
    hw = np.array([float(hardy_littlewood_explicit(x, zs)) for x in xs])
    return Scan(xs, R, H, rw, hw)
