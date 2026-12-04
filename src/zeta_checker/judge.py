from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from zeta_checker import hatches

OKAY = "Your solution is okay!"
ACCEPT = "accept"
TAIL = 4000
KERNELS = {
    "lean": ("Lean default kernel accepts", "Lean default kernel rejects"),
    "nanoda": ("Nanoda kernel accepts", "Nanoda kernel rejected"),
}


@dataclass(frozen=True)
class Case:
    suite: str
    config: str
    solution: str
    expect: str


@dataclass(frozen=True)
class Outcome:
    case: Case
    accepted: bool
    reason: str
    matched: bool
    seconds: float
    hatches: tuple[str, ...]
    kernels: dict[str, bool]
    tail: str


def load(path: Path) -> list[Case]:
    spec = json.loads(path.read_text(encoding="utf-8"))
    return [
        Case(s["name"], s["config"], c["solution"], c["expect"])
        for s in spec["suites"]
        for c in s["cases"]
    ]


def reason(output: str) -> str:
    lines = [ln.strip() for ln in output.splitlines() if ln.strip()]
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].startswith("uncaught exception:"):
            head = lines[i].removeprefix("uncaught exception:").strip()
            return " ".join([head, *lines[i + 1 :]])[:400]
    return lines[-1] if lines else ""


def kernels(output: str) -> dict[str, bool]:
    out = {}
    for name, (yes, no) in KERNELS.items():
        if yes in output:
            out[name] = True
        elif no in output:
            out[name] = False
    return out


def verdict(case: Case, code: int, output: str) -> tuple[bool, bool]:
    accepted = code == 0 and OKAY in output
    if len(set(kernels(output).values())) > 1:
        return accepted, False
    if case.expect == ACCEPT:
        return accepted, accepted
    return accepted, not accepted and case.expect in output


def with_nanoda(root: Path, config: str) -> Path:
    src = root / config
    spec = json.loads(src.read_text(encoding="utf-8"))
    spec["enable_nanoda"] = True
    dst = src.with_name(f".nanoda-{src.name}")
    dst.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    return dst


def run(
    cases_file: Path,
    root: Path,
    command: list[str],
    suites: list[str] | None = None,
    nanoda: bool = False,
    timeout: float = 3600,
) -> list[Outcome]:
    cases = [c for c in load(cases_file) if suites is None or c.suite in suites]
    if suites is not None and {c.suite for c in cases} != set(suites):
        raise KeyError(f"unknown suite in {sorted(suites)}")
    target = root / "Solution.lean"
    if target.exists():
        raise FileExistsError(f"{target} exists; the judge writes its own")
    configs = {c.config: root / c.config for c in cases}
    written: list[Path] = []
    out = []
    try:
        if nanoda:
            for k in configs:
                configs[k] = with_nanoda(root, k)
                written.append(configs[k])
        for case in cases:
            src = (cases_file.parent / case.solution).read_text(encoding="utf-8")
            target.write_text(src, encoding="utf-8")
            t0 = time.perf_counter()
            proc = subprocess.run(
                [*command, configs[case.config].relative_to(root).as_posix()],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
            dt = time.perf_counter() - t0
            text = proc.stdout + proc.stderr
            accepted, matched = verdict(case, proc.returncode, text)
            hits = sorted({h.rule for h in hatches.scan_source(src, case.solution)})
            out.append(
                Outcome(
                    case,
                    accepted,
                    reason(text),
                    matched,
                    dt,
                    tuple(hits),
                    kernels(text),
                    text[-TAIL:],
                )
            )
    finally:
        target.unlink(missing_ok=True)
        for p in written:
            p.unlink()
    return out
