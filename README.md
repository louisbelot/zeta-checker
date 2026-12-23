# zeta-checker

Tools for checking claimed proofs of the Riemann Hypothesis.

Two claims came out on 2026-11-20. Levent Alpöge released a Lean 4 development
with a short note ([alpo.ge/remark.pdf](https://alpo.ge/remark.pdf)), and Ravi
Vakil posted Alessandro Masullo's manuscript on the Generalized Riemann
Hypothesis ([announcement](https://math216.wordpress.com/2026/11/20/hurried-announcement-alessandro-masullo-grh/)).
This repo checks them mechanically: what exactly the Lean code states, whether
anything in it gets around the kernel, how the proof is put together, and what
the manuscript claims, section by section.

It doesn't host either author's files. The scripts download them, check them
against recorded hashes and work on local copies.

Nothing here judges whether the mathematics is right. That is for the people
reading the proofs. Every number reported comes with the command that produced
it.

Some of the outputs have browser views at
[louisbelot.github.io/zeta-checker](https://louisbelot.github.io/zeta-checker/): the prime
races to 10^12 and a zoomable declaration graph (see [Browser pages](#browser-pages)).

## What runs where

Everything in this repo reads files as text. It never builds, elaborates or runs
the downloaded Lean code: a lakefile, a macro, `#eval`, `run_cmd` or `initialize`
can execute arbitrary programs, so anything that executes the development belongs
in a throwaway Linux sandbox, not on a laptop.

A kernel check of this development doesn't fit on a free GitHub runner (4 vCPU,
16 GB, 14 GB of disk, 6 hours per job). The comparator setup above reports a build on
48 cores and 503 GB of RAM on course for 7 to 10 hours, Lake setup files totalling
around a terabyte if they are not deleted during the build, and an independent export
of 61.6 GB that peaked at 163 GB of memory. So this repo stops at static checks and
points to those runs for the kernel replay.

## Install

```
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

Python 3.10 or newer. `pdftotext` (poppler) is used for PDFs when it is on the
PATH, with pypdf as the fallback. `--chart` needs matplotlib (the `plot` extra, also
part of `dev`).

All commands take `-w/--workspace`, a folder outside the repo for downloads and
outputs (or set `ZETA_CHECKER_WORKSPACE`). Run anything that reads the downloads
with `python -I` so nothing from the current folder gets imported.

## The pipeline

```
zeta-checker fetch --record             download into <workspace>/downloads, hash, record
zeta-checker fetch                      verify local files against manifest.json
zeta-checker fetch --rehash             stream every source again and compare hashes
zeta-checker extract --list             check the split tarball without writing anything
zeta-checker extract                    extract into <workspace>/alpoge_lean
zeta-checker pdftext <pdf>...           page-numbered text and outline into <workspace>/text
zeta-checker find <txt> <regex>         grep that prints page numbers
zeta-checker inventory <dir>            files, lines and bytes by extension and folder
zeta-checker config <lean-project>      toolchain, pins, Lake options, lib coverage
zeta-checker scan <lean-project>        escape hatches, grouped by risk
zeta-checker statements <lean-project>  top-level statements traced to their definitions
zeta-checker imports <lean-project>     import graph and the cone of the statement modules
zeta-checker decls <lean-project>       declaration graph and its dominator tree
zeta-checker manuscript <txt>           numbered results, cross-references, markers, citations
zeta-checker tex <main.tex>             the same from LaTeX source, plus missing proofs and labels
zeta-checker audit <lean-project>       every static check on a project, one JSON report
zeta-checker forms                      the statement library of RH and its equivalents
zeta-checker criteria                   Robin, Lagarias, Li and Báez-Duarte, numerically
zeta-checker riesz                      Riesz and Hardy-Littlewood against the zeros
zeta-checker li                         Li coefficients from the contour, the zeros and intervals
zeta-checker colossal                   Robin's inequality on every colossally abundant number
zeta-checker nicolas                    Nicolas's inequality at every primorial
zeta-checker debruijn                   zeros of the de Bruijn-Newman family H_t and their motion
zeta-checker bounds                     Schoenfeld's and Büthe's prime bounds at every x to a limit
zeta-checker sharp                      36 published prime bounds: where each one really starts to hold
zeta-checker turing                     every zero to a height, counted and certified (Turing 1953)
zeta-checker explicit                   von Mangoldt's explicit formulas for ψ and ψ1 from the zeros
zeta-checker bias                       Chebyshev's bias, Riemann's formula for π, the Skewes crossing
zeta-checker race                       prime races mod 3 and 4 from the zeros of L(s, χ)
zeta-checker multirace                  four-way races mod 8 and 12 (Feuerverger-Martin)
zeta-checker lehmer                     Lehmer pairs and de Bruijn-Newman lower bounds
zeta-checker inequity                   every race up to q = 50, Fiorilli-Martin's series
zeta-checker grh                        GRH to a height for every primitive character mod q ≤ 100
zeta-checker dh                         Davenport-Heilbronn: the certificate fails, the zeros are boxed
zeta-checker judge <cases.json>         comparator on planted solutions, every verdict checked
zeta-checker pages                      data files for the browser pages from the --json outputs
```

`inventory`, `scan`, `statements`, `imports` and `decls` also take `--archive STEM --under DIR`
to read the `.lean` files straight out of the hashed tarball instead of the extracted
copy. On Windows that matters: opening 175,000 small files one by one is slow when an
antivirus checks each open, while the tar stream is 14 opens.

`manifest.json` holds the URL, size, SHA-256 and the server's ETag and
Last-Modified for each of the 16 files. A rerun of `fetch` fails if a local file no
longer matches, and `fetch --upstream` flags a changed ETag or size on the server.
`extract` also hashes the 14 parts as one stream before it reads a member, and the
manifest records that joined digest: 239,275,554 bytes, SHA-256
`9631b4f020199e580ba86178cb56c6e9b09f690c2369a80dc4334aa93f49c7fc`. The community's
comparator setup
([leanprover-community/riemann-hypothesis](https://github.com/leanprover-community/riemann-hypothesis),
`verification/NOTES.md`) publishes the same digest for its copy, so both read identical
bytes.
`fetch --upstream` also asks for the part after the last one. The server answers any
path with an HTML page and status 200, so the probe looks at the content type, not the
status, before it reports a new part.

The alpo.ge parts come without a Content-Length on HEAD and the server ignores
Range requests for them, so the downloader verifies sizes from the GET response,
resumes with Range where a server allows it and restarts where it doesn't.

## Safe extraction

The archive is 14 parts that concatenate into one gzip stream. `extract` reads the
parts through a concatenating reader, so no joined copy is written. It makes two
passes. The first decompresses everything and checks every member: symlinks, hard
links, device files, FIFOs, absolute paths and `..` components are refused, and so
are names that would misbehave on Windows (reserved names like `aux.lean`, `:` and
other forbidden characters, trailing dots) and names that collide case-insensitively
or where a file and a folder share a path. The gzip CRC is checked to the end of the
stream. Only a clean listing gets a second pass, which writes regular files with
exclusive-create, so nothing already on disk is overwritten.

Some paths in the development are longer than 260 characters once they sit under a
workspace folder. Windows refuses those unless long paths are enabled system-wide,
so every write and walk goes through `\\?\` extended-length paths instead.

## The escape-hatch scanner

A grep for `sorry` is easy to fool in both directions: the word sits in comments and
docstrings, and a real `sorry` can hide after a string that contains `--`. The
scanner first masks a Lean file the way Lean's own tokenizer would see it, then
matches on code only. The masker handles nested `/- -/` comments, doc comments,
string escapes and gaps, raw strings `r#"..."#`, interpolated strings (`s!`, `m!`,
`f!`, where the `{...}` parts are code), character literals versus primes in names
like `f'`, and `«guillemet»` names, which may legally contain `--` or `/-`.

The rules come from the Lean reference's guide to validating a proof, the
comparator tool and the usual ways to slip a proof past `#print axioms`:

| group | what it catches |
|---|---|
| unproven | `sorry`, `admit`, `stop`, `sorryAx`, `mkSorry`, `MVarId.admit` |
| axioms | every `axiom` declaration, with its name |
| kernel | `set_option debug.skipKernelTC`, `addDecl`, `addDeclWithoutChecking`, `modifyEnv`, `setEnv` |
| compiler | `native_decide`, `decide +native`, `Lean.ofReduceBool`, `trustCompiler`, `@[implemented_by]`, `@[extern]`, `@[csimp]` |
| unchecked | `opaque`, `unsafe`, `partial`, `unsafeCast`, `MVarId.assign` |
| meta | `macro`, `macro_rules`, `elab`, `syntax`, `notation`, `infix`, name literals like ``` ``sorryAx ``` |
| exec | `#eval`, `run_cmd`, `initialize`, `IO.Process` |
| options | every `set_option`, ranked by what the option can change |

`MVarId.assign` closes a goal with a term the elaborator never checked against the
goal's type. That is sound as long as the kernel checks the finished declaration, but
it means the kernel is the only check, so those proofs are the ones to replay with an
independent checker. The rule came from comparing this scanner with the static scan
in the community's comparator setup, which lists two such tactics in the development.

Attribute names only count inside `@[...]` or `attribute [...]`, and an escaped
`«sorry»` is a plain identifier, reported separately. The tests plant every hatch in
`tests/fixtures/lean/planted.lean`, including a `sorry` inside a macro and one
inside an interpolated string, and put decoys in `decoys.lean`; each expected hit is
written next to its line, so the test is the file itself. Run on the fixtures:

```
$ zeta-checker scan tests/fixtures/lean --risk critical --show 1
2 files, 126 lines, 4126 bytes scanned
risk      group      rule                           hits  files
critical  unproven   sorry                            10      1
critical  unproven   MVarId.admit                      1      1
critical  unproven   admit                             1      1
critical  axioms     axiom                             1      1
critical  unproven   mkSorry                           1      1
critical  kernel     set_option debug.skipKernelTC     1      1
critical  unproven   stop                              1      1
high      exec       Process                           1      1
high      compiler   decide +native                    1      1
...
[critical] sorry
  planted.lean:9  theorem plain : 2 + 2 = 5 := sorry  -- expect: sorry
```

A static scan is a triage step. It says where to look and which lines need a human;
it can't prove the absence of tricks that only show up after elaboration. That is
what `#print axioms`, lean4checker and comparator in a sandbox are for.

## Statements

`statements` reads the modules a Lakefile lists as roots, prints every theorem with
its exact signature and unfolds statement definitions. It splits a statement into
binders, premises and conclusion, so `∀ (s : ℂ) (_ : riemannZeta s = 0) ...` and
`∀ s : ℂ, riemannZeta s = 0 → ...` line up item by item, and compares against
Mathlib's `RiemannHypothesis` (copied from `Mathlib/NumberTheory/LSeries/RiemannZeta.lean`
at the pinned commit). On the test project, a restatement that writes the cast
`(n : ℂ)` explicitly comes out as:

```
  against RiemannHypothesis (leanprover-community/mathlib4@0df444a360ea Mathlib/NumberTheory/LSeries/RiemannZeta.lean:185)
    binder     same
    premise    same
    premise    only here: `(`; only here: `: ℂ )`
      here:    ¬∃ n : ℕ, s = -2 * ((n : ℂ) + 1)
      mathlib: ¬∃ n : ℕ, s = -2 * (n + 1)
    premise    same
    conclusion same
```

It then searches the whole tree for declarations that reuse a name from the
statements and for `notation`, `syntax` or macros whose atoms mention one, which is
how a statement can be made to mean something other than what it says. The fixture
project plants both (`def riemannZeta` in a side namespace and
`notation "RiemannHypothesis" => True`), and the test checks that both are found.

## Declaration graph

`decls` builds a graph of declarations from source text alone. Each theorem, def,
structure and instance is a node, and an edge goes from a declaration to every
project name its signature or proof mentions. Names are resolved the way Lean would
look them up: the declaration's own namespaces from the innermost out (a
`theorem Foo.bar` inside `namespace A` sees `A.Foo`, `A` and the root), then the
file's `open`s, and a dotted name that matches nothing falls back to its prefix, so
`Pack.val` links to the structure `Pack`. It takes two passes over the files: the
first collects every declared name, the second resolves references against them,
which keeps memory to one integer per edge instead of holding a million proof bodies.

The walk starts from every declaration in the root modules. From the reached part it
computes the dominator tree (Cooper, Harvey and Kennedy's iterative algorithm): a
declaration dominates another if every chain of references from the main theorems to
the second passes through the first. Weighting each node by the source lines it
spans, the big subtrees are the lemmas the whole proof funnels through, which is a
more useful map of a large development than a raw call graph. On the fixture project:

```
dominator tree, subtrees of at least 1 lines, depth 8:
primitive  [2 decls, 7 lines]  src/Main.lean:8
  Proof.grh  [1 decls, 6 lines]  src/Proof/Core.lean:7
PrimitiveZerosOnLine  [1 decls, 3 lines]  src/Statements.lean:7
ZetaZerosOnLine  [1 decls, 3 lines]  src/Statements.lean:4
Proof.rh  [1 decls, 2 lines]  src/Proof/Core.lean:5
riemannHypothesis  [1 decls, 2 lines]  src/Main.lean:4
zeros  [1 decls, 2 lines]  src/Main.lean:6
```

`Proof.rh` sits at the top level because two main theorems use it, so neither
dominates it. `--svg` draws the same tree with a bar per node.

What a source-level graph misses is everything elaboration decides: instances found
by type class search, lemmas a `simp` set or a tactic picks up without naming them,
and generalized field notation (`h.trans` where only the type of `h` says which
`trans`). So "not reached by name" is not the same as unused. The exact graph needs
the built environment, which is the sandbox job's business.

## Manuscript triage

`manuscript` works on the page-numbered text from `pdftext`. It indexes numbered
results (`Theorem 7.2.1.4 (Title).`, nested parentheses in titles included) with
their pages, and builds a cross-reference graph by assigning each mention of a
numbered result to the result whose header precedes it. Mentions inside citation
brackets don't count, so `[AB, Lemma 1]` is not a reference to Lemma 1.
A line holding only `Theorem 3.1.2.4.` at the left margin is a sentence that wrapped,
not a header; the parser skips it.

It then reports references to numbers that have no header, numbers used by two
headers, gaps in each numbering sequence (and whether the missing number is an
equation label such as `(3.1.2.5)`, since equations share the counter), editorial
markers (`??` from unresolved LaTeX references, TODO, "to be written", omitted
proofs) with page and line, and every bracket citation matched against the
bibliography.

With `--main 1.1` it also prints the shape of the reference graph: strongly connected
components with more than one result (Tarjan's algorithm, iterative so a long chain
can't overflow the stack), references to a result stated later in the text, the cone
of the main result (everything it reaches) and the longest chain under it, counted on
the condensation so a cycle counts once. A cycle in mention order is a fact about the
text, not about the logic: "see Remark 4" inside Theorem 3 and "by Theorem 3" inside
Remark 4 form one.

`tex` does the same from LaTeX source, which arXiv usually has and which removes the
guessing a PDF needs. It splices `\input` and `\include` (refusing paths outside the
source folder and input cycles), drops comments, `\iffalse` blocks and `comment`
environments while keeping line numbers, and reads `\newtheorem` and `\declaretheorem`
declarations to number every theorem-like environment the way LaTeX would: shared
counters, counters reset per section or chapter, starred environments unnumbered,
letters after `\appendix`. Edges come from `\ref`, `\cref`, `\autoref` and friends; a
`proof` belongs to the last result before it that needs one, or to the result its
optional argument references (`\begin{proof}[Proof of Theorem~\ref{thm:main}]`). It
lists results with no proof environment (and whether their statement cites a source),
references to labels that don't exist, labels defined twice, `\todo` notes, comments
that say TODO, FIXME or "gap", and citation keys missing from the `.bib` or `.bbl`.

```
$ zeta-checker tex tests/fixtures/tex/paper/main.tex --main thm:main
...
results with no proof environment: 3
where                result     cites  label
sections/defs.tex:4  Claim             sections/defs.tex:4
main.tex:33          Lemma 2.3  yes    lem:weil
main.tex:36          Lemma 2.4         lem:open
...
cycles among results: 1
  Lemma 2.1 -> Lemma 2.2
references to a result stated later: 3
  Theorem 1.1 -> Lemma 2.1
  Theorem 1.1 -> Proposition A.1
  Lemma 2.1 -> Lemma 2.2
cone of Theorem 1.1: 4 of 10 results, longest chain 1
```

## Audit

`audit` runs the static checks above on one Lean project and writes a single report:
Lake configuration, the hatch scan, the statements of the root modules (the `roots` of
every `lean_lib` without globs, or `--module`), and the import cone of those modules.
Each finding has a severity (`critical`, `high`, `medium`, `low`, `info`), a code, a
file and line, and the text behind it. The JSON carries `"schema": 1` and is sorted,
so two runs over the same files give identical bytes. The exit code is 2 for any
critical finding, 1 for high, 0 otherwise, which makes it usable as a CI gate.

The import cone decides how much a hit matters. An `axiom` in a module the statement
files never import can't be in the proof, so it is reported as `low`; inside the cone
it stays `critical`. Low-risk hits inside the cone (raised heartbeats, notation) are
only counted, and so is any option set to `false` or `0`. On the root theorems it
looks at every hypothesis: `False`, `¬ True` or `⊥` is vacuous, a hypothesis equal to
the conclusion or naming the statement itself is circular, and a hypothesis that uses
a name the project declares gets flagged so a person reads that definition.

Names are checked against the module where the statement is elaborated, not the whole
project. If `Main` proves `ZerosOnLine` and that Prop is defined in a `Statements`
module that imports only Mathlib, then the `riemannZeta` inside it is Mathlib's, even
when `Main` imports a module that declares its own `riemannZeta`. Such a declaration
is reported as `low`. It becomes `high` only when the module declaring it is in the
import cone of the module where that name is read.

`debug.skipKernelTC` counts wherever it is set,
including `leanOptions` and `-D` arguments in the lakefile, where it would switch the
kernel off for a whole library without appearing in any `.lean` file.

On the fixture project (one `sorry` behind the RH theorem, and a shadowing definition
and notation in a module nothing imports):

```
$ zeta-checker audit tests/fixtures/project
project: leanprover/lean4:v4.33.1, lakefile.toml
7 modules, 41 lines; cone of Statements, Main
  3 modules, 29 lines
severity  findings
critical         2
high             0
medium           1
low              3
info             7
[critical] hatch sorry  src/Proof/Core.lean:5  theorem rh : RiemannHypothesis := sorry
[critical] hatch sorry  src/Proof/Core.lean:10  sorry
[medium] statement-differs  src/Main.lean:6  zeros vs RiemannHypothesis: premise: only here: `(`; only here: `: ℂ )`
```

`tests/test_audit.py` builds fake projects that each hide one trick and checks that
the audit flags it: a `False` hypothesis, `¬ True →`, RH assumed to prove RH, a
hypothesis defined in the project, an extra `axiom`, `skipKernelTC` in source, in
`leanOptions` and as a `-D` argument, `sorry` behind a macro, `native_decide`, a goal
closed with `MVarId.assign`, a project `riemannZeta`, notation over the statement's
name, the critical line moved to 1/3, no RH theorem at all, a `lakefile.lean`, a
module named like a Mathlib file, a manifest that disagrees with the pin and an
unofficial toolchain. A clean project is the control and must produce nothing at
`medium` or above.

## Equivalent forms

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

## Comparator end to end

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

## Numerical checks

`criteria` checks the forms against the numbers, so a typo in a constant or an
inequality turned around doesn't survive:

```
$ zeta-checker criteria --li 10 --baez-duarte 2000 --chart docs/baez_duarte.png --bcf-chart docs/bcf.png
Robin, n <= 100000: 27 exceptions, largest 5040
  2 3 4 5 6 8 9 10 12 16 18 20 24 30 36 48 60 72 84 120 180 240 360 720 840 2520 5040
Lagarias, n <= 100000: 0 violations, equality at [1], tightest n = 12 (relative slack 0.01136)

Li coefficients (contour r = 0.8, 512 points)
 n  lambda_n
 1  0.023095708966
 2  0.092345735228
 3  0.207638920554
 ...
10  2.279339363193

Baez-Duarte distance (Landreau-Richard constant 0.046191)
least squares, and Bettin-Conrey-Farmer c_k = -mu(k)(1 - log k / log N)
   N  d_N^2        d_N^2 log N  BCF d_N^2    BCF d_N^2 log N
   2  0.289964574  0.200988     3.106230072  2.153075
   5  0.036101600  0.058103     1.310759781  2.109586
  10  0.023771866  0.054737     0.671484761  1.546151
 200  0.008920725  0.047265     0.134680653  0.713581
 600  0.007085287  0.045324     0.094358899  0.603607
1000  0.006555964  0.045287     0.081289972  0.561531
1400  0.006310027  0.045711     0.073984442  0.535960
2000  0.006114100  0.046473     0.067421148  0.512462
BCF fit d_N^2 log N = C + c / log N over N >= 200: C = 0.04575, c = 3.5517
wrote docs/baez_duarte.png
```

The Robin exceptions are OEIS A067698 term for term. The Li coefficients come from
the Keiper-Li expansion `log ξ(1/(1-z)) = log ξ(0) + Σ λ_n z^n / n`: sample
`log ξ` on the circle `|z| = 0.8`, unwrap the phase, and take a discrete Fourier
transform. The map `z ↦ 1/(1-z)` sends the unit disk to `re s > 1/2`, so under RH
the expansion converges in the whole disk and the zeros sit on its boundary (for
`re ρ = 1/2`, `|1 - 1/ρ| = 1`). If the unwrapped phase doesn't close up, a zero is
inside the contour and the command raises. The values agree with Maślanka's table
(arXiv:math/0402168) in every printed digit for n = 1 to 15 and at n = 100
(118.603775377), and λ_1 and λ_2 agree to 1e-14 with their closed forms in γ and the
Stieltjes constant γ_1.

`d_N²` is the squared distance from `1_(0,1]` to the span of `{1/(kt)}`, `k ≤ N`.
The Gram matrix comes from Vasyunin's closed form, which writes `⟨{1/(ht)}, {1/(kt)}⟩`
with `log 2π - γ`, `log(h/k)` and the cotangent sums `V(h, k) = Σ_a {ah/k} cot(πa/k)`.
`V(h, k)` only depends on `h mod k`, so one matrix product per `k` gives a whole column,
`O(N³)` in all, and one float64 Cholesky factorization gives `d_N²` for every `N` at
once (the leading blocks of a Cholesky factor are the factors of the leading blocks).
N = 2000 takes 17 s. The 40-digit mpmath version stays in the tests as the reference:
the two agree to 1e-12 up to N = 30, and Vasyunin's formula is itself checked against
direct integration. The Gram matrix has condition number 1.5e7 at N = 2000, so float64
has room to spare.

![d_N² log N up to N = 2000](docs/baez_duarte.png)

Báez-Duarte, Balazard, Landreau and Saias showed that `liminf d_N² log N` is at least
the sum of `m(ρ)²/|ρ|²` over the zeros on the critical line, which is
`2 + γ - log 4π = 0.04619` if RH holds and every zero is simple, and Landreau and
Richard conjectured that `d_N² log N` tends to that value. The product first drops
below the line at N = 41 and is below it for 1,531 of the N up to 2000, with a low of
0.0442 at N = 695, then climbs back to 0.0465 by N = 2000. A liminf says nothing about
finite N, so this is what the numbers look like, not evidence either way.

The least-squares coefficients are optimal for each N but have no formula. Bettin,
Conrey and Farmer (arXiv:1211.5191) took the mollifier coefficients
`c_k = -μ(k)(1 - log k / log N)` and showed, under RH and a bound on `Σ 1/|ζ'(ρ)|²`,
that they reach the same constant: `d_N² log N → 2 + γ - log 4π`. The sign comes from
`Σ_k μ(k) {u/k} = -1` for `u ≥ 1` in the limit. Their distance is the quadratic form
`1 - 2 c·b + cᵀGc` with the same Gram matrix. Writing `c = a + β/log N` with
`a = -μ` and `β = μ log k`, every term is a prefix sum of `a`, `β` against `b` or `G`,
and the prefix quadratic forms `Σ_{i,j≤N} u_i G_ij v_j` all come from one
lower-triangular product and a cumulative sum. So `d_N²` for every N up to 2000 costs
`O(N²)` after the Gram matrix (0.02 s, against 14 s for the matrix). It agrees with
the direct quadratic form to 1e-12, and at N = 3 and 4 with an independent
computation: substitute `u = 1/t`, integrate `(1 - Σ c_k {u/k})²/u²` exactly on each
`[m, m + 1]`, where it is `(p + qu)²/u²`, for 5000 periods of `lcm(1..N)`, and add the
periodic tail.

![least squares against BCF](docs/bcf.png)

The BCF distance is 11 times the optimum at N = 2000 and comes down slowly. A fit
`d_N² log N = C + c/log N` over `200 ≤ N ≤ 2000` gives `C = 0.0458` and `c = 3.55`,
and the fitted curve tracks the data down to N = 10. Over N up to 4000 the same fit
gives C between 0.047 and 0.049 depending on where it starts, with largest residuals
between 0.003 and 0.014 from the oscillating part, so the numbers are consistent with
the limit 0.0462 without pinning down its third decimal. Adding a `1/log² N` term makes the fit
unstable. Most of the gap at accessible N is that second-order term: `3.55/log N` is
still 0.47 at N = 2000.

## Riesz and Hardy-Littlewood

`riesz` evaluates both functions three ways and checks that they agree.

The Möbius sums are cut at K and the rest is bounded. The tail of the Riesz sum is
`x Σ_{n>K} μ(n) h(n)` with `h(n) = (1 - e^(-x/n²))/n²`, positive, decreasing and at most
`x/n⁴`. Bounding `|μ| ≤ 1` gives `x²/(3K³)`, too weak to see the signal. Summing by
parts twice and using `|M(n)| ≤ √n`, which holds for every `n ≤ 10^16` (the Mertens
conjecture checked that far, Hurst 2018), gives `(15/7) x² K^(-7/2)` plus terms from beyond
`10^16` that are below 1e-30 here. Hardy-Littlewood is the same with `h(n) ≤ x/n³`: `(11/5) x K^(-5/2)`.
Each x gets the smallest K whose main bound term is under 1% of the wave amplitude below,
capped at 2·10^7. Float rounding is bounded by `(log₂ K + 5) ε Σ|terms|` and added in.

The explicit formula comes from Mellin inversion. `x Σ μ(n)/n² e^(-x/n²)` is
`(1/2πi) ∫ Γ(s) x^(1-s) / ζ(2 - 2s) ds` on `0 < re s < 1/2`. Moving the line right
picks up a pole at `s = 1 - ρ/2` for each zero and at `s = 1 + m` for each trivial zero:

```
Riesz(x) = Σ_ρ Γ(1 - ρ/2) x^(ρ/2) / (2ζ'(ρ)) + Σ_{m≥1} m! x^(-m) / (2ζ'(-2m))
HL(x)    = Σ_ρ Γ((1 - ρ)/2) x^((ρ-1)/2) / (2ζ'(ρ)) + Σ_{m≥1} Γ(m + 1/2) x^(-m-1/2) / (2ζ'(-2m))
```

assuming simple zeros. `ζ'(-2m) = (-1)^m (2m)! ζ(2m+1) / (2(2π)^(2m))`, checked against
mpmath. On the critical line `|x^(ρ/2)| = x^(1/4)`, so this is where the exponents 1/4 and
-1/4 come from. `Γ(1 - ρ/2)` decays like `e^(-πγ/4)`, so 30 zeros are more than enough
and the first zero carries 99.6% of the amplitude. The three ways agree to 1e-12 for
x up to 100 to 1e-10 (series and explicit formula to 1e-12; the power series runs in
mpmath at `x/2.3 + 30` digits to survive the cancellation), and the Möbius sums stay within their bound of the explicit formula
everywhere:

```
$ zeta-checker riesz --chart docs/riesz.png
Riesz and Hardy-Littlewood functions at 120 points, x in [1, 1e+09]
  Moebius sums up to n = 20,000,000, explicit formula over 30 zeros
  sum |Gamma(1 - rho/2) / zeta'(rho)|   = 7.802901e-05
  sum |Gamma((1 - rho)/2) / zeta'(rho)| = 2.934138e-05
  Riesz: largest |sum - explicit| / truncation bound = 0.173
  HL: largest |sum - explicit| / truncation bound = 0.155
x         Riesz          explicit       bound    HL             explicit       bound
1         4.398179e-02   4.398180e-02   7.5e-07  -4.805338e-01  -4.805338e-01  2.9e-07
32.6      -3.997703e-01  -3.997701e-01  1.9e-06  -6.590128e-02  -6.590127e-02  1.2e-07
1.06e+03  -1.559285e-02  -1.559241e-02  4.4e-06  -4.180577e-04  -4.180615e-04  5.1e-08
3.45e+04  -1.369157e-03  -1.368698e-03  1.1e-05  -2.738849e-06  -2.739149e-06  2.2e-08
1.12e+06  -2.536088e-03  -2.534332e-03  2.5e-05  -6.133131e-07  -6.144164e-07  9.0e-09
3.66e+07  -5.388960e-03  -5.382570e-03  6.1e-05  -3.563351e-07  -3.566171e-07  3.8e-09
2.09e+08  -6.979720e-03  -6.973102e-03  9.6e-05  -2.425586e-07  -2.425144e-07  2.4e-09
7.2 s
wrote docs/riesz.png
```

![Riesz and Hardy-Littlewood against the explicit formula](docs/riesz.png)

The striking number is the amplitude. Under RH, `|Riesz(x)| ≤ 7.8·10^-5 x^(1/4)` plus
the trivial-zero part, which starts at `-16.4/x` and dominates until x is about
2·10^4. At x = 10^9 the function is about 0.008 while `x^(1/4)` is 178. So
`O(x^(1/4+ε))` is a statement about a wave that is tiny next to its own bound, and a
numerical check sees the first zero and not much else. The waves in the chart are
`cos((γ_1/2) log x + φ)`, one period every factor of `e^(4π/γ_1) ≈ 2.4` in x.

## Robin on colossally abundant numbers

A colossally abundant (CA) number maximizes `σ(n)/n^(1+ε)` for some ε > 0 (Alaoglu and
Erdős, 1944). Robin (1984) showed that if RH fails then Robin's inequality fails at
infinitely many CA numbers, and that an n between two consecutive CA numbers does no
worse than the larger of the two. So checking every CA number up to some size checks
every n up to that size. This is how Briggs (2006) reached 10^(10^10).

The CA numbers come from one sorted list. The exponent of p goes from k - 1 to k when
ε drops below `ε(p, k) = log(1 + (p - 1)/(p^(k+1) - p)) / log p`, so walking the
critical values in decreasing order multiplies by one prime at a time, and every
product is the next CA number (OEIS A004490 for the first 16, and a brute-force argmax
of `σ(m)/m^(1+ε)` over m ≤ 300,000 for the first 10). The step also changes
`log σ(N)/N` by exactly `ε(p, k) log p`, so `log N` and `log σ(N)/N` are two cumulative
sums. `colossal` runs a segmented sieve, merges the k = 1 events (one per prime,
already in order) with the few k ≥ 2 events, and checks Robin at every N with numpy:

```
$ zeta-checker colossal --limit 2.4e10 --chart docs/robin_colossal.png
colossally abundant N > 5040 with every prime factor <= 24,000,000,000
  checked 1,050,206,459 numbers in 134.4 s, largest N = 10^10,423,115,272
  Robin holds at every one: margin minus float error bound >= 2.067e-07
  float error bound at the largest N: 1.64e-09
  smallest relative gap between consecutive critical epsilons: 8.18e-14
  lowest (e^g loglog N - sigma(N)/N) sqrt(log N) = 0.235680 at log N = 10.9231
```

Two things can go wrong in floating point, and both are measured. The sums carry an
error bound built per segment (one rounding per carry, and `k U` times the segment's
own sum inside it), which at the end is 1.6e-9, while the margin minus that bound
never drops below 2.1e-7. And the order of the events depends on ε computed in float.
The closest two consecutive critical values ever get is a relative gap of 8.2e-14,
about 400 times the error in computing them, so no two events can have been swapped.

![Robin's inequality on CA numbers](docs/robin_colossal.png)

The chart is `D(N) = (e^γ log log N - σ(N)/N) √(log N)`. Under RH, Ramanujan's
unpublished part of "Highly composite numbers" gives `limsup (σ(n)/n - e^γ log log n)
√(log n) ≤ -e^γ(2√2 - 4 - γ + log 4π) = -1.3932`. `D` climbs from 0.236 at N = 55440
to about 1.64 near log N = 1000, then settles onto 1.393 and oscillates around it
(1.370 at log N = 3.9e9, 1.376 at the end). A finite range can't decide a limsup; the
check that matters is that the margin stays positive. Morrill and Platt pushed the
same check to 10^(10^13.099), well past this.

## Nicolas's inequality on primorials

Nicolas (1983) proved that RH holds exactly when `N_k/φ(N_k) > e^γ log log N_k` for every
primorial `N_k = 2·3·5···p_k`; if RH fails, the inequality fails for infinitely many `k`.
`ZetaForms.Nicolas` states it with Mathlib's `primorial` and `Nat.totient`. Nicolas
(2012) also showed that under RH the normalized gap
`c(n) = (n/φ(n) - e^γ log log n)√(log n)` has limsup `e^γ(2 + β)`, where
`β = Σ_ρ 1/(ρ(1-ρ)) = 2 + γ - log 4π`. The tests recompute β from the 1581 certified
zeros below 2000 plus the smooth tail of the count; it agrees to 3e-9.

`zeta-checker nicolas` checks the inequality at every primorial with `p ≤ limit`.
`log(N_k/φ(N_k))` is the running sum of `-log1p(-1/p)` and `log N_k = θ(p)`, so the check
is the sign of `Σ -log(1 - 1/p) - γ - log log θ(p)`, with the same explicit float error
bound as `sharp`.

```
$ zeta-checker nicolas --limit 1e9 --chart docs/nicolas.png
N_k/phi(N_k) > e^gamma log log N_k at all 50,847,534 primorials with p <= 1,000,000,000
22.6 s, log(N/phi(N)) = 3.608474171, log N = theta = 999968978.577565
smallest margin log(N/phi(N)) - gamma - log log log N = 2.980305e-06 at p = 999,999,937, float error 2.3e-10: holds True
c(N_k) = (N/phi(N) - e^gamma log log N) sqrt(log N): largest 4.062836 at p = 317, last above e^gamma(2 + beta) = 3.644415 at p = 1,591,873
```

The margin shrinks like `2/(√p log p)` and is still 10^4 times the float error at
`p = 10^9`. `c(N_k)` peaks at 4.0628 at `p = 317`, sits above Nicolas's limsup for small
primorials and drops below it for good (up to `10^9`) after `p = 1591873`.

![c(N_k) per bin against e^gamma(2 + beta)](docs/nicolas.png)

## The de Bruijn-Newman flow

`debruijn` computes `H_t` straight from the definition in mpmath: Φ to the working
precision, the integral cut where `exp(-π e^(4u))` is below it, and split into
pieces shorter than a period of `cos(zu)`. `H_0(x)` is about `e^(-πx/8)`, so the
precision grows with x to absorb the cancellation. The tests check `H_0(z)` against
`ξ(1/2 + iz/2)/8` from `mpmath.zeta` at real and complex z (agreement 1e-14), the heat
equation `∂_t H = -∂²_z H` by finite differences, and that the first zeros of `H_0` are
twice the ordinates of the zeta zeros.

Each zero moves with velocity `H_zz/H_z` (differentiate `H_t(x(t)) = 0` and use the
heat equation). Writing `H_t` as a product over its zeros turns that into the system
`dx_k/dt = 2 Σ_{j≠k} 1/(x_k - x_j)` over all zeros ±x_j, which is how the zeros repel.
The command computes both, with the sum over 100 zeros plus a tail from the smooth
zero density and a correction for where the count sits at the cutoff:

```
$ zeta-checker debruijn --chart docs/debruijn.png
zeros of H_0 and their velocity at t = 0 (100 zeros in the sum)
k  x_k(0)         H_zz/H_z       2 sum 1/(x_k - x_j)
1  28.2694502835  -0.5796305775  -0.5796305027
2  42.0440792775  -0.754995498   -0.7549953861
3  50.0217151603  -0.5858331605  -0.5858330267
4  60.8497522517  -0.9554212573  -0.9554210932
5  65.8701231755  -0.4654454579  -0.4654452794
6  75.1723563177  -0.8386670015  -0.838666796
```

With 300 zeros the first velocity agrees to 4e-8. All six zeros drift left as t
grows, pushed by the much denser zeros above them, and the first zero tracked with
Newton's method moves at the predicted speed to 1e-4. Over `-0.5 ≤ t ≤ 0.5` they stay
real and the paths are close to straight lines. The shaded band is where Λ is known
to lie: at least 0 (Rodgers and Tao) and at most 0.2 (Platt and Trudgian, 2021).

![zeros of H_t](docs/debruijn.png)

## Lehmer pairs

Two consecutive zeros that sit unusually close give a lower bound on Λ. Csordas, Smith
and Varga (1994) call γ_k, γ_(k+1) a Lehmer pair when `Δ² g < 4/5`, with Δ the gap and
`g = Σ 1/(γ - γ_k)² + 1/(γ - γ_(k+1))²` over every other zero, both signs included. Then

```
Λ ≥ λ = ((1 - 5Δ²g/4)^(4/5) - 1) / (8 g_x)
```

in the variable of `H_t`, whose zeros are x = 2γ. `Δ²g` doesn't change under that
rescaling but g does (g_x = g/4), so in terms of the ordinates it is `... / (2g)`.
Stopple's "Lehmer pairs revisited" (arXiv:1508.05870) writes the formula with the
ordinates and 8g, which is the same bound for a heat flow on Ξ(t) with time scaled by 4.
The convention was settled by computing `H_t` directly (`debruijn.H`, the same code as
above) for the lowest Lehmer pair, zeros 34 and 35: the bound with 2g is -0.3954 and the
pair collides between t = -0.3745 and -0.3738 (bisection on a 16-point sign grid; the
whole command took 217 s on 16 workers). With 8g the bound would be -0.0988, and the
pair is still real far below that.

`lehmer` takes the certified zeros to 10^4 from `turing`, and every bound is in the
direction that keeps λ a valid lower bound: λ falls as Δ or g grows, so Δ uses the outer
ends of the two brackets and each distance in g the inner ends. Zeros above T come from
Stieltjes integration by parts against Trudgian's upper bound for N(t), the count at T
being the certified one. Pairs whose nearby zeros alone already give `Δ²g ≥ 4/5` skip the
tail, so their g in the JSON is a lower bound and their score only a lower bound too.
The zeros of the ten best pairs are tightened to 1e-9 with mpmath before the final pass.

```
$ zeta-checker lehmer --collide 34 --chart docs/lehmer.png
N(10000) = 10142 certified; 550 Lehmer pairs (Delta^2 g < 4/5)
pairs with both zeros below 1000: 29 (Stopple 2015: 29)
   k  gamma_k      Delta     g       Delta^2 g  lambda
6709  7005.062866  0.037698  4.8785  0.006933   -7.1121e-04
4765  5229.198557  0.043254  4.6312  0.008665   -9.3647e-04
1496  1977.173944  0.097503  2.8058  0.026674   -4.7694e-03
5700  6093.192335  0.091091  4.3703  0.036264   -4.1680e-03
3777  4292.726445  0.090818  5.7355  0.047306   -4.1490e-03
...
best: Lambda >= -7.1121e-04 from zeros 6709 and 6710
zeros 34 and 35 under the heat flow: at t = -0.3954 they are gone, collide for t in [-0.3745, -0.3738]
```

The count below 1000 matches Stopple's 29 with room on both sides: the 29th pair has
`Δ²g` = 0.779 and the 30th 0.810. The best pair is Lehmer's own, near t = 7005, the
example that gave the phenomenon its name. Its bound, Λ ≥ -7.1e-4, is far from the
records (Saouter, Gourdon and Demichel reached -1.15e-11 in 2011, before Rodgers and
Tao proved Λ ≥ 0), but it is the order of magnitude the zeros below 10^4 can give.

![Lehmer pairs to height 10^4 and their bounds](docs/lehmer.png)

## Li coefficients three ways

`zeta-checker li` computes each `λ_n` from the contour above, from the zeros, and as a
certified interval (rows cut):

```
$ zeta-checker li --n 30 --zeros 200 --certify
Li coefficients: 200 zeros, height 397.15
 n  contour          zeros-contour  sum lo     sum hi     archimedean   finite       certified lo        width
 1  0.023095708966   +1.5e-09       0.021035   0.023120   -0.554119956  0.577215665  0.023095708966121   1.7e-27
 2  0.092345735228   +6.0e-09       0.084102   0.092441   -0.874539362  0.966885097  0.0923457352280467  4.3e-27
10  2.279339363193   +1.5e-07       2.073258   2.281720   0.955535679   1.323803684  2.27933936319316    1.3e-25
20  8.769276872093   +6.0e-07       7.944988   8.778799   8.098624059   0.670652813  8.76927687209322    2.3e-24
30  18.553792290813  +1.4e-06       16.699284  18.575213  17.856652330  0.697139961  18.5537922908134    3.3e-23

lambda_1..lambda_30 certified positive: True
```

**From the zeros.** `λ_n = Σ_ρ [1 - (1 - 1/ρ)^n]`. For `ρ = 1/2 + iγ`, `1 - 1/ρ` has
modulus 1 and argument `2 arctan(1/2γ)`, so a conjugate pair contributes
`4 sin²(n arctan(1/2γ))`, which is never negative. The terms fall off like `n²/γ²` and
the raw sum converges slowly: 200 zeros give 91% of `λ_10`. Call the height `T` (midway
between the last zero used and the next). The tail is the Stieltjes integral of the term
against `N(t)`; with the smooth count `M(t) = (t/2π) log(t/2πe) + 7/8` it becomes an
integral against `log(t/2π)/2π` plus a boundary correction `f(T)(M(T) - N(T))`. The
corrected sum is within `1.5e-9 n²` of the contour value at 200 zeros:

| zeros | error at n = 1 | n = 10 |
|---:|---:|---:|
| 25 | 1.4e-6 | 1.4e-4 |
| 50 | 3.0e-7 | 3.0e-5 |
| 100 | -1.7e-9 | -1.7e-7 |
| 150 | 1.2e-8 | 1.2e-6 |
| 200 | 1.5e-9 | 1.5e-7 |

The error is not monotone in the height because what is left is the integral of the
fluctuating part `S(t)` against the term, and that depends on where `T` falls. For a
bound instead of an estimate, integrate by parts,
`Σ_{γ>T} f(γ) = ∫_T^∞ (N(t) - N(T)) (-f'(t)) dt`, and replace `N(t)` by Trudgian's
explicit bound `M(t) + 0.112 log t + 0.278 log log t + 2.510 + 0.2/t` (valid for
`t ≥ e`). This needs `f` decreasing past `T`, that is `2n arctan(1/2T) ≤ π`, and the code
refuses larger `n`. Every contour value from n = 1 to 30 lands inside
`[sum lo, sum hi]`.

**Archimedean and finite parts.** `ξ(s) = π^(-s/2) Γ(1 + s/2) · (s - 1) ζ(s)`, and the
Keiper-Li coefficients add over the factors. The Gamma factor has the closed form
`1 - (n/2)(γ + log π + 2 log 2) + Σ_{k=2}^n (-1)^k C(n,k) (1 - 2^-k) ζ(k)`, which the
tests check against the contour run on `log Γ(1 + s/2) - (s/2) log π` alone. The finite
part, `λ_n` minus that, is exactly `γ` at n = 1 and stays between 0.5 and 1.5 for
`n ≤ 30` while the archimedean part grows like `(n/2) log n`.

**Certified intervals.** `enclose.py` redoes the contour in interval arithmetic
(`mpmath.iv`). ζ comes from Euler-Maclaurin with 20 terms and 12 Bernoulli corrections
plus the remainder bound `|T_(m+1)| |s + 2m + 1| / (σ + 2m + 1)`; Γ from Stirling at
`w + 20`, remainder bounded by `sec^(2m)(arg w / 2)` times the first omitted term, then
divided by the rising product. Two things a floating-point contour takes on trust are
bounded instead.

The first is aliasing. The DFT on `M` points returns `λ_n` plus
`n Σ_l λ_(n+lM) r^(lM) / (n+lM)`. Expanding `1 - (1 - 1/ρ)^k` to second order and
summing over the zeros gives `|λ_k| ≤ k λ_1 + k² e^(k/14) Σ_{γ>0} 1/γ²` with no
hypothesis beyond the fact that no zero has `|γ| < 14`. `Σ 1/γ²` is bounded by
integrating Trudgian's bound against `2/t³`, which gives 0.0418 (the true value is
0.0231). With `r = 0.8` and `M = 512` the aliasing term is under 1.1e-30 for every
`n ≤ 30`.

The second is the branch of the log. The same bound gives `|F'(z)| ≤ Σ k |λ_k| r^(k-1)`
on the circle, hence how far `log ξ` can move between two samples. Each sample is
rotated by the previous phase before the principal log is taken, and the code checks
that half the previous width plus that step is below `π/2`, so the branch cannot slip.

Widths come out between 1.7e-27 and 3.3e-23 at 30 digits, every enclosure contains
Maślanka's printed value, and all lower ends are positive. So `λ_1, ..., λ_30 > 0` is
proved, given Trudgian's bound, the absence of zeros below height 14, and correct
interval routines in mpmath. At 40 digits and 1024 points the same code encloses `λ_100`
in an interval of width 4e-16 around 118.6037753768. Decimal output rounds the endpoints
outward.

## Explicit bounds for primes

Schoenfeld (1976) turned RH into explicit inequalities:
`|ψ(x) - x| < √x log²x / 8π` for `x ≥ 73.2`, the same for `θ(x)` from `x ≥ 599`, and
`|π(x) - li(x)| < √x log x / 8π` from `x ≥ 2657`. A single `x` where one fails would
disprove RH. Büthe (2018) proved `|ψ(x) - x| ≤ 0.94√x` for `11 ≤ x ≤ 10^19` by a
separate computation. `zeta-checker bounds --limit 1e9 --chart docs/bounds.png` checks all four for every real `x` up to a
limit, not only at sample points.

ψ, θ and π are step functions, so between two consecutive prime powers `q_k < q_(k+1)`
the deviation from `x` (or from `li(x)`, which is increasing) is largest at one of the
two ends, and the bound is smallest at the left end. Checking
`max(v_k - g(q_k), g(q_(k+1)) - v_k) < B(q_k)` at every prime power covers the whole
interval. A segmented sieve in numpy walks the primes in blocks of 4M; `li` is anchored
with mpmath at the start of each block and integrated across each prime gap with 6-point
Gauss-Legendre (error under 1e-8 against mpmath).

```
bound      c          k  stated from  last failure below  source
psi        0.0397887  2  73.2         59                  Schoenfeld 1976, under RH
theta      0.0397887  2  599          599                 Schoenfeld 1976, under RH
pi         0.0397887  1  2657         2657                Schoenfeld 1976, under RH
psi-buthe  0.94       0  11           11                  Buthe 2018, proved for x <= 1e19

every x in [stated threshold, 1,000,000,000], 16.9 s
bound      max ratio  at x  float error
psi        0.995580   89    1.8e-01
theta      0.995391   797   1.8e-01
pi         0.980137   2657  9.1e-03
psi-buthe  0.945687   13    1.8e-01
psi(1,000,000,000) = 1000001595.990427, theta(1,000,000,000) = 999968978.577565, pi(1,000,000,000) = 50847534.000000
theta(x) - x <= -1.2082 at x = 3: theta(x) < x throughout: True
pi(x) - li(x) <= -0.0452 at x = 2: pi(x) < li(x) throughout: True
```

"Last failure below" is computed exactly on `[2, 10^4]`: the θ and π thresholds are
sharp, each bound fails just below the prime 599 or 2657. The ψ bound already holds from
59, so 73.2 is safe but not tight. The worst ratios sit right at the thresholds and fall
off with `x`: by `10^8` they are 0.06, 0.12 and 0.13, while Büthe's bound, with no log
factor, has its largest ratio between 0.72 and 0.86 in every decade from `10^2` on. The
float column is `4 n ε` times the largest value in a block, far below the bound itself
(Schoenfeld's `B(10^9) ≈ 5.4e5` for ψ).

![Ratio of each prime-counting error to its bound](docs/bounds.png)

## Where the explicit bounds start to hold

`zeta-checker sharp` goes further than `bounds`: 36 inequalities for π, θ and ψ from
Rosser and Schoenfeld (1962), Dusart's preprint (arXiv:1002.0442v1: the whole table of
Theorem 5.2 and the six π bounds of Theorem 6.9), and the RH-conditional bounds of
Schoenfeld (1976), Lee and Nosal (arXiv:2312.05628) and Büthe. For each one it finds the
last real `x` where the inequality fails and the best constant on the checked range,
exactly rather than at sample points.

Every bound is written as `f(x) ≤ a(x) + c·b(x)` (or `≥`), or `x/(log x - c)` for the pole
forms, increasing in `x` and in `c`. On a step `[q_k, q_(k+1))` where `f` is constant, an
upper bound is tightest at the left end and a lower bound at the right end, so one
evaluation per step settles the whole interval. Solving `g(x, c) = f(x)` for `c` gives the
effective constant on that step, and its max (or min) over all steps is the smallest
constant that works on the range. Some shapes are not increasing near `x = 2` (`x/log x`
below `e`, the pole forms below `e^(c+1)`), so each bound has a floor, found on a grid and
tested to `10^12`, and nothing below it is claimed. Float error is carried as an explicit
bound (`j ε S_j` for a running sum, one ulp per block carry) and subtracted from every
margin.

```
$ zeta-checker sharp --limit 1e10
every x in [2, 10,000,000,000], 16 workers, 401.9 s
psi(10,000,000,000) = 10000042119.833460, theta(10,000,000,000) = 9999939830.657766, pi(10,000,000,000) = 455052511.000000
bound              side   c        stated from  fails up to    sharp  c* on range                  verdict
pi-rs-1            lower  1        17           17             yes    1.04502 at 29                holds
pi-rs-2            upper  1.25506  1            -              -      1.25506 at 113               holds
theta-rs-4         lower  -0.5     563          563            yes    -0.493055 at 569             holds
psi-rs-1           upper  1.03883  0            -              -      1.03882 at 113               holds
pi-dusart-2        upper  1.2762   1            -              -      1.2761 at 1627               holds
pi-dusart-4        upper  1.1      60184        60183.7365969  yes    1.09996 at 60184             holds
pi-dusart-5        lower  2        88783        88789          -      1.99056 at 88789             FAILS
pi-dusart-6        upper  2.334    2.95365e+09  2953652301.44  -      2.334 at 2.95365e+09         FAILS
theta-eta1-0.001   abs    0.001    9.08995e+08  908994923      yes    0.000999799 at 9.08995e+08   holds
theta-eta2-0.01    abs    0.01     7.71313e+09  7713133853     yes    0.0099994 at 7.71313e+09     holds
theta-eta3-10      abs    10       32321        32321          yes    9.90891 at 32323             holds
psi-schoenfeld     abs    1        73.2         59             no     0.918094 at 97               holds
psi-lee-nosal      abs    1        101          101            yes    0.96255 at 223               holds
theta-lee-nosal    abs    1        2657         2657           yes    0.979609 at 3299             holds
pi-dusart-5: pi(88783) = 8596 by Lucy's method, bound there 8596.04240458926, holds from 88789
pi-dusart-6: pi(2.95365e+09) = 142325757 by Lucy's method, bound there 142325756.337876, holds from 2953652301.44

RH verified to height T gives Schoenfeld's bounds while 4.92 sqrt(x/log x) <= T
verification         T          x up to
Platt 2017           3.061e+10  1.896e+21
Platt-Trudgian 2021  3e+12      2.169e+25
```

(14 of the 36 rows shown.) Twenty of the stated thresholds are sharp. Nineteen are the
prime where the bound starts to hold, from 17 up to Dusart's 7713133853; Dusart's 60184
for `π < x/(log x - 1.1)` sits in the gap where the bound starts to hold at 60183.74. The
constants attained at small `x` land where the papers put them: 1.25506 is
`30 log 113 / 113`, Dusart's 1.2762 is chosen at `p_258 = 1627`, 1.03883 is `ψ(113)/113`.
Schoenfeld's ψ bound already holds from 59, which is the threshold Büthe later stated.
The same scan to `10^11` took 54 minutes and changed nothing in the table except one
best constant: `π(x) log x / x` is still drifting down to 1, so for `π > x/log x` the
minimum moves to the end of the range (1.04304 at `10^11`, against 1.04502 at 29 when the
scan stops at `10^10`). `π(10^11) = 4118054813` and `θ(x) < x` throughout.

Two of Dusart's π bounds, as printed in the arXiv preprint, do not hold from their
stated threshold. The lower bound with constant 2 fails on `[88782.51, 88789)`, where
`π = 8596`, and holds from the next prime. The upper bound with 2.334 fails from
2953652287 up to 2953652301.44. The counts at both points are recomputed by Lucy's
`O(x^(3/4))` prime-counting method, independent of the sieve, and the bound by mpmath at
40 digits.

The scan runs in two passes over blocks of 4M: the first sieves each block and returns
its last prime power, weight total and count, which gives every chunk its exact starting
state; the second checks the chunks in separate processes and merges the results. The
answer is bit-identical to the one-process scan.

![Dusart's theta bounds against the running maximum](docs/sharp.png)

Each red point is one row `(x_k, η_k)` of Dusart's table; the blue line is the largest
value of `|θ(x) - x| log^k x / x` from `x` up to `10^10`. A point sitting on the line is a
sharp threshold.

## Counting the zeros: Turing's method

Verifying RH to a height `T` means two things: find a sign change of the real function
`Z(t)` for each zero on the critical line, and prove that there are no other zeros below
`T`. Sign changes give a lower bound on `N(T)`. The upper bound is Turing's (1953) idea:
`N(t) = θ(t)/π + 1 + S(t)`, and while `S(t)` itself is only known to be `O(log t)`, its
integral is small. Trudgian (2011, Theorem 2.2) proves
`|∫_{t1}^{t2} S(t) dt| ≤ 2.067 + 0.059 log t2` for `t2 > t1 > 168π`.

`zeta-checker turing` turns that into a certificate. If `E = N(t0) - C(t0)` zeros were
missed below `t0` (`C` counts the sign changes found), at least as many are missed below
every `t > t0`, so `S(t) ≥ E + C(t) - θ(t)/π - 1` on `[t0, t0 + h]`. Integrating and
using Trudgian's bound,

```
E ≤ (2.067 + 0.059 log(t0 + h) - ∫ (C(t) - θ(t)/π - 1) dt) / h
```

and since `E` is an integer, a right side below 1 means `E = 0`. `C(t)` steps at the
right end of each zero's bracket, which only lowers it, and `∫θ` is bounded above by the
trapezoid rule, an overestimate because `θ` is convex there. The end `t0 + h` runs over
the next 64 Gram points and the smallest bound is kept.

`Z(t)` comes from the Riemann-Siegel formula with the first two correction terms and
Gabcke's (1979) remainder bound `|R| ≤ 0.053 t^(-5/4)` for `t ≥ 200`, plus a float
allowance. A sign counts only when `|Z|` exceeds that error. `C0(p)` has removable
poles at `p = 1/4, 3/4`; writing the numerator and denominator around the pole gives the
exact form `C0 = ± sin(2πd(p + p0 - 1)) / sin(2πd)` with `d = p - p0`, which has no
cancellation. `C1 = -Ψ'''(p)/96π²` is a degree-63 Chebyshev fit of the third derivative
taken with mpmath at 40 digits (error under 2e-13). Below `t = 200` the sign comes from
mpmath's `siegelz` at 20 digits instead of an explicit remainder. Against mpmath at 4,500
heights from 200 to 20,000 the largest remainder is `0.0520 t^(-5/4)`, so Gabcke's
constant is nearly attained and the formula is the right one.

The scan evaluates `Z` at Gram points, splits them into Gram blocks between good Gram
points, and refines a block with 2, 4, 8, ... points per interval until it shows as many
sign changes as it has intervals (Rosser's rule). Brackets are then shrunk by bisection
on certified signs.

```
Gram points g_-1 .. g_10206, 846 bad, first [126, 134, 195, 211, 232, 254]
9361 Gram blocks, longest 3, 822 needed extra points
Rosser's rule holds in every block: True

N(t0) - (zeros found below t0) <= excess, so N(t0) is exact when excess < 1
t0          zeros found  S(t0)    h      excess bound
1000.4756           649  +0.0000  68.94  0.0265
2000.0076          1517  +0.0000  65.23  0.0282
...
9000.1396          8978  +0.0000  53.58  0.0410
10000.0000        10142  -0.9653  52.85  0.0385

N(10000) = 10142 certified: True
Riemann-von Mangoldt with Trudgian's error: 10138.81 <= N <= 10147.12
every zero below 10000 is simple and on the line; bracket widths median 1.8e-06, widest 2.7e-02 at 8215.238
3.7 s
```

Since each of the 10,142 brackets holds a sign change and the count is exact, each holds
exactly one zero, of multiplicity one, on the line. Gram's law first fails at `g_126`,
as known. The tests plant a failure: deleting two neighbouring brackets (a missed pair)
pushes the excess bound above 1, so the certificate is refused.

![S(t) at every zero to height 10,000](docs/turing.png)

## The explicit formula

von Mangoldt's formula `ψ0(x) = x - Σ_ρ x^ρ/ρ - log 2π - ½ log(1 - x⁻²)` converges
only conditionally, and a truncation at height `T` has an error of size `x log²x / T`
(Dudek 2016 gives explicit constants, but only for very large `x`). `zeta-checker explicit` uses the
certified zeros from `turing` for two things. The first is the picture: ψ0 rebuilt from
10, 100 and 10,142 zeros.

```
formula minus psi0(x), with K zeros
x          psi0(x)      K=10       K=100     K=1000    K=10142
10.5       7.8320       -0.1299    +0.0032   -0.0112   +0.0023
1000.5     996.6809     +1.0886    -2.3709   -0.0330   +0.0233
10000.5    10013.3967   +8.4274    +6.0932   +4.9520   +0.2484
1000000.5  999586.5975  +261.4013  +51.6567  +36.6947  -6.9198
```

The second is a check with a proved error. Integrating once,
`ψ1(x) = ∫_0^x ψ = x²/2 - Σ_ρ x^(ρ+1)/(ρ(ρ+1)) - x log 2π + ζ'(-1)/ζ(-1) - Σ_r x^(1-2r)/(2r(2r-1))`,
where `ζ'(-1)/ζ(-1) = 12 log A - 1` (`A` is Glaisher's constant) and the trivial-zero sum
is `artanh(1/x) + (x/2) log(1 - x⁻²)`. The sum over zeros converges absolutely. Every
zero below `T` is on the line (from the count), so the only unknown is the tail above
`T`, at most `2 x^(β+1) Σ_{γ>T} γ⁻²`. The sum is bounded by parts with the exact `N(T)`
and Trudgian's (2014) bound on `N(t)` above it: `1.333e-4` at `T = 10^4`. ψ1 itself is
summed exactly over prime powers. The check passes when the residual stays inside the
tail with `β = 1/2` (RH above `T`) plus an allowance for float rounding and the width of
each zero's bracket; with `β < 1` it is unconditional.

```
psi1(x) = int_0^x psi against its formula at 3000 x in [2, 1e+06]
sum over zeros above the height of 1/gamma^2 <= 1.3330e-04
x from  worst residual  allowance  ratio, RH tail  ratio, beta<1
1e0     -4.418e-05      1.5e-06    0.0585          4.14e-02
1e1     +2.198e-03      1.2e-03    0.0211          2.93e-03
1e2     -9.587e-02      6.5e-02    0.0321          2.78e-03
1e3     -2.325e+00      6.2e+00    0.0185          4.14e-04
1e4     -6.257e+01      2.6e+02    0.0101          1.01e-04
1e5     +2.014e+03      1.1e+04    0.0124          3.57e-05
inside the bound with the RH tail: True, with beta < 1: True
```

Dropping the first zero, 14.1347..., breaks it by a factor of 37, which is what the test
checks.

![psi0 from the zeros, and the psi1 residual against its tail bound](docs/explicit.png)

## Chebyshev's bias and Skewes

li(x) overcounts the primes at every x anyone has computed, yet π(x) > li(x) does happen:
Saouter and Demichel (2010) proved it around `x = e^727.951335792`, refining the region
Bays and Hudson (2000) found with a million zeros. Both facts come from one sum over the
zeros. Under RH, with `E(x) = (π(x) - li(x)) log x / √x`,

```
E(x) = -1 - Σ_ρ x^(iγ)/ρ + O(1/log x)
```

The `-1` comes from the prime squares (`½ li(√x)`), and the oscillating sum has to beat
it. `zeta-checker bias` takes the 10,142 zeros below `T = 10^4` from `turing`, tightens
every bracket to `5e-10` with mpmath sign checks at both ends (about 3 minutes on 16
processes), and checks three things.

**Riemann's formula for π.** `π(x) = Σ_n μ(n)/n J(x^(1/n))` with
`J(u) = li(u) - Σ_ρ li(u^ρ) - log 2 + ∫_u^∞ dt/(t(t²-1) log t)`, where `li(u^ρ)` is
`Ei(ρ log u)`. Exact counts come from Lucy's method (`sharp.prime_count`, 3.8 s at 10^10).

```
pi(x) against li(x), E(x) = (pi - li) log x / sqrt x, and Riemann's formula
x     pi(x)        li - pi  E(x)     -1 - sum  R, K=100  R, K=1000  R, K=10142
1e2   25           5.2      -2.4072  -1.4481   +0.209    +0.026     +0.007
1e4   1,229        17.2     -1.5834  -0.8031   +0.706    +0.540     +0.025
1e6   78,498       129.6    -1.7903  -1.3754   +3.981    +2.633     -0.504
1e8   5,761,455    754.4    -1.3897  -1.2138   -46.938   -21.044    +7.912
1e10  455,052,511  3103.6   -0.7146  -0.5615   +81.037   +74.985    +9.354
```

The `R` columns are Riemann's formula minus π(x). With all 10,142 zeros it is within 9.4
of π(10^10), where li is off by 3,104. `-1 - sum` is the leading term with 1,000 zeros;
it misses E(x) by 0.15 to 1.0 on this range, which is the size of the `O(1/log x)` terms.
On 60 points from 100 to 10^10 the largest E(x) is -0.6735, at 1.124e9.

**The Rubinstein-Sarnak density.** Under RH and linear independence of the γ, `E(e^y)`
has a limiting distribution, that of `-1 + Σ_γ (2/|ρ|) cos θ_γ` with independent uniform
angles. Its characteristic function is `e^(-it) Π J0(2t/|ρ|)`, and Gil-Pelaez inversion
gives the logarithmic density of `{π(x) > li(x)}`. The zeros above T enter as a Gaussian
whose variance is known exactly, because the total is `Σ_ρ 1/|ρ|² = 2 + γ - log 4π`.

```
  K =    100: delta = 2.6360e-07, Gaussian tail variance 6.222e-03
  K =  1,000: delta = 2.6300e-07, Gaussian tail variance 1.439e-03
  K = 10,142: delta = 2.6300e-07, Gaussian tail variance 2.665e-04
  variance: sum over 10142 zeros 0.04592489 + tail 2.665e-04 = 0.04619140
            against 2 + gamma - log 4 pi = 0.04619142
```

Rubinstein and Sarnak (1994) give 0.00000026. The tail estimate
`(log(T/2π) + 1)/(πT)` from the Riemann-von Mangoldt density closes the variance gap to
2e-8, a check that no zero below T is missing.

**Near the crossing.** The truncated sum `-1 - Σ_{|γ|≤T} x^(iγ)/ρ`, maximized in a window
of ±0.05 around log x = 727.951335792, with an allowance for the bracket widths of
`Σ w (y/|ρ| + 1/|ρ|²)`:

```
  K =    100: max -0.17098 at 727.953081, allowance 6.9e-08
  K =    300: max -0.10938 at 727.953279, allowance 2.6e-07
  K =  1,000: max -0.02007 at 727.951099, allowance 5.4e-07
  K =  3,000: max -0.03430 at 727.951795, allowance 8.5e-07
  K = 10,142: max +0.00439 at 727.952074, allowance 1.3e-06
  Lehman weights exp(-gamma^2 / 2 alpha), alpha = 6.25e+06: -0.04581 at 727.951335792,
            max -0.03615 at 727.952002
```

With 3,000 zeros the sum stays below zero; with all 10,142 it goes positive by far more
than the allowance. That is evidence, not a proof: the truncation error of the raw sum is
not bounded here. Lehman's (1966) Gaussian weights are what make the error provable, and
with α = (T/4)² they damp exactly the high zeros that push the sum up, so the smoothed
sum stays negative. The rigorous versions use millions of zeros. With 1,000 zeros the
largest value of the sum for log x in [5, 1000] is -0.02006 at 853.853, the region te
Riele found in 1987 (6.658e370).

![E(x) against Riemann's formula, and the zero sum near the crossing](docs/bias.png)

## Prime races mod 4 and mod 3

Primes 3 mod 4 stay ahead of primes 1 mod 4 almost all the time. Leech (1957) found the
first exception at 26861, and Bays and Hudson (1978) found that most of the exceptions
below 2·10^10 sit in one stretch of about 410 million integers near 1.85·10^10. The same
mechanism as in the section above drives it, with the zeros of `L(s, χ_{-4})` in place of
the zeta zeros, so the check has three parts: the zeros, the race, and the law that links
them.

**Zeros of L(s, χ).** `lfunc.Character(d)` is the Kronecker symbol `(d/·)` for a
fundamental discriminant d, which covers every real primitive character. With `a = 1` for
odd characters and `θ(t, χ) = (t/2) log(q/π) + Im log Γ((1/2 + a + it)/2)`, the function
`Z(t, χ) = e^(iθ) L(1/2 + it, χ)` is real, and `N(T, χ) = θ(T)/π + S(T, χ)` counts the
zeros with `0 < γ ≤ T` (no `+1`, since `L(s, χ)` has no pole). L is evaluated as
`q^(-s) Σ_a χ(a) ζ(s, a/q)`: the first `qM` terms directly, the rest by Euler-Maclaurin
with 24 Bernoulli terms, and the error carries Backlund's bound on the remainder plus a
bound on the float rounding. Against `mpmath.dirichlet` at 30 digits the values agree to
1e-13 and the stated bound stays under 5e-10 up to t = 1500. 10,000 values at t ≤ 2000
take 0.3 s.

The Gram-block scan and Turing's method from `turing` now take a family (θ, Gram points,
signs, the bound on `∫ S`), so the same code certifies both. For Dirichlet L-functions the
bound is Trudgian's (2011, Thm 3.3), `|∫_{t1}^{t2} S(t, χ) dt| ≤ 1.975 + 0.084 log(q t2/2π)`
for `t2 > t1 > 50`, or Rumely's (1993) `1.8397 + 0.1242 log(q t2/2π)`, whichever is
larger at that height. Below the first Gram point, where θ is not yet increasing, the scan
samples Z every 0.02 from t = 0.

```
zeta-checker race --mod 4 --height 5000 --limit 2e10
L(s, chi_-4): N(5000) = 5623 by Turing's method, excess 0.052, certified: True
first zeros 6.0209489047, 10.2437703041, 12.9880980123; brackets at most 1.2e-08 wide; 12.7 s
```

Eight characters (`d = -4, -3, 5, 8, -8, -7, 12, -20`) all certify at T = 1000, and their
counts sit inside the explicit bound of Bennett, Martin, O'Bryant and Rechnitzer
(arXiv:2005.02989). A test deletes two found zeros and checks that the certificate fails.

**The race.** `race.scan(q, a, b, limit)` sieves in segments of 3·2^20 on a process pool,
in one pass. A worker cannot know `Δ = π(x;q,b) - π(x;q,a)` at the start of its segment, so
it returns everything relative to 0: the net change, the integers and the log measure spent
at each local level (two `bincount`s), the local extremes, and the record points of the
walk. The parent folds the segments in order, shifting each by the running Δ: the integers
with Δ < 0 are the levels below `-Δ0`, ties are the level `-Δ0`. `E(x) = Δ log x / √x` is
monotone on each constant piece past e², so its maximum over a segment is at a record:
the first time the walk reaches a new high (for Δ > 0) or the last time it stands above
everything after it (for Δ < 0), and the same with lows for the minimum. Region boundaries
are the one thing that cannot be shifted, so the few segments where the walk crosses `-Δ0`
are sieved a second time once their offset is known. Tests compare all of it with a
brute-force loop, at segment sizes down to 777.

```
pi(x;4,1) and pi(x;4,3) to 2e+10 in 16.6 s on 16 workers (13.30 ns per integer per worker)
pi(2e+10;4,1) = 441,101,890, pi(2e+10;4,3) = 441,104,825, pi(2e+10) = 882,206,716
6653 regions where class 1 leads, covering 590,860,962 integers
first lead change at 26,861, prime number 2,946
clusters (a region starting before twice the previous end joins it):
    first x       last x  regions   integers
      26861        26862        1          2
     616841       633798       52       3404
   12306137     12382326       75      27218
  951784481    952223490      182     120308
 6309280709   6403150198     3117   72069430
18465126293  19033524538     3226  518640600
longest region: 18,536,693,261 to 18,953,583,238 (416,889,978 integers)
largest lead of class 1: 2,719 at 18,699,356,297
ties on 299,027 integers; logarithmic share with class 3 ahead or level on [2, 2e+10]: 0.997965
E(x) = (pi(x;4,3) - pi(x;4,1)) log x / sqrt x from x = 8: max 2.4134 at 126,227, min -0.4703 at 18,699,356,297
```

The longest region is the stretch Bays and Hudson describe. The same command
with `--limit 1e12` (486.8 s) finds nothing more: the same 6,653 regions in the same six
clusters, with the class counts at 10^12 equal to OEIS A091098 and A091099
(18,803,924,340 and 18,803,987,677). Bays and Hudson (1979, "Numerical and graphical description of all axis
crossing regions for moduli 4 and 8 which occur before 10^12") found the same six, counting
primes at steps of 10^7 above 10^9 and checking inside a step only where Δ was small; this
run checks every prime. Mod 3 the race never changes leader up to 2·10^10 (E stays above
0.0821, reached at 198,589); the first change is known to come at 608,981,813,029.

**The mod 3 crossing.** Bays and Hudson found it on Christmas Day 1976 and published the
details in 1978 ("Details of the first region of integers x with π3,2(x) < π3,1(x)", Math.
Comp. 32). Reaching it took a faster sieve. `bounds.segment_primes` now keeps only the
numbers 6k ± 1, interleaved in one boolean array so that index order is numeric order,
starts from a tiled pattern with the multiples of 5, 7, 11 and 13 already struck, slices
out the primes below 2^14 one at a time, and strikes the larger ones in vectorized rounds
(every prime above 2^14 hits a segment of 2^20 indices at most 32 times, so each round is
one scatter over the primes that still have a hit left). On one core, on a segment of 2^22
integers at 6·10^11, that is 2.05 ns per integer against 12.0 ns for the plain sieve, which
ran a Python-level slice for each of the 63,000 base primes. With the single pass, the mod 4
race to 2·10^10 went from 34.6 s to 17.6 s on 8 workers and from 27.4 s to 16.6 s on 16
(same output, bit for bit). A worker alone does a segment of 3·2^20 in about 12 ms; under
full load it takes several times longer, since every worker allocates fresh numpy arrays
of a few MB per step and they contend for memory, so 8 workers already get most of the
speed.

```
zeta-checker race --mod 3 --height 5000 --limit 1e12 --chart docs/race3.png --region-chart docs/race3_region.png
pi(x;3,1) and pi(x;3,2) to 1e+12 in 480.7 s on 16 workers (7.69 ns per integer per worker)
pi(1e+12;3,1) = 18,803,933,520, pi(1e+12;3,2) = 18,803,978,497, pi(1e+12) = 37,607,912,018
OEIS: 18,803,933,520 and 18,803,978,497, equal: True
10408 regions where class 1 leads, covering 316,889,212 integers
first lead change at 608,981,813,029, prime number 23,338,590,792 (Bays-Hudson, OEIS A096630: True)
clusters (a region starting before twice the previous end joins it):
     first x        last x  regions   integers
608981813029  610968213796    10408  316889212
longest region: 609,186,533,689 to 609,246,218,026 (59,684,338 integers)
largest lead of class 1: 1,538 at 609,224,663,413
ties on 572,386 integers; logarithmic share with class 2 ahead or level on [2, 1e+12]: 0.999981
E(x) = (pi(x;3,2) - pi(x;3,1)) log x / sqrt x from x = 8: max 2.4474 at 344,558,471, min -0.0535 at 609,224,663,413
```

Three things are checked against numbers computed elsewhere: the class counts at 10^12 (OEIS
A091115 and A091116), π(10^12) = 37,607,912,018, and the rank of the first crossing prime
(A096630: the first n primes lean towards 1 mod 3 from n = 23,338,590,792 on). A test walks
the race from 608,981,813,029 with Δ = 0 just before it and gets the first 19 terms of OEIS
A306891 (primes p with π(p;3,2) < π(p;3,1)); outside the tests, the same walk matches all
10,000 terms of its b-file, up to 608,983,924,051. Every one of the 10,408 regions below
10^12 lies in one stretch, from 608,981,813,029 to 610,968,213,796. The log share of x with
class 2 ahead is 0.999981 on [2, 10^12], still above the Rubinstein-Sarnak limit 0.999063:
the whole stretch spans 0.0033 in log x, out of 27.6.

![Δ(x) through the first region where primes 1 mod 3 lead](docs/race3_region.png)

`race.envelope` draws it: it walks the window in segments and keeps the minimum and maximum
of Δ in each of 1500 bins, starting from Δ at the left end, which is `-race.net` over the
stretch before the first crossing (Δ is exactly 0 just before 608,981,813,029, since the
step there is -1 and Δ was not negative before). The stretch is two clusters of regions: one
ends at 609,340,824,641 and the next starts at 610,704,087,757, 1.36·10^9 later. The same
run's `--chart` ([docs/race3.png](docs/race3.png)) is the mod 3 version of the chart at the
end of this section: E(x) to 10^12 with the zero sum from 5,393 zeros. The sum reaches
-0.107 in the dip near 6.09·10^11 (E itself reaches -0.0535), and it also goes to -0.095
near 198,500, where E only comes down to 0.082: the truncated sum predicts a crossing there
that the primes do not make.

**The Rubinstein-Sarnak law.** Under GRH, `E(x) = 1 + 2 Re Σ_{γ>0} x^(iγ)/ρ + O(1/log x)`,
where the 1 comes from the prime squares, which are all 1 mod 4. Under linear independence
of the γ, `E(e^y)` has the law of `1 + Σ (2/|ρ|) cos θ_γ`, and Gil-Pelaez gives
`δ(q; b, a)`, the logarithmic density of the x where class b leads. The tail above T is
Gaussian with variance `Σ_ρ 1/|ρ|² - Σ_{γ≤T}`, and the total has a closed form: the
completed L-function is symmetric about 1/2, so `Σ_ρ 1/(ρ(1-ρ)) = 2Λ'/Λ(1, χ)`, which is
`log(q/π) + ψ((1+a)/2) + 2 L'/L(1, χ)`. For `χ_{-4}` that is 0.155568, equal to the
closed form through `L'(1, χ_{-4}) = (π/4)(γ + 2 log 2 + 3 log π - 4 log Γ(1/4))` to 1e-12.

```
mod 4: sum over zeros of 1/|rho|^2: 0.154991 from 5623 zeros, 0.155568 in closed form
       delta(4;3,1) = 0.995928 under GRH and LI (published 0.9959)
mod 3: sum over zeros of 1/|rho|^2: 0.112671 from 5393 zeros, 0.113230 in closed form
       delta(3;2,1) = 0.999063 under GRH and LI (published 0.9990)
```

Both match Rubinstein and Sarnak (1994). The densities do not move in the sixth digit
between 380 and 5,623 zeros. The empirical log share on `[2, 2·10^10]` is 0.997965,
higher than the limit: the histogram in the chart sits right of the law by the
`O(1/log x)` terms that the law drops.

**The explicit formula for Π(x, χ).** For odd χ, `Π(x, χ) = Σ_{p^k ≤ x} χ(p^k)/k` equals
`-Σ_ρ li(x^ρ) + log L(0, χ) + ∫_x^∞ dt/((t²-1) log t)`, the last term from the trivial
zeros at -1, -3, .... `L(0, χ) = -B_{1,χ} = -(1/q) Σ χ(a) a`, so 1/2 for `χ_{-4}` and
1/3 for `χ_{-3}`. The truncated sum smears each prime's jump over a window of width about
`x/T`, so the check runs in the middle of the widest prime gap after `10^j`:

```
     x  Pi(x, chi)  m = 1405  m = 2811  m = 5623
  1344  0.8000      +0.0066   -0.0149   +0.0204
 11760  -5.9345     +0.0315   -0.1109   +0.1700
100880  11.9139     +0.0548   -0.6600   -0.2880
```

Leaving out `log L(0, χ)` shifts every row by log 2, which a test checks.

![The race mod 4 against the zero sum, and the Rubinstein-Sarnak law](docs/race.png)

## Every primitive character mod q ≤ 100

`chars.Dirichlet(q, exps)` is a Dirichlet character given by its exponents on the cyclic
factors of `(Z/qZ)^*`: a primitive root for each odd prime power, and `-1` and `5` for
`2^k`. Phases are kept as integers over a common denominator, so `χ(n) = 1` is an exact
test, and conductor and primitivity are decided by brute force from the definition rather
than from the construction. The tests check the counts against `φ(q)` and the
multiplicative formula for the number of primitive characters, orthogonality, `|τ(χ)|² = q`,
`τ(χ)τ(χ̄) = χ(-1) q`, and that the 61 real ones are exactly the Kronecker symbols already
in `lfunc`.

For a complex character `L(1/2 + it, χ)` is not real after the usual rotation. The root
number `ε(χ) = τ(χ) / (i^a √q)` enters the functional equation
`Λ(s, χ) = ε Λ(1 - s, χ̄)`, and `Z(t, χ) = ε^(-1/2) e^(iθ(t)) L(1/2 + it, χ)` is real. A test
checks the functional equation with `mpmath.dirichlet` at 1e-12 for six characters, which
pins down ε independently of the Gauss sum code. `lfunc.Periodic` carries `φ = arg ε / 2`
and shifts θ by it, so Gram points, Z and Turing's method run unchanged.

Two things were not obvious until the sweep ran.

**The constant term.** The counting formula is `N(T, χ) = (θ(T) - φ)/π + c + S(T, χ)`
with `c = (φ - arg L(1/2, χ))/π`, where `arg L(1/2, χ)` is followed continuously along the
real axis from σ = 4. c is always an integer, and for real characters it is 0. For 118 of
the 1815 characters it is ±1, because `arg L(1/2, χ)` lands past ±π/2, and with c fixed at
0 their certificates would be off by one. `LSeries.offset` follows the argument on 40
points with bisection wherever a step turns by more than 0.5. Turing's method now also
refuses a negative excess: it means the bound says there are fewer zeros than the scan has
already found, which only happens with a wrong constant.

**Zeros the scan nearly missed.** `L(s, χ)` for 53.23 has a zero at height 0.0064289, and
73.40 has one at 0.0013492. The scan started at t = 0.02, so the first run reported excess
1.04 and refused 53.23. It now starts at t = 0. Separately, 95.3.5 has two zeros at
357.546044 and 357.547383, 0.0013 apart, with |Z| at most 3.5e-6 between them. The Gram
block search gave up at 256 subdivisions and the certificate came back with excess 2.07.
The limit is now 65536, and only failing blocks ever go that deep.

```
zeta-checker grh --qmax 100 --height 1000 --workers 14
1815 primitive characters with 3 <= q <= 100 (61 real, 1754 complex), height 1000
certified by Turing's method: 1815; zeros on the line: 2,359,916
largest excess 0.100 (89.73); |S(T)| at most 1.302
lowest first zero in [0.0013, 0.0016] (73.40)
smallest |L(1/2, chi)| = 0.000880 (73.40)
1669 s on 14 workers
```

Each character is counted on `0 < t ≤ 1000`. Since `Z(-t, χ) = Z(t, χ̄)`, running both χ
and χ̄ covers `|t| ≤ 1000`. That is GRH to height 1000 for every primitive character with
conductor at most 100. Rumely (1993) went further (height 10,000 for q ≤ 13 and 2,500 for
the other moduli he covered) and Platt (arXiv:1305.3087) much further, to q ≤ 400,000, so
this is a small range rechecked by an independent implementation. The brackets are refined
only 6 times per zero (the excess needs the upper ends of the brackets, not their
digits), and the whole sweep is 23,300 CPU seconds.

## Davenport-Heilbronn: a planted failure

The Davenport-Heilbronn function
`f(s) = 5^(-s) (ζ(s, 1/5) + κ ζ(s, 2/5) - κ ζ(s, 3/5) - ζ(s, 4/5))`, with
`κ = (√(10 - 2√5) - 2)/(√5 - 1) = 0.284079...`, is the combination
`((1 - iκ) L(s, χ) + (1 + iκ) L(s, χ̄))/2` for the character mod 5 with `χ(2) = i`. It
satisfies the same kind of functional equation as an odd real character mod 5,
`Λ(s) = Λ(1 - s)`, but has no Euler product and has zeros off the line. That makes it the
right test for a checker: anything that certifies RH for ζ should refuse it.

It does. `dh.series()` is just another `lfunc.Periodic`, and the Turing excess stays near
0.05 until the scan nears 85.7, then jumps by 2 at each pair of zeros off the line (ρ and
1 - ρ̄, so the line is two short each time). The control in the chart is `L(s, χ)` for the
same character, which stays flat.

![Turing excess for Davenport-Heilbronn and for L(s, χ) mod 5](docs/dh.png)

The argument principle then locates the zeros. `argument.Series` evaluates any periodic
Dirichlet series in mpmath interval arithmetic by Euler-Maclaurin on the Hurwitz zeta
functions, with the remainder bound added as a box. Evaluated on a whole contour segment
at once, it gives a rectangle that holds every value of f along that segment. If the
rectangle misses 0, f stays in a half-plane there, so the change of argument along the
segment is the principal value between its ends. Otherwise the segment is split. The
winding number comes out as an interval that must contain exactly one integer.
`argument.locate` splits boxes until each nonzero one is 0.02 wide, avoiding splits on
which f vanishes (the critical line, for instance).

```
zeta-checker dh --height 200
kappa = 0.284079043840412; |Lambda(s) - Lambda(1 - s)| = 2.9e-17 at s = 0.3 + 7.1i
box [0.8010, 0.8127] x [85.6888, 85.7004] holds 1 zero; Newton: 0.808517 + 85.699348i (inside: True); mirror box holds 1
box [0.6497, 0.6613] x [114.1584, 114.1720] holds 1 zero; Newton: 0.650830 + 114.163343i (inside: True); mirror box holds 1
box [0.5682, 0.5798] x [166.4678, 166.4804] holds 1 zero; Newton: 0.574356 + 166.479306i (inside: True); mirror box holds 1
box [0.7195, 0.7312] x [176.6922, 176.7046] holds 1 zero; Newton: 0.724258 + 176.702461i (inside: True); mirror box holds 1
4 zeros right of the line below 200 by the argument principle (862 s); Turing deficit at 200: 8
```

The search covers `0.51 ≤ σ ≤ 2` (f has no zeros past 2, since there
`|f - 1| ≤ ζ(2) - 1 < 1`) in the height windows where the excess jumps. The first box
matches Spira's 0.808517 + 85.699348i, which a 2015 note and a 2025 preprint have
questioned. With
interval arithmetic, each zero is enclosed in a box of side 0.012 and so is its mirror
`1 - σ + it`. The bound on `∫ S` used for f is the one proved for Dirichlet L-functions,
whose proof needs the Euler product, so the certificate proves nothing about f. The point is only that the certificate refuses and the four
pairs it misses are exactly the ones the argument principle finds.

## The class number formula, |d| ≤ 10^5

For a fundamental discriminant d the class number formula ties `L(1, χ_d)` to the
arithmetic of the quadratic field: `h = w √|d| L(1, χ_d) / 2π` when d < 0 (w = 6, 4 or 2
roots of unity) and `h R = √d L(1, χ_d) / 2` when d > 0, R the regulator. `classno` computes
both sides with nothing shared between them.

The analytic side is the Euler-Maclaurin code from `lfunc`, moved to the real axis
(`LSeries.real`). At s = 1 the pole terms of the Hurwitz zeta functions cancel because
`Σ χ(r) = 0`, and the code evaluates their sum as `-Σ χ(r) log(qu) (e^x - 1)/x` with
`x = (1 - s) log(qu)`, which is exact at s = 1 and stable next to it. The remainder after
12 Bernoulli terms is bounded by the first omitted term (valid for real s), plus a rounding
bound. A second, unrelated evaluation of `L(1, χ_d)` comes from the incomplete gamma series
of the next section. The two agree to 7.4e-15 everywhere.

The algebraic side is Gauss's reduction theory. For d < 0, h counts primitive reduced forms
`(a, b, c)`, `|b| ≤ a ≤ c`. For d > 0 the reduced indefinite forms fall into cycles under
the reduction operator ρ; the number of cycles is the narrow class number h⁺, and
`h = h⁺` when the principal cycle also holds `(-1, b, -c)` (a unit of norm -1), else
`h = h⁺/2`. The regulator comes from the continued fraction of `ω = (d mod 2 + √d)/2`:
`R = Σ log((P_i + √d)/Q_i)` over one period, and the parity of the period gives the norm of
the unit. The code checks that the parity and the principal cycle agree, and the tests check
R against brute-force Pell solutions.

```
zeta-checker classno --max 100000 --chart docs/classno.png
60,786 fundamental discriminants with |d| <= 100,000 (30,392 negative, 30,394 positive)
h from reduced forms equals the analytic formula within its bound: 60,786
largest |formula - h| = 2.84e-13 (d = -98159, h = 508); largest bound 1.86e-07
L(1, chi_d) by Euler-Maclaurin against the incomplete gamma series: largest gap 7.44e-15 (d = -3)
real fields: unit of norm -1 for 8,497 of 30,394; h = 1 for 10,079; narrow class number twice h for 21,897
largest class numbers: h(-95471) = 533, h(90001) = 87 with R = 6.3969
Watkins (2004) Table 4, h with every field inside the range: 24 of 24 counts agree
398 s on 14 workers
```

The last line is an outside check. Watkins (Math. Comp. 2004) found every imaginary quadratic
field with class number up to 100. For each h whose largest |d| in his table is at most
10^5 (h ≤ 23 and h = 25), the number of d < 0 with that class number must equal his count,
and it does: 9 fields with h = 1 (the Heegner list), 18 with h = 2, up to 68 with h = 23.
In the chart, his largest discriminant for each h sits on the lower edge of the cloud, where
it should.

![h(d) against |d| and the distribution of L(1, χ_d)](docs/classno.png)

## No real zeros of L(s, χ_d) in (0, 1)

A real zero of `L(s, χ_d)` close to 1 would be a Siegel zero. For each real character this
checks that there are none in (0, 1) at all, the question Low (1968) and Watkins (2004)
settled for odd characters to much larger moduli, here with a different series. For a real primitive character the completed function is

```
Λ(s) = (q/π)^((s+a)/2) Γ((s+a)/2) L(s, χ) = Σ χ(n) n^a [G((s+a)/2, x_n) + G((1-s+a)/2, x_n)]
G(z, x) = ∫_1^∞ e^(-xu) u^(z-1) du = Γ(z, x) x^(-z),   x_n = π n² / q
```

(the root number is 1 for every real χ). Each `g_n(σ) = n^a [G((σ+a)/2) + G((1-σ+a)/2)]`
is positive and, because `∂G/∂z = ∫ e^(-xu) u^(z-1) log u du` grows with z, increasing on
[1/2, 1]. So on any interval `[α, β]` there,
`Λ(σ) ≥ Σ_{χ(n)=1} g_n(α) - Σ_{χ(n)=-1} g_n(β)`. The checker splits [1/2, 1] into 8
pieces and halves any piece where this lower bound is not positive. Since
`Λ(σ) = Λ(1 - σ)` and the gamma factor is positive on (0, 1), a positive Λ on [1/2, 1]
rules out zeros on all of (0, 1). The series stops at `x_n ≥ 40` with a tail bound from
`G(z, x) ≤ e^(-x)/x` for z ≤ 1. Each G value gets a relative allowance of 1e-12; the tests
measure scipy's `gammaincc` against mpmath at 2.3e-14 or better over the range used, and a
planted series with a zero at σ = 3/4 is refused.

```
zeta-checker realzeros --max 100000
60,786 real primitive characters chi_d with |d| <= 100,000: L(sigma, chi_d) > 0 on [1/2, 1] certified for 60,786, so no real zeros in (0, 1)
smallest certified lower bound for L on [1/2, 1]: 0.000004 (d = -72787)
smallest L(1/2, chi_d) = 0.001798 (d = 14693)
intervals per character: at most 44; evaluation points 559,386
26.9 s on 14 workers
```

Watkins reached 3·10^8 with Epstein zeta functions of binary forms. The point here is a short
certificate that anyone can rerun in half a minute. The smallest lower bound is small only
because pieces are halved until the bound turns positive; L itself stays above 0.0017 at
σ = 1/2 across the range.

## Low-lying zeros and the symplectic prediction

Katz and Sarnak predict that the zeros of `L(s, χ_d)` nearest the central point, averaged
over d, follow the eigenvalues of random symplectic matrices: in units of the mean spacing
the density is `W(x) = 1 - sin(2πx)/2πx`, so zeros are pushed away from s = 1/2. Rubinstein
(2001, arXiv:math/9907213) tested this numerically; `lowzeros` repeats the experiment for
every fundamental 1,000 ≤ |d| ≤ 10^5.

Euler-Maclaurin costs `O(q)` per point, too much for 60,000 characters. On the critical line
the incomplete gamma series above becomes a Fourier integral of one function:

```
Λ(1/2 + it) = 2 Re ∫_0^∞ K(v) e^((1/2+a)v/2) e^(itv/2) dv,   K(v) = Σ χ(n) n^a exp(-π n² e^v / q)
```

K is sampled once at 400 Gauss-Legendre nodes (a sum over about 4√q terms), after which
each value of `Λ(1/2 + it)` is a 400-term dot product. The tests check it against
`|γ factor| · Z(t)` from `lfunc` to 1e-9 relative up to t = 11 (the error grows like
`e^(πt/4)`, since Λ decays and the integrand does not) and the zeros against Turing-certified
ones for d = -163 and 229. Zeros come from sign changes on a 0.01 grid refined by Brent's
method; on the 1,820 discriminants with |d| ≥ 97,000 a 0.0025 grid finds no extra zeros, and
a 0.05 grid missed 2 of 10,941. Each zero is unfolded as `x = θ(γ)/π`, the smooth part of
the zero count, so the mean density is 1.

```
zeta-checker lowzeros --chart docs/lowzeros.png
60,179 real characters chi_d with 1,000 <= |d| <= 100,000: 361,694 zeros with unfolded height x = theta(gamma)/pi below 6
one-level density with phi = sinc^4: symplectic 0.2083, no repulsion 0.6667
|d| (bin centre)  sign   characters  mean of 2 sum phi(x)
1,414             d < 0         306  0.3762 +- 0.0268
...
80,000            d < 0       10927  0.3166 +- 0.0042
1,414             d > 0         305  0.4219 +- 0.0287
...
80,000            d > 0       10946  0.3516 +- 0.0044
fit A + B/log|d| for d < 0: A = 0.2159 +- 0.0270, B = 1.141
fit A + B/log|d| for d > 0: A = 0.2108 +- 0.0288, B = 1.589
density of unfolded zeros on [0, 0.1): 0.0419 (symplectic 0.0217, flat 1); zeros per character below x = 6: 6.010
94 s on 14 workers
```

![Density of unfolded low zeros and the one-level density by |d|](docs/lowzeros.png)

The histogram shows the repulsion at x = 0 and also something the limit law does not have:
beyond the first zero, the density swings with period 1. Gram points are the integers in this
unfolding, and at these conductors Gram's law holds most of the time: 83% of the intervals
`[n, n + 1)`, 1 ≤ n ≤ 5, hold exactly one zero, so zeros pile up near the half-integers. Comparing bin by bin with W therefore says little. The fair comparison is a
smooth test function. With `φ(x) = sinc⁴(x)` the limit is
`∫ φ W = 2/3 - 11/24 = 5/24 = 0.2083`, against 2/3 with no repulsion. Its Fourier transform
is supported in [-2, 2]; Özlük and Snyder proved the symplectic limit under GRH for support
inside (-2, 2), so this test function sits at the edge of what is proved. The family averages sit
at 0.32 to 0.42 and fall slowly with |d|, as lower-order terms of size 1/log|d| predict. A
weighted fit `A + B/log|d|` over the dyadic bins gives A = 0.216 ± 0.027 for d < 0 and
0.211 ± 0.029 for d > 0, both consistent with 5/24 and far from 2/3. The fit is an
extrapolation from log|d| between 7.3 and 11.3, so the error bars matter more than the
central values. Zeros above x = 6 are dropped, which changes the sum by less than 4e-5.

## Four-way races mod 8 and 12

Feuerverger and Martin (2000, arXiv:math/9910184) computed the density of every ordering
`π(x;8,a1) > π(x;8,a2) > ...` under GRH and LI. `multirace` recomputes all of their mod 8
tables and their mod 12 three-way values, then scans the primes to 10^12.

Mod 8 every nonprincipal character is real: `χ_-4`, `χ_8` and `χ_-8`. Under LI the three
zero sums are independent, so

```
E(x;8,a) = (log x/√x)(4 π(x;8,a) - π(x))  →  -c(8,a) + Σ_χ χ(a) Y_χ,   c(8,1) = 3, c(8,a) = -1 otherwise
```

where each `Y_χ = Σ_γ (2/|ρ|) cos θ_γ` is a one-dimensional law with characteristic function
`Π J0(2t/|ρ|)` (the `bias.Law` from the mod 4 race, with a Gaussian tail fixed by the closed
form for `Σ 1/|ρ|²`). An ordering is a polytope in `(y1, y2, y3)`, so its density is a 3-D
integral of a product density. Instead of FM's multidimensional Fourier inversion the code
integrates directly: `y1` on Gauss-Legendre panels cut at the y1-coordinates of every
triple-plane intersection, so the slice integral is smooth on each panel; for fixed y1 the
slice is a convex polygon, `y2` runs on panels cut at its vertices, and `y3` is done exactly
by a cubic Hermite spline of the CDF (values and derivative from Gil-Pelaez). Pairs use a
1-D Gil-Pelaez integral, a separate code path.

```
zeta-checker multirace --mod 8 --limit 1e12 --chart docs/multirace.png
L(s, chi_-4): N(1000) = 868, certified: True
L(s, chi_8): N(1000) = 979, certified: True
L(s, chi_-8): N(1000) = 979, certified: True
sum of the 24 four-way densities minus 1: -9.3e-11
four-way densities summed to each pair, against the 1-D pair integral: 1.1e-10

against Feuerverger-Martin 2000 (51 published values)
...
largest difference 2.0e-07

pi(x;8,a) for a in (1, 3, 5, 7) to 1e+12 in 1048.5 s
counts 9,401,951,850, 9,401,994,474, 9,401,972,490, 9,401,993,203

four-way orderings: density under GRH and LI, log share of [2, 1e+12]
order  delta      observed  first x
7531   0.1924940  0.1218    487
3571   0.1919527  0.1594    149
5731   0.1663386  0.1296    439
3751   0.1648168  0.1102    607
5371   0.1406374  0.1166    61
7351   0.1398456  0.0855    503
3715   0.0015371  0.0013    35,615,130,497
7315   0.0008983  0.0000    588,067,889
...
1573   0.0000006  0.0000    never
```

![The 24 orderings mod 8: density, published value, and what the primes do up to 10^12](docs/multirace.png)

All 51 published mod 8 values agree to within 2.0e-7; the largest gap is the four-way
ordering 3751 (0.1648168 against 0.1648170), inside the "one or two units in the seventh
decimal place" FM give for their four-way table. Mod 12 the three-way values of their
Theorem 1 agree to 6.6e-8. With Gaussian marginals the same integrator matches scipy's
multivariate normal orthant probabilities to 2e-8 in the tests, and summing four-way
densities back to pairs reproduces the 1-D integral to about 1e-10.

The primes are far from these limits even at 10^12. Only 8 of the 24 orderings ever
occur, and before 588,067,889 class 1 is always last: that is where it first takes third
place, the Bays-Hudson (1979) region Martin cites in arXiv:math/0010086. The eighth,
3715, first appears at 35,615,130,497, inside the second stretch where class 1 passes
class 5; the two-class `race --mod 8` scan puts the start of that stretch at
35,615,130,457, which is a separate code path agreeing with it. 3715 then holds for 0.13%
of the log measure of [2, 10^12], close to its limiting density 0.15%, while 7315 (density
0.09%) has only 2.6e-5. The four counts add up to π(10^12) - 1 = 37,607,912,017, the
missing prime being 2.

The scan works on one segment of the sieve at a time and packs the six pairwise
comparisons into a 6-bit code per gap between primes. It sieves each segment once: a
worker returns the net count per class and, for each pair, the range of the pairwise
difference inside the segment measured from 0. Once the counts at the segment start are
known, a pair whose shifted range doesn't contain 0 has the same sign all through the
segment; if all six do, the ordering is constant and its log share is log(hi/lo) without
looking at the primes again. Only segments where some pair might cross or tie are sieved
a second time with the offset known: 1,117 of 3,179 at 10^10, because 3, 5 and 7 stay
close to each other. Inside a segment the classes are counted with int32 cumulative sums
over a lookup of p mod q, and the logs are taken once per run of equal codes instead of
once per gap. Mod 8 to 10^10 on 14 workers went from 18.0 s to 9.0 s with identical
counts, first points and log shares to 2e-13; 10^12 took 1048.5 s on 16 workers.

## Every race up to q = 50, and the Fiorilli-Martin series

Fiorilli and Martin (2013, arXiv:0912.4908) give an asymptotic series for the density of
a race between a nonsquare a and a square b:

```
δ(q;a,b) = 1/2 + ρ/√(2πV) Σ_{ℓ≤K} V^(-ℓ) Σ_{j≤ℓ} ρ^(2j) s(ℓ, j) + O(ρ^(2K+3) / V^(K+3/2))
```

with ρ(q) the number of real characters, `V = Σ_χ |χ(a) - χ(b)|² b(χ)` the variance and the
coefficients s built from the normalized cumulants `W_k` of `log J0`. `inequity` computes the
exact densities for every q ≤ 50 and compares.

The exact side needs every primitive character with conductor ≤ 50 (470 of them, complex
ones included, from `chars`), their zeros certified by Turing's method to height 500, and
`b(χ) = log(q/π) + ψ((1+a)/2) + 2 Re L'/L(1, χ)`. L'(1, χ) comes from the Hurwitz expansion
`(1/q) Σ χ(n) (log q · ψ(n/q) - γ1(n/q))` with Stieltjes constants, because `mpmath.dirichlet`
at s = 1 hangs for some characters. The density depends on a and b only through
`r = a b⁻¹`, since `|χ(a) - χ(b)| = |1 - χ(r)|`, so each q has one race per nonsquare r.

```
zeta-checker inequity --qmax 50 --chart docs/inequity.png
470 primitive characters with conductor <= 50, 254,576 zeros to height 500, all certified: True (183.4 s)
b(chi) from L'/L(1, chi) against the zeros plus the Riemann-von Mangoldt tail above 500: largest gap 1.4e-05
382 distinct densities delta(q;a,1), a a nonsquare, in 41.9 s
V(q;a,1) against Fiorilli-Martin Theorem 1.4 (arithmetic closed form): 1.9e-15

Fiorilli-Martin 2013 Table 8 (top 120 races), 51 rows with q <= 50: largest difference 1.2e-06; races above 0.898647 here 69, listed 69, same set: True
...
Fiorilli-Martin series to order K minus the exact density, 147 races with rho^2/V < 0.1
K  median   90%      max
0  1.4e-03  3.7e-03  1.5e-02
1  6.0e-05  4.7e-04  6.0e-03
2  1.6e-05  2.3e-04  4.6e-03
3  2.4e-06  1.4e-04  4.2e-03
```

![All 382 races with q ≤ 50, and the series error against ρ²/V](docs/inequity.png)

Independent checks, in the order printed: b(χ) from L'/L(1) agrees with the sum over the
zeros plus the Riemann-von Mangoldt tail above 500 to 1.4e-5; V agrees with FM's Theorem 1.4,
an arithmetic closed form through `Λ`, `φ` and `L'/L(1, χ*)`, to 1.9e-15; and FM's Table 8 (the
120 most biased races) has 51 rows with q ≤ 50, all within 1.2e-6. The set of races above its
cutoff 0.898647 is exactly the 69 found here. The two largest gaps are δ(8;7,1) and
δ(24;7,1), where Table 8 itself differs from FM 2000's rigorously bounded 0.9989378 by 1.2e-6;
the value here is 0.99893779. For complex characters FM 2000's own tables are the outlier:
δ(5;2,1) is 0.952140 there, 0.952175 in FM 2013 and 0.9521746 here, and mod 7 and 11 differ
by up to 2e-4 the same way. A Monte Carlo of the random-phase model for δ(19;3,1) (4 million
draws) gives 0.59945 ± 0.00025 against 0.59927 from the quadrature. Heights 250 and 500 give
densities within 3e-8 of each other.

The series has to be read as asymptotic in `ρ²/V`, not in 1/V. On a synthetic law
`Φ(x) = J0(x)^N` the order-K error drops by 2.83, 5.65, 11.3, 22.6 and 44.8 when N doubles,
which is 2^(K+3/2) as Theorem 1.1 says. On the real races the median error falls from
1.4e-3 at K = 0 to 2.4e-6 at K = 3 among the 147 races with ρ²/V < 0.1, but a few never
get below 1e-3 (one row per modulus):

```
 q   a  delta     leading   gamma_1  character
19   3  0.599268  0.614073  0.0190   19.5
25   3  0.613926  0.623772  0.3964   25.7
27  26  0.614708  0.625363  0.4052   27.13
```

`W_k` carries `Σ (1/4 + γ²)^(-k)`, so one zero close to the real axis makes the coefficients
grow geometrically: the character 19.5 has a zero at height 0.0190 and `W_6 ≈ 2941` for the
races mod 19. Its term `(2/|ρ|) cos θ` has amplitude near 4, a bounded arcsine-shaped piece
that no Gaussian expansion captures at V ≈ 50. That is the effect Bays, Ford, Hudson and
Rubinstein (2001) describe for zeros near the real axis.

## Browser pages

[louisbelot.github.io/zeta-checker](https://louisbelot.github.io/zeta-checker/) draws the JSON
that the commands write. Nothing is computed in the browser except the layout. The data
files in `web/data` come from:

```
zeta-checker race --mod 3 --limit 1e12 --json race3.json
zeta-checker race --mod 4 --limit 1e12 --json race4.json
zeta-checker inequity --qmax 50 --json inequity.json
zeta-checker decls mathlib4 --start RiemannHypothesis riemannZeta_ne_zero_of_one_le_re \
    riemannZeta_one_sub --web graph.json
zeta-checker pages --race race3.json race4.json --inequity inequity.json --graph graph.json \
    --graph-source https://github.com/leanprover-community/mathlib4/blob/v4.33.1 \
    --graph-label "Mathlib v4.33.1"
```

`pages` shrinks the raw outputs (about 1 MB per race) to what the
pages draw: 4,000 samples of E(x) and of the zero sum, the law on 401 points, clusters
instead of every region. The two sieves to 10^12 took 492 s (mod 3) and 479 s (mod 4) on 16
workers, with the class counts equal to OEIS as before.

**Races.** One tab per modulus: E(x) against the explicit formula with the stretches where
the squares lead shaded, the Rubinstein-Sarnak law against a histogram of the exact E(x),
the counts, and the clusters. The histogram sits to the right of the law, and the page
says why: the prime squares contribute ½π(√x) log x / √x ≈ 1 + 2/log x + 8/log²x,
and only the 1 is left in the limit. `pages` fits exact minus zero sum against 1/log x
over the 4,000 samples: 1.985/log x + 0.031 for mod 3 and 1.624/log x + 0.052 for mod 4.
Below that, every δ(q;a,1) with q ≤ 50 as a scatter, and per modulus the exact density next
to the Fiorilli-Martin series at K = 0 to 3.

**Declaration graph.** `decls --start` begins the walk at named declarations instead of
whole modules, and `--web` writes the dominator tree in columns (name, kind, location,
own lines, dominated lines and declarations, parent) plus each node's references. The page
is an icicle: width is dominated source lines, a click zooms in, and the side panel lists
what a declaration uses and what uses it, with links into Mathlib's source at the tag.

Mathlib v4.33.1 parses to 263,357 declarations in 8,852 files (103 s). The statement
`RiemannHypothesis` alone reaches 32 of them, all definitions: the statement is cheap. The
proofs are not. From the three roots, 10,684 declarations and 71,197 lines are reached by
name. At the top sit the pieces more than one root needs: `Real.Gamma_one_half_eq`
(10,130 lines, 2,321 of them under the change-of-variables formula) and
`HurwitzZeta.hurwitzEvenFEPair` (8,342 lines, 5,244 of them under the Jacobi theta
functional equation). `riemannZeta_ne_zero_of_one_le_re` dominates 6,414 lines, and 6,162
of those sit under `riemannZeta_one`: Mathlib defines ζ(1) as (γ - log 4π)/2, so the
statement covers s = 1 and its proof goes through the asymptotics of ζ near the pole.

The published graph is Mathlib's, which is Apache-2.0. The same commands run on any Lean
project, including the downloaded development, but that output stays in the local
workspace.

Tests for the page code run with `node --test` in `web/` (scales, ticks, histogram, icicle
layout, search), and `tests/test_pages.py` checks the published data: OEIS class counts,
E(10^12) against the counts, the law integrating to 1, clusters adding up to the region
count, and every tree node at least as large as its exported children.

## Tests

```
.venv/bin/python -m pytest
.venv/bin/ruff check .
```

The tests never touch the network: downloads run against a fake server that drops
connections, ignores ranges and returns short bodies, and archives and PDFs are built
inside the tests.

## License

MIT
