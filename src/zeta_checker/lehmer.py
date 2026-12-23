from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import pairwise

import mpmath
import numpy as np
from scipy.integrate import quad

from zeta_checker import debruijn

THRESHOLD = 0.8


@dataclass(frozen=True)
class Pair:
    k: int
    lo: float
    gap: float
    g: float

    @property
    def score(self) -> float:
        return self.gap**2 * self.g

    @property
    def lehmer(self) -> bool:
        return self.score < THRESHOLD

    @property
    def bound(self) -> float:
        return lam(self.gap, self.g)

    def row(self) -> dict:
        return {
            "k": self.k,
            "gamma": self.lo,
            "gap": self.gap,
            "g": self.g,
            "score": self.score,
            "bound": self.bound if self.lehmer else None,
        }


def lam(gap: float, g: float) -> float:
    c = gap * gap * g
    return ((1 - 1.25 * c) ** 0.8 - 1) / (2 * g)


def count_upper(t: float) -> float:
    u = t / (2 * math.pi)
    L = math.log(t)
    return u * math.log(u / math.e) + 7 / 8 + 0.112 * L + 0.278 * math.log(L) + 2.51 + 0.2 / t


def tail(a: float, b: float, T: float, n: int, sign: int = -1) -> float:
    def f(s):
        t = math.exp(s)
        return count_upper(t) * t * (2 / (t + sign * a) ** 3 + 2 / (t + sign * b) ** 3)

    h = 1 / (T + sign * a) ** 2 + 1 / (T + sign * b) ** 2
    s0 = math.log(T)
    return quad(f, s0, s0 + 80, points=[s0 + 1, s0 + 5], limit=200)[0] - h * n


def pairs(lo: np.ndarray, hi: np.ndarray, T: float, block: int = 512) -> list[Pair]:
    n = len(lo)
    out = []
    for s in range(0, n - 1, block):
        k = np.arange(s, min(s + block, n - 1))
        d = np.maximum(lo[None, :] - hi[k, None], lo[k, None] - hi[None, :])
        e = np.maximum(lo[None, :] - hi[k + 1, None], lo[k + 1, None] - hi[None, :])
        d[np.arange(len(k)), k] = d[np.arange(len(k)), k + 1] = np.inf
        e[np.arange(len(k)), k] = e[np.arange(len(k)), k + 1] = np.inf
        near = (1 / d**2 + 1 / e**2).sum(axis=1)
        mirror = (
            1 / (lo[None, :] + lo[k, None]) ** 2 + 1 / (lo[None, :] + lo[k + 1, None]) ** 2
        ).sum(axis=1)
        gap = hi[k + 1] - lo[k]
        for i, j in enumerate(k):
            if gap[i] ** 2 * near[i] >= THRESHOLD:
                out.append(Pair(int(j) + 1, float(lo[j]), float(gap[i]), float(near[i])))
                continue
            up = tail(float(hi[j]), float(hi[j + 1]), T, n)
            down = tail(float(lo[j]), float(lo[j + 1]), T, n, sign=1)
            g = near[i] + mirror[i] + up + down
            out.append(Pair(int(j) + 1, float(lo[j]), float(gap[i]), float(g)))
    return out


def _sign(job) -> int:
    t, x = job
    return int(mpmath.sign(debruijn.H(mpmath.mpf(t), mpmath.mpf(x))))


def _real(ex, t: float, xs) -> bool:
    s = list(ex.map(_sign, [(t, x) for x in xs]))
    return sum(a != b for a, b in pairwise(s)) >= 2


def collision(p: Pair, workers: int, tol: float = 1e-3) -> tuple[bool, float, float]:
    x1, x2 = 2 * p.lo, 2 * (p.lo + p.gap)
    xs = np.linspace(x1 - (x2 - x1), x2 + (x2 - x1), 16)
    a, b = p.bound, 0.0
    with ProcessPoolExecutor(workers) as ex:
        gone = not _real(ex, a, xs)
        while b - a > tol:
            m = (a + b) / 2
            if _real(ex, m, xs):
                b = m
            else:
                a = m
    return gone, a, b
