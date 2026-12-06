from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from fractions import Fraction
from functools import cache, cached_property

import mpmath
import numpy as np

from zeta_checker import bias, chars, lfunc
from zeta_checker.multirace import c, positive, units

ITERS = 24
POINTS = 4000
REACH = 12.0
TINY = 1e-14
EULER = float(np.euler_gamma)
CUTOFF = 0.898647
TABLE8 = [
    (24, 5, 5, 0.999988),
    (24, 11, 11, 0.999983),
    (12, 11, 11, 0.999977),
    (24, 23, 23, 0.999889),
    (24, 7, 7, 0.999834),
    (24, 19, 19, 0.999719),
    (8, 3, 3, 0.999569),
    (12, 5, 5, 0.999206),
    (24, 17, 17, 0.999125),
    (3, 2, 2, 0.999063),
    (8, 7, 7, 0.998939),
    (24, 13, 13, 0.998722),
    (12, 7, 7, 0.998606),
    (8, 5, 5, 0.997395),
    (4, 3, 3, 0.995928),
    (15, 2, 8, 0.983853),
    (40, 19, 19, 0.980455),
    (15, 14, 14, 0.979043),
    (48, 23, 23, 0.978096),
    (48, 41, 41, 0.977183),
    (40, 29, 29, 0.977161),
    (20, 3, 7, 0.976713),
    (48, 31, 31, 0.970470),
    (40, 7, 23, 0.969427),
    (40, 13, 37, 0.969114),
    (20, 19, 19, 0.966662),
    (15, 7, 13, 0.964719),
    (40, 31, 31, 0.960718),
    (48, 5, 29, 0.960195),
    (40, 3, 27, 0.960099),
    (16, 7, 7, 0.959790),
    (48, 11, 35, 0.959245),
    (15, 11, 11, 0.955226),
    (48, 19, 43, 0.952194),
    (5, 2, 3, 0.952175),
    (20, 13, 17, 0.948637),
    (16, 3, 11, 0.947721),
    (48, 13, 37, 0.946479),
    (40, 17, 33, 0.946002),
    (40, 11, 11, 0.945757),
    (40, 39, 39, 0.942554),
    (48, 7, 7, 0.939000),
    (16, 5, 13, 0.938369),
    (20, 11, 11, 0.931367),
    (48, 47, 47, 0.929478),
    (16, 15, 15, 0.926101),
    (21, 5, 17, 0.923779),
    (40, 21, 21, 0.922567),
    (48, 17, 17, 0.918910),
    (21, 2, 11, 0.911872),
    (28, 11, 23, 0.898807),
]


@cache
def _hurwitz(n: int, q: int) -> tuple[mpmath.mpf, mpmath.mpf]:
    a = mpmath.mpf(n) / q
    return mpmath.digamma(a), mpmath.stieltjes(1, a)


def logderiv(chi: chars.Dirichlet) -> complex:
    q = chi.q
    with mpmath.workdps(30):
        lq = mpmath.log(q)
        L, dL = mpmath.mpc(0), mpmath.mpc(0)
        for n in range(1, q):
            v = complex(chi.values[n])
            if v:
                psi, g1 = _hurwitz(n, q)
                L += v * psi
                dL += v * (lq * psi - g1)
        return complex(-dL / L)


def b(q: int, a: int, ld: complex) -> float:
    psi = -EULER - (0 if a else 2 * math.log(2))
    return math.log(q / math.pi) + psi + 2 * ld.real


def tail(q: int, T: float) -> float:
    return 2 * (math.log(q * T / (2 * math.pi)) + 1) / (math.pi * T)


@dataclass(frozen=True)
class Prim:
    label: str
    q: int
    gammas: np.ndarray
    ld: complex
    excess: float
    certified: bool
    a: int
    mate: str

    @property
    def b(self) -> float:
        return b(self.q, self.a, self.ld)

    @property
    def P(self) -> float:
        return float(np.sum(8 / (1 + 4 * self.gammas**2)))


def _prim(job) -> Prim:
    chi, T, iters = job
    run, certs = lfunc.count_zeros(chi.series(), T, iters=iters)
    cert = certs[0]
    g = run.ordinates[: cert.count]
    ld = logderiv(chi)
    return Prim(chi.label, chi.q, g, ld, cert.excess, cert.certified, chi.a, chi.conj.label)


def primitives(qmax: int, T: float, workers: int = 1, iters: int = ITERS) -> dict[str, Prim]:
    todo = [(x, T, iters) for q in range(qmax, 2, -1) for x in chars.primitive(q)]
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            out = list(ex.map(_prim, todo))
    else:
        out = [_prim(j) for j in todo]
    return {p.label: p for p in out}


def inducing(chi: chars.Dirichlet) -> chars.Dirichlet:
    d = chi.conductor
    live = [n for n in range(chi.q) if math.gcd(n, chi.q) == 1]
    for psi in chars.primitive(d):
        if np.allclose(psi(live), chi(live)):
            return psi
    raise ValueError(f"no primitive character inducing {chi.label}")


def rho(q: int) -> int:
    return c(q, 1) + 1


def nonsquares(q: int) -> list[int]:
    return [r for r in units(q) if c(q, r) == -1]


@cache
def _lambdas(m: int) -> tuple[Fraction, ...]:
    f = [Fraction((-1) ** k, 4**k * math.factorial(k) ** 2) for k in range(m + 1)]
    g = [Fraction(0)] * (m + 1)
    for n in range(1, m + 1):
        g[n] = f[n] - sum(Fraction(k, n) * g[k] * f[n - k] for k in range(1, n))
    return tuple(g)


def lam(k: int) -> Fraction:
    return _lambdas(k)[k]


def _parts(total: int, top: int):
    if total == 0:
        yield {}
        return
    for k in range(min(total, top), 0, -1):
        for rest in _parts(total - k, k):
            out = dict(rest)
            out[k] = out.get(k, 0) + 1
            yield out


def s(ell: int, j: int, W: dict[int, float]) -> float:
    total = 0.0
    for part in _parts(ell - j, ell):
        n = ell + sum(part.values())
        term = float(math.prod(range(2 * n - 1, 0, -2)))
        for size, i in part.items():
            term *= (-W[size + 1]) ** i / math.factorial(i)
        total += term
    return (-1) ** j / math.factorial(2 * j + 1) * total


@dataclass(frozen=True)
class Race:
    q: int
    r: int
    rho: int
    V: float
    W: dict[int, float]
    delta: float

    def series(self, K: int) -> float:
        total = 0.0
        for ell in range(K + 1):
            inner = sum(self.rho ** (2 * j) * s(ell, j, self.W) for j in range(ell + 1))
            total += inner / self.V**ell
        return 0.5 + self.rho / math.sqrt(2 * math.pi * self.V) * total

    @property
    def leading(self) -> float:
        return self.series(0)


@dataclass(frozen=True)
class Modulus:
    q: int
    prims: dict[str, Prim]
    kmax: int = 6

    @cached_property
    def characters(self) -> list[tuple[chars.Dirichlet, Prim]]:
        out = []
        for chi in chars.characters(self.q)[1:]:
            out.append((chi, self.prims[inducing(chi).label]))
        return out

    @cached_property
    def laws(self) -> dict[str, bias.Law]:
        out = {}
        for _, p in self.characters:
            rest = (2 * p.b - p.P - self.prims[p.mate].P) / 2
            out[p.label] = bias.Law.of(p.gammas, p.P + rest)
        return out

    def weights(self, r: int) -> list[tuple[Prim, float]]:
        return [(p, abs(1 - complex(chi(r)))) for chi, p in self.characters]

    def V(self, r: int) -> float:
        return sum(w * w * p.b for p, w in self.weights(r))

    def W(self, r: int) -> dict[int, float]:
        V = self.V(r)
        out = {1: 0.5}
        for k in range(2, self.kmax + 1):
            S = sum(w ** (2 * k) * np.sum((0.25 + p.gammas**2) ** -k) for p, w in self.weights(r))
            out[k] = float(4**k * abs(lam(k)) * S / V)
        return out

    def phis(self, rs: list[int], t: np.ndarray) -> list[np.ndarray]:
        cache: dict[tuple[str, float], np.ndarray] = {}
        out = []
        for r in rs:
            phi = np.ones_like(t)
            for p, w in self.weights(r):
                key = (p.label, round(w, 12))
                if key not in cache:
                    cache[key] = self.laws[p.label].cf(w * t)
                phi = phi * cache[key]
            out.append(phi)
        return out

    def races(self) -> list[Race]:
        rs = nonsquares(self.q)
        Vs = [self.V(r) for r in rs]
        top, n = REACH / math.sqrt(min(Vs)), POINTS
        while True:
            t = np.linspace(0.0, top, n + 1)[1:]
            phis = self.phis(rs, t)
            if max(float(np.abs(ph[-n // 10 :]).max()) for ph in phis) < TINY:
                break
            top, n = 2 * top, 2 * n
        m = rho(self.q)
        return [
            Race(self.q, r, m, V, self.W(r), positive(m, t, ph))
            for r, V, ph in zip(rs, Vs, phis, strict=True)
        ]

    def closed_V(self, r: int) -> float:
        q, phi = self.q, chars.totient(self.q)
        g = math.gcd(q, r - 1)
        K = mangoldt(q // g) / chars.totient(q // g) - mangoldt(q) / phi
        M = sum(w * w * p.ld.real for p, w in self.weights(r))
        return 2 * phi * (big_l(q) + K + (math.log(2) if r == q - 1 else 0.0)) + 2 * M


def mangoldt(n: int) -> float:
    f = chars.factor(n)
    return math.log(next(iter(f))) if len(f) == 1 else 0.0


def big_l(q: int) -> float:
    tail = sum(math.log(p) / (p - 1) for p in chars.factor(q))
    return math.log(q) - tail + mangoldt(q) / chars.totient(q) - EULER - math.log(2 * math.pi)
