from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from zeta_checker import bounds

GAMMA = 0.57721566490153286
BETA = 2 + GAMMA - math.log(4 * math.pi)
LIMSUP = math.exp(GAMMA) * (2 + BETA)
EPS = np.finfo(float).eps


@dataclass
class Scan:
    limit: int
    count: int = 0
    margin: float = math.inf
    margin_at: int = 0
    error: float = 0.0
    log_ratio: float = 0.0
    theta: float = 0.0
    cmax: float = -math.inf
    cmax_at: int = 0
    last_above: int = 0
    bins: dict[int, tuple[float, float]] = field(default_factory=dict)

    @property
    def holds(self) -> bool:
        return self.margin > self.error

    def curve(self) -> list[tuple[float, float, float]]:
        return [(2.0 ** (k / bounds.BINS), lo, hi) for k, (lo, hi) in sorted(self.bins.items())]


def scan(limit: int, seg: int = 1 << 22) -> Scan:
    out = Scan(limit)
    base = bounds.primes_upto(math.isqrt(limit) + 1)
    S = T = drift = 0.0
    for lo in range(2, limit + 1, seg):
        P = bounds.segment_primes(lo, min(lo + seg, limit + 1), base)
        if not len(P):
            continue
        p = P.astype(float)
        dS, dT = -np.log1p(-1 / p), np.log(p)
        cS, cT = np.cumsum(dS), np.cumsum(dT)
        s, t = S + cS, T + cT
        j = np.arange(1, len(p) + 1)
        errS = drift + EPS * (j * cS + 2 * s)
        L = np.log(np.maximum(t, 1.5))
        err = errS + EPS * (j * cT + 2 * t) / (t * L) + 4 * EPS
        m = np.where(t > 1, s - GAMMA - np.log(L), np.inf)
        k = int(np.argmin(m - err))
        if m[k] - err[k] < out.margin - out.error:
            out.margin, out.margin_at, out.error = float(m[k]), int(P[k]), float(err[k])
        c = np.where(t > 1, math.exp(GAMMA) * L * np.expm1(m) * np.sqrt(t), -np.inf)
        i = int(np.argmax(c))
        if c[i] > out.cmax:
            out.cmax, out.cmax_at = float(c[i]), int(P[i])
        above = np.flatnonzero(c > LIMSUP)
        if len(above):
            out.last_above = int(P[above[-1]])
        keys = np.floor(bounds.BINS * np.log2(p))
        for key in np.unique(keys):
            sel = c[keys == key]
            a, b = out.bins.get(int(key), (math.inf, -math.inf))
            out.bins[int(key)] = (min(a, float(sel.min())), max(b, float(sel.max())))
        S, T = float(s[-1]), float(t[-1])
        drift = float(errS[-1])
        out.count += len(P)
    out.log_ratio, out.theta = S, T
    return out
