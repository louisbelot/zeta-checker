from __future__ import annotations

import math
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass

import numpy as np

from zeta_checker import lfunc, realzeros

Form = tuple[int, int, int]
WATKINS = {
    1: (9, 163),
    2: (18, 427),
    3: (16, 907),
    4: (54, 1555),
    5: (25, 2683),
    6: (51, 3763),
    7: (31, 5923),
    8: (131, 6307),
    9: (34, 10627),
    10: (87, 13843),
    11: (41, 15667),
    12: (206, 17803),
    13: (37, 20563),
    14: (95, 30067),
    15: (68, 34483),
    16: (322, 31243),
    17: (45, 37123),
    18: (150, 48427),
    19: (47, 38707),
    20: (350, 58507),
    21: (85, 61483),
    22: (139, 85507),
    23: (68, 90787),
    24: (511, 111763),
    25: (95, 93307),
}


def fundamentals(D: int) -> list[int]:
    sf = np.ones(D + 1, dtype=bool)
    for p in range(2, math.isqrt(D) + 1):
        sf[p * p :: p * p] = False
    out = []
    for m in range(3, D + 1):
        for d in (-m, m):
            if d % 4 == 1:
                ok = sf[m]
            elif d % 4 == 0:
                k = d // 4
                ok = k % 4 in (2, 3) and sf[abs(k)]
            else:
                ok = False
            if ok:
                out.append(d)
    return out


def definite(d: int) -> list[Form]:
    D = -d
    top = math.isqrt(D // 3)
    a = np.repeat(np.arange(1, top + 1), 2 * np.arange(1, top + 1))
    b = np.concatenate([np.arange(1 - k, k + 1) for k in range(1, top + 1)])
    num = b * b + D
    ok = num % (4 * a) == 0
    a, b, c = a[ok], b[ok], num[ok] // (4 * a[ok])
    ok = (c >= a) & ~((c == a) & (b < 0)) & (np.gcd(np.gcd(a, b), c) == 1)
    return list(zip(a[ok].tolist(), b[ok].tolist(), c[ok].tolist(), strict=True))


def indefinite(d: int) -> list[Form]:
    s = math.isqrt(d)
    out = []
    for b in range(s, 0, -1):
        if (b - d) % 2:
            continue
        N = (d - b * b) // 4
        for m in range((s - b) // 2 + 1, (s + b) // 2 + 1):
            if N % m == 0:
                for a in (m, -m):
                    c = -N // a
                    if math.gcd(a, b, c) == 1:
                        out.append((a, b, c))
    return out


def rho(f: Form, d: int) -> Form:
    a, b, c = f
    m = abs(c)
    b2 = -b + 2 * m * ((math.isqrt(d) + b) // (2 * m))
    return c, b2, (b2 * b2 - d) // (4 * c)


def cycles(d: int) -> list[list[Form]]:
    left = set(indefinite(d))
    out = []
    while left:
        f = start = min(left)
        cyc = []
        while True:
            left.discard(f)
            cyc.append(f)
            f = rho(f, d)
            if f == start:
                break
        out.append(cyc)
    return out


def principal(d: int) -> Form:
    s = math.isqrt(d)
    b = s if (s - d) % 2 == 0 else s - 1
    return 1, b, (b * b - d) // 4


def regulator(d: int) -> tuple[float, int]:
    s, root = math.isqrt(d), math.sqrt(d)
    P, Q = d % 2, 2
    R, k = 0.0, 0
    while True:
        P = (P + s) // Q * Q - P
        Q = (d - P * P) // Q
        R += math.log((P + root) / Q)
        k += 1
        if Q == 2:
            return R, k


def units(d: int) -> int:
    return {-3: 6, -4: 4}.get(d, 2)


@dataclass(frozen=True)
class Check:
    d: int
    h: int
    narrow: int
    norm: int
    R: float
    L1: float
    err: float
    smooth: float
    analytic: float
    bound: float
    seconds: float

    @property
    def ok(self) -> bool:
        return abs(self.analytic - self.h) <= self.bound

    def row(self) -> dict:
        return asdict(self) | {"ok": self.ok}


def check(d: int) -> Check:
    start = time.perf_counter()
    chi = lfunc.Character(d)
    val, e = chi.real(1.0)
    L1, err = float(val[0]), float(e[0])
    smooth = float(realzeros.L(d, 1.0)[0][0])
    if d < 0:
        h = narrow = len(definite(d))
        norm, R = 0, 0.0
        scale = units(d) * math.sqrt(-d) / (2 * math.pi)
        bound = err * scale
    else:
        cyc = cycles(d)
        narrow = len(cyc)
        R, k = regulator(d)
        norm = -1 if k % 2 else 1
        p = principal(d)
        same = next(c for c in cyc if p in c)
        if (norm == -1) != ((-p[0], p[1], -p[2]) in same):
            raise ValueError(f"norm of the unit and the principal cycle disagree at {d}")
        h = narrow if norm == -1 else narrow // 2
        scale = math.sqrt(d) / (2 * R)
        bound = err * scale + L1 * scale * float(lfunc.EPS) * (8 * k / R + 4)
    return Check(
        d, h, narrow, norm, R, L1, err, smooth, L1 * scale, bound, time.perf_counter() - start
    )


def sweep(D: int, workers: int = 1):
    ds = sorted(fundamentals(D), key=lambda d: -abs(d))
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            yield from ex.map(check, ds, chunksize=16)
    else:
        yield from map(check, ds)


def counts(rows) -> Counter:
    return Counter(c.h for c in rows if c.d < 0)
