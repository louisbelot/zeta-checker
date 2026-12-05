from __future__ import annotations

import math
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import cache

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq

from zeta_checker import lfunc

NODES = 400
CUT = 60.0
STEP = 0.01
XMAX = 6.0


@cache
def _legendre() -> tuple[np.ndarray, np.ndarray]:
    return np.polynomial.legendre.leggauss(NODES)


@dataclass(frozen=True, eq=False)
class Kernel:
    d: int
    v: np.ndarray
    f: np.ndarray

    def Lam(self, t) -> np.ndarray:
        t = np.atleast_1d(np.asarray(t, dtype=float))
        return 2 * (np.exp(0.5j * np.outer(t, self.v)) @ self.f).real


def kernel(d: int) -> Kernel:
    q, a = abs(d), int(d < 0)
    V = math.log(CUT * q / math.pi)
    x, w = _legendre()
    v = (x + 1) * V / 2
    N = math.ceil(math.sqrt(CUT * q / math.pi))
    n = np.arange(1, N + 1)
    c = lfunc.kroneckers(d, n)
    live = c != 0
    n, c = n[live].astype(float), c[live].astype(float)
    K = np.exp(-np.outer(np.exp(v), math.pi * n * n / q)) @ (c * n**a)
    return Kernel(d, v, K * np.exp((0.5 + a) / 2 * v) * w * V / 2)


def zeros(d: int, xmax: float = XMAX) -> np.ndarray:
    k, chi = kernel(d), lfunc.Character(d)
    T = float(chi.gram(xmax))
    t = np.arange(STEP, T + STEP, STEP)
    y = k.Lam(t)
    hit = np.flatnonzero(np.sign(y[:-1]) * np.sign(y[1:]) < 0)
    g = np.array([brentq(lambda s: k.Lam(s)[0], t[i], t[i + 1], xtol=1e-12) for i in hit])
    return g[g <= T]


def unfold(d: int, g: np.ndarray) -> np.ndarray:
    return lfunc.Character(d).theta(g) / math.pi


def W(x) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    return 1 - np.sinc(2 * x)


def fejer2(x) -> np.ndarray:
    return np.sinc(np.asarray(x, dtype=float)) ** 4


FEJER2_USP = 2 / 3 - 11 / 24
FEJER2_FLAT = 2 / 3


@dataclass(frozen=True)
class Row:
    d: int
    gammas: tuple[float, ...]
    x: tuple[float, ...]
    seconds: float


def run(d: int, xmax: float = XMAX) -> Row:
    start = time.perf_counter()
    g = zeros(d, xmax)
    x = unfold(d, g)
    return Row(d, tuple(g.tolist()), tuple(x.tolist()), time.perf_counter() - start)


def _run(job) -> Row:
    return run(*job)


def sweep(ds: list[int], xmax: float = XMAX, workers: int = 1):
    jobs = [(d, xmax) for d in sorted(ds, key=lambda d: -abs(d))]
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            yield from ex.map(_run, jobs, chunksize=32)
    else:
        yield from map(_run, jobs)


def fejer_sum(row: Row) -> float:
    return 2 * float(fejer2(np.array(row.x)).sum())


def bins(lo: int, hi: int) -> list[tuple[int, int]]:
    out, a = [], lo
    while a < hi:
        out.append((a, min(2 * a, hi)))
        a *= 2
    return out


def expected(a: float, b: float) -> float:
    return quad(W, a, b)[0] / (b - a)


def means(rows, lo: int, hi: int, sign: int) -> list[tuple[float, float, float, int]]:
    out = []
    for a, b in bins(lo, hi):
        D = [fejer_sum(r) for r in rows if a <= abs(r.d) < b and r.d * sign > 0]
        if len(D) > 1:
            out.append(
                (math.sqrt(a * b), float(np.mean(D)), float(np.std(D) / math.sqrt(len(D))), len(D))
            )
    return out


def extrapolate(points) -> tuple[float, float, float]:
    u = np.array([1 / math.log(m) for m, _, _, _ in points])
    y = np.array([v for _, v, _, _ in points])
    w = np.array([1 / e for _, _, e, _ in points])
    A = np.vstack([np.ones_like(u), u]).T * w[:, None]
    coef, *_ = np.linalg.lstsq(A, y * w, rcond=None)
    cov = np.linalg.inv(A.T @ A)
    return float(coef[0]), float(coef[1]), float(math.sqrt(cov[0, 0]))
