from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache

import mpmath
from mpmath import iv

from zeta_checker.enclose import bernoulli, box

TERMS = 12
MIN_EDGE = 1e-7
ROTATIONS = (1, -1j, -1, 1j)
SPLITS = (0.5, 0.45, 0.55, 0.4, 0.6)


@cache
def _log(k: int, a: int, q: int):
    return iv.log(iv.mpf(k) + iv.mpf(a) / q)


def hurwitz(s, a: int, q: int, n: int):
    total = iv.mpc(0)
    for k in range(n):
        total += iv.exp(-s * _log(k, a, q))
    x = iv.mpf(n) + iv.mpf(a) / q
    xs = iv.exp(-s * _log(n, a, q))
    total += x * xs / (s - 1) + xs / 2
    poch, fact = s, iv.mpf(2)
    for k in range(1, TERMS + 1):
        total += bernoulli(2 * k) / fact * poch * xs / x ** (2 * k - 1)
        poch *= (s + 2 * k - 1) * (s + 2 * k)
        fact *= (2 * k + 1) * (2 * k + 2)
    sigma = s.real.a + 2 * TERMS + 1
    if sigma <= 0:
        raise ValueError("Euler-Maclaurin needs re s > -(2m + 1)")
    first = abs(bernoulli(2 * TERMS + 2) / fact * poch * xs / x ** (2 * TERMS + 1))
    return total + box(first * abs(s + 2 * TERMS + 1) / sigma)


@dataclass(frozen=True)
class Series:
    q: int
    terms: tuple

    def __call__(self, s):
        size = max(abs(mpmath.mpf(s.imag.a)), abs(mpmath.mpf(s.imag.b)), 1)
        n = int(size / math.pi) + 20
        total = iv.mpc(0)
        for a, c in self.terms:
            total += c * hurwitz(s, a, self.q, n)
        return iv.exp(-s * iv.log(iv.mpf(self.q))) * total


def periodic(q: int, values: Sequence[complex]) -> Series:
    terms = [(a or q, complex(v)) for a, v in enumerate(values) if v != 0]
    return Series(q, tuple((a, iv.mpc(v.real, v.imag)) for a, v in terms))


def _point(z: complex):
    return iv.mpc(z.real, z.imag)


def _segment(z0: complex, z1: complex):
    re = iv.mpf([min(z0.real, z1.real), max(z0.real, z1.real)])
    im = iv.mpf([min(z0.imag, z1.imag), max(z0.imag, z1.imag)])
    return iv.mpc(re, im)


def _half_plane(w) -> complex | None:
    for r in ROTATIONS:
        if (w * r).real.a > 0:
            return r
    return None


def _arg(w, r):
    v = w * r
    return iv.atan2(v.imag, v.real)


@dataclass
class Winding:
    turns: object
    segments: int

    @property
    def count(self) -> int:
        lo, hi = mpmath.mpf(self.turns.a), mpmath.mpf(self.turns.b)
        n = round(float((lo + hi) / 2))
        if not (n - 0.5 < lo and hi < n + 0.5):
            raise ValueError(f"winding number not pinned down: [{lo}, {hi}]")
        return n


def winding(f: Callable, x0: float, x1: float, y0: float, y1: float) -> Winding:
    corners = [complex(x0, y0), complex(x1, y0), complex(x1, y1), complex(x0, y1)]
    values: dict[complex, object] = {}

    def at(z: complex):
        if z not in values:
            values[z] = f(_point(z))
        return values[z]

    total, segments = iv.mpf(0), 0
    for z0, z1 in zip(corners, corners[1:] + corners[:1], strict=True):
        stack = [(z0, z1)]
        while stack:
            a, b = stack.pop()
            r = _half_plane(f(_segment(a, b)))
            fa, fb = at(a), at(b)
            if r is not None and _half_plane(fa * r) == 1 and _half_plane(fb * r) == 1:
                total += _arg(fb, r) - _arg(fa, r)
                segments += 1
                continue
            if abs(b - a) < MIN_EDGE:
                raise ValueError(f"f vanishes on or next to the contour near {a}")
            m = (a + b) / 2
            stack += [(m, b), (a, m)]
    return Winding(total / (2 * iv.pi), segments)


@dataclass(frozen=True)
class Box:
    x0: float
    x1: float
    y0: float
    y1: float
    count: int

    @property
    def center(self) -> complex:
        return complex((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2)


def _split(f: Callable, b: Box) -> tuple[Box, Box]:
    wide = b.x1 - b.x0 >= b.y1 - b.y0
    lo, hi = (b.x0, b.x1) if wide else (b.y0, b.y1)
    for frac in SPLITS:
        m = lo + frac * (hi - lo)
        one, two = (
            ((b.x0, m, b.y0, b.y1), (m, b.x1, b.y0, b.y1))
            if wide
            else (
                (b.x0, b.x1, b.y0, m),
                (b.x0, b.x1, m, b.y1),
            )
        )
        try:
            return Box(*one, winding(f, *one).count), Box(*two, 0)
        except ValueError:
            continue
    raise ValueError(f"no clean split of {b}")


def locate(f: Callable, x0: float, x1: float, y0: float, y1: float, size: float) -> list[Box]:
    out, todo = [], [Box(x0, x1, y0, y1, winding(f, x0, x1, y0, y1).count)]
    while todo:
        b = todo.pop()
        if b.count == 0:
            continue
        if max(b.x1 - b.x0, b.y1 - b.y0) <= size:
            out.append(b)
            continue
        first, second = _split(f, b)
        todo += [first, Box(second.x0, second.x1, second.y0, second.y1, b.count - first.count)]
    return sorted(out, key=lambda b: (b.y0, b.x0))
