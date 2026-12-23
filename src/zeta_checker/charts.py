from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from zeta_checker import multirace as mr  # noqa: E402
from zeta_checker.criteria import LANDREAU_RICHARD  # noqa: E402


def baez_duarte(d, path: Path) -> None:
    n = np.arange(1, len(d) + 1)
    y = np.asarray(d) * np.log(n)
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.plot(n[1:], y[1:], lw=1, color="#1f5fa8")
    ax.axhline(LANDREAU_RICHARD, color="#c0392b", lw=1, ls="--")
    ax.annotate(
        rf"$2 + \gamma - \log 4\pi = {LANDREAU_RICHARD:.5f}$",
        (5, LANDREAU_RICHARD),
        xytext=(6, -16),
        textcoords="offset points",
        ha="left",
        color="#c0392b",
    )
    ax.set_xscale("log")
    ax.set_xlim(5, len(d))
    ax.set_ylim(0.04, 0.058)
    ax.set_xlabel("N")
    ax.set_ylabel(r"$d_N^2 \log N$")
    ax.set_title(f"Nyman-Beurling-Baez-Duarte distance, N up to {len(d)}")
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def bcf(d, v, fit, path: Path) -> None:
    C, c, lo = fit
    n = np.arange(1, len(d) + 1)
    m = np.arange(2, len(d) + 1)
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.plot(n[1:], d[1:] * np.log(n[1:]), lw=1, color="#1f5fa8", label="least squares")
    ax.plot(m, v * np.log(m), lw=0.8, color="#d35400", label="Bettin-Conrey-Farmer")
    f = np.geomspace(10, len(d), 200)
    ax.plot(
        f,
        C + c / np.log(f),
        lw=1.4,
        ls=(0, (1.5, 2)),
        color="#111111",
        label=rf"fit ${C:.4f} + {c:.2f}/\log N$, $N \geq {lo}$",
    )
    ax.axhline(
        LANDREAU_RICHARD,
        color="#c0392b",
        lw=1,
        ls="--",
        label=rf"$2 + \gamma - \log 4\pi = {LANDREAU_RICHARD:.5f}$",
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(2, len(d))
    ax.set_xlabel("N")
    ax.set_ylabel(r"$d_N^2 \log N$")
    ax.set_title("Baez-Duarte distance: optimal coefficients against the BCF mollifier")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def colossal(scan, path: Path) -> None:
    from zeta_checker.colossal import RAMANUJAN

    x, y = np.array(scan.curve).T
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.plot(x, y, lw=1.2, color="#1f5fa8")
    ax.axhline(RAMANUJAN, color="#c0392b", lw=1, ls="--")
    ax.annotate(
        rf"$e^\gamma(2\sqrt{{2}} - 4 - \gamma + \log 4\pi) = {RAMANUJAN:.4f}$",
        (x[-1], RAMANUJAN),
        xytext=(-6, -16),
        textcoords="offset points",
        ha="right",
        color="#c0392b",
    )
    ax.set_xscale("log")
    ax.set_xlim(x[0], x[-1])
    ax.set_xlabel(r"$\log N$")
    ax.set_ylabel(r"$(e^\gamma \log\log N - \sigma(N)/N)\,\sqrt{\log N}$")
    ax.set_title(f"Robin's inequality on {scan.count:,} colossally abundant numbers")
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def debruijn(ts, paths, path: Path) -> None:
    x = np.array([[float(v) for v in row] for row in paths])
    x -= x[list(ts).index(0)]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.axvspan(0, 0.2, color="#f2d7d5", lw=0)
    ax.annotate(
        r"$0 \leq \Lambda \leq 0.2$",
        (0.1, 0.97),
        xycoords=("data", "axes fraction"),
        ha="center",
        va="top",
        color="#c0392b",
    )
    gap = 0.045 * (x.max() - x.min())
    order = np.argsort(x[-1])
    spots = x[-1][order].copy()
    for i in range(1, len(spots)):
        spots[i] = max(spots[i], spots[i - 1] + gap)
    spots -= max(0.0, spots[-1] - x.max())
    for k, y in zip(order, spots, strict=True):
        ax.plot(ts, x[:, k], lw=1.2, color="#1f5fa8")
        ax.annotate(
            rf"$x_{k + 1}$", (ts[-1], y), xytext=(4, 0), textcoords="offset points", va="center"
        )
    ax.set_xlim(ts[0], ts[-1])
    ax.set_xlabel("t")
    ax.set_ylabel(r"$x_k(t) - x_k(0)$")
    ax.set_title(r"Real zeros of $H_t$, displacement from $x_k(0) = 2\gamma_k$")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def riesz(scan, zs, path: Path, xmin: float = 1e4) -> None:
    from zeta_checker import riesz as rz

    ar, ah = rz.amplitudes(zs)
    keep = scan.x >= xmin
    xs = np.geomspace(xmin, scan.x[-1], 600)
    rw = np.array([float(rz.riesz_explicit(x, zs)) for x in xs]) / xs**0.25
    hw = np.array([float(rz.hardy_littlewood_explicit(x, zs)) for x in xs]) * xs**0.25
    px = scan.x[keep]
    rv = np.array([v.value for v in scan.riesz])[keep] / px**0.25
    hv = np.array([v.value for v in scan.hl])[keep] * px**0.25
    fig, (top, bot) = plt.subplots(2, 1, figsize=(8, 6.4), dpi=150, sharex=True)
    panels = (
        (top, rw, rv, ar, r"$\mathrm{Riesz}(x)\,/\,x^{1/4}$"),
        (bot, hw, hv, ah, r"$\mathrm{HL}(x)\,x^{1/4}$"),
    )
    for ax, wave, pts, a, label in panels:
        ax.plot(xs, wave, lw=1, color="#1f5fa8", label=f"explicit formula, {len(zs)} zeros")
        ax.plot(px, pts, "o", ms=2.5, color="#c0392b", label="Moebius sum")
        for s in (1, -1):
            ax.axhline(s * a, color="#7f8c8d", lw=0.8, ls="--")
        lo, hi = min(wave.min(), -a), max(wave.max(), a)
        ax.set_ylim(lo - 0.15 * (hi - lo), hi + 0.35 * (hi - lo))
        ax.set_ylabel(label)
        ax.grid(alpha=0.3, which="both")
    top.legend(loc="upper right", fontsize=8)
    bot.set_xscale("log")
    bot.set_xlim(xmin, scan.x[-1])
    bot.set_xlabel("x")
    top.set_title(
        r"Riesz and Hardy-Littlewood functions, dashed: $\pm\sum_\rho |\Gamma/\zeta'(\rho)|$"
    )
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def bounds(scan, path: Path) -> None:
    labels = {
        "psi": r"$|\psi(x) - x|$",
        "theta": r"$|\theta(x) - x|$",
        "pi": r"$|\pi(x) - \mathrm{li}(x)|$",
    }
    labels["psi-buthe"] = labels["psi"] + r" vs $0.94\sqrt{x}$"
    colors = {"psi": "#1f5fa8", "theta": "#2e8b57", "pi": "#c0392b", "psi-buthe": "#8e6bb8"}
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    for name, track in scan.tracks.items():
        x, y = np.array(track.curve()).T
        ax.step(x, y, where="pre", lw=1.2, color=colors[name], label=labels[name])
    ax.axhline(1, color="0.3", lw=1, ls="--")
    ax.set_xscale("log")
    ax.set_ylim(0, 1.3)
    ax.set_xlim(10, scan.limit)
    ax.set_xlabel("$x$")
    ax.set_ylabel("largest ratio to the bound in the bin")
    top = f"$10^{{{math.log10(scan.limit):.3g}}}$"
    ax.set_title(f"Explicit prime bounds, every $x$ from the stated threshold to {top}")
    ax.legend(loc="upper right", ncol=2, frameon=False)
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def turing(g, S, T: float, path: Path) -> None:
    from zeta_checker.zeros import trudgian

    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.plot(g, S, ".", ms=1, color="#1f5fa8", label=r"$S(\gamma_k^+)$")
    ax.plot(g, S - 1, ".", ms=1, color="#7fa7d4", label=r"$S(\gamma_k^-)$")
    t = np.linspace(3.0, T, 400)
    b = np.array([float(trudgian(x)) for x in t])
    ax.plot(t, b, color="#c0392b", lw=1.2, label="Trudgian's bound on $|S(t)|$")
    ax.plot(t, -b, color="#c0392b", lw=1.2)
    ax.axhline(0, color="0.3", lw=0.8)
    ax.set_xlim(0, T)
    ax.set_ylim(-b.max() * 1.15, b.max() * 1.4)
    ax.set_xlabel("t")
    ax.set_ylabel(r"$S(t) = N(t) - \theta(t)/\pi - 1$")
    ax.set_title(f"All {len(g):,} zeros up to height {T:,.0f}, certified by Turing's method")
    ax.legend(loc="upper right", ncol=3, frameon=False, markerscale=6)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def explicit(x, psi0, curves, chk, path: Path) -> None:
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7.2), dpi=150)
    a1.plot(x, psi0, color="0.15", lw=1.4, label=r"$\psi_0(x)$")
    colors = ["#e3a33b", "#2e8b57", "#1f5fa8"]
    for (m, y), c in zip(curves.items(), colors, strict=True):
        a1.plot(x, y, color=c, lw=0.9, label=f"{m:,} zeros")
    a1.set_xlim(x[0], x[-1])
    a1.set_xlabel("$x$")
    a1.set_ylabel(r"$\psi_0(x)$")
    a1.set_title(
        r"$x - \sum_\rho x^\rho/\rho - \log 2\pi - \frac{1}{2}\log(1 - x^{-2})$, truncated"
    )
    a1.legend(loc="upper left", frameon=False)
    a1.grid(alpha=0.3)
    bound = 2 * chk.x**1.5 * chk.tail
    a2.plot(chk.x, np.abs(chk.residual), color="#1f5fa8", lw=0.8, label="|residual|")
    a2.plot(chk.x, bound, color="#c0392b", lw=1.2, label="tail bound, RH above the height")
    a2.plot(chk.x, chk.allowance, color="0.5", lw=1, ls="--", label="float and bracket allowance")
    a2.set_xscale("log")
    a2.set_yscale("log")
    a2.set_xlim(chk.x[0], chk.x[-1])
    a2.set_xlabel("$x$")
    a2.set_ylabel("absolute error")
    a2.set_title(rf"$\psi_1(x) = \int_0^x \psi$ against its formula with {chk.count:,} zeros")
    a2.legend(loc="upper left", frameon=False)
    a2.grid(alpha=0.3, which="both")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def sharp(scan, path: Path) -> None:
    from zeta_checker.sharp import DUSART_THETA

    fig, axes = plt.subplots(1, 3, figsize=(12, 4), dpi=150)
    for ax, k in zip(axes, (1, 2, 3), strict=True):
        rows = [(x0, eta) for kk, eta, x0 in DUSART_THETA if kk == k]
        ck = scan.checks[f"theta-eta{k}-{rows[0][1]:g}"]
        x, y = np.array(ck.curve()).T
        ax.step(x, y, where="post", lw=1.3, color="#1f5fa8", label="largest value from $x$ on")
        px, py = np.array([(x0, eta) for x0, eta in rows if x0 <= scan.limit]).T
        ax.plot(px, py, "o", ms=5, color="#c0392b", label=r"Dusart's $(x_k, \eta_k)$")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(2, scan.limit)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
        ax.set_xlabel("$x$")
        ax.set_title(rf"$|\theta(x) - x| \, \log^{k} x \, / \, x$")
        ax.grid(alpha=0.3, which="both")
    axes[0].legend(loc="lower left", frameon=False)
    top = f"$10^{{{math.log10(scan.limit):.3g}}}$"
    fig.suptitle(rf"Dusart's bounds on $\theta$ against every $x$ up to {top}")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def nicolas(scan, path: Path) -> None:
    from zeta_checker.nicolas import LIMSUP

    x, lo, hi = np.array([r for r in scan.curve() if r[0] >= 5]).T
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.fill_between(x, lo, hi, step="post", color="#1f5fa8", alpha=0.35, lw=0)
    ax.step(x, hi, where="post", lw=1.1, color="#1f5fa8", label=r"$c(N_k)$, range per bin")
    ax.axhline(LIMSUP, color="#c0392b", lw=1.2, ls="--", label=r"$e^\gamma(2+\beta)$")
    ax.set_xscale("log")
    ax.set_xlim(5, scan.limit)
    ax.set_xlabel("largest prime $p$ in the primorial $N_k$")
    ax.set_ylabel(r"$(N_k/\varphi(N_k) - e^\gamma \log\log N_k)\sqrt{\log N_k}$")
    top = f"$10^{{{math.log10(scan.limit):.3g}}}$"
    ax.set_title(rf"Nicolas's inequality at every primorial with $p \leq$ {top}")
    ax.legend(loc="lower left", frameon=False)
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def bias(x, exact, dense, curves, y, sums, path: Path) -> None:
    from zeta_checker.bias import BAYS_HUDSON

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7.8), dpi=150)
    for m, e in curves.items():
        a1.plot(dense, e, color="#1f5fa8", lw=0.7, label=f"Riemann's formula, {m:,} zeros")
    a1.plot(x, exact, "o", ms=3.5, color="0.1", label="exact (Lucy's prime count)")
    a1.axhline(-1, color="0.45", lw=0.9, ls="--", label="mean $-1$ under RH")
    a1.axhline(0, color="#c0392b", lw=0.9)
    a1.set_xscale("log")
    a1.set_xlim(dense[0], dense[-1])
    a1.set_ylim(-3.2, 0.3)
    a1.set_xlabel("$x$")
    a1.set_ylabel(r"$(\pi(x) - \mathrm{li}(x)) \log x / \sqrt{x}$")
    a1.set_title(r"Chebyshev's bias: $\pi(x) < \mathrm{li}(x)$ up to $10^{10}$")
    a1.legend(loc="lower right", frameon=False, fontsize=8)
    a1.grid(alpha=0.3, which="major")
    colors = ["#e3a33b", "#7f8c8d", "#1f5fa8"]
    for (m, s), c in zip(sums.items(), colors, strict=False):
        a2.plot(y, s, color=c, lw=0.8, label=f"{m:,} zeros")
    a2.axhline(0, color="#c0392b", lw=0.9)
    a2.axvline(BAYS_HUDSON, color="0.45", lw=0.8, ls="--")
    a2.set_xlim(y[0], y[-1])
    a2.ticklabel_format(axis="x", useOffset=False)
    a2.set_xlabel(r"$\log x$")
    a2.set_ylabel(r"$-1 - \sum_{|\gamma| \leq T} x^{i\gamma}/\rho$")
    a2.legend(loc="lower center", frameon=False, fontsize=8)
    a2.grid(alpha=0.3)
    top = list(sums.values())[-1]
    c = y[np.argmax(top)]
    a2.set_title(f"Near Saouter-Demichel's log x = 727.951336 (dashed); inset: {c:.6f} ± 8e-4")
    zoom = a2.inset_axes([0.06, 0.6, 0.26, 0.34])
    sel = np.abs(y - c) < 8e-4
    for s, col in zip(sums.values(), colors, strict=False):
        zoom.plot(y[sel] - c, s[sel], color=col, lw=0.9)
    zoom.axhline(0, color="#c0392b", lw=0.9)
    zoom.set_xlim(-8e-4, 8e-4)
    zoom.set_xticks([-8e-4, -4e-4, 0, 4e-4, 8e-4], ["-8e-4", "-4e-4", "0", "4e-4", "8e-4"])
    zoom.set_ylim(-0.08, 0.02)
    zoom.tick_params(labelsize=6)
    zoom.grid(alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def race_region(q, a, b, edges, low, high, first, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    x = edges / 1e9
    ax.fill_between(
        x[:-1], low, high, step="post", color="0.25", lw=0.4, label="min and max per bin"
    )
    ax.fill_between(
        x[:-1],
        np.minimum(low, 0),
        0,
        step="post",
        color="#c0392b",
        alpha=0.6,
        lw=0,
        label=f"class {a} ahead",
    )
    ax.axhline(0, color="#c0392b", lw=0.8)
    ax.axvline(first / 1e9, color="#1f5fa8", lw=0.8, ls="--", label=f"first change, {first:,}")
    ax.set_xlim(x[0], x[-1])
    ax.set_ylim(min(low.min(), 0) * 1.1, max(high.max(), 1) * 1.3)
    ax.set_xlabel(r"$x / 10^9$")
    ax.set_ylabel(rf"$\pi(x;{q},{b}) - \pi(x;{q},{a})$")
    ax.set_title(f"The first stretch where primes {a} mod {q} lead")
    ax.legend(loc="upper right", frameon=False, fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def race(q, a, b, x, e, pred, k, u, pdf, delta, path: Path) -> None:
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7.4), dpi=150)
    a1.plot(
        x,
        pred,
        color="#1f5fa8",
        lw=0.7,
        label=rf"$1 + 2\,\mathrm{{Re}} \sum x^{{i\gamma}}/\rho$, {k:,} zeros",
    )
    a1.plot(x, e, color="0.1", lw=0.8, label="exact (segmented sieve)")
    a1.axhline(1, color="0.45", lw=0.9, ls="--", label="mean 1 under GRH")
    a1.axhline(0, color="#c0392b", lw=0.9)
    a1.set_xscale("log")
    a1.set_xlim(x[0], x[-1])
    a1.set_xlabel("$x$")
    a1.set_ylabel(rf"$(\pi(x;{q},{b}) - \pi(x;{q},{a})) \log x / \sqrt{{x}}$")
    a1.set_title(f"The prime race mod {q}: class {a} leads only where the curve dips below 0")
    a1.set_ylim(-0.6, 3.1)
    a1.legend(loc="upper center", ncol=3, frameon=False, fontsize=8)
    a1.grid(alpha=0.3, which="major")
    a2.hist(
        e,
        bins=80,
        range=(u[0], u[-1]),
        density=True,
        color="0.75",
        label=r"exact, uniform in $\log x$",
    )
    a2.plot(u, pdf, color="#1f5fa8", lw=1.2, label="Rubinstein-Sarnak law from the zeros")
    neg = u <= 0
    a2.fill_between(
        u[neg], pdf[neg], color="#c0392b", alpha=0.5, lw=0, label=f"mass below 0: {1 - delta:.6f}"
    )
    a2.axvline(0, color="#c0392b", lw=0.9)
    a2.set_xlim(u[0], u[-1])
    a2.set_xlabel("$E(x)$")
    a2.set_ylabel("density")
    a2.set_title(rf"$\delta({q};{b},{a}) = {delta:.6f}$ under GRH and LI")
    a2.legend(loc="upper right", frameon=False, fontsize=8)
    a2.grid(alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def dh(certs, control, heights, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.4), dpi=150)
    t = [c.t0 for c in certs]
    ax.step(
        t,
        [c.excess for c in certs],
        where="post",
        color="#c0392b",
        lw=1.2,
        label="Davenport-Heilbronn $f(s)$",
    )
    ax.step(
        [c.t0 for c in control],
        [c.excess for c in control],
        where="post",
        color="#1f5fa8",
        lw=1.2,
        label=r"$L(s, \chi)$, $\chi$ mod 5 with $\chi(2) = i$",
    )
    for k, h in enumerate(heights):
        ax.axvline(h, color="0.45", lw=0.8, ls="--", label="zero off the line" if k == 0 else None)
    ax.axhline(1, color="0.1", lw=0.8)
    ax.set_xlim(t[0], t[-1])
    ax.set_ylim(-0.3, max(c.excess for c in certs) + 0.7)
    ax.set_xlabel("$t_0$")
    ax.set_ylabel("Turing excess")
    ax.set_title("Turing's method certifies a count only while the excess stays below 1")
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def classno(rows, path: Path) -> None:
    from zeta_checker.classno import WATKINS

    neg = [c for c in rows if c.d < 0]
    pos = [c for c in rows if c.d > 0]
    top = max(abs(c.d) for c in rows)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7.4), dpi=150)
    D = np.array([-c.d for c in neg])
    h = np.array([c.h for c in neg])
    a1.scatter(D, h, s=0.4, color="0.55", lw=0, rasterized=True, label="h(d) from reduced forms")
    x = np.geomspace(3, top, 200)
    a1.plot(x, np.sqrt(x) / math.pi, color="#1f5fa8", lw=1, label=r"$\sqrt{|d|}/\pi$  ($L(1)=1$)")
    far = [(d, k) for k, (_, d) in WATKINS.items() if d <= top]
    a1.scatter(
        [d for d, _ in far],
        [k for _, k in far],
        s=14,
        color="#c0392b",
        zorder=3,
        label=f"largest |d| with h = k, Watkins 2004 ({len(far)} values)",
    )
    a1.set_xscale("log")
    a1.set_yscale("log")
    a1.set_xlim(3, top)
    a1.set_xlabel("$|d|$")
    a1.set_ylabel("$h(d)$")
    a1.set_title(
        rf"Imaginary quadratic fields, $|d| \leq$ {top:,}: $h = w\sqrt{{|d|}}\,L(1,\chi_d)/2\pi$"
    )
    a1.legend(loc="upper left", frameon=False, fontsize=8)
    a1.grid(alpha=0.3, which="major")
    bins = np.linspace(0, 6, 121)
    a2.hist([c.L1 for c in neg], bins=bins, histtype="step", color="#c0392b", label="d < 0")
    a2.hist([c.L1 for c in pos], bins=bins, histtype="step", color="#1f5fa8", label="d > 0")
    a2.set_xlim(0, 6)
    a2.set_xlabel(r"$L(1, \chi_d)$, Euler-Maclaurin")
    a2.set_ylabel("discriminants per bin")
    a2.set_title(f"{len(neg):,} negative and {len(pos):,} positive fundamental discriminants")
    a2.legend(loc="upper right", frameon=False, fontsize=8)
    a2.grid(alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def lowzeros(rows, edges, seen, path: Path) -> None:
    from matplotlib.ticker import NullFormatter

    from zeta_checker.lowzeros import FEJER2_FLAT, FEJER2_USP, W, extrapolate, means

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7.4), dpi=150)
    x = np.linspace(0, edges[-1], 600)
    a1.stairs(seen, edges, color="0.35", lw=1, label=rf"{len(rows):,} characters $\chi_d$")
    a1.plot(x, W(x), color="#1f5fa8", lw=1.2, label=r"USp: $1 - \sin(2\pi x)/2\pi x$")
    a1.axhline(1, color="0.5", lw=0.9, ls="--", label="no repulsion")
    a1.set_xlim(0, edges[-1])
    a1.set_ylim(0, max(1.6, 1.08 * seen.max()))
    a1.set_xlabel(r"unfolded height $x = \theta(\gamma)/\pi$")
    a1.set_ylabel("zeros per character per unit x")
    a1.set_title("Zeros repel x = 0; past it they sit between Gram points (integer x)")
    a1.legend(loc="upper right", frameon=False, fontsize=8, ncol=3)
    a1.grid(alpha=0.3)
    lo = min(abs(r.d) for r in rows)
    hi = max(abs(r.d) for r in rows) + 1
    for sign, color, name in ((-1, "#c0392b", "d < 0"), (1, "#1f5fa8", "d > 0")):
        pts = means(rows, lo, hi, sign)
        xs, ys, es = ([p[i] for p in pts] for i in range(3))
        a2.errorbar(xs, ys, es, color=color, marker="o", ms=3, lw=0, elinewidth=1, capsize=2)
        A, B, eA = extrapolate(pts)
        u = np.geomspace(xs[0], xs[-1], 100)
        a2.plot(
            u,
            A + B / np.log(u),
            color=color,
            lw=1,
            label=f"{name}: fit A + B/log|d|, A = {A:.3f} ± {eA:.3f}",
        )
    a2.axhline(FEJER2_USP, color="#1f5fa8", lw=0.9, ls=":", label=f"USp limit {FEJER2_USP:.4f}")
    a2.axhline(FEJER2_FLAT, color="0.5", lw=0.9, ls="--", label=f"no repulsion {FEJER2_FLAT:.4f}")
    a2.set_xscale("log")
    a2.set_ylim(0, 0.95)
    a2.set_xlim(0.9 * lo, 1.2 * hi)
    a2.xaxis.set_minor_formatter(NullFormatter())
    a2.set_xlabel("$|d|$ (dyadic bins)")
    a2.set_ylabel(r"mean of $\sum_\gamma \phi(x_\gamma)$, $\phi = \mathrm{sinc}^4$")
    a2.set_title("One-level density with a test function: the family average against the limits")
    a2.legend(loc="upper right", frameon=False, fontsize=8, ncol=2)
    a2.grid(alpha=0.3, which="both")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def multirace(q, four, dens, pub, scan, path: Path) -> None:
    order = sorted(four, key=lambda o: -dens[o])
    x = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=150)
    ax.bar(x, [dens[o] for o in order], color="#9ab8d8", label="density under GRH and LI")
    known = [i for i, o in enumerate(order) if o in pub]
    if known:
        ax.plot(
            known,
            [pub[order[i]] for i in known],
            "x",
            color="#1f5fa8",
            ms=6,
            label="Feuerverger-Martin 2000",
        )
    seen = [i for i, o in enumerate(order) if scan.share(o) > 0]
    ax.plot(
        seen,
        [scan.share(order[i]) for i in seen],
        "o",
        color="#c0392b",
        ms=4,
        label=f"observed: log share of [2, {scan.limit:.3g}]",
    )
    ax.set_yscale("log")
    ax.set_ylim(3e-7, 0.6)
    ax.set_xticks(x, [mr.name(o) for o in order], rotation=60, fontsize=8)
    ax.set_xlim(-0.6, len(order) - 0.4)
    ax.set_xlabel(rf"ordering $a_1 a_2 a_3 a_4$: $\pi(x;{q},a_1) > \dots > \pi(x;{q},a_4)$")
    ax.set_ylabel("logarithmic density")
    ax.set_title(f"The four-way prime race mod {q}")
    ax.legend(loc="upper right", frameon=False, fontsize=8)
    ax.grid(alpha=0.3, axis="y", which="major")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def inequity(races, errs, u, qmax: int, path: Path) -> None:
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.6), dpi=150)
    colors = {2: "#1f5fa8", 4: "#e08a1e", 8: "#c0392b", 16: "#5b8c3a"}
    for m in sorted({rc.rho for rc in races}):
        pts = [rc for rc in races if rc.rho == m]
        a1.plot(
            [rc.q for rc in pts],
            [rc.delta for rc in pts],
            "o",
            ms=3,
            color=colors.get(m, "0.4"),
            label=rf"$\rho(q) = {m}$",
        )
    a1.axhline(0.5, color="0.5", lw=0.8, ls="--")
    a1.set_xlabel("$q$")
    a1.set_ylabel(r"$\delta(q;a,1)$, $a$ a nonsquare")
    a1.set_title(rf"Every nonsquare-square race with $q \leq {qmax}$")
    a1.set_ylim(0.45, 1.02)
    a1.legend(loc="center left", frameon=False, fontsize=8)
    a1.grid(alpha=0.3)
    scale = np.array([np.sqrt(rc.V) / rc.rho for rc in races])
    marks = ("o", "s", "^", "D", "v", "P")
    for K in range(errs.shape[1]):
        y = errs[:, K] * scale
        keep = y > 0
        a2.loglog(u[keep], y[keep], marks[K % len(marks)], ms=2.5, alpha=0.7, label=f"$K = {K}$")
    grid = np.geomspace(u.min(), 1.0, 50)
    for K in range(errs.shape[1]):
        a2.loglog(grid, 0.5 * grid ** (K + 1), color="0.4", lw=0.6, ls=":")
    a2.set_xlim(u.min() * 0.8, u.max() * 1.2)
    a2.set_ylim(1e-7, 20)
    a2.set_xlabel(r"$\rho(q)^2 / V(q;a,1)$")
    a2.set_ylabel(r"$|\delta_K - \delta| \cdot \sqrt{V} / \rho$")
    a2.set_title("Fiorilli-Martin series to order $K$ (dotted: slope $K+1$)")
    a2.legend(loc="lower right", frameon=False, fontsize=8)
    a2.grid(alpha=0.3, which="major")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def lehmer(pairs, T: float, path: Path) -> None:
    g = np.array([p.lo for p in pairs])
    s = np.array([p.score for p in pairs])
    hit = s < 0.8
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7), dpi=150, sharex=True)
    a1.scatter(g[~hit], s[~hit], s=0.6, color="0.6", lw=0, rasterized=True)
    a1.scatter(g[hit], s[hit], s=3, color="#1f5fa8", lw=0, label=f"Lehmer pairs ({hit.sum()})")
    a1.axhline(0.8, color="#c0392b", lw=1, ls="--")
    a1.annotate(
        r"$\Delta^2 g = 4/5$",
        (g.max(), 0.8),
        xytext=(-4, 5),
        textcoords="offset points",
        ha="right",
        color="#c0392b",
        bbox={"fc": "white", "ec": "none", "pad": 1},
    )
    a1.set_yscale("log")
    a1.set_ylabel(r"$\Delta^2 g$")
    a1.set_title(f"Consecutive zeta zeros to height {T:,.0f}")
    a1.legend(loc="lower left", frameon=False, fontsize=8)
    a1.grid(alpha=0.3, which="major")
    b = -np.array([p.bound for p in pairs if p.lehmer])
    a2.scatter(g[hit], b, s=4, color="#1f5fa8", lw=0)
    best = int(np.argmin(b))
    a2.annotate(
        rf"$\Lambda \geq -{b[best]:.3g}$ at $\gamma = {g[hit][best]:.2f}$",
        (g[hit][best], b[best]),
        xytext=(-60, 30),
        textcoords="offset points",
        ha="right",
        va="center",
        arrowprops={"arrowstyle": "-", "color": "0.3", "lw": 0.8},
    )
    a2.set_yscale("log")
    a2.set_ylim(b.min() / 2, 1)
    a2.set_xlabel(r"$\gamma$ (lower zero of the pair)")
    a2.set_ylabel(r"$-\lambda$, the Csordas-Smith-Varga bound")
    a2.grid(alpha=0.3, which="major")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
