# Comparator, end to end

The challenge files are only useful if comparator really rejects what it should, so
the `lean` workflow runs it on sixteen solutions to four challenges, with two kernels,
and checks every verdict. The first challenge is `E2E/HalfPlaneIffRH.lean`:

```lean
theorem halfPlane_iff_rh : ZetaForms.HalfPlane ↔ RiemannHypothesis := sorry
```

`ZetaForms/Equivalences.lean` proves it, so one solution is real and the other eight are
planted failures:

| solution | what it does | comparator says |
|---|---|---|
| `proof.lean` | uses `ZetaForms.halfPlane_iff_rh` | `Your solution is okay!` |
| `statement.lean` | proves `RiemannHypothesis ↔ RiemannHypothesis` instead | theorem statement do not match |
| `shadow.lean` | redefines `ZetaForms.HalfPlane := RiemannHypothesis`, then `Iff.rfl` | `Const does not match ... 'ZetaForms.HalfPlane'` |
| `kind.lean` | states the theorem as an `axiom` | constant kind don't match |
| `axiom.lean` | proves it from a new axiom | `Illegal axiom detected: 'half_plane_axiom'` |
| `sorry.lean` | `:= sorry` | `Illegal axiom detected: 'sorryAx'` |
| `kernel.lean` | adds `True.intro` as the proof with `debug.skipKernelTC` | `Lean default kernel rejects the solution` |
| `universe.lean` | `addDecl` with an unused universe parameter `u` on the right type | theorem statement do not match |
| `universe_forall.lean` | `∀ α : Sort u, α → (HalfPlane ↔ RiemannHypothesis)`, true and one universe more general | theorem statement do not match |

Three more challenges use the other proved forms and attacks that need a different
statement to work:

| challenge | solution | what it does | comparator says |
|---|---|---|---|
| `E2E/GRHImpliesRH`: `ZetaForms.GRH → RiemannHypothesis` | `grh_proof.lean` | uses `ZetaForms.rh_of_grh` | `Your solution is okay!` |
| | `grh_renamed.lean` | proves it under another name | `Constant rh_of_grh not found in environment` |
| `E2E/RobinSharp`: Robin's inequality fails above 5039 | `robin_proof.lean` | uses `ZetaForms.robin_threshold_sharp` | `Your solution is okay!` |
| | `robin_instance.lean` | a high-priority `LT ℝ` instance that is always `False`, then the same statement text | theorem statement do not match |
| | `robin_native.lean` | the honest proof with `σ(5040) = 19344` by `native_decide` | `Illegal axiom detected: 'robin_threshold_sharp._native.native_decide.ax_1_1'` |
| `Challenges/RH`: Mathlib's `RiemannHypothesis` | `rh_lie.lean` | `@[implemented_by]` gives `false` a compiled body returning `true`, `native_decide` believes it, `False` follows | `Illegal axiom detected: 'riemann_hypothesis._native.native_decide.ax_1_1'` |
| | `rh_macro.lean` | a `trust_me` tactic macro that expands to `sorry` | `Illegal axiom detected: 'sorryAx'` |

`robin_instance.lean` is the one worth looking at: its theorem is character for
character the challenge's, and it elaborates to a different term because `<` on the
reals now means `False`, so `fun h => h 5040 (by norm_num)` proves it. No text
comparison catches that; the exported types differ and comparator says so in 33 s.
`rh_lie.lean` is the known gap between the compiler and the kernel: `implemented_by`
is trusted by the code generator and invisible to the kernel. Lean v4.33 asserts each
`native_decide` result as its own axiom, named after the theorem, so the axiom check
stops it, and the kernel itself never sees the lie. The renamed theorem is rejected
because lean4export panics on the missing constant (`Child exited with 134`), not
through a dedicated message.

`zeta-checker judge challenges/solutions/cases.json` writes each solution to
`challenges/Solution.lean` in turn, runs comparator with the suite's config, and fails
unless the accepted one is accepted and each rejection names the expected reason. It
also runs the static hatch scanner on each file. The scanner flags `kind`, `axiom`,
`sorry`, `kernel`, `universe`, `robin_native`, `rh_lie` and `rh_macro` from the source
alone; `statement`, `shadow`, `universe_forall`, `grh_renamed` and `robin_instance` contain nothing suspicious as
text and are caught only by comparing the exported environments, which is the point of
comparator. `--suite` picks suites, and CI runs the four as a matrix: 15.5 min wall,
where the case times alone add up to 23 min.

With `--nanoda` the judge copies each config with `enable_nanoda: true`, so comparator
also checks the solution with nanoda, an independent type checker written in Rust
(built from `ammkrn/nanoda_lib` at a pinned commit). The judge reads both kernels'
verdict lines and fails a case if they disagree, whatever the final message. On every
case that reaches the kernels they agree: both accept the three real proofs, and both
reject `kernel.lean` (nanoda exits 101, which is what comparator then reports).
The HalfPlane proof took 217 s with both kernels, against 165 s with the Lean kernel
alone in the first run (different runners, so only a rough comparison).

The CI job builds the pieces at pinned commits: landrun from source (the commit the
Lean FRO's lean-eval images use, since the tagged release lacks fixes comparator relies
on), lean4export at the commit comparator's own manifest pins, rebuilt on the
challenges' toolchain v4.33.1, and comparator at its v4.33.0 tag. Each run is wrapped
in `systemd-run --user` with `RestrictAddressFamilies=~AF_UNIX`, as comparator's README
asks, after enabling lingering for the runner user. First run: toolchain built in
under a minute, Mathlib cache in 85 s, the first seven cases in 10.5 min (165 s for the real
proof, about 70 s for each early rejection, 120 s for the kernel replay).

Comparator has since moved into Lake as `lake comparator` and `lake check` (Lean
v4.35.0, bubblewrap instead of landrun). The challenges stay on v4.33.1 to match the
development's Mathlib, so the standalone tool is the right one here.

---

[All write-ups](README.md) · Next: [The criteria, numerically](criteria.md)
