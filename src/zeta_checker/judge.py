from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from zeta_checker import hatches

OKAY = "Your solution is okay!"
ACCEPT = "accept"


@dataclass(frozen=True)
class Case:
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


def load(path: Path) -> tuple[str, list[Case]]:
    spec = json.loads(path.read_text(encoding="utf-8"))
    return spec["config"], [Case(c["solution"], c["expect"]) for c in spec["cases"]]


def reason(output: str) -> str:
    lines = [ln.strip() for ln in output.splitlines() if ln.strip()]
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].startswith("uncaught exception:"):
            head = lines[i].removeprefix("uncaught exception:").strip()
            return " ".join([head, *lines[i + 1 :]])[:400]
    return lines[-1] if lines else ""


def verdict(case: Case, code: int, output: str) -> tuple[bool, bool]:
    accepted = code == 0 and OKAY in output
    if case.expect == ACCEPT:
        return accepted, accepted
    return accepted, not accepted and case.expect in output


def run(cases_file: Path, root: Path, command: list[str], timeout: float = 3600) -> list[Outcome]:
    config, cases = load(cases_file)
    target = root / "Solution.lean"
    if target.exists():
        raise FileExistsError(f"{target} exists; the judge writes its own")
    out = []
    try:
        for case in cases:
            src = (cases_file.parent / case.solution).read_text(encoding="utf-8")
            target.write_text(src, encoding="utf-8")
            t0 = time.perf_counter()
            proc = subprocess.run(
                [*command, config],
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
            out.append(Outcome(case, accepted, reason(text), matched, dt, tuple(hits)))
    finally:
        target.unlink(missing_ok=True)
    return out
