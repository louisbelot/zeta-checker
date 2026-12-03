from __future__ import annotations

import math
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from functools import lru_cache

import mpmath
import numpy as np

from zeta_checker import bounds

EPS = np.finfo(float).eps
S = 1 / (8 * math.pi)
LI_ERR = 1e-6


@dataclass(frozen=True)
class XLog:
    coef: tuple[float, ...]

    def __call__(self, x):
        if not self.coef:
            return np.zeros_like(x)
        r = 1 / np.log(x)
        acc = self.coef[-1]
        for c in reversed(self.coef[:-1]):
            acc = acc * r + c
        return x * acc

    def mp(self, x: mpmath.mpf) -> mpmath.mpf:
        L = mpmath.log(x)
        return x * mpmath.fsum(c / L**j for j, c in enumerate(self.coef))


def xlog(*coef: float) -> XLog:
    return XLog(tuple(float(c) for c in coef))


def li_exact(x):
    return np.array([float(mpmath.li(t)) for t in np.atleast_1d(x)])


def schoenfeld(p: int) -> Callable:
    return lambda x: S * np.sqrt(x) * np.log(x) ** p


def lee_nosal(x):
    L = np.log(x)
    return S * np.sqrt(x) * L * (L - np.log(L))


def lee_nosal_11(x):
    L = np.log(x)
    return np.sqrt(x) * L * (S * L - (1 / (2 * math.pi) + 1.465 / L) * np.log(L) + 1.2325)


def buthe(x):
    return np.sqrt(x)


ZERO, IDENT = xlog(), xlog(1.0)
PI2, PI3 = xlog(0, 1, 1), xlog(0, 0, 0, 1)


@dataclass(frozen=True)
class Ineq:
    name: str
    kind: str
    side: str
    c: float
    start: float
    source: str
    a: Callable | None
    b: Callable | None
    floor: float | None = None
    upto: float = math.inf

    def g(self, x, c: float | None = None):
        c = self.c if c is None else c
        if self.a is None:
            return x / (np.log(x) - c)
        return self.a(x) + c * self.b(x)

    def h(self, x, v):
        if self.a is None:
            return np.log(x) - x / v
        return (v - self.a(x)) / self.b(x)


RS = "Rosser-Schoenfeld 1962"
DUSART = "Dusart 2010 (arXiv:1002.0442)"
DUSART_THETA = (
    (0, 1, 1),
    (1, 1.2323, 2),
    (1, 0.001, 908_994_923),
    (2, 3.965, 2),
    (2, 0.2, 3_594_641),
    (2, 0.05, 122_568_683),
    (2, 0.01, 7_713_133_853),
    (3, 20.83, 2),
    (3, 10, 32_321),
    (3, 1, 89_967_803),
    (3, 0.78, 158_822_621),
    (4, 1300, 2),
)


def _theta_eta(k: int, eta: float, x0: float) -> Ineq:
    b = xlog(*([0.0] * k + [1.0]))
    return Ineq(f"theta-eta{k}-{eta:g}", "theta", "abs", eta, x0, DUSART, IDENT, b)


CATALOG = (
    Ineq("pi-rs-1", "pi", "lower", 1, 17, RS, ZERO, xlog(0, 1)),
    Ineq("pi-rs-2", "pi", "upper", 1.25506, 1, RS, ZERO, xlog(0, 1)),
    Ineq("pi-rs-3", "pi", "lower", 0.5, 59, RS, xlog(0, 1), xlog(0, 0, 1)),
    Ineq("pi-rs-4", "pi", "upper", 1.5, 1, RS, xlog(0, 1), xlog(0, 0, 1)),
    Ineq("pi-rs-5", "pi", "lower", 0.5, 67, RS, None, None),
    Ineq("pi-rs-6", "pi", "upper", 1.5, math.exp(1.5), RS, None, None),
    Ineq("theta-rs-1", "theta", "upper", 1.01624, 0, RS, ZERO, IDENT),
    Ineq("theta-rs-2", "theta", "lower", -1, 41, RS, IDENT, xlog(0, 1)),
    Ineq("theta-rs-3", "theta", "upper", 0.5, 1, RS, IDENT, xlog(0, 1)),
    Ineq("theta-rs-4", "theta", "lower", -0.5, 563, RS, IDENT, xlog(0, 1)),
    Ineq("psi-rs-1", "psi", "upper", 1.03883, 0, RS, ZERO, IDENT),
    Ineq("pi-dusart-1", "pi", "lower", 1, 599, DUSART, xlog(0, 1), xlog(0, 0, 1)),
    Ineq("pi-dusart-2", "pi", "upper", 1.2762, 1, DUSART, xlog(0, 1), xlog(0, 0, 1)),
    Ineq("pi-dusart-3", "pi", "lower", 1, 5393, DUSART, None, None),
    Ineq("pi-dusart-4", "pi", "upper", 1.1, 60184, DUSART, None, None),
    Ineq("pi-dusart-5", "pi", "lower", 2, 88783, DUSART, PI2, PI3),
    Ineq("pi-dusart-6", "pi", "upper", 2.334, 2_953_652_287, DUSART, PI2, PI3),
    *(_theta_eta(*row) for row in DUSART_THETA),
    Ineq("psi-schoenfeld", "psi", "abs", 1, 73.2, "Schoenfeld 1976, RH", IDENT, schoenfeld(2)),
    Ineq("theta-schoenfeld", "theta", "abs", 1, 599, "Schoenfeld 1976, RH", IDENT, schoenfeld(2)),
    Ineq("pi-schoenfeld", "pi", "abs", 1, 2657, "Schoenfeld 1976, RH", li_exact, schoenfeld(1), 2),
    Ineq("psi-lee-nosal", "psi", "abs", 1, 101, "Lee-Nosal 2023, RH", IDENT, lee_nosal),
    Ineq("theta-lee-nosal", "theta", "abs", 1, 2657, "Lee-Nosal 2023, RH", IDENT, lee_nosal),
    Ineq("psi-lee-nosal-11", "psi", "abs", 1, 11, "Lee-Nosal 2023, RH", IDENT, lee_nosal_11),
    Ineq("psi-buthe", "psi", "abs", 0.94, 11, "Buthe 2018", IDENT, buthe, None, 1e19),
)
BY_NAME = {i.name: i for i in CATALOG}


def floor(i: Ineq, top: float = 1e7, n: int = 400_001) -> float:
    if i.floor is not None:
        return i.floor
    x = np.geomspace(2, top, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        sides = [i.g(x)] if i.side != "abs" else [i.g(x), i.g(x, -i.c)]
    bad = np.zeros(n - 1, dtype=bool)
    for g in sides:
        bad |= ~(np.diff(g) >= 0)
    return 2.0 if not bad.any() else float(x[np.flatnonzero(bad)[-1] + 1])


def _sides(i: Ineq) -> list[tuple[int, float]]:
    if i.side == "upper":
        return [(1, i.c)]
    if i.side == "lower":
        return [(-1, i.c)]
    return [(1, i.c), (-1, -i.c)]


def _eval(i: Ineq, q, v, liv, err, x_from: float, s: int, c: float):
    keep = q[1:] > x_from
    lo, hi, v, err = q[:-1][keep], q[1:][keep], v[keep], err[keep]
    xs = np.maximum(lo, x_from) if s > 0 else hi
    if i.a is None:
        H = np.log(xs) - xs / v
        g = xs / (np.log(xs) - c)
    else:
        if i.a is li_exact:
            A = (liv[:-1] if s > 0 else liv[1:])[keep]
            if s > 0 and len(xs) and xs[0] != lo[0]:
                A = A.copy()
                A[0] = float(mpmath.li(xs[0]))
        else:
            A = i.a(xs)
        B = i.b(xs)
        H = (v - A) / B
        g = A + c * B
    return xs, hi, v, H, s * (g - v) - err


def _refine(i: Ineq, a: float, b: float, v: float, c: float) -> float:
    def fails(x):
        return float(i.h(np.array([x]), v)[0]) >= c

    if fails(b):
        return b
    for _ in range(80):
        m = (a + b) / 2
        a, b = (m, b) if fails(m) else (a, m)
    return a


@dataclass
class Check:
    ineq: Ineq
    floor: float
    worst: float = -math.inf
    worst_at: float = math.nan
    last: float | None = None
    margin: float = math.inf
    margin_at: float = math.nan
    tight: bool | None = None
    bins: dict[int, float] = field(default_factory=dict)

    @property
    def x0(self) -> float:
        return max(self.ineq.start, self.floor)

    @property
    def cstar(self) -> float:
        return -self.worst if self.ineq.side == "lower" else self.worst

    @property
    def holds(self) -> bool:
        return self.margin > 0

    def update(self, q, v, liv, err) -> None:
        i = self.ineq
        top = q[-1]
        if top <= self.floor:
            return
        if i.upto < top:
            cut = int(np.searchsorted(q, i.upto, side="right"))
            q, v, err = np.append(q[:cut], i.upto), v[:cut], err[:cut]
            liv = None if liv is None else np.append(liv[:cut], float(mpmath.li(i.upto)))
        for s, c in _sides(i):
            xs, hi, vv, H, slack = _eval(i, q, v, liv, err, self.floor, s, c)
            if len(xs):
                bounds.bin_max(self.bins, np.floor(bounds.BINS * np.log2(xs)), s * H)
            bad = np.flatnonzero(slack <= 0)
            if len(bad):
                k = bad[-1]
                x = float(hi[k]) if s < 0 else _refine(i, float(xs[k]), float(hi[k]), vv[k], c)
                self.last = x if self.last is None else max(self.last, x)
            if self.x0 > max(self.floor, q[0]):
                xs, hi, vv, H, slack = _eval(i, q, v, liv, err, self.x0, s, c)
            if not len(xs):
                continue
            e = s * H
            j = int(np.argmax(e))
            if e[j] > self.worst:
                self.worst, self.worst_at = float(e[j]), float(xs[j])
            j = int(np.argmin(slack))
            if slack[j] < self.margin:
                self.margin, self.margin_at = float(slack[j]), float(xs[j])

    def state(self) -> tuple:
        return self.worst, self.worst_at, self.last, self.margin, self.margin_at, self.bins

    def absorb(self, st: tuple) -> None:
        worst, worst_at, last, margin, margin_at, bins = st
        if worst > self.worst:
            self.worst, self.worst_at = worst, worst_at
        if last is not None:
            self.last = last if self.last is None else max(self.last, last)
        if margin < self.margin:
            self.margin, self.margin_at = margin, margin_at
        for k, e in bins.items():
            self.bins[k] = max(self.bins.get(k, -math.inf), e)

    def curve(self) -> list[tuple[float, float]]:
        out, top = [], -math.inf
        for k in sorted(self.bins, reverse=True):
            top = max(top, self.bins[k])
            out.append((2.0 ** (k / bounds.BINS), top))
        return out[::-1]


@dataclass
class Scan:
    limit: int
    checks: dict[str, Check]
    totals: dict[str, float] = field(default_factory=dict)


@lru_cache(maxsize=4)
def _context(limit: int):
    return bounds.primes_upto(math.isqrt(limit) + 1), *bounds.higher_powers(limit)


def _start() -> dict:
    log2 = math.log(2)
    return {"psi": (2, log2, 0.0), "theta": (2, log2, 0.0), "pi": (2, 1.0, 0.0)}


def _run(checks: list[Check], limit: int, segs, state: dict) -> dict:
    base, hq, hw = _context(limit)
    end = limit + 1
    state = dict(state)
    for lo, hi in segs:
        for kind, (q, w) in bounds.events(lo, hi, base, hq, hw).items():
            mine = [ck for ck in checks if ck.ineq.kind == kind]
            q0, v0, drift = state[kind]
            local = np.concatenate(([0.0], np.cumsum(w)))
            v = v0 + local
            q = np.concatenate(([q0], q)).astype(float)
            if hi == end:
                q, v, local = np.append(q, end), np.append(v, v[-1]), np.append(local, local[-1])
            err = drift + EPS * (np.arange(len(v)) * local + 8 * np.maximum(q, v))
            liv = None
            if any(ck.ineq.a is li_exact for ck in mine):
                liv = bounds.li_steps(q, float(mpmath.li(q0)))
            for ck in mine:
                e = err[:-1] + (LI_ERR if ck.ineq.a is li_exact else 0.0)
                ck.update(q, v[:-1], liv, e)
            state[kind] = (int(q[-1]), float(v[-1]), float(err[-1]))
    return state


def _totals(job) -> dict:
    limit, lo, hi = job
    base, hq, hw = _context(limit)
    out = {}
    for kind, (q, w) in bounds.events(lo, hi, base, hq, hw).items():
        local = np.cumsum(w)
        out[kind] = (int(q[-1]) if len(q) else None, float(local[-1]) if len(w) else 0.0, len(w))
    return out


def _advance(state: dict, tot: dict) -> dict:
    nxt = {}
    for kind, (q0, v0, drift) in state.items():
        qlast, t, m = tot[kind]
        q = q0 if qlast is None else qlast
        v = v0 + t
        nxt[kind] = (q, v, drift + EPS * (m * t + 8 * max(float(q), v)))
    return nxt


def _chunk(job) -> dict:
    floors, limit, segs, state = job
    checks = [Check(BY_NAME[n], f) for n, f in floors.items()]
    _run(checks, limit, segs, state)
    return {ck.ineq.name: ck.state() for ck in checks}


def scan(limit: int, ineqs=CATALOG, seg: int = 1 << 22, workers: int = 1) -> Scan:
    checks = {i.name: Check(i, floor(i)) for i in ineqs}
    end = limit + 1
    segs = [(lo, min(lo + seg, end)) for lo in range(3, end, seg)]
    state = _start()
    if workers <= 1:
        state = _run(list(checks.values()), limit, segs, state)
    else:
        starts = []
        with ProcessPoolExecutor(workers) as ex:
            for tot in ex.map(_totals, [(limit, lo, hi) for lo, hi in segs]):
                starts.append(state)
                state = _advance(state, tot)
            cuts = np.linspace(0, len(segs), min(len(segs), 4 * workers) + 1).astype(int)
            floors = {n: ck.floor for n, ck in checks.items()}
            jobs = [
                (floors, limit, segs[a:b], starts[a])
                for a, b in zip(cuts[:-1], cuts[1:], strict=True)
            ]
            for res in ex.map(_chunk, jobs):
                for name, st in res.items():
                    checks[name].absorb(st)
    hq = _context(limit)[1]
    for ck in checks.values():
        ck.tight = None if ck.ineq.start > limit else _tight(ck, hq)
    return Scan(limit, checks, {k: v for k, (_, v, _) in state.items()})


def _tight(ck: Check, hq: np.ndarray) -> bool | None:
    if ck.last is None or ck.last > ck.ineq.start:
        return None
    lo, hi = ck.last, ck.ineq.start
    if hi - lo > 1e7:
        return False
    a, b = math.floor(lo) + 1, math.ceil(hi)
    if a >= b:
        return True
    inside = list(bounds.segment_primes(a, b, bounds.primes_upto(math.isqrt(b) + 1)))
    if ck.ineq.kind == "psi":
        inside += [int(p) for p in hq if a <= p < b]
    return not any(lo < p < hi for p in inside)


PLATT_2017 = 3.0610046e10
PLATT_TRUDGIAN_2021 = 3e12


def buthe_range(T: float) -> float:
    y = (T / 4.92) ** 2
    x = y * math.log(y)
    for _ in range(100):
        nxt = y * math.log(x)
        if abs(nxt - x) <= 1e-15 * x:
            return nxt
        x = nxt
    return x


ZERO_FREE = (
    ("Mossinghoff-Trudgian-Yang 2024", 5.558691, 2.0),
    ("Bellotti-Trudgian-Yang 2026", 4.896, 3.0),
)


def zero_free_width(R: float, t: float) -> float:
    return 1 / (R * math.log(t))


def prime_count(n: int) -> int:
    if n < 2:
        return 0
    r = math.isqrt(n)
    V = np.array([n // i for i in range(1, r + 1)] + list(range(n // r - 1, 0, -1)), dtype=np.int64)
    S = V - 1
    small = n // r - 1

    def at(v):
        return np.where(v <= small, len(V) - v, n // np.maximum(v, 1) - 1)

    for p in range(2, r + 1):
        sp = S[at(p - 1)]
        if S[at(p)] == sp:
            continue
        m = int(np.searchsorted(-V, -p * p, side="right"))
        S[:m] -= S[at(V[:m] // p)] - sp
    return int(S[0])


def witness(i: Ineq, x: float, dps: int = 40) -> tuple[int, mpmath.mpf]:
    with mpmath.workdps(dps):
        X = mpmath.mpf(x)
        g = X / (mpmath.log(X) - i.c) if i.a is None else i.a.mp(X) + i.c * i.b.mp(X)
    return prime_count(math.floor(x)), g
