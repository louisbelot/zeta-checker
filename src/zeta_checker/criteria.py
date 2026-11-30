from __future__ import annotations

import math
from dataclasses import dataclass

import mpmath
import numpy as np

EULER = float(mpmath.euler)
LANDREAU_RICHARD = 2 + EULER - math.log(4 * math.pi)


def sigma_table(n: int) -> list[int]:
    s = [0] * (n + 1)
    for d in range(1, n + 1):
        for m in range(d, n + 1, d):
            s[m] += d
    return s


def mobius(n: int) -> np.ndarray:
    mu = np.ones(n + 1, dtype=np.int8)
    mu[0] = 0
    composite = np.zeros(n + 1, dtype=bool)
    for p in range(2, n + 1):
        if composite[p]:
            continue
        composite[p * p :: p] = True
        mu[p::p] *= -1
        mu[p * p :: p * p] = 0
    return mu


def robin_exceptions(n: int) -> list[int]:
    s = sigma_table(n)
    c = math.exp(EULER)
    out = []
    for k in range(2, n + 1):
        bound = c * k * math.log(math.log(k))
        if abs(s[k] - bound) < 1e-9 * abs(bound):
            hit = s[k] >= mpmath.exp(mpmath.euler) * k * mpmath.log(mpmath.log(k))
        else:
            hit = s[k] >= bound
        if hit:
            out.append(k)
    return out


@dataclass(frozen=True)
class Lagarias:
    n: int
    violations: list[int]
    equal: list[int]
    tightest: int
    slack: float


def lagarias(n: int) -> Lagarias:
    s = sigma_table(n)
    h = 0.0
    violations, equal = [], []
    tightest, slack = 0, math.inf
    for k in range(1, n + 1):
        h += 1 / k
        bound = h + math.exp(h) * math.log(h)
        rel = (bound - s[k]) / bound
        if rel < 0:
            violations.append(k)
        elif rel == 0:
            equal.append(k)
        elif rel < slack:
            tightest, slack = k, rel
    return Lagarias(n, violations, equal, tightest, slack)


def vasyunin(h: int, k: int):
    return mpmath.fsum(
        mpmath.frac(mpmath.mpf(a * h) / k) * mpmath.cot(mpmath.pi * a / k) for a in range(1, k)
    )


def gram(h: int, k: int):
    d = math.gcd(h, k)
    h, k = h // d, k // d
    c = (mpmath.log(2 * mpmath.pi) - mpmath.euler) / 2 * (mpmath.mpf(1) / h + mpmath.mpf(1) / k)
    c += mpmath.mpf(k - h) / (2 * h * k) * mpmath.log(mpmath.mpf(h) / k)
    c -= mpmath.pi / (2 * h * k) * (vasyunin(h, k) + vasyunin(k, h))
    return c / d


def chi_dot(k: int):
    return (1 - mpmath.euler + mpmath.log(k)) / k


def baez_duarte(n: int, dps: int = 40) -> list[float]:
    with mpmath.workdps(dps):
        L, y, out = [], [], []
        dist = mpmath.mpf(1)
        for i in range(n):
            row = []
            for j in range(i):
                dot = mpmath.fsum(row[t] * L[j][t] for t in range(j))
                row.append((gram(i + 1, j + 1) - dot) / L[j][j])
            diag = gram(i + 1, i + 1) - mpmath.fsum(a * a for a in row)
            if diag <= 0:
                raise ValueError(f"Gram matrix not positive definite at N = {i + 1}")
            row.append(mpmath.sqrt(diag))
            L.append(row)
            dot = mpmath.fsum(row[t] * y[t] for t in range(i))
            y.append((chi_dot(i + 1) - dot) / row[i])
            dist -= y[i] ** 2
            out.append(float(dist))
    return out


def vasyunin_table(n: int) -> np.ndarray:
    V = np.zeros((n + 1, n + 1))
    h = np.arange(1, n + 1)
    for k in range(2, n + 1):
        a = np.arange(1, k)
        w = (np.outer(np.arange(k), a) % k / k) @ (1 / np.tan(np.pi * a / k))
        V[1:, k] = w[h % k]
    return V


def gram_matrix(n: int) -> np.ndarray:
    V = vasyunin_table(n)
    h = np.arange(1, n + 1)[:, None]
    k = h.T
    d = np.gcd(h, k)
    h, k = h // d, k // d
    c = (math.log(2 * math.pi) - EULER) / 2 * (1 / h + 1 / k)
    c += (k - h) / (2 * h * k) * np.log(h / k)
    c -= np.pi / (2 * h * k) * (V[h, k] + V[k, h])
    return c / d


def baez_duarte_float(n: int, G: np.ndarray | None = None) -> np.ndarray:
    k = np.arange(1, n + 1)
    L = np.linalg.cholesky(gram_matrix(n) if G is None else G[:n, :n])
    y = np.linalg.solve(L, (1 - EULER + np.log(k)) / k)
    return 1 - np.cumsum(y**2)


def bcf_coefficients(N: int) -> np.ndarray:
    k = np.arange(1, N + 1)
    return -mobius(N)[1:] * (1 - np.log(k) / math.log(N))


def distance(c: np.ndarray, G: np.ndarray) -> float:
    n = len(c)
    b = (1 - EULER + np.log(np.arange(1, n + 1))) / np.arange(1, n + 1)
    return float(1 - 2 * c @ b + c @ G[:n, :n] @ c)


def _prefix_forms(G: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    low = np.tril(G, -1)
    return np.cumsum(u * (low @ v) + v * (low @ u) + u * v * np.diag(G))


def baez_duarte_bcf(n: int, G: np.ndarray | None = None) -> np.ndarray:
    G = gram_matrix(n) if G is None else G[:n, :n]
    k = np.arange(1, n + 1)
    mu = mobius(n)[1:].astype(float)
    a, beta = -mu, mu * np.log(k)
    b = (1 - EULER + np.log(k)) / k
    L = np.log(k[1:])
    A, B = np.cumsum(a * b)[1:], np.cumsum(beta * b)[1:]
    Qaa, Qab, Qbb = (_prefix_forms(G, u, v)[1:] for u, v in ((a, a), (a, beta), (beta, beta)))
    return 1 - 2 * (A + B / L) + Qaa + 2 * Qab / L + Qbb / L**2


def log_fit(d: np.ndarray, lo: int) -> tuple[float, float]:
    N = np.arange(2, len(d) + 2)
    L = np.log(N[N >= lo])
    X = np.stack([np.ones_like(L), 1 / L], 1)
    (C, c), *_ = np.linalg.lstsq(X, d[N >= lo] * L, rcond=None)
    return float(C), float(c)
