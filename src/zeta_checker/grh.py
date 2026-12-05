from __future__ import annotations

import math
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass

from zeta_checker import chars, lfunc

ITERS = 6


@dataclass(frozen=True)
class Check:
    label: str
    q: int
    a: int
    order: int
    eps: tuple[float, float]
    offset: int
    T: float
    count: int
    excess: float
    S: float
    first: tuple[float, float]
    central: float
    seconds: float

    @property
    def certified(self) -> bool:
        return 0 <= self.excess < 1

    def row(self) -> dict:
        return asdict(self) | {"certified": self.certified}


def check(chi: chars.Dirichlet, T: float, iters: int = ITERS) -> Check:
    start = time.perf_counter()
    L = chi.series()
    run, certs = lfunc.count_zeros(L, T, iters=iters)
    cert = certs[0]
    return Check(
        chi.label,
        chi.q,
        chi.a,
        chi.order,
        (chi.eps.real, chi.eps.imag),
        L.offset,
        T,
        cert.count,
        cert.excess,
        cert.count - float(L.theta(T)) / math.pi - L.offset,
        (float(run.lo[0]), float(run.hi[0])),
        abs(complex(L.mp_L(0.5))),
        time.perf_counter() - start,
    )


def _check(job) -> Check:
    return check(*job)


def sweep(qmax: int, T: float, workers: int = 1, qmin: int = 3, iters: int = ITERS):
    todo = [c for q in range(qmax, qmin - 1, -1) for c in chars.primitive(q)]
    jobs = [(c, T, iters) for c in todo]
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            yield from ex.map(_check, jobs)
    else:
        yield from map(_check, jobs)
