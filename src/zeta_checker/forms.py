from __future__ import annotations

import difflib
from collections.abc import Iterable
from dataclasses import dataclass

from zeta_checker import statements


@dataclass(frozen=True)
class Form:
    name: str
    file: str
    relation: str
    source: str
    keys: frozenset[str]
    statement: str


def _form(name, file, relation, source, keys, statement):
    return Form(f"ZetaForms.{name}", file, relation, source, frozenset(keys), statement)


FORMS = (
    _form(
        "HalfPlane",
        "ZetaForms/RH.lean",
        "equivalent to RH",
        "functional equation",
        (),
        "∀ s : ℂ, 1 / 2 < s.re → riemannZeta s ≠ 0",
    ),
    _form(
        "GRH",
        "ZetaForms/GRH.lean",
        "implies RH",
        "standard",
        ("LFunction",),
        "∀ {N : ℕ} [NeZero N] (χ : DirichletCharacter ℂ N) (s : ℂ), "
        "χ.LFunction s = 0 → 0 < s.re → s.re < 1 → s.re = 1 / 2",
    ),
    _form(
        "GRHPrimitive",
        "ZetaForms/GRH.lean",
        "implies RH",
        "standard",
        ("LFunction", "IsPrimitive"),
        "∀ {N : ℕ} [NeZero N] (χ : DirichletCharacter ℂ N), χ.IsPrimitive → ∀ s : ℂ, "
        "χ.LFunction s = 0 → 0 < s.re → s.re < 1 → s.re = 1 / 2",
    ),
    _form(
        "GRHHalfPlane",
        "ZetaForms/GRH.lean",
        "equivalent to GRH",
        "standard",
        ("LFunction",),
        "∀ {N : ℕ} [NeZero N] (χ : DirichletCharacter ℂ N) (s : ℂ), "
        "1 / 2 < s.re → (χ ≠ 1 ∨ s ≠ 1) → χ.LFunction s ≠ 0",
    ),
    _form(
        "Robin",
        "ZetaForms/Divisors.lean",
        "equivalent to RH",
        "Robin 1984",
        ("sigma", "eulerMascheroniConstant"),
        "∀ n : ℕ, 5040 < n → (ArithmeticFunction.sigma 1 n : ℝ) < "
        "Real.exp Real.eulerMascheroniConstant * n * Real.log (Real.log n)",
    ),
    _form(
        "Lagarias",
        "ZetaForms/Divisors.lean",
        "equivalent to RH",
        "Lagarias 2002",
        ("sigma", "harmonic"),
        "∀ n : ℕ, 1 ≤ n → (ArithmeticFunction.sigma 1 n : ℝ) ≤ "
        "(harmonic n : ℝ) + Real.exp (harmonic n : ℝ) * Real.log (harmonic n : ℝ)",
    ),
    _form(
        "Nicolas",
        "ZetaForms/Primorial.lean",
        "equivalent to RH",
        "Nicolas 1983",
        ("primorial", "totient"),
        "∀ n : ℕ, 2 ≤ n → Real.exp Real.eulerMascheroniConstant * "
        "Real.log (Real.log (primorial n)) < (primorial n : ℝ) / (Nat.totient (primorial n))",
    ),
    _form(
        "VonKoch",
        "ZetaForms/VonKoch.lean",
        "equivalent to RH",
        "von Koch 1901",
        ("primeCounting",),
        "∃ C : ℝ, ∀ x : ℝ, 2 ≤ x → |(Nat.primeCounting ⌊x⌋₊ : ℝ) - "
        "∫ t in (2 : ℝ)..x, 1 / Real.log t| ≤ C * Real.sqrt x * Real.log x",
    ),
    _form(
        "Schoenfeld",
        "ZetaForms/VonKoch.lean",
        "equivalent to RH",
        "Schoenfeld 1976",
        ("primeCounting", "logIntegral"),
        "∀ x : ℝ, 2657 ≤ x → |(Nat.primeCounting ⌊x⌋₊ : ℝ) - logIntegral x| < "
        "Real.sqrt x * Real.log x / (8 * Real.pi)",
    ),
    _form(
        "Mertens",
        "ZetaForms/Mertens.lean",
        "equivalent to RH",
        "Littlewood 1912",
        ("moebius",),
        "∀ ε : ℝ, 0 < ε → ∃ C : ℝ, ∀ x : ℕ, "
        "|∑ n ∈ Finset.Icc 1 x, (ArithmeticFunction.moebius n : ℝ)| ≤ "
        "C * (x : ℝ) ^ ((1 : ℝ) / 2 + ε)",
    ),
    _form(
        "Riesz",
        "ZetaForms/Riesz.lean",
        "equivalent to RH",
        "Riesz 1916",
        ("riesz",),
        "∀ ε : ℝ, 0 < ε → ∃ C : ℝ, ∀ x : ℝ, 1 ≤ x → |riesz x| ≤ C * x ^ ((1 : ℝ) / 4 + ε)",
    ),
    _form(
        "HardyLittlewood",
        "ZetaForms/Riesz.lean",
        "equivalent to RH",
        "Hardy-Littlewood 1916",
        ("hardyLittlewood",),
        "∀ ε : ℝ, 0 < ε → ∃ C : ℝ, ∀ x : ℝ, 1 ≤ x → "
        "|hardyLittlewood x| ≤ C * x ^ (-(1 : ℝ) / 4 + ε)",
    ),
    _form(
        "Li",
        "ZetaForms/Li.lean",
        "equivalent to RH",
        "Li 1997",
        ("iteratedDeriv",),
        "∀ n : ℕ, 1 ≤ n → 0 ≤ liCoeff n",
    ),
    _form(
        "DeBruijnNewman",
        "ZetaForms/DeBruijnNewman.lean",
        "equivalent to RH",
        "de Bruijn 1950, Newman 1976",
        ("deBruijnH",),
        "∀ t : ℝ, 0 < t → ∀ z : ℂ, deBruijnH t z = 0 → z.im = 0",
    ),
    _form(
        "BaezDuarte",
        "ZetaForms/BaezDuarte.lean",
        "equivalent to RH",
        "Báez-Duarte 2003",
        ("fract",),
        "∀ ε : ℝ, 0 < ε → ∃ (N : ℕ) (c : ℕ → ℝ), ∫⁻ t in Set.Ioi (0 : ℝ), "
        "ENNReal.ofReal ((Set.indicator (Set.Ioc (0 : ℝ) 1) (fun _ => (1 : ℝ)) t - "
        "∑ k ∈ Finset.range N, c k * Int.fract (1 / ((k + 1 : ℝ) * t))) ^ 2) < ENNReal.ofReal ε",
    ),
)

BY_NAME = {f.name: f for f in FORMS}


def lookup(stmt: str, expr: str, found: Iterable[str]) -> tuple[Form | None, bool]:
    if stmt in BY_NAME:
        return BY_NAME[stmt], True
    toks = statements.tokens(statements.squash(expr))
    for f in FORMS:
        if statements.alpha_equal(expr, f.statement):
            return f, True
    have = {n.rsplit(".", 1)[-1] for n in found}
    hits = [f for f in FORMS if f.keys and f.keys <= have]
    if not hits:
        return None, False

    def score(f: Form) -> tuple[int, float]:
        ref = statements.tokens(statements.squash(f.statement))
        return len(f.keys), difflib.SequenceMatcher(a=toks, b=ref, autojunk=False).ratio()

    return max(hits, key=score), False


def _cell(s: str) -> str:
    return f"`{s}`".replace("|", "\\|") if s else ""


def report(audit: dict) -> str:
    out = [f"# Root theorems of {audit['root']} against the statement library", ""]
    out += ["| theorem | states | closest form | relation | match |", "|---|---|---|---|---|"]
    for t in audit["theorems"]:
        f = BY_NAME.get(t["reference"])
        relation = f.relation if f else ("Mathlib's statement" if t["reference"] else "")
        match = "exact" if t["exact"] else "differs" if t["reference"] else "none"
        out.append(
            f"| `{t['decl']}` | `{t['statement']}` | {_cell(t['reference'] or '')} "
            f"| {relation} | {match} |"
        )
    for t in audit["theorems"]:
        out += ["", f"## {t['decl']}", "", f"{t['file']}:{t['line']}, states `{t['statement']}`"]
        if t["unfolds"]:
            out.append(f"(unfolds `{t['unfolds']}` from {t['scope']})")
        if not t["reference"]:
            out += ["", "No form in the library uses the same key definitions."]
            continue
        f = BY_NAME.get(t["reference"])
        if f:
            out += ["", f"Closest form `{f.name}` ({f.file}, {f.source}), {f.relation}."]
        if t["exact"]:
            out += ["", "Equal to the reference up to bound variable names and binder grouping."]
            continue
        out += ["", "| part | here | reference | difference |", "|---|---|---|---|"]
        for kind, here, ref, note in t["rows"]:
            out.append(f"| {kind} | {_cell(here)} | {_cell(ref)} | {note} |")
    return "\n".join(out) + "\n"
