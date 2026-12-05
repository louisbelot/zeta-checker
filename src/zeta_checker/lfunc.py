from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from functools import cache, cached_property

import mpmath
import numpy as np
from scipy.special import loggamma, psi

from zeta_checker import turing

EPS = np.finfo(float).eps
RUMELY = (1.8397, 0.1242)
TRUDGIAN = (1.975, 0.084)
TURING_FROM = 50.0
TERMS = 24
CHUNK = 256
HEAD_STEP = 0.02
OFFSET_FROM = 4.0
OFFSET_STEPS = 40
OFFSET_TURN = 0.5
OFFSET_MIN = 1e-6
MP_DPS = 20
REAL_TERMS = 12
REAL_M = 6


def jacobi(a: int, m: int) -> int:
    a %= m
    out = 1
    while a:
        while a % 2 == 0:
            a //= 2
            if m % 8 in (3, 5):
                out = -out
        a, m = m, a
        if a % 4 == 3 and m % 4 == 3:
            out = -out
        a %= m
    return out if m == 1 else 0


def kronecker(d: int, n: int) -> int:
    if n == 0:
        return int(abs(d) == 1)
    out = 1
    while n % 2 == 0:
        n //= 2
        if d % 2 == 0:
            return 0
        if d % 8 in (3, 5):
            out = -out
    return out * jacobi(d, n)


def jacobis(a: np.ndarray, m: np.ndarray) -> np.ndarray:
    a, m = a % m, m.copy()
    out = np.ones(len(a), dtype=np.int64)
    while (live := a != 0).any():
        while (even := live & (a % 2 == 0)).any():
            a = np.where(even, a // 2, a)
            out = np.where(even & ((m % 8 == 3) | (m % 8 == 5)), -out, out)
        out = np.where(live & (a % 4 == 3) & (m % 4 == 3), -out, out)
        a, m = np.where(live, m % np.where(live, a, 1), a), np.where(live, a, m)
    return np.where(m == 1, out, 0)


def kroneckers(d: int, n: np.ndarray) -> np.ndarray:
    n = np.asarray(n, dtype=np.int64)
    out = np.where(n == 0, int(abs(d) == 1), 1).astype(np.int64)
    odd = np.maximum(n, 1)
    two = 0 if d % 2 == 0 else (-1 if d % 8 in (3, 5) else 1)
    while (even := odd % 2 == 0).any():
        odd = np.where(even, odd // 2, odd)
        out = np.where(even, out * two, out)
    live = n > 0
    out[live] *= jacobis(np.full(live.sum(), d, dtype=np.int64), odd[live])
    return out


def squarefree(n: int) -> bool:
    return all(n % (p * p) for p in range(2, math.isqrt(n) + 1))


def fundamental(d: int) -> bool:
    if d % 4 == 1:
        return d != 1 and squarefree(abs(d))
    m = d // 4
    return d % 4 == 0 and m % 4 in (2, 3) and squarefree(abs(m))


@cache
def _bernoulli() -> np.ndarray:
    return np.array(
        [float(mpmath.bernoulli(2 * j) / mpmath.factorial(2 * j)) for j in range(1, TERMS + 2)]
    )


class LSeries:
    phi = 0.0

    def __call__(self, n) -> np.ndarray:
        return self.values[np.asarray(n) % self.q]

    def theta(self, t) -> np.ndarray:
        t = np.asarray(t, dtype=float)
        lg = loggamma((0.5 + self.a + 1j * t) / 2).imag
        return t / 2 * math.log(self.q / math.pi) + lg - self.phi

    def dtheta(self, t) -> np.ndarray:
        t = np.asarray(t, dtype=float)
        return 0.5 * math.log(self.q / math.pi) + 0.5 * psi((0.5 + self.a + 1j * t) / 2).real

    @cached_property
    def turn(self) -> float:
        lo, hi = 0.0, 1.0
        while self.dtheta(hi) <= 0:
            lo, hi = hi, 2 * hi
        for _ in range(100):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if self.dtheta(mid) <= 0 else (lo, mid)
        return hi

    @property
    def first(self) -> int:
        return math.floor(float(self.theta(self.turn)) / math.pi) + 1

    def gram(self, n) -> np.ndarray:
        target = np.asarray(n, dtype=float) * math.pi
        lo = np.full(target.shape, self.turn)
        hi = lo + 10.0
        while (short := self.theta(hi) < target).any():
            hi = np.where(short, 2 * hi, hi)
        for _ in range(64):
            mid = (lo + hi) / 2
            below = self.theta(mid) < target
            lo, hi = np.where(below, mid, lo), np.where(below, hi, mid)
        t = (lo + hi) / 2
        for _ in range(2):
            t = t - (self.theta(t) - target) / self.dtheta(t)
        return t

    def L(self, t) -> tuple[np.ndarray, np.ndarray]:
        t = np.atleast_1d(np.asarray(t, dtype=float))
        out, err = np.empty(len(t), dtype=complex), np.empty(len(t))
        order = np.argsort(np.abs(t))
        for i in range(0, len(t), CHUNK):
            k = order[i : i + CHUNK]
            out[k], err[k] = self._L(t[k])
        return out, err

    def _L(self, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        q = self.q
        s = 0.5 + 1j * t[:, None]
        size = float(np.abs(s).max())
        M = math.ceil((size + 2 * TERMS) / math.pi) + 2
        n = np.arange(1, q * M + 1)
        c = self(n)
        live = c != 0
        n, c = n[live], c[live].astype(np.result_type(c.dtype, float))
        logn = np.log(n)
        w = c * n**-0.5
        direct = np.exp(-1j * np.outer(t, logn)) @ w
        mags = np.abs(w)
        rnd = EPS * ((2 * np.abs(t)[:, None] * logn + 4 + len(n)) @ mags)
        res = np.flatnonzero(self.values)
        u = M + res / q
        cu = self.values[res].astype(np.result_type(self.values.dtype, float))
        logu = np.log(u)
        power = np.exp(-s * logu) * q**-s
        tail = (power * u * cu / (s - 1) + power * cu / 2).sum(axis=1)
        bern = _bernoulli()
        poch = s.copy()
        term = power / u
        for j in range(TERMS):
            piece = bern[j] * poch * term * cu
            tail = tail + piece.sum(axis=1)
            rnd = rnd + EPS * (2 * size * logu.max() + 4 + 2 * TERMS) * np.abs(piece).sum(axis=1)
            poch = poch * (s + 2 * j + 1) * (s + 2 * j + 2)
            term = term / (u * u)
        last = np.abs(bern[TERMS] * poch * term).sum(axis=1)
        trunc = last * np.abs(s[:, 0] + 2 * TERMS + 1) / (2 * TERMS + 1.5)
        return direct + tail, trunc + rnd

    def real(self, sigma) -> tuple[np.ndarray, np.ndarray]:
        s = np.atleast_1d(np.asarray(sigma, dtype=float))[:, None]
        q, M = self.q, REAL_M
        n = np.arange(1, q * M + 1)
        c = self(n)
        live = c != 0
        n, c = n[live], c[live].astype(np.result_type(c.dtype, float))
        logn = np.log(n)
        terms = c * np.exp(-s * logn)
        rnd = EPS * (len(n) + 4 + 2 * s[:, 0] * logn[-1]) * np.abs(terms).sum(axis=1)
        res = np.flatnonzero(self.values)
        u = M + res / q
        cu = self.values[res].astype(np.result_type(self.values.dtype, float))
        logqu = np.log(q * u)
        power = np.exp(-s * logqu)
        x = (1 - s) * logqu
        ratio = np.divide(np.expm1(x), x, out=np.ones_like(x), where=x != 0)
        tail = -(cu * logqu * ratio).sum(axis=1) / q + (power * cu).sum(axis=1) / 2
        bern = _bernoulli()
        poch = s.copy()
        term = power / u
        for j in range(REAL_TERMS):
            piece = bern[j] * poch * term * cu
            tail = tail + piece.sum(axis=1)
            rnd = rnd + EPS * (2 * s[:, 0] * logqu.max() + 4 + 2 * j) * np.abs(piece).sum(axis=1)
            poch = poch * (s + 2 * j + 1) * (s + 2 * j + 2)
            term = term / (u * u)
        trunc = np.abs(bern[REAL_TERMS] * poch * term * cu).sum(axis=1)
        return terms.sum(axis=1) + tail, trunc + rnd + EPS * np.abs(tail) * len(res)

    def Z(self, t) -> tuple[np.ndarray, np.ndarray]:
        t = np.atleast_1d(np.asarray(t, dtype=float))
        val, err = self.L(t)
        lg = loggamma((0.5 + self.a + 1j * t) / 2)
        th = t / 2 * math.log(self.q / math.pi) + lg.imag - self.phi
        dth = 8 * EPS * (np.abs(lg) + np.abs(t) * math.log(self.q))
        z = (np.exp(1j * th) * val).real
        return z, err + np.abs(val) * (dth + 4 * EPS)

    def signs(self, t) -> np.ndarray:
        z, err = self.Z(t)
        return np.where(np.abs(z) > err, np.sign(z), 0).astype(int)

    def bound(self, t) -> np.ndarray:
        x = np.log(self.q * np.asarray(t, dtype=float) / (2 * math.pi))
        return np.maximum(RUMELY[0] + RUMELY[1] * x, TRUDGIAN[0] + TRUDGIAN[1] * x)

    @property
    def family(self) -> turing.Family:
        return turing.Family(
            self.theta, self.gram, self.signs, self.bound, TURING_FROM, self.offset, self.first
        )

    @cached_property
    def offset(self) -> int:
        with mpmath.workdps(MP_DPS):
            arg = self._real_arg()
        c = (self.phi - arg) / math.pi
        if abs(c - round(c)) > 1e-6:
            raise ValueError(f"Z(0) is not real: offset {c}")
        return round(c)

    def _real_arg(self) -> float:
        def at(x: float) -> complex:
            return complex(self.mp_L(mpmath.mpf(1.0 + 1e-9 if x == 1.0 else x)))

        xs = np.linspace(OFFSET_FROM, 0.5, OFFSET_STEPS)
        v = [at(x) for x in xs]
        total = float(np.angle(v[0]))
        stack = [(xs[i], xs[i + 1], v[i], v[i + 1]) for i in reversed(range(len(xs) - 1))]
        while stack:
            a, b, fa, fb = stack.pop()
            step = float(np.angle(fb / fa))
            if abs(step) <= OFFSET_TURN:
                total += step
            elif a - b < OFFSET_MIN:
                raise ValueError(f"L(sigma) too close to 0 near sigma = {b}")
            else:
                m = (a + b) / 2
                fm = at(m)
                stack += [(m, b, fm, fb), (a, m, fa, fm)]
        return total

    def mp_Z(self, t: float) -> float:
        s = mpmath.mpc(0.5, t)
        g = mpmath.loggamma((s + self.a) / 2)
        th = t / 2 * mpmath.log(mpmath.mpf(self.q) / mpmath.pi) + g.imag - self.phi
        return float(mpmath.re(mpmath.expj(th) * self.mp_L(s)))

    def mp_L(self, s, derivative: int = 0) -> mpmath.mpc:
        return mpmath.dirichlet(s, [v.item() for v in self.values], derivative)


@dataclass(frozen=True)
class Character(LSeries):
    d: int

    def __post_init__(self) -> None:
        if not fundamental(self.d):
            raise ValueError(f"{self.d} is not a fundamental discriminant")

    @property
    def q(self) -> int:
        return abs(self.d)

    @property
    def a(self) -> int:
        return int(self.d < 0)

    @cached_property
    def values(self) -> np.ndarray:
        return kroneckers(self.d, np.arange(self.q))

    def L0(self) -> Fraction:
        return -sum(Fraction(int(c) * k, self.q) for k, c in enumerate(self.values))

    def variance(self) -> float:
        logd = float(self.mp_L(1, 1) / self.mp_L(1))
        return math.log(self.q / math.pi) + float(psi((1 + self.a) / 2)) + 2 * logd


@dataclass(frozen=True, eq=False)
class Periodic(LSeries):
    q: int
    a: int
    values: np.ndarray
    phi: float = 0.0


def count_zeros(chi: LSeries, T: float, every: float | None = None, iters: int = 48):
    head = np.arange(0.0, float(chi.gram(chi.first)), HEAD_STEP)
    return turing.count_zeros(T, every, chi.family, at=head, iters=iters)
