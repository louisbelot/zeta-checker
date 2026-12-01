from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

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
