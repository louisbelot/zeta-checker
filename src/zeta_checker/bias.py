from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize_scalar
from scipy.special import expi, j0

from zeta_checker.criteria import LANDREAU_RICHARD

LOG2 = math.log(2)
BAYS_HUDSON = 727.951335792
CHUNK = 1024


def li(x) -> np.ndarray:
    return expi(np.log(np.asarray(x, dtype=float)))


def normalized(x, pi) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    return (np.asarray(pi, dtype=float) - li(x)) * np.log(x) / np.sqrt(x)


def zero_sum(y, gammas, weights=None) -> np.ndarray:
    y = np.atleast_1d(np.asarray(y, dtype=float))
    rho = 0.5 + 1j * np.asarray(gammas, dtype=float)
    c = 1 / rho if weights is None else weights / rho
    out = np.empty(len(y))
    for i in range(0, len(y), CHUNK):
        out[i : i + CHUNK] = 2 * (np.exp(1j * np.outer(y[i : i + CHUNK], rho.imag)) @ c).real
    return -1 - out


def lehman(gammas, alpha: float) -> np.ndarray:
    g = np.asarray(gammas, dtype=float)
    return np.exp(-g * g / (2 * alpha))


def peak(lo: float, hi: float, gammas, weights=None) -> tuple[float, float]:
    step = 0.1 * 2 * math.pi / float(np.max(gammas))
    y = np.arange(lo, hi, step)
    s = zero_sum(y, gammas, weights)
    tops = np.flatnonzero((s[1:-1] >= s[:-2]) & (s[1:-1] >= s[2:])) + 1
    best = (float(y[np.argmax(s)]), float(s.max()))
    for i in tops[np.argsort(s[tops])[-5:]]:
        res = minimize_scalar(
            lambda u, c=y[i]: -zero_sum(c + u, gammas, weights)[0],
            bounds=(-step, step),
            method="bounded",
            options={"xatol": 1e-12},
        )
        if -res.fun > best[1]:
            best = (float(y[i] + res.x), float(-res.fun))
    return best


def allowance(y, gammas, width) -> np.ndarray:
    a = np.abs(0.5 + 1j * np.asarray(gammas, dtype=float))
    y = np.atleast_1d(np.asarray(y, dtype=float))
    w = np.asarray(width, dtype=float)
    return y * np.sum(w / a) + np.sum(w / a**2)


def mobius(n: int) -> np.ndarray:
    mu = np.ones(n + 1, dtype=int)
    mu[0] = 0
    for p in range(2, n + 1):
        if all(p % q for q in range(2, math.isqrt(p) + 1)):
            mu[p::p] *= -1
            mu[p * p :: p * p] = 0
    return mu


def _far(u: float) -> float:
    return quad(lambda s: math.exp(-2 * s) / (-math.expm1(-2 * s) * s), math.log(u), np.inf)[0]


def J(u, gammas) -> np.ndarray:
    u = np.atleast_1d(np.asarray(u, dtype=float))
    out = np.zeros(len(u))
    live = u >= 2
    lu = np.log(u[live])
    rho = 0.5 + 1j * np.asarray(gammas, dtype=float)
    zeros = np.zeros(len(lu))
    for i in range(0, len(lu), CHUNK // 8):
        zeros[i : i + CHUNK // 8] = 2 * expi(np.outer(lu[i : i + CHUNK // 8], rho)).real.sum(axis=1)
    far = np.array([_far(v) for v in u[live]])
    out[live] = expi(lu) - zeros - LOG2 + far
    return out


def riemann_pi(x, gammas) -> np.ndarray:
    x = np.atleast_1d(np.asarray(x, dtype=float))
    top = int(math.log2(x.max()))
    mu = mobius(max(top, 1))
    return sum(mu[n] / n * J(x ** (1 / n), gammas) for n in range(1, top + 1) if mu[n])


def variance_tail(T: float) -> float:
    return (math.log(T / (2 * math.pi)) + 1) / (math.pi * T)


@dataclass(frozen=True)
class Law:
    r: np.ndarray
    tail: float

    @classmethod
    def of(cls, gammas, total: float = LANDREAU_RICHARD) -> Law:
        r = 2 / np.abs(0.5 + 1j * np.asarray(gammas, dtype=float))
        return cls(r, total - float(np.sum(r * r)) / 2)

    @property
    def variance(self) -> float:
        return float(np.sum(self.r**2)) / 2 + self.tail

    def cf(self, t: np.ndarray) -> np.ndarray:
        out = np.exp(-0.5 * self.tail * t * t)
        for i in range(0, len(self.r), 256):
            out = out * np.prod(j0(np.outer(t, self.r[i : i + 256])), axis=1)
        return out

    def above(self, mean: float = -1.0, top: float = 80.0, n: int = 40_000) -> float:
        t = np.linspace(0.0, top, n + 1)[1:]
        h = top / n
        f = np.sin(-mean * t) / t * self.cf(t)
        integral = h * (-mean / 2 + f[:-1].sum() + f[-1] / 2)
        return 0.5 - integral / math.pi

    def cdf(self, x, top: float = 80.0, n: int = 40_000) -> np.ndarray:
        t = np.linspace(0.0, top, n + 1)[1:]
        w = np.full(n, top / n)
        w[-1] /= 2
        g = w * self.cf(t) / t
        x = np.atleast_1d(np.asarray(x, dtype=float))
        out = np.empty(len(x))
        for i in range(0, len(x), 256):
            xs = x[i : i + 256]
            out[i : i + 256] = top / n * xs / 2 + np.sin(np.outer(xs, t)) @ g
        return 0.5 + out / math.pi

    def pdf(self, x, mean: float = 0.0, top: float = 80.0, n: int = 40_000) -> np.ndarray:
        t = np.linspace(0.0, top, n + 1)
        f = np.cos(np.outer(np.asarray(x, dtype=float) - mean, t)) * self.cf(t)
        return (top / n) * (f.sum(axis=1) - (f[:, 0] + f[:, -1]) / 2) / math.pi
