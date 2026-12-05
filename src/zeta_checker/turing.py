from __future__ import annotations

import math
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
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


def trudgian(t) -> np.ndarray:
    return TRUDGIAN_A + TRUDGIAN_B * np.log(t)


@dataclass(frozen=True)
class Family:
    theta: Callable
    gram: Callable
    signs: Callable
    bound: Callable
    start: float
    poles: int
    first: int = -1


ZETA = Family(theta, gram, signs, trudgian, TRUDGIAN_FROM, 1)


@dataclass(frozen=True)
class Block:
    first: int
    length: int
    found: int
    refined: int

    @property
    def rosser(self) -> bool:
        return self.found >= self.length


@dataclass(frozen=True)
class Certificate:
    t0: float
    count: int
    excess: float
    h: float

    @property
    def certified(self) -> bool:
        return 0 <= self.excess < 1


@dataclass
class Run:
    T: float
    n: np.ndarray
    g: np.ndarray
    good: np.ndarray
    blocks: list[Block]
    t: np.ndarray
    s: np.ndarray
    lo: np.ndarray
    hi: np.ndarray

    def count(self, t: float) -> int:
        return int(np.searchsorted(self.hi, t, side="right"))

    @property
    def ordinates(self) -> np.ndarray:
        return (self.lo + self.hi) / 2

    @property
    def bad_gram(self) -> np.ndarray:
        return self.n[~self.good]


def _changes(s: np.ndarray) -> int:
    s = s[s != 0]
    return int(np.count_nonzero(s[1:] != s[:-1]))


def _block(g: np.ndarray, sg: np.ndarray, a: int, b: int, max_split: int, sign: Callable):
    k = b - a
    found = _changes(sg[a : b + 1])
    if found >= k:
        return Block(a, k, found, 1), g[a : b + 1], sg[a : b + 1]
    m = 2
    while True:
        frac = np.arange(m) / m
        t = (g[a:b, None] + (g[a + 1 : b + 1] - g[a:b])[:, None] * frac).ravel()
        t = np.append(t, g[b])
        s = sign(t)
        s[::m] = sg[a : b + 1]
        found = _changes(s)
        if found >= k or m >= max_split:
            return Block(a, k, found, m), t, s
        m *= 2


def gram_scan(
    T: float, extra: int = 64, max_split: int = 1 << 16, at=(), fam: Family = ZETA
) -> Run:
    top = int(math.ceil(float(fam.theta(T)) / math.pi)) + extra
    n = np.arange(fam.first, top + 1)
    g = fam.gram(n)
    sg = fam.signs(g)
    good = sg == np.where(n % 2 == 0, 1, -1)
    idx = np.flatnonzero(good)
    blocks, ts, ss = [], [g[: idx[0]]], [sg[: idx[0]]]
    for a, b in zip(idx[:-1], idx[1:], strict=True):
        blk, t, s = _block(g, sg, int(a), int(b), max_split, fam.signs)
        blocks.append(blk)
        ts.append(t[:-1])
        ss.append(s[:-1])
    ts.append(g[idx[-1] :])
    ss.append(sg[idx[-1] :])
    t, s = np.concatenate(ts), np.concatenate(ss)
    if len(at):
        extra_t = np.asarray(at, dtype=float)
        t, s = np.concatenate((t, extra_t)), np.concatenate((s, fam.signs(extra_t)))
        order = np.argsort(t, kind="stable")
        t, s = t[order], s[order]
    keep = s != 0
    t, s = t[keep], s[keep]
    flip = np.flatnonzero(s[1:] != s[:-1])
    return Run(T, n, g, good, blocks, t, s, t[flip], t[flip + 1])


def refine(run: Run, iters: int = 48, width: float = 1e-10, fam: Family = ZETA) -> None:
    lo, hi = run.lo.copy(), run.hi.copy()
    signs = fam.signs
    left = signs(lo)
    low = np.flatnonzero(hi < GABCKE_FROM) if fam is ZETA else []
    with mpmath.workdps(MP_DPS):
        for k in low:
            try:
                x = float(mpmath.findroot(mpmath.siegelz, (lo[k], hi[k]), solver="anderson"))
            except ValueError:
                continue
            a, b = x - width / 4, x + width / 4
            if lo[k] < a and b < hi[k] and list(signs([a, b])) == [left[k], -left[k]]:
                lo[k], hi[k] = a, b
    live = hi - lo > width
    frac = np.full(len(lo), 0.5)
    for _ in range(iters):
        if not live.any():
            break
        i = np.flatnonzero(live)
        mid = lo[i] + frac[i] * (hi[i] - lo[i])
        s = signs(mid)
        same = s == left[i]
        lo[i[same]] = mid[same]
        other = (s != 0) & ~same
        hi[i[other]] = mid[other]
        unsure = s == 0
        live[i[unsure & (frac[i] != 0.5)]] = False
        frac[i] = np.where(unsure, 1 / 3, 0.5)
        live[i] &= (hi[i] - lo[i]) > width
    run.lo, run.hi = lo, hi


def _mp_z(t: float) -> float:
    with mpmath.workdps(MP_DPS):
        return float(mpmath.siegelz(t))


def _sharpen(job) -> tuple[float, float]:
    lo, hi, width = job
    if hi - lo <= width:
        return lo, hi
    za, zb = _mp_z(lo), _mp_z(hi)
    if abs(za) <= MP_ERR or abs(zb) <= MP_ERR or za * zb > 0:
        return lo, hi
    for _ in range(64):
        if hi - lo <= width:
            break
        x = (lo * zb - hi * za) / (zb - za)
        d = width / 4
        x = min(max(x, lo + d), hi - d)
        a, b = x - d, x + d
        fa, fb = _mp_z(a), _mp_z(b)
        if abs(fa) > MP_ERR and abs(fb) > MP_ERR and fa * fb < 0 and fa * za > 0:
            return a, b
        sure_a, sure_b = abs(fa) > MP_ERR, abs(fb) > MP_ERR
        if not (sure_a or sure_b):
            break
        if sure_b and fb * za > 0:
            lo, za = b, fb
        elif sure_a and fa * za > 0:
            lo, za = a, fa
        if sure_a and fa * zb > 0:
            hi, zb = a, fa
        elif sure_b and fb * zb > 0:
            hi, zb = b, fb
    return lo, hi


def tighten(run: Run, idx, width: float = 1e-9, workers: int = 1) -> None:
    idx = np.asarray(idx, dtype=int)
    jobs = [(float(run.lo[k]), float(run.hi[k]), width) for k in idx]
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            out = list(ex.map(_sharpen, jobs, chunksize=16))
    else:
        out = [_sharpen(j) for j in jobs]
    lo, hi = run.lo.copy(), run.hi.copy()
    for k, (a, b) in zip(idx, out, strict=True):
        lo[k], hi[k] = a, b
    run.lo, run.hi = lo, hi


def theta_integral_upper(
    a: float, b: np.ndarray, pieces: int = 64, theta: Callable = theta
) -> np.ndarray:
    knots = np.concatenate(([a], b))
    frac = np.arange(pieces) / pieces
    t = (knots[:-1, None] + np.diff(knots)[:, None] * frac).ravel()
    t = np.append(t, knots[-1])
    v = theta(t)
    trap = np.concatenate(([0.0], np.cumsum(np.diff(t) * (v[1:] + v[:-1]) / 2)))
    total = trap[::pieces][1:]
    slack = (b - a) * (16 * EPS * np.abs(theta(b)) + 1e-13)
    return total + slack


def turing(run: Run, t0: float, max_intervals: int = 64, fam: Family = ZETA) -> Certificate:
    if t0 <= fam.start:
        raise ValueError(f"t0 = {t0} is below {fam.start:g}")
    if not np.any(run.t == t0):
        raise ValueError(f"t0 = {t0} is not a sample point with a certified sign")
    c = run.count(t0)
    j = int(np.searchsorted(run.g, t0, side="right"))
    t1 = run.g[j : j + max_intervals]
    if len(t1) == 0:
        raise ValueError(f"no Gram points above t0 = {t0}; scan higher")
    h = t1 - t0
    inside = (run.hi > t0)[:, None] & (run.hi[:, None] <= t1)
    steps = c * h + np.sum(np.where(inside, t1 - run.hi[:, None], 0.0), axis=0)
    th = theta_integral_upper(t0, t1, theta=fam.theta)
    excess = (fam.bound(t1) - steps + fam.poles * h + th / np.pi) / h
    k = int(np.argmin(excess))
    return Certificate(float(t0), c, float(excess[k]), float(h[k]))


def count_zeros(
    T: float, every: float | None = None, fam: Family = ZETA, at=(), iters: int = 48
) -> tuple[Run, list[Certificate]]:
    run = gram_scan(T, at=np.append(at, T), fam=fam)
    refine(run, iters=iters, fam=fam)
    heights = [T]
    if every:
        good = run.g[run.good]
        for m in np.arange(every, T, every):
            heights.append(float(good[np.searchsorted(good, max(m, fam.start), side="right")]))
    return run, [turing(run, h, fam=fam) for h in sorted(set(heights))]


def jumps(run: Run, k: int) -> tuple[np.ndarray, np.ndarray]:
    g = run.ordinates[:k]
    return g, np.arange(1, k + 1) - theta(g) / np.pi - 1
