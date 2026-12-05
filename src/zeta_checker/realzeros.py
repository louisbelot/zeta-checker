from __future__ import annotations

import math
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass

import numpy as np
from scipy.special import exp1, gamma, gammaincc

from zeta_checker import lfunc

CUT = 40.0
REL = 1e-12
GRID = 8
DEPTH = 30


def G(z: float, x: np.ndarray) -> np.ndarray:
    if z == 0:
        return exp1(x)
    return gammaincc(z, x) * gamma(z) * x**-z


@dataclass(frozen=True, eq=False)
class Series:
    d: int
    q: int
    a: int
    c: np.ndarray
    x: np.ndarray
    w: np.ndarray
    tail: float

    def terms(self, sigma: float) -> np.ndarray:
        return self.w * (G((sigma + self.a) / 2, self.x) + G((1 - sigma + self.a) / 2, self.x))

    def err(self, g: np.ndarray) -> float:
        return (REL + len(g) * lfunc.EPS) * float(g.sum()) + self.tail

    def Lam(self, sigma: float) -> tuple[float, float]:
        g = self.terms(sigma)
        return float(self.c @ g), self.err(np.abs(self.c) * g)

    def gamma_factor(self, sigma: float) -> float:
        z = (sigma + self.a) / 2
        return (self.q / math.pi) ** z * float(gamma(z))


def series(d: int, cut: float = CUT) -> Series:
    q, a = abs(d), int(d < 0)
    N = math.ceil(math.sqrt(cut * q / math.pi))
    n = np.arange(1, N + 1)
    c = lfunc.kroneckers(d, n)
    live = c != 0
    n, c = n[live], c[live].astype(float)
    r = math.exp(-2 * math.pi * N / q)
    tail = 2 * q / math.pi * N ** (a - 2) * math.exp(-math.pi * N * N / q) * r / (1 - r)
    return Series(d, q, a, c, math.pi * n * n / q, n.astype(float) ** a, tail)


def L(d: int, sigma) -> tuple[np.ndarray, np.ndarray]:
    S = series(d)
    out = [S.Lam(s) for s in np.atleast_1d(sigma)]
    k = np.array([S.gamma_factor(s) for s in np.atleast_1d(sigma)])
    return np.array([v for v, _ in out]) / k, np.array([e for _, e in out]) / k


@dataclass(frozen=True)
class Cert:
    d: int
    certified: bool
    intervals: int
    evals: int
    margin: float
    half: float
    seconds: float

    def row(self) -> dict:
        return asdict(self)


def certify(S: Series) -> Cert:
    start = time.perf_counter()
    pos, neg = np.clip(S.c, 0, None), np.clip(-S.c, 0, None)
    seen: dict[float, tuple[float, float, float]] = {}

    def at(sigma: float) -> tuple[float, float, float]:
        if sigma not in seen:
            g = S.terms(sigma)
            seen[sigma] = float(pos @ g), float(neg @ g), S.err((pos + neg) * g)
        return seen[sigma]

    grid = np.linspace(0.5, 1.0, GRID + 1).tolist()
    work = [(lo, hi, 0) for lo, hi in zip(grid[:-1], grid[1:], strict=True)]
    done, margin, ok = 0, math.inf, True
    while work:
        lo, hi, depth = work.pop()
        p, _, e_lo = at(lo)
        _, m, e_hi = at(hi)
        low = p - m - e_lo - e_hi
        if low > 0:
            done += 1
            margin = min(margin, low / max(S.gamma_factor(lo), S.gamma_factor(hi)))
        elif depth == DEPTH:
            ok = False
            break
        else:
            mid = (lo + hi) / 2
            work += [(mid, hi, depth + 1), (lo, mid, depth + 1)]
    p, m, _ = at(0.5)
    half = (p - m) / S.gamma_factor(0.5)
    return Cert(S.d, ok, done, len(seen), float(margin), half, time.perf_counter() - start)


def check(d: int) -> Cert:
    return certify(series(d))


def sweep(ds: list[int], workers: int = 1):
    ds = sorted(ds, key=lambda d: -abs(d))
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            yield from ex.map(check, ds, chunksize=32)
    else:
        yield from map(check, ds)
