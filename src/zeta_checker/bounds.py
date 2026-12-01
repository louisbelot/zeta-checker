from __future__ import annotations

import math
from dataclasses import dataclass, field

import mpmath
import numpy as np

EPS = np.finfo(float).eps
GL_NODES, GL_WEIGHTS = np.polynomial.legendre.leggauss(6)
BINS = 4


@dataclass(frozen=True)
class Bound:
    name: str
    kind: str
    c: float
    power: int
    stated: float
    source: str

    def __call__(self, x):
        return self.c * np.sqrt(x) * np.log(x) ** self.power


S = 1 / (8 * math.pi)
BOUNDS = (
    Bound("psi", "psi", S, 2, 73.2, "Schoenfeld 1976, under RH"),
    Bound("theta", "theta", S, 2, 599, "Schoenfeld 1976, under RH"),
    Bound("pi", "pi", S, 1, 2657, "Schoenfeld 1976, under RH"),
    Bound("psi-buthe", "psi", 0.94, 0, 11, "Buthe 2018, proved for x <= 1e19"),
)
BY_NAME = {b.name: b for b in BOUNDS}


def primes_upto(n: int) -> np.ndarray:
    s = np.ones(n + 1, dtype=bool)
    s[:2] = False
    for p in range(2, math.isqrt(n) + 1):
        if s[p]:
            s[p * p :: p] = False
    return np.flatnonzero(s)


def segment_primes(lo: int, hi: int, base: np.ndarray) -> np.ndarray:
    s = np.ones(hi - lo, dtype=bool)
    for p in base:
        p = int(p)
        if p * p >= hi:
            break
        start = max(p * p, -(-lo // p) * p)
        s[start - lo :: p] = False
    if lo < 2:
        s[: 2 - lo] = False
    return np.flatnonzero(s) + lo


def higher_powers(n: int) -> tuple[np.ndarray, np.ndarray]:
    q, w = [], []
    for p in primes_upto(math.isqrt(n)):
        p = int(p)
        x = p * p
        while x <= n:
            q.append(x)
            w.append(math.log(p))
            x *= p
    order = np.argsort(q)
    return np.array(q, dtype=np.int64)[order], np.array(w)[order]


def li_steps(q: np.ndarray, anchor: float) -> np.ndarray:
    a, b = q[:-1].astype(float), q[1:].astype(float)
    mid, half = (a + b) / 2, (b - a) / 2
    t = mid[:, None] + half[:, None] * GL_NODES
    gaps = half * (1 / np.log(t) @ GL_WEIGHTS)
    return anchor + np.concatenate(([0.0], np.cumsum(gaps)))


def _steps(kind: str, n: int) -> tuple[np.ndarray, np.ndarray]:
    P = primes_upto(n)
    if kind == "psi":
        hq, hw = higher_powers(n)
        q, w = np.concatenate((P, hq)), np.concatenate((np.log(P), hw))
    else:
        q, w = P, (np.ones(len(P)) if kind == "pi" else np.log(P))
    order = np.argsort(q)
    return q[order].astype(float), np.cumsum(w[order])


def last_failure(bound: Bound, n: int = 10_000) -> float:
    q, v = _steps(bound.kind, n)

    def target(x):
        return float(mpmath.li(x)) if bound.kind == "pi" else x

    worst = 0.0
    for k in range(len(q) - 1):
        lo, hi, val = q[k], q[k + 1], v[k]
        if target(hi) - val >= bound(hi):
            worst = max(worst, hi)
        elif val - target(lo) >= bound(lo):
            a, b = lo, hi
            for _ in range(60):
                m = (a + b) / 2
                a, b = (m, b) if val - target(m) >= bound(m) else (a, m)
            worst = max(worst, a)
    return worst


def _bin_max(acc: dict[int, float], keys: np.ndarray, r: np.ndarray) -> None:
    for k in np.unique(keys):
        top = float(r[keys == k].max())
        acc[int(k)] = max(acc.get(int(k), 0.0), top)


@dataclass
class Track:
    bound: Bound
    start: float
    ratio: float = 0.0
    at: float = 0.0
    above: float = -math.inf
    above_at: float = 0.0
    rounding: float = 0.0
    bins: dict[int, float] = field(default_factory=dict)
    decades: dict[int, float] = field(default_factory=dict)

    def update(self, q: np.ndarray, v: np.ndarray, t: np.ndarray) -> None:
        x0 = q[:-1].astype(float)
        dev = np.maximum(v[:-1] - t[:-1], t[1:] - v[:-1])
        r = dev / self.bound(x0)
        keep = x0 >= self.start
        if keep.any():
            i = int(np.argmax(np.where(keep, r, -np.inf)))
            if r[i] > self.ratio:
                self.ratio, self.at = float(r[i]), float(x0[i])
            _bin_max(self.bins, np.floor(BINS * np.log2(x0[keep])), r[keep])
            _bin_max(self.decades, np.floor(np.log10(x0[keep])), r[keep])
        signed = v[:-1] - t[:-1]
        j = int(np.argmax(signed))
        if signed[j] > self.above:
            self.above, self.above_at = float(signed[j]), float(x0[j])
        err = 4 * len(q) * EPS * max(abs(v[-1]), abs(t[-1]))
        self.rounding = max(self.rounding, err)

    def curve(self) -> list[tuple[float, float]]:
        return [(2.0 ** ((k + 1) / BINS), r) for k, r in sorted(self.bins.items())]


@dataclass
class Scan:
    limit: int
    tracks: dict[str, Track]
    totals: dict[str, float]


def _events(lo, hi, base, hq, hw):
    P = segment_primes(lo, hi, base)
    logs = np.log(P.astype(float))
    sel = (hq >= lo) & (hq < hi)
    q = np.concatenate((P, hq[sel]))
    order = np.argsort(q, kind="stable")
    w = np.concatenate((logs, hw[sel]))[order]
    return {"psi": (q[order], w), "theta": (P, logs), "pi": (P, np.ones(len(P)))}


def scan(limit: int, seg: int = 1 << 22, starts: dict[str, float] | None = None) -> Scan:
    starts = {b.name: b.stated for b in BOUNDS} | (starts or {})
    tracks = {b.name: Track(b, starts[b.name]) for b in BOUNDS}
    base = primes_upto(math.isqrt(limit) + 1)
    hq, hw = higher_powers(limit)
    log2 = math.log(2)
    carry = {"psi": (2, log2), "theta": (2, log2), "pi": (2, 1.0)}
    end = limit + 1
    for lo in range(3, end, seg):
        hi = min(lo + seg, end)
        for kind, (q, w) in _events(lo, hi, base, hq, hw).items():
            q0, v0 = carry[kind]
            v = v0 + np.concatenate(([0.0], np.cumsum(w)))
            q = np.concatenate(([q0], q))
            if hi == end:
                q, v = np.append(q, end), np.append(v, v[-1])
            x = q.astype(float)
            t = li_steps(x, float(mpmath.li(q0))) if kind == "pi" else x
            for tr in tracks.values():
                if tr.bound.kind == kind:
                    tr.update(q, v, t)
            carry[kind] = (int(q[-1]), float(v[-1]))
    return Scan(limit, tracks, {k: v for k, (_, v) in carry.items()})
