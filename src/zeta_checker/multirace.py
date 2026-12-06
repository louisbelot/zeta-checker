from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cached_property
from itertools import combinations, pairwise

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from zeta_checker import bias, lfunc

MODULI = {8: (-4, 8, -8), 12: (-4, -3, 12)}
PUBLISHED = {
    8: {
        (3, 1): 0.9995688,
        (5, 1): 0.9973946,
        (7, 1): 0.9989378,
        (5, 3, 1): 0.4996015,
        (3, 5, 1): 0.4974123,
        (3, 1, 5): 0.0025550,
        (5, 1, 3): 0.0003808,
        (1, 3, 5): 0.0000327,
        (1, 5, 3): 0.0000177,
        (7, 3, 1): 0.4995765,
        (3, 7, 1): 0.4989440,
        (3, 1, 7): 0.0010483,
        (7, 1, 3): 0.0004173,
        (1, 3, 7): 0.0000077,
        (1, 7, 3): 0.0000062,
        (5, 7, 1): 0.4990135,
        (7, 5, 1): 0.4974474,
        (7, 1, 5): 0.0024769,
        (5, 1, 7): 0.0009337,
        (1, 7, 5): 0.0000757,
        (1, 5, 7): 0.0000528,
        (3, 5, 7): 0.1928013,
        (7, 5, 3): 0.1928013,
        (3, 7, 5): 0.1664263,
        (5, 7, 3): 0.1664263,
        (7, 3, 5): 0.1407724,
        (5, 3, 7): 0.1407724,
        (1, 3, 5, 7): 0.0000014,
        (1, 3, 7, 5): 0.0000029,
        (1, 5, 3, 7): 0.0000007,
        (1, 5, 7, 3): 0.0000006,
        (1, 7, 3, 5): 0.0000023,
        (1, 7, 5, 3): 0.0000009,
        (3, 1, 5, 7): 0.0000500,
        (3, 1, 7, 5): 0.0000696,
        (3, 5, 1, 7): 0.0007972,
        (3, 5, 7, 1): 0.1919526,
        (3, 7, 1, 5): 0.0015371,
        (3, 7, 5, 1): 0.1648170,
        (5, 1, 3, 7): 0.0000027,
        (5, 1, 7, 3): 0.0000023,
        (5, 3, 1, 7): 0.0001315,
        (5, 3, 7, 1): 0.1406374,
        (5, 7, 1, 3): 0.0000848,
        (5, 7, 3, 1): 0.1663386,
        (7, 1, 3, 5): 0.0000261,
        (7, 1, 5, 3): 0.0000154,
        (7, 3, 1, 5): 0.0008983,
        (7, 3, 5, 1): 0.1398456,
        (7, 5, 1, 3): 0.0002910,
        (7, 5, 3, 1): 0.1924939,
    },
    12: {
        (5, 7, 11): 0.1984521,
        (11, 7, 5): 0.1984521,
        (5, 11, 7): 0.1215630,
        (7, 11, 5): 0.1215630,
        (7, 5, 11): 0.1799849,
        (11, 5, 7): 0.1799849,
    },
}
STEP = 0.0025
PANEL = 0.2
NODES, WEIGHTS = np.polynomial.legendre.leggauss(16)


def name(order) -> str:
    return ("" if max(order) < 10 else ",").join(map(str, order))


def units(q: int) -> list[int]:
    return [a for a in range(1, q) if math.gcd(a, q) == 1]


def c(q: int, a: int) -> int:
    return sum(1 for b in range(q) if b * b % q == a % q) - 1


def grid(top: float = 80.0, n: int = 40_000) -> np.ndarray:
    return np.linspace(0.0, top, n + 1)[1:]


def positive(mu: float, t: np.ndarray, phi: np.ndarray) -> float:
    f = np.sin(mu * t) / t * phi
    return 0.5 + t[0] * (mu / 2 + f[:-1].sum() + f[-1] / 2) / math.pi


def _panels(cuts, lo: float, hi: float) -> np.ndarray:
    edges = np.unique(np.clip(np.asarray([lo, hi, *cuts], dtype=float), lo, hi))
    out = []
    for a, b in zip(edges[:-1], edges[1:], strict=True):
        m = max(1, math.ceil((b - a) / PANEL))
        out.append(np.linspace(a, b, m + 1)[:-1])
    return np.append(np.concatenate(out), hi)


def _nodes(edges: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    a, b = edges[:-1, None], edges[1:, None]
    half = (b - a) / 2
    return ((a + b) / 2 + half * NODES).ravel(), (half * WEIGHTS).ravel()


@dataclass(frozen=True)
class Marginal:
    law: bias.Law

    @cached_property
    def width(self) -> float:
        return 12 * math.sqrt(self.law.variance)

    @cached_property
    def _spline(self) -> CubicHermiteSpline:
        n = math.ceil(self.width / STEP)
        y = np.linspace(-self.width, self.width, 2 * n + 1)
        return CubicHermiteSpline(y, self.law.cdf(y), self.law.pdf(y))

    def cdf(self, y) -> np.ndarray:
        return self._spline(np.clip(y, -self.width, self.width))

    def pdf(self, y) -> np.ndarray:
        return self._spline(y, 1)


@dataclass(frozen=True)
class Game:
    q: int
    marginals: tuple[Marginal, Marginal, Marginal]

    @cached_property
    def values(self) -> np.ndarray:
        return np.array([[lfunc.kronecker(d, a) for a in range(self.q)] for d in MODULI[self.q]])

    def pair(self, a: int, b: int) -> float:
        t = grid()
        phi = np.ones_like(t)
        for m, k in zip(self.marginals, self.values[:, a] - self.values[:, b], strict=True):
            if k:
                phi = phi * m.law.cf(abs(k) * t)
        return positive(c(self.q, b) - c(self.q, a), t, phi)

    def density(self, order) -> float:
        A = np.array([self.values[:, a] - self.values[:, b] for a, b in pairwise(order)])
        R = np.array([c(self.q, a) - c(self.q, b) for a, b in pairwise(order)], float)
        L = np.array([m.width for m in self.marginals])
        planes = [(row, r) for row, r in zip(A.astype(float), R, strict=True)]
        planes += [(s * np.eye(3)[k], L[k]) for k in range(3) for s in (1.0, -1.0)]
        cuts = []
        for trio in combinations(planes, 3):
            M = np.array([p[0] for p in trio])
            if abs(np.linalg.det(M)) > 1e-12:
                cuts.append(np.linalg.solve(M, [p[1] for p in trio])[0])
        y1, w1 = _nodes(_panels(cuts, -L[0], L[0]))
        f1 = self.marginals[0].pdf(y1)
        return float(
            sum(w * f * self._slice(y, A, R, L) for y, w, f in zip(y1, w1, f1, strict=True))
        )

    def _slice(self, y1: float, A: np.ndarray, R: np.ndarray, L: np.ndarray) -> float:
        lo2, hi2 = -L[1], L[1]
        lower, upper = [(0.0, -L[2])], [(0.0, L[2])]
        for (a0, a1, a2), r in zip(A, R, strict=True):
            rr = r - a0 * y1
            if a2 > 0:
                lower.append((-a1 / a2, rr / a2))
            elif a2 < 0:
                upper.append((-a1 / a2, rr / a2))
            elif a1 > 0:
                lo2 = max(lo2, rr / a1)
            elif a1 < 0:
                hi2 = min(hi2, rr / a1)
            elif rr >= 0:
                return 0.0
        if lo2 >= hi2:
            return 0.0
        lines = lower + upper
        cuts = [(k2 - k1) / (m1 - m2) for (m1, k1), (m2, k2) in combinations(lines, 2) if m1 != m2]
        y2, w2 = _nodes(_panels(cuts, lo2, hi2))
        lo = np.max([m * y2 + k for m, k in lower], axis=0)
        hi = np.min([m * y2 + k for m, k in upper], axis=0)
        third = self.marginals[2]
        gap = np.where(hi > lo, third.cdf(hi) - third.cdf(lo), 0.0)
        return float(np.sum(w2 * self.marginals[1].pdf(y2) * gap))


def game(q: int, zeros: dict[int, np.ndarray]) -> Game:
    laws = []
    for d in MODULI[q]:
        laws.append(Marginal(bias.Law.of(zeros[d], lfunc.Character(d).variance())))
    return Game(q, tuple(laws))
