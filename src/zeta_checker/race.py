from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from dataclasses import dataclass
from functools import lru_cache, partial

import numpy as np
from scipy.special import exp1, expi

from zeta_checker import bounds
from zeta_checker.lfunc import Character

SEG = 3 << 20
E_FROM = 8
CLASS_COUNTS = {
    (3, 1): {9: 25422713, 10: 227523123, 11: 2059018668, 12: 18803933520},
    (3, 2): {9: 25424820, 10: 227529387, 11: 2059036144, 12: 18803978497},
    (4, 1): {9: 25423491, 10: 227523275, 11: 2059020280, 12: 18803924340},
    (4, 3): {9: 25424042, 10: 227529235, 11: 2059034532, 12: 18803987677},
}
FIRST_LEAD = {3: (608981813029, 23338590792)}


@dataclass
class Piece:
    net: int
    count_a: int
    count_b: int
    primes: int
    low: int
    width: np.ndarray
    logw: np.ndarray
    top: tuple[int, int]
    bottom: tuple[int, int]
    peaks: tuple[np.ndarray, np.ndarray]
    dips: tuple[np.ndarray, np.ndarray]
    samples: dict[int, int]

    @property
    def high(self) -> int:
        return self.low + len(self.width) - 1


@dataclass
class Race:
    q: int
    a: int
    b: int
    limit: int
    count_a: int
    count_b: int
    primes: int
    below: int
    ties: int
    log_below: float
    regions: list[tuple[int, int]]
    ranks: list[int]
    top: tuple[int, int]
    bottom: tuple[int, int]
    e_top: tuple[float, int]
    e_bottom: tuple[float, int]
    samples: dict[int, int]

    @property
    def log_density(self) -> float:
        return 1 - self.log_below / math.log((self.limit + 1) / 2)


@lru_cache(maxsize=4)
def _base(limit: int) -> np.ndarray:
    return bounds.primes_upto(math.isqrt(limit) + 1)


def _steps(lo: int, hi: int, q: int, a: int, b: int, base) -> tuple[np.ndarray, np.ndarray]:
    p = bounds.segment_primes(lo, hi, base)
    r = p % q
    return p, (r == b).astype(np.int64) - (r == a)


def _records(lv, left, right, sign: int) -> tuple[np.ndarray, np.ndarray]:
    m = sign * lv
    first = np.concatenate(([True], m[1:] > np.maximum.accumulate(m)[:-1]))
    last = np.concatenate((m[:-1] > np.maximum.accumulate(m[::-1])[::-1][1:], [True]))
    xs = np.concatenate((left[first], right[last]))
    o = np.argsort(xs, kind="stable")
    return np.concatenate((lv[first], lv[last]))[o], xs[o]


def _piece(job) -> Piece:
    q, a, b, limit, lo, hi, xs = job
    p, st = _steps(lo, hi, q, a, b, _base(limit))
    x = np.concatenate(([lo], p, [hi]))
    lv = np.concatenate(([0], np.cumsum(st)))
    width = np.diff(x)
    low = int(lv.min())
    k = lv - low
    real = width > 0
    xr, lr = x[:-1][real], lv[real]
    i, j = int(np.argmax(lr)), int(np.argmin(lr))
    left, right = np.maximum(x[:-1], E_FROM), x[1:] - 1
    keep = real & (right >= left)
    none = (np.zeros(0, np.int64), np.zeros(0, np.int64))
    args = (lv[keep], left[keep], right[keep])
    return Piece(
        int(st.sum()),
        int(np.count_nonzero(st < 0)),
        int(np.count_nonzero(st > 0)),
        len(p),
        low,
        np.bincount(k, weights=width),
        np.bincount(k, weights=np.log(x[1:] / x[:-1])),
        (int(lr[i]), int(xr[i])),
        (int(lr[j]), int(xr[j])),
        _records(*args, 1) if keep.any() else none,
        _records(*args, -1) if keep.any() else none,
        {
            int(t): int(lv[n])
            for t, n in zip(xs, np.searchsorted(x, xs, side="right") - 1, strict=True)
        },
    )


def _crossings(job) -> tuple[list[int], list[int], list[int]]:
    q, a, b, limit, lo, hi, v0, before = job
    p, st = _steps(lo, hi, q, a, b, _base(limit))
    neg = v0 + np.concatenate(([0], np.cumsum(st))) < 0
    down = np.flatnonzero(neg[1:] & ~neg[:-1])
    up = ~neg[1:] & neg[:-1]
    return p[down].tolist(), p[up].tolist(), (before + down + 1).tolist()


def leaders(q: int, a: int, b: int, lo: int, hi: int, v0: int) -> np.ndarray:
    p, st = _steps(lo, hi, q, a, b, bounds.primes_upto(math.isqrt(hi) + 1))
    return p[v0 + np.cumsum(st) < 0]


def net(q: int, a: int, b: int, lo: int, hi: int, seg: int = SEG) -> int:
    base = bounds.primes_upto(math.isqrt(hi) + 1)
    return sum(int(_steps(s, min(s + seg, hi), q, a, b, base)[1].sum()) for s in range(lo, hi, seg))


def envelope(q: int, a: int, b: int, lo: int, hi: int, v0: int, bins: int, seg: int = SEG):
    edges = np.unique(np.linspace(lo, hi, bins + 1).astype(np.int64))
    low = np.full(len(edges) - 1, np.iinfo(np.int64).max)
    high = np.full(len(edges) - 1, np.iinfo(np.int64).min)
    base = bounds.primes_upto(math.isqrt(hi) + 1)
    v = v0
    for s in range(lo, hi, seg):
        e = min(s + seg, hi)
        p, st = _steps(s, e, q, a, b, base)
        xs = np.concatenate(([s], p))
        vals = v + np.concatenate(([0], np.cumsum(st)))
        v = int(vals[-1])
        if len(p) and p[0] == s:
            xs, vals = xs[1:], vals[1:]
        inside = edges[(edges >= s) & (edges < e)]
        k = np.searchsorted(xs, inside, side="right") - 1
        xs, vals = np.concatenate((xs, inside)), np.concatenate((vals, vals[k]))
        ids = np.searchsorted(edges, xs, side="right") - 1
        np.minimum.at(low, ids, vals)
        np.maximum.at(high, ids, vals)
    return edges, low, high


def _extreme(cands, v0: int, best: tuple[float, int], sign: int) -> tuple[float, int]:
    lev, xs = cands
    if not len(xs):
        return best
    xf = xs.astype(float)
    e = (v0 + lev) * np.log(xf) / np.sqrt(xf)
    i = int(np.argmax(sign * e))
    return (float(e[i]), int(xs[i])) if sign * e[i] > sign * best[0] else best


def scan(q: int, a: int, b: int, limit: int, samples=(), seg: int = SEG, workers: int = 1) -> Race:
    end = limit + 1
    xs = np.unique(np.asarray(samples, dtype=np.int64))
    cuts = [(lo, min(lo + seg, end)) for lo in range(2, end, seg)]
    jobs = [(q, a, b, limit, lo, hi, xs[(xs >= lo) & (xs < hi)]) for lo, hi in cuts]
    v = before = count_a = count_b = 0
    below = ties = log_below = 0.0
    top, bottom = (-math.inf, 0), (math.inf, 0)
    e_top, e_bottom = (-math.inf, 0), (math.inf, 0)
    found, straddle = {}, []
    with ProcessPoolExecutor(workers) if workers > 1 else nullcontext() as ex:
        run = partial(ex.map, chunksize=max(1, len(jobs) // (64 * workers))) if ex else map
        for (lo, hi), pc in zip(cuts, run(_piece, jobs), strict=True):
            level = v + np.arange(pc.low, pc.high + 1)
            below += pc.width[level < 0].sum()
            ties += pc.width[level == 0].sum()
            log_below += pc.logw[level < 0].sum()
            if v + pc.low < 0 <= v + pc.high:
                straddle.append((q, a, b, limit, lo, hi, v, before))
            if v + pc.top[0] > top[0]:
                top = (v + pc.top[0], pc.top[1])
            if v + pc.bottom[0] < bottom[0]:
                bottom = (v + pc.bottom[0], pc.bottom[1])
            e_top = _extreme(pc.peaks, v, e_top, 1)
            e_bottom = _extreme(pc.dips, v, e_bottom, -1)
            found.update({t: v + u for t, u in pc.samples.items()})
            v += pc.net
            before += pc.primes
            count_a += pc.count_a
            count_b += pc.count_b
        cross = list(run(_crossings, straddle))
    st = [t for c in cross for t in c[0]]
    en = [t for c in cross for t in c[1]]
    if len(en) < len(st):
        en.append(end)
    return Race(
        q=q,
        a=a,
        b=b,
        limit=limit,
        count_a=count_a,
        count_b=count_b,
        primes=before,
        below=int(below),
        ties=int(ties),
        log_below=float(log_below),
        regions=list(zip(st, en, strict=True)),
        ranks=[r for c in cross for r in c[2]],
        top=top,
        bottom=bottom,
        e_top=e_top,
        e_bottom=e_bottom,
        samples=found,
    )


def trivial(x) -> np.ndarray:
    u = np.log(np.asarray(x, dtype=float))
    return sum(exp1((2 * m - 1) * u) for m in range(1, 40))


def explicit_Pi(x, gammas, chi: Character) -> np.ndarray:
    x = np.atleast_1d(np.asarray(x, dtype=float))
    rho = 0.5 + 1j * np.asarray(gammas, dtype=float)
    lx = np.log(x)
    zs = np.array([2 * expi(rho * u).real.sum() for u in lx])
    return -zs + math.log(float(chi.L0())) + trivial(x)


def exact_Pi(x: int, chi_sum: int, chi: Character) -> float:
    total = float(chi_sum)
    k = 2
    while 2**k <= x:
        p = bounds.primes_upto(int(round(x ** (1 / k))) + 1)
        p = p[p**k <= x]
        total += float(np.sum(chi(p).astype(float) ** k)) / k
        k += 1
    return total


def gap_middle(x0: int, span: int = 2000) -> int:
    p = bounds.segment_primes(x0, x0 + span, bounds.primes_upto(math.isqrt(x0 + span) + 1))
    i = int(np.argmax(np.diff(p)))
    return int(p[i] + p[i + 1]) // 2


def clusters(regions, factor: float = 2.0) -> list[tuple[int, int, int, int]]:
    out = []
    for s, e in regions:
        if out and s < factor * out[-1][1]:
            a, _, n, size = out[-1]
            out[-1] = (a, e, n + 1, size + e - s)
        else:
            out.append((s, e, 1, e - s))
    return out
