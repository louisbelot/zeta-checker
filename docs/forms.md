# Equivalent forms of RH

A claimed proof doesn't have to state RH in Mathlib's words. It can prove Robin's
inequality, or Li's criterion, and leave the equivalence to the literature. So the
audit needs to know those forms too, and they need to be written down in Lean
precisely enough that a mismatch shows.

`challenges/` is a small Lake project pinned to Mathlib v4.33.1 (the same commit as
the development). `ZetaForms` holds one `def ... : Prop` per form:

| form | statement | source |
| --- | --- | --- |
| `HalfPlane` | `riemannZeta s ≠ 0` for `1/2 < re s` | functional equation |
| `GRH`, `GRHPrimitive` | zeros of `χ.LFunction` in `0 < re s < 1` are on `re s = 1/2` | standard |
| `GRHHalfPlane` | `χ.LFunction s ≠ 0` for `1/2 < re s`, away from the pole of `χ = 1` | standard |
| `Robin` | `σ(n) < e^γ n log log n` for `n > 5040` | Robin 1984 |
| `Lagarias` | `σ(n) ≤ H_n + exp(H_n) log H_n` for `n ≥ 1` | Lagarias 2002 |
| `Nicolas` | `N/φ(N) > e^γ log log N` for every primorial `N = n#`, `n ≥ 2` | Nicolas 1983 |
| `VonKoch` | `\|π(x) - ∫_2^x dt/log t\| ≤ C √x log x` for `x ≥ 2` | von Koch 1901 |
| `Schoenfeld` | `\|π(x) - li(x)\| < √x log x / 8π` for `x ≥ 2657` | Schoenfeld 1976 |
| `Mertens` | `\|Σ_{n≤x} μ(n)\| ≤ C x^(1/2+ε)` | Littlewood 1912 |
| `Riesz` | `\|x Σ_n μ(n)/n² e^(-x/n²)\| ≤ C x^(1/4+ε)` for `x ≥ 1` | Riesz 1916 |
| `HardyLittlewood` | `\|Σ_n μ(n)/n (e^(-x/n²) - 1)\| ≤ C x^(-1/4+ε)` for `x ≥ 1` | Hardy-Littlewood 1916 |
| `Li` | `λ_n ≥ 0` for `n ≥ 1` | Li 1997 |
| `BaezDuarte` | `1_(0,1]` is a limit of sums `Σ c_k {1/(kt)}` in `L²(0,∞)` | Báez-Duarte 2003 |
| `DeBruijnNewman` | every zero of `H_t` is real, for every `t > 0` | de Bruijn 1950, Newman 1976 |

`Challenges/` has one comparator challenge per form (`theorem robin : ZetaForms.Robin
:= sorry`) and `comparator/` the matching config, so a proof of any of them can be
checked with [leanprover/comparator](https://github.com/leanprover/comparator) the
same way as a proof of Mathlib's `RiemannHypothesis`. The `lean` workflow builds the
library against the Mathlib cache on every change: `ZetaForms` must build with no
`sorry`, and each challenge with exactly one.

`RobinSharp.lean` proves that Robin's threshold can't be lowered: the inequality fails
at 5040, `e^γ · 5040 · log log 5040 < σ(5040) = 19344`. `σ(5040)` is `decide +kernel` on
the divisor sum. `γ < 0.5812` comes from Mathlib's `γ < H_n - log n` at n = 128, with
`log 128 = 7 log 2` bounded by `log_two_gt_d9` and `H_128` summed by `norm_num`. Then
`e^0.5812 < 1.7883` from the Taylor bound `Real.exp_bound'` with 10 terms, and
`log log 5040 < 2.145` from two partial-sum lower bounds on `exp`
(`5040 < exp 8.53` and `8.53 < exp 2.145`). That makes the product at most 19332.96,
0.06% under 19344. The margins were chosen in Python first; the proof itself is checked
only in the `lean` workflow. `robin_threshold_sharp` packages it as the negation of
Robin's statement with 5039 in place of 5040.

Junk values are where these statements go wrong. Mathlib gives every function a
value everywhere, so `completedRiemannZeta 1` is some number and
`s * (s - 1) / 2 * completedRiemannZeta s`, the textbook ξ, is `0` at `s = 1`
instead of `1/2`. It is then not differentiable at 1, `deriv` there is Mathlib's
default 0, and a Li criterion built on it gets λ_1 = 0 for free. `ZetaForms.riemannXi` is defined from
the entire `completedRiemannZeta₀` instead, as `(s (s - 1) Λ₀(s) + 1) / 2`, and
`Sanity.lean` proves that it is `1/2` at 1 and equals the textbook ξ away from 0 and
1. The Báez-Duarte distance is a lower Lebesgue integral (`∫⁻` into `ℝ≥0∞`) for the
same reason: a Bochner integral of a non-integrable function is `0`, which is less
than every ε. The `GRH` strip is open, which keeps out the pole of the principal
character and the extra zeros on `re s = 0` that an imprimitive character picks up
from its Euler factors.

Infinite sums have the same trap. `tsum` of a family that isn't summable is 0, and over
`ℝ` summable means absolutely summable. Riesz wrote his function as the power series
`Σ_{k≥1} (-1)^(k+1) x^k / ((k-1)! ζ(2k))` and Hardy and Littlewood theirs as
`Σ_{k≥1} (-x)^k / (k! ζ(2k+1))`. Expanding `e^(-x/n²)` turns them into `x Σ μ(n)/n²
e^(-x/n²)` and `Σ μ(n)/n e^(-x/n²)`. The first sum is absolutely convergent and is what
`ZetaForms.riesz` uses. The second is not: `Σ μ(n)/n` converges to 0 only
conditionally (that is the prime number theorem), so in Lean that `tsum` is 0 for every
x and the form would read `|0| ≤ C x^(-1/4+ε)`, true for free. `ZetaForms.hardyLittlewood`
subtracts the `k = 0` term instead, `Σ μ(n)/n (e^(-x/n²) - 1)`, which is the same
function because `Σ μ(n)/n = 0` and is absolutely convergent because
`|e^(-u) - 1| ≤ u`. `riesz_summable` and `hardyLittlewood_summable` in `Riesz.lean`
prove both families summable for `x ≥ 0` (bounded by `1/n²` and `x/n³`), so neither
`tsum` is a junk value.

Mathlib has no logarithmic integral. `VonKoch` can live without one, since li(x) and
`∫_2^x dt/log t` differ by the constant li(2) = 1.0451... and C absorbs it. Schoenfeld's
explicit form can't: its constant is fixed at 1/8π, and at x = 2657 the inequality holds
with 0.57 to spare, less than li(2), so dropping li(2) would change the statement.
li(x) is a principal value at t = 1, and writing it as a limit of two integrals in Lean
would give `limUnder` a junk value to fall back on. `ZetaForms.logIntegral` uses
Ramanujan's absolutely convergent series instead, `γ + log log x + Σ_{n≥1} (log
x)^n/(n·n!)`, equal to li(x) for `x > 1`, and `summable_logIntegral` proves the family
summable for every x (each term is bounded by the exponential series in `|log x|`). The
Python tests check the series against `mpmath.li` to 1e-18 relative at 2, 2657, 10^6 and
10^12, and that the inequality holds at 2657 and fails at 2656.9 (π = 383, gap +0.41).

Two of the equivalences are proved, so the kernel checks them on every build.
`Equivalences.lean` has `halfPlane_iff_rh : HalfPlane ↔ RiemannHypothesis` and
`rh_of_grh : GRH → RiemannHypothesis`. The first goes through Mathlib's functional
equation: a zero with `re s < 1/2` gives a zero at `1 - s` unless one of the factors
`(2π)^(s-1)`, `Γ(1-s)` or `cos(π(1-s)/2)` vanishes, and the cosine only vanishes at
`s = -2k`, which is a trivial zero, `s = 0` (where `ζ = -1/2`) or right of the line.
The second specializes GRH to the trivial character mod 1, whose `LFunction` is
`riemannZeta`, and uses non-vanishing on `re s ≥ 1` to land in the strip.

`audit` uses the library. A root theorem that states a form, word for word or by
name, gets `reference: ZetaForms.Robin`, `exact: true` and an `info` finding saying
which form it is and what it implies. One that uses a form's key constants
(`sigma` and `eulerMascheroniConstant` for Robin, `iteratedDeriv` reached through
the project's own definitions for Li) is compared against it line by line, and
every difference is a `medium` finding. Moving Robin's 5040 to 2520 gives
``robin vs ZetaForms.Robin: premise: `2520` here, `5040` in reference``. When
several forms share the key constants (the three GRH forms all use `LFunction`), the
closest one by token similarity wins. `forms --audit report.json --out forms.md` writes
the matches as Markdown: one table row per root theorem (closest form, its relation to
RH, exact or not), then the line-by-line differences under each inexact one.

The comparison works up to alpha-equivalence. Before lining items up it splits
binder groups (`(a b : ℕ)` is `(a : ℕ) (b : ℕ)`), turns a named hypothesis that nothing
later mentions into a premise (`(hz : riemannZeta s = 0)` is `riemannZeta s = 0 →`, the
same Pi type in the kernel), expands binder predicates (`∀ ε > 0, P` is
`∀ ε, ε > 0 → P`) and normalizes `fun`/`λ`, `=>`/`↦` and `->`/`→`. Then it renames
bound variables. Top-level binders on the two sides are paired in order by their
types, so `(N : ℕ) (χ : DirichletCharacter ℂ N)` pairs with `(M : ℕ) (ψ :
DirichletCharacter ℂ M)`, and each pair gets one fresh name that can't clash with a
free constant. Binders inside an item (`∃`, `∀`, `fun`, `∑ i ∈ s`, `{x | p x}`) are
renamed by position, with the scope ending at the bracket that closes around the
binder, so in `(∃ m, m = n) ∧ m = 0` the second `m` stays free. `∀ x, x = y` against
`∀ y, y = y` stays different. When a line does differ, the diff is shown with the
reference's names, so a renamed statement with one wrong constant reports only the
constant. The tests rename every bound variable of every form at random and check the
result still matches, and check that no two forms match each other. `audit` uses the
same test for "states this form exactly", so `∀ (m : ℕ) (hm : 5040 < m), ...` is
recognised as Robin's statement.

`∀ (b a : ℕ), b - a = 0` is the same statement as `∀ (a b : ℕ), a - b = 0`, but
`∀ (a b : ℕ), b - a = 0` is not, and the comparison says so. A premise that appears on
both sides in a different position is an `info` finding (`statement-reordered`),
since `A → B → C` and `B → A → C` are equivalent but not the same term.

`DeBruijnNewman` defines `Φ(u) = Σ_n (2π²n⁴e^(9u) - 3πn²e^(5u)) exp(-πn²e^(4u))` and
`H_t(z) = ∫_0^∞ e^(tu²) Φ(u) cos(zu) du`, and states that `H_t` has only real zeros
for every `t > 0`. `H_0(z) = ξ(1/2 + iz/2)/8`, so the zeros of `H_0` are real exactly
when RH holds. De Bruijn showed that real zeros stay real as t grows, which gives RH ⇒
the form. The zeros move continuously in t, so a zero of `H_0` off the axis would
leave zeros off the axis for small `t > 0`, which gives the converse. The usual
phrasing is "the de Bruijn-Newman constant Λ is at most 0", with Λ an infimum. The
form avoids `sInf` on purpose: `Real.sInf` is 0 on an empty set and on a set with no
lower bound, so `Λ ≤ 0` written that way means RH only once de Bruijn's and Newman's
theorems are formalized as well. Rodgers and Tao proved Λ ≥ 0 (2018), so RH is
equivalent to Λ = 0.

---

[All write-ups](README.md) · Next: [Comparator, end to end](comparator.md)
