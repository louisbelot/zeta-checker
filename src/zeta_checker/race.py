from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from scipy.special import exp1, expi

from zeta_checker import bounds
from zeta_checker.lfunc import Character

SEG = 1 << 22
E_FROM = 8


@dataclass
class Piece:
    net: int = 0
    count_a: int = 0
    count_b: int = 0
    below: int = 0
    ties: int = 0
    log_below: float = 0.0
    starts: list[int] = field(default_factory=list)
    ends: list[int] = field(default_factory=list)
    top: tuple[int, int] = (0, 2)
    bottom: tuple[int, int] = (0, 2)
    e_top: tuple[float, int] = (-math.inf, 0)
    e_bottom: tuple[float, int] = (math.inf, 0)
    samples: dict[int, int] = field(default_factory=dict)


@dataclass
class Race:
    q: int
    a: int
    b: int
    limit: int
    count_a: int
    count_b: int
    below: int
    ties: int
    log_below: float
    regions: list[tuple[int, int]]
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


def _net(job) -> int:
    q, a, b, limit, lo, hi = job
    return int(_steps(lo, hi, q, a, b, _base(limit))[1].sum())


def _piece(job) -> Piece:
    q, a, b, limit, lo, hi, v0, xs = job
    p, st = _steps(lo, hi, q, a, b, _base(limit))
    x = np.concatenate(([lo], p, [hi]))
    v = v0 + np.concatenate(([0], np.cumsum(st)))
    width = np.diff(x)
    neg = v < 0
    out = Piece(int(st.sum()), int(np.count_nonzero(st < 0)), int(np.count_nonzero(st > 0)))
    out.below = int(width[neg].sum())
    out.ties = int(width[v == 0].sum())
    out.log_below = float(np.log(x[1:][neg] / x[:-1][neg]).sum())
    out.starts = [int(t) for t in p[neg[1:] & ~neg[:-1]]]
    out.ends = [int(t) for t in p[~neg[1:] & neg[:-1]]]
    real = width > 0
    xr, vr = x[:-1][real], v[real]
    i, j = int(np.argmax(vr)), int(np.argmin(vr))
    out.top, out.bottom = (int(vr[i]), int(xr[i])), (int(vr[j]), int(xr[j]))
    left, right = np.maximum(x[:-1], E_FROM), x[1:] - 1
    keep = real & (right >= left)
    if keep.any():
        xe = np.concatenate((left[keep], right[keep])).astype(float)
        ve = np.tile(v[keep], 2)
        e = ve * np.log(xe) / np.sqrt(xe)
        i, j = int(np.argmax(e)), int(np.argmin(e))
        out.e_top, out.e_bottom = (float(e[i]), int(xe[i])), (float(e[j]), int(xe[j]))
    if len(xs):
        k = np.searchsorted(x, xs, side="right") - 1
        out.samples = {int(s): int(v[i]) for s, i in zip(xs, k, strict=True)}
    return out


def scan(q: int, a: int, b: int, limit: int, samples=(), seg: int = SEG, workers: int = 1) -> Race:
    end = limit + 1
    cuts = [(lo, min(lo + seg, end)) for lo in range(2, end, seg)]
    xs = np.unique(np.asarray(samples, dtype=np.int64))
    head = [(q, a, b, limit, lo, hi) for lo, hi in cuts]
    part = [xs[(xs >= lo) & (xs < hi)] for lo, hi in cuts]
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            v0 = np.concatenate(([0], np.cumsum(list(ex.map(_net, head)))[:-1]))
            jobs = [(*h, int(v), x) for h, v, x in zip(head, v0, part, strict=True)]
            pieces = list(ex.map(_piece, jobs))
    else:
        pieces, v = [], 0
        for h, x in zip(head, part, strict=True):
            pieces.append(_piece((*h, v, x)))
            v += pieces[-1].net
    st = [s for pc in pieces for s in pc.starts]
    en = [e for pc in pieces for e in pc.ends]
    if len(en) < len(st):
        en.append(end)
    return Race(
        q,
        a,
        b,
        limit,
        sum(pc.count_a for pc in pieces),
        sum(pc.count_b for pc in pieces),
        sum(pc.below for pc in pieces),
        sum(pc.ties for pc in pieces),
        sum(pc.log_below for pc in pieces),
        list(zip(st, en, strict=True)),
        max((pc.top for pc in pieces), key=lambda t: t[0]),
        min((pc.bottom for pc in pieces), key=lambda t: t[0]),
        max((pc.e_top for pc in pieces), key=lambda t: t[0]),
        min((pc.e_bottom for pc in pieces), key=lambda t: t[0]),
        {k: v for pc in pieces for k, v in pc.samples.items()},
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
