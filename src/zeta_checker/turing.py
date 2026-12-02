from __future__ import annotations

import math
from functools import cache

import mpmath
import numpy as np

EPS = np.finfo(float).eps
GABCKE_FROM = 200.0
GABCKE_C = 0.053
MP_DPS = 20
MP_ERR = 1e-12
TRUDGIAN_A, TRUDGIAN_B = 2.067, 0.059
TRUDGIAN_FROM = 168 * math.pi
CHUNK = 2048


def theta(t):
    t = np.asarray(t, dtype=float)
    return t / 2 * np.log(t / (2 * np.pi)) - t / 2 - np.pi / 8 + 1 / (48 * t) + 7 / (5760 * t**3)


def gram(n: np.ndarray) -> np.ndarray:
    n = np.asarray(n, dtype=float)
    t = np.maximum(20.0, 2 * np.pi * (n + 1) / np.log(n + 3) + 20)
    for _ in range(60):
        step = (theta(t) - n * np.pi) / (0.5 * np.log(t / (2 * np.pi)))
        t = t - step
        if np.all(np.abs(step) < 1e-12 * t):
            break
    return t


def c0(p: np.ndarray) -> np.ndarray:
    hi = p >= 0.5
    p0 = np.where(hi, 0.75, 0.25)
    d = p - p0
    a = 2 * np.pi * (p + p0 - 1)
    safe = np.where(d == 0, 1.0, d)
    ratio = np.where(d == 0, a / (2 * np.pi), np.sin(a * safe) / np.sin(2 * np.pi * safe))
    return np.where(hi, ratio, -ratio)


def _psi(p):
    tau = 2 * mpmath.pi
    return mpmath.cos(tau * (p * p - p - mpmath.mpf(1) / 16)) / mpmath.cos(tau * p)


@cache
def _psi3() -> np.polynomial.Chebyshev:
    k = np.arange(64)
    p = (1 + np.cos(np.pi * (k + 0.5) / 64)) / 2
    with mpmath.workdps(40):
        v = [float(mpmath.diff(_psi, mpmath.mpf(x), 3)) for x in p]
    return np.polynomial.Chebyshev.fit(p, v, 63, domain=[0, 1])


def c1(p: np.ndarray) -> np.ndarray:
    return -_psi3()(p) / (96 * np.pi**2)


def riemann_siegel(t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    t = np.asarray(t, dtype=float)
    z, err = np.empty_like(t), np.empty_like(t)
    for i in range(0, len(t), CHUNK):
        u = t[i : i + CHUNK]
        a = np.sqrt(u / (2 * np.pi))
        N = np.floor(a)
        n = np.arange(1, int(N.max()) + 1)
        th = theta(u)
        w = np.where(n <= N[:, None], n**-0.5, 0.0)
        s = 2 * np.sum(w * np.cos(th[:, None] - u[:, None] * np.log(n)), axis=1)
        sign = np.where(N % 2 == 1, 1.0, -1.0)
        z[i : i + CHUNK] = s + sign * a**-0.5 * (c0(a - N) + c1(a - N) / a)
        phase = np.abs(th) + u * np.log(N) + 1
        err[i : i + CHUNK] = GABCKE_C * u**-1.25 + 64 * EPS * phase * (2 * np.sqrt(N) + 1)
    return z, err


def Z(t) -> tuple[np.ndarray, np.ndarray]:
    t = np.atleast_1d(np.asarray(t, dtype=float))
    low = t < GABCKE_FROM
    z, err = np.empty_like(t), np.empty_like(t)
    if (~low).any():
        z[~low], err[~low] = riemann_siegel(t[~low])
    with mpmath.workdps(MP_DPS):
        z[low] = [float(mpmath.siegelz(x)) for x in t[low]]
    err[low] = MP_ERR
    return z, err


def signs(t) -> np.ndarray:
    z, err = Z(t)
    return np.where(np.abs(z) > err, np.sign(z), 0).astype(int)

