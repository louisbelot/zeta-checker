from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from functools import cached_property
from itertools import combinations, pairwise, permutations

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from zeta_checker import bias, bounds, lfunc
from zeta_checker.race import SEG, _base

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


@dataclass
class Tally:
    net: np.ndarray
    log: np.ndarray = field(default_factory=lambda: np.zeros(0))
    first: dict[int, int] = field(default_factory=dict)


@dataclass
class Scan:
    q: int
    classes: tuple[int, ...]
    limit: int
    counts: tuple[int, ...]
    log: dict[tuple[int, ...], float]
    ties: float
    first: dict[tuple[int, ...], int]
    rescanned: int = 0

    def share(self, order) -> float:
        return self.log.get(tuple(order), 0.0) / math.log((self.limit + 1) / 2)


def _codes(classes) -> tuple[list[tuple[int, int]], dict[int, tuple[int, ...]]]:
    pairs = list(combinations(range(len(classes)), 2))
    table = {}
    for perm in permutations(range(len(classes))):
        rank = {k: i for i, k in enumerate(perm)}
        code = sum(1 << j for j, (u, v) in enumerate(pairs) if rank[u] < rank[v])
        table[code] = tuple(classes[k] for k in perm)
    return pairs, table


def _walk(q, classes, lo, hi, base) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    p = bounds.segment_primes(lo, hi, base)
    k = len(classes)
    lut = np.full(q, k, np.int8)
    lut[list(classes)] = np.arange(k)
    c = lut[p % q]
    v = np.zeros((k, len(p) + 1), np.int32)
    for i in range(k):
        np.cumsum(c == i, dtype=np.int32, out=v[i, 1:])
    u, w = map(list, zip(*_codes(classes)[0], strict=True))
    return p, v[:, -1].astype(np.int64), v[u] - v[w]


@dataclass
class Piece:
    net: np.ndarray
    low: np.ndarray
    high: np.ndarray


def _piece(job) -> Piece:
    q, classes, limit, lo, hi = job
    _, net, d = _walk(q, classes, lo, hi, _base(limit))
    return Piece(net, d.min(axis=1), d.max(axis=1))


def _offsets(v0, pairs) -> np.ndarray:
    return np.array([v0[u] - v0[w] for u, w in pairs], dtype=np.int64)


def _settled(piece: Piece, v0: np.ndarray, pairs) -> int | None:
    off = _offsets(v0, pairs)
    up, down = off + piece.low > 0, off + piece.high < 0
    if not np.all(up | down):
        return None
    return int(sum(1 << j for j in np.flatnonzero(up)))


def _tally(job) -> Tally:
    q, classes, limit, lo, hi, v0 = job
    p, net, d = _walk(q, classes, lo, hi, _base(limit))
    pairs = _codes(classes)[0]
    off = _offsets(v0, pairs)
    code = np.zeros(d.shape[1], np.int32)
    tie = np.zeros(d.shape[1], bool)
    for j in range(len(pairs)):
        code |= (d[j] > -off[j]).astype(np.int32) << j
        tie |= d[j] == -off[j]
    code[tie] = 1 << len(pairs)
    x = np.concatenate(([lo], p, [hi]))
    cut = np.flatnonzero(code[1:] != code[:-1]) + 1
    start = np.concatenate(([0], cut))
    left, right = x[start], x[np.append(cut, len(code))]
    runs = code[start]
    out = Tally(net)
    out.log = np.bincount(runs, weights=np.log(right / left), minlength=(1 << len(pairs)) + 1)
    real = right > left
    seen, at = np.unique(runs[real], return_index=True)
    out.first = {int(k): int(left[real][i]) for k, i in zip(seen, at, strict=True)}
    return out


def scan(q: int, limit: int, classes=None, seg: int = SEG, workers: int = 1) -> Scan:
    classes = tuple(classes or units(q))
    end = limit + 1
    cuts = [(lo, min(lo + seg, end)) for lo in range(2, end, seg)]
    head = [(q, classes, limit, lo, hi) for lo, hi in cuts]
    pairs, table = _codes(classes)
    rescanned = 0
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            pieces = list(ex.map(_piece, head))
            v0 = np.cumsum(
                [np.zeros(len(classes), np.int64), *(p.net for p in pieces[:-1])], axis=0
            )
            codes = [_settled(p, v, pairs) for p, v in zip(pieces, v0, strict=True)]
            redo = [(*h, v) for h, v, k in zip(head, v0, codes, strict=True) if k is None]
            rescanned = len(redo)
            again = iter(list(ex.map(_tally, redo)))
        tallies = []
        for (_, _, _, lo, hi), p, k in zip(head, pieces, codes, strict=True):
            if k is None:
                tallies.append(next(again))
                continue
            t = Tally(p.net, np.zeros((1 << len(pairs)) + 1), {k: lo})
            t.log[k] = math.log(hi / lo)
            tallies.append(t)
    else:
        tallies, v = [], np.zeros(len(classes), np.int64)
        for h in head:
            tallies.append(_tally((*h, v)))
            v = v + tallies[-1].net
    total = sum(t.log for t in tallies)
    first = {}
    for t in tallies:
        for k, x in t.first.items():
            if k in table and table[k] not in first:
                first[table[k]] = x
    counts = tuple(int(n) for n in sum(t.net for t in tallies))
    log = {order: float(total[k]) for k, order in table.items()}
    ties = float(total[1 << len(pairs)])
    return Scan(q, classes, limit, counts, log, ties, first, rescanned)
