from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from zeta_checker import race as racemod


def rounded(xs, digits: int) -> list[float]:
    return [round(float(x), digits) for x in xs]


def thin(xs: list, n: int) -> list:
    if len(xs) <= n:
        return list(xs)
    step = (len(xs) - 1) / (n - 1)
    return [xs[round(i * step)] for i in range(n)]


def offset(x, E, pred) -> list[float]:
    L = np.log(np.asarray(x, dtype=float))
    A = np.column_stack([1 / L, np.ones_like(L)])
    c, *_ = np.linalg.lstsq(A, np.asarray(E) - np.asarray(pred), rcond=None)
    return [round(float(c[0]), 3), round(float(c[1]), 4)]


def race(body: dict, law_points: int = 401) -> dict:
    regions = [tuple(r) for r in body["regions"]]
    longest = max(regions, key=lambda r: r[1] - r[0]) if regions else None
    cert = body["certificate"]
    return {
        "q": body["q"],
        "a": body["a"],
        "b": body["b"],
        "limit": body["limit"],
        "counts": body["counts"],
        "density": body["density"],
        "log_density": body["log_density"],
        "variance": body["variance"],
        "zeros": len(body["zeros"]),
        "height": cert["t0"],
        "excess": round(cert["excess"], 4),
        "seconds": round(body["seconds"], 1),
        "workers": body["workers"],
        "regions": len(regions),
        "below": body["below"],
        "ties": body["ties"],
        "first": [regions[0][0], body["ranks"][0]] if regions else None,
        "longest": [longest[0], longest[1] - 1] if longest else None,
        "clusters": [[s, e - 1, n, size] for s, e, n, size in racemod.clusters(regions)],
        "e_top": body["e_top"],
        "e_bottom": body["e_bottom"],
        "offset": offset(body["curve"]["x"], body["curve"]["E"], body["curve"]["pred"]),
        "curve": {
            "x": [int(x) for x in body["curve"]["x"]],
            "E": rounded(body["curve"]["E"], 4),
            "pred": rounded(body["curve"]["pred"], 4),
        },
        "law": {
            "u": rounded(thin(body["law"]["u"], law_points), 4),
            "pdf": rounded(thin(body["law"]["pdf"], law_points), 5),
        },
    }


def inequity(body: dict) -> dict:
    by_q = defaultdict(list)
    rho = {}
    for rc in body["races"]:
        rho[rc["q"]] = rc["rho"]
        row = [rc["a"], round(rc["V"], 6), round(rc["delta"], 7), *rounded(rc["series"], 7)]
        by_q[rc["q"]].append(row)
    return {
        "height": body["height"],
        "characters": body["characters"],
        "moduli": [{"q": q, "rho": rho[q], "races": sorted(by_q[q])} for q in sorted(by_q)],
    }


def write(path: Path, body) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(body, separators=(",", ":"), ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")
    return len(text) + 1


def build(
    out: Path,
    races: list[Path],
    ineq: Path | None,
    graph: Path | None,
    about: dict | None = None,
) -> dict[str, int]:
    sizes = {}

    def load(p: Path):
        return json.loads(p.read_text(encoding="utf-8"))

    for p in races:
        r = race(load(p))
        name = f"race{r['q']}.json"
        sizes[name] = write(out / name, r)
    if ineq is not None:
        sizes["inequity.json"] = write(out / "inequity.json", inequity(load(ineq)))
    if graph is not None:
        sizes["graph.json"] = write(out / "graph.json", load(graph) | (about or {}))
    return sizes
