from __future__ import annotations

import cmath
import math
from dataclasses import dataclass
from functools import cache, cached_property
from itertools import product

import numpy as np

from zeta_checker.lfunc import Periodic

QUARTERS = np.array([1, 1j, -1, -1j])


def factor(n: int) -> dict[int, int]:
    out, p = {}, 2
    while p * p <= n:
        while n % p == 0:
            out[p] = out.get(p, 0) + 1
            n //= p
        p += 1
    if n > 1:
        out[n] = out.get(n, 0) + 1
    return out


def totient(n: int) -> int:
    return math.prod((p - 1) * p ** (k - 1) for p, k in factor(n).items())


def primitive_root(p: int) -> int:
    rs = factor(p - 1)
    for g in range(2, p * p):
        if all(pow(g, (p - 1) // r, p) != 1 for r in rs) and pow(g, p - 1, p * p) != 1:
            return g
    raise ValueError(f"no primitive root mod {p}")


def _dlog(g: int, m: int, order: int, r: np.ndarray) -> np.ndarray:
    log = {pow(g, v, m): v for v in range(order)}
    return np.array([log.get(int(x), 0) for x in r])


@cache
def cycles(q: int) -> tuple[tuple[int, np.ndarray], ...]:
    n = np.arange(q)
    out = []
    for p, k in sorted(factor(q).items()):
        m = p**k
        r = n % m
        if p == 2:
            if k >= 2:
                out.append((2, (r % 4 == 3).astype(int)))
            if k >= 3:
                out.append((m // 4, _dlog(5, m, m // 4, np.where(r % 4 == 1, r, (-r) % m))))
        else:
            order = (p - 1) * p ** (k - 1)
            out.append((order, _dlog(primitive_root(p), m, order, r)))
    return tuple(out)


@dataclass(frozen=True)
class Dirichlet:
    q: int
    exps: tuple[int, ...]

    @property
    def label(self) -> str:
        return f"{self.q}.{'.'.join(map(str, self.exps)) or '0'}"

    @cached_property
    def den(self) -> int:
        return math.lcm(1, *(o for o, _ in cycles(self.q)))

    @cached_property
    def k(self) -> np.ndarray:
        L = self.den
        k = sum(
            (e * (L // o) * ind for e, (o, ind) in zip(self.exps, cycles(self.q), strict=True)),
            np.zeros(self.q, dtype=int),
        )
        units = np.gcd(np.arange(self.q), self.q) == 1
        return np.where(units, k % L, -1)

    @cached_property
    def order(self) -> int:
        return self.den // math.gcd(self.den, *self.k[self.k >= 0].tolist())

    @property
    def real(self) -> bool:
        return self.order <= 2

    @property
    def a(self) -> int:
        return int(self.k[self.q - 1] != 0)

    @cached_property
    def values(self) -> np.ndarray:
        live = self.k >= 0
        if self.real:
            return np.where(live, np.where(self.k == 0, 1, -1), 0)
        quarter = (4 * self.k) % self.den == 0
        exact = QUARTERS[np.where(quarter, 4 * self.k // self.den, 0) % 4]
        z = np.where(quarter, exact, np.exp(2j * np.pi * self.k / self.den))
        return np.where(live, z, 0)

    def __call__(self, n) -> np.ndarray:
        return self.values[np.asarray(n) % self.q]

    @property
    def conj(self) -> Dirichlet:
        return Dirichlet(
            self.q, tuple((-e) % o for e, (o, _) in zip(self.exps, cycles(self.q), strict=True))
        )

    @cached_property
    def conductor(self) -> int:
        divisors = (d for d in range(1, self.q + 1) if self.q % d == 0)
        return next(d for d in divisors if all(self.k[n] <= 0 for n in range(1, self.q, d)))

    @property
    def primitive(self) -> bool:
        return self.conductor == self.q

    def gauss(self) -> complex:
        n = np.arange(self.q)
        return complex(np.sum(self.values * np.exp(2j * np.pi * n / self.q)))

    @cached_property
    def eps(self) -> complex:
        return self.gauss() / (1j**self.a * math.sqrt(self.q))

    def series(self) -> Periodic:
        if not self.primitive:
            raise ValueError(f"{self.label} has conductor {self.conductor}, not {self.q}")
        return Periodic(self.q, self.a, self.values, cmath.phase(self.eps) / 2)


def characters(q: int) -> list[Dirichlet]:
    return [Dirichlet(q, e) for e in product(*(range(o) for o, _ in cycles(q)))]


def primitive(q: int) -> list[Dirichlet]:
    return [c for c in characters(q) if c.primitive]


def count_primitive(q: int) -> int:
    return math.prod(p - 2 if k == 1 else p ** (k - 2) * (p - 1) ** 2 for p, k in factor(q).items())
