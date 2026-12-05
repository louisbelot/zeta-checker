from __future__ import annotations

import math

import mpmath
import numpy as np
from mpmath import iv

from zeta_checker import argument, turing
from zeta_checker.lfunc import Periodic

Q = 5
SPIRA = complex(0.808517, 85.699348)


def kappa():
    r5 = iv.sqrt(iv.mpf(5))
    return (iv.sqrt(10 - 2 * r5) - 2) / (r5 - 1)


KAPPA = float(mpmath.mpf(kappa().mid))


def series() -> Periodic:
    return Periodic(Q, 1, np.array([0.0, 1.0, KAPPA, -KAPPA, -1.0]))


def enclosure() -> argument.Series:
    k = iv.mpc(kappa())
    return argument.Series(Q, ((1, iv.mpc(1)), (2, k), (3, -k), (4, iv.mpc(-1))))


def mp_f(s) -> mpmath.mpc:
    with mpmath.workdps(30):
        k = (mpmath.sqrt(10 - 2 * mpmath.sqrt(5)) - 2) / (mpmath.sqrt(5) - 1)
        return mpmath.dirichlet(s, [0, 1, k, -k, -1])


def refine(z: complex) -> complex:
    with mpmath.workdps(30):
        return complex(mpmath.findroot(mp_f, mpmath.mpc(z.real, z.imag)))


def mirror(z: complex) -> complex:
    return complex(1 - z.real, z.imag)


def completed(s) -> mpmath.mpc:
    return (Q / mpmath.pi) ** ((s + 1) / 2) * mpmath.gamma((s + 1) / 2) * mp_f(s)


def windows(certs: list[turing.Certificate]) -> list[tuple[float, float]]:
    out = []
    for i in range(1, len(certs)):
        if math.floor(certs[i].excess) > math.floor(certs[i - 1].excess):
            lo, hi = certs[i - 1].t0, certs[min(i + 1, len(certs) - 1)].t0
            if out and lo <= out[-1][1]:
                lo = out.pop()[0]
            out.append((lo, hi))
    return out
