# DEVLOG

## 2026-11-20

First working day. The package, its CI and the whole acquisition side, plus the first
static checks on Lean code.

**Fetching.** `manifest.json` lists the 16 files (remark.pdf, the 14 archive parts,
Masullo's PDF) with size, SHA-256, ETag and Last-Modified. `fetch --record` hashed
the local copies and `fetch --rehash` streamed all 246,277,664 bytes again from the
two servers: every hash matched. The downloader retries 5xx, 408, 425 and 429 with
exponential backoff, fails fast on other 4xx, resumes with Range when the server
answers 206 and starts over when it answers 200. That second case is real: alpo.ge
ignores Range on the archive parts and gives no Content-Length on HEAD. The tests use a
fake opener that drops connections a third of the way in, lies about Content-Length and
returns 503 twice, so none of them touch the network.

**Extraction.** The parts are read through a `RawIOBase` that concatenates files, so
the 239 MB archive is never joined on disk. Pass one decompresses the stream (the gzip
check counts members and catches truncation and trailing junk) and vets every tar
member. Pass two runs only on a clean listing and writes files with mode `xb`. The
released archive passed: 175,190 regular files, no directory entries, no links, no
special files, nothing absolute or with `..`, no case collisions, 1,270,753,280 bytes
of tar.

The first real extraction died on a 270-character path. Long paths are off in this
machine's registry and flipping a system setting for one tool is the wrong fix, so
`fs.long` adds the `\\?\` prefix and every walk and write goes through it. `fs.walk`
also raises on unreadable folders instead of skipping them, since `os.walk` silently
drops what it can't list. A test now builds a 300-character member and runs extract,
inventory and scan over it.

**PDF text.** pdftotext when present (it handles the manuscript's 940 pages in a few
seconds), pypdf otherwise. Pages are separated by `--- page N ---` lines so `find`
can report page numbers, and the outline goes to a separate file. The PDF tests build
a three-page PDF with an outline byte by byte.

**Lake config.** `config` reads lean-toolchain, lakefile.toml and lake-manifest.json:
whether the toolchain is an official release tag, whether each `require` rev matches
the manifest, Lean options and arguments, any key that brings native code
(`precompileModules`, `extern_lib`, link args), which `lean_lib` globs cover which
modules (Lake's `.+` and `.*` semantics), modules no lib builds, and any file that is
not Lean source or Lake config, with ELF, PE, Mach-O and olean magic numbers.

**Masker and scanner.** The design choice that matters: instead of a token stream, the
masker replaces comments and literal contents with spaces and keeps every newline and
every character offset. Regexes then run over code only, at C speed, and line numbers
come straight from offsets. Lean's identifier rules are copied from `isIdFirst` and
`isIdRest` (ASCII letters, `_`, `'`, `!`, `?`, Greek except λ Π Σ, the letter-like
block that holds ℂ ℕ ℝ, subscripts). The scanner prefilters each file with one combined
regex on the raw text, which is sound because masking can only remove matches, never
create them.

**Statements.** Declarations are parsed with their namespace (namespace, section,
mutual, `end` with dotted names, `_root_`), signatures end at `:=`, `where`, a leading
`|` or the next command at column 0. `shape` turns a statement into binders, premises
and conclusion, treating `(_ : P)` as a premise and stopping at an unparenthesized
binder like `∃`, which in Lean extends to the end of the expression. `compare` aligns
two shapes with difflib and diffs mismatched items token by token. The reference
statement is Mathlib's `RiemannHypothesis` at commit 0df444a3, which is the upstream
tag v4.33.1.

**Imports.** `imports` builds the import graph from masked headers (so commented-out
imports don't count, and `public`, `meta` and `import all` from the module system
do), computes the cone of the statement modules and splits a scan's hits into inside
and outside that cone.

**Reading from the tarball.** The first full scan read the extracted files one by one
and crawled: another job had all 16 cores busy, and on Windows every open of a small
file waits for the antivirus. After 15 minutes it had used about a minute of CPU. The
scanner, inventory, import graph and statement trace now take `(path, bytes)` pairs, and
`--archive` feeds them straight from the hashed parts, 14 opens instead of 175,187. On
the same loaded machine the whole scan took 1m56s, the inventory 19s. A test checks
that archive mode and directory mode give identical reports.

**A false positive.** The first real run flagged one `stop`. It was a structure field,
`stop : κ n = tau`, which Lean accepts as a name. `stop` and `admit` followed by a colon
now count as names (`(sorry : T)` still counts, since that is a type ascription), and
the decoy file has a structure with both fields.

All of it ran on the released files today. The outputs are in the local workspace and
stay there until they have been read through.

Next: a Linux CI job that builds only the cone of the main theorems with no secrets and
prints `#print axioms`, after measuring what that build needs; then comparator with a
challenge file holding Mathlib's statement.

## 2026-11-20, second session

Three new pieces: a declaration graph built from source, a triage pass for long
manuscripts, and a check on the context the statement files are elaborated in.

**Statement context.** `statements` now lists, for each root module, which of its
imports are project modules and every `instance`, `attribute`, `set_option`, notation,
macro, `open` or `variable` command in it (comments and strings masked first). A
statement file that imports only Mathlib and has none of these can't have its meaning
changed by a project instance, coercion or notation, because none of them is in scope
when it is elaborated. Anything stated elsewhere in terms of it still has to match it in
the kernel, so that is the file worth checking by hand.

**Declaration graph.** `decls` turns every theorem, def, structure and instance into a
node and every resolvable name in its signature or proof into an edge. Resolution
follows Lean's lookup order: the declaration's namespaces from the innermost out (with
the prefix of a dotted declaration name counted as a namespace, the way Lean opens it
for the body), then the file's `open`s, then the prefix of a dotted name, so a field or
constructor reference lands on its structure. Locally bound names are dropped before
lookup: binders after `fun`, `∀`, `∃`, big operators, `intro`, `obtain`, `have`, `let`,
`set`, `choose`, `with`, binder groups and match arms. Tactic names are dropped too.
Without that, a root-level `def change` in some file collected an edge from every proof
that used the `change` tactic, and a root-level `hm` from every proof with a hypothesis
called `hm`. Both showed up in the first full run as tiny nodes at the top of the tree.
References come from the whole declaration text, so `where` bodies and structure fields
count too; the first version only read what followed `:=` and missed them.

It takes two passes so memory stays flat: pass one records names, pass two resolves.
Edges go in one flat `array('i')` with offsets (CSR), about 4 bytes each, so a graph
with millions of edges fits in a few hundred megabytes of Python. Over the hashed
archive the whole thing (two decompressions of 1.27 GB of tar, two parses of every
file, resolution, dominators) takes about five and a half minutes on this machine
(5m32s for the last run).

The output is the dominator tree of the part reachable from the root modules, computed
with Cooper, Harvey and Kennedy's iterative algorithm ("A Simple, Fast Dominance
Algorithm", 2001): number nodes in DFS postorder, then repeat over reverse postorder,
setting each node's idom to the intersection of its processed predecessors' idoms,
walking two fingers up the current tree until they meet. It converges in a few passes on
graphs like this and needs nothing but arrays. A node's subtree in that tree is the
set of declarations that can only be reached through it, so weighting nodes by source
lines shows where a proof funnels. The tests check it against a brute-force definition
(d dominates v iff v is unreachable once d is removed) on 300 random graphs, and on
an irreducible graph, a loop of two nodes entered from two sides, so that only the entry
dominates either of them.

Limits, also in the README: instances found by type class search, lemmas used by
`simp` or tactics without being named, and generalized field notation are invisible
from source. "Not reached by name" is a lower bound on what the proof uses, not a list
of dead code.

**Manuscript triage.** `manuscript` indexes numbered results from the page-numbered
text, with titles that can contain one or two levels of parentheses. pdftotext's layout
mode keeps indentation, which helped: headers are indented, while a line at the margin
holding only `Theorem 3.1.2.4.` is a sentence that wrapped. The first version took
those as headers and reported numbers declared three times; the rule now is that a
margin line needs a title or text after the period. A reference such as
`Lemma 2.2.2.1(3) provides` is never a header because the title has to follow a space.

Cross-references are assigned to the result whose header precedes them, with citation
brackets blanked out first so `[AB, Lemma 1]` doesn't count. It reports numbers
referenced but never declared, numbers declared twice, gaps in each sequence (checked
against equation labels, which share the counter), and markers in four groups:
unresolved references (`??`), editorial phrases, deferrals and omitted proofs, plus
footnotes that are notes to the author ("3Check this." in pdftotext's output, the
footnote number glued to the text). The bibliography is parsed from the outline's
Bibliography page and every bracket citation is matched against its keys.

Next: the size of a sandbox build compared with Mathlib's, then the Linux CI job that
builds the main theorems' cone with no secrets and prints `#print axioms`, and
comparator with a challenge file holding Mathlib's statement.

## 2026-11-23

An `audit` command that runs every static check on a Lean project and writes one
report, a suite of planted failures it has to catch, and tracking of the upstream
files against an independent verification effort.

**Cross-check.** The Lean community has a public comparator setup for the development
(leanprover-community/riemann-hypothesis, notes in `verification/`). Its notes publish
the SHA-256 of the 14 parts joined: `9631b4f0...f49c7fc`, 239,275,554 bytes. Hashing
the local parts as one stream gives the same digest, so both audits read the same
bytes. Their static scan and this one agree on `addDecl` in one file and on the five
`BuildAid` files that call `modifyEnv`. They count 33 `run_tac`; a plain text search
here finds 32 in 16 files, the same as the scanner, so the gap is not masking. They
also describe two tactics that close a goal with `MVarId.assign`, which skips the
elaborator's type check and leaves the kernel as the only check. The scanner had no
rule for that. It has one now (`MVarId.assign`, medium, only on a qualified call so a
local named `assign` doesn't count), and on the development it finds the three call
sites the notes describe.

Their build numbers also settle where a kernel check can run: 48 cores and 503 GB of
RAM on course for 7 to 10 hours, Lake setup files of about a terabyte unless deleted
during the build, an export of 61.6 GB that peaked at 163 GB. A free GitHub runner has
16 GB and 14 GB of disk, so no sandbox workflow was added. The README says so.

**Tracking upstream.** The manifest now records the joined digest of a split archive,
and `extract` checks it before reading a member (`--record` stores it the first time).
`fetch --upstream` also asks for the part after the last one. The server returns 200
and an HTML page for any path, so a status code says nothing; the probe reads the
content type. Run today: all 16 files unchanged, `part15` is an HTML page.

**audit.** One pass that loads the Lake config, finds the root modules (the `roots` of
each `lean_lib` without globs), parses their theorems, builds the import graph and its
cone, scans every file for hatches and traces every name the statements use. Findings
have a severity, a code, a place and the text, sorted on all five fields so the JSON is
the same however the files are read. The exit code is 2 for critical, 1 for high.

The import cone sets the severity. A hatch outside the cone is `low`, since nothing the
statements import can reach it; inside, it keeps the scanner's risk. Options set to
`false` or `0` are counted, not listed: on the development every one of the 11,203
`set_option autoImplicit` lines sets it to `false`, which only makes elaboration
stricter.

Hypotheses on the root theorems are checked one by one: `False`, `¬ True` or `⊥` is
vacuous, a hypothesis equal to the conclusion or naming the statement is circular, and a
hypothesis using a project-declared name is high. The first version looked for that name
anywhere in the cone and flagged `DirichletCharacter.LFunction` in two GRH statements,
because the development declares a `def LFunction` in two namespaces of its own. That was
wrong in principle: those statements are Props defined in `Statements.lean`, which
imports only Mathlib, so nothing from the project is in scope where their names are
resolved. Each theorem now carries the file its statement is elaborated in (the Prop's
file when it unfolds one), and a declaration is high only if its module is in that
file's import cone.

Lake options get the same ranking as `set_option`, read from `leanOptions` (nested
tables flattened to dotted names) and from `-Dname=value` in `moreLeanArgs` and
`weakLeanArgs`. `debug.skipKernelTC = true` in a lakefile would turn the kernel off for
a whole library and never show up in a `.lean` file.

A bug the self-review caught: findings were deduplicated through a set, so two hatches
of the same rule on one line collapsed into one. The test that reads the files in
reverse order now also counts them.

**Planted failures.** `tests/test_audit.py` writes small fake projects, each with one
trick: a `False` hypothesis, `¬ True →`, RH assumed to prove RH, a hypothesis defined in
the project, an extra `axiom`, `skipKernelTC` in source, in `leanOptions` and as a `-D`
argument, `sorry` behind a macro, `native_decide`, a goal closed by `MVarId.assign`, a
project `riemannZeta` the statement can see, notation over the statement's name, the
critical line moved to 1/3, no RH theorem, a `lakefile.lean`, a module named like a
Mathlib file, a manifest that disagrees with the pin and an unofficial toolchain. All
are flagged at medium or above. A clean project is the control and gives nothing.

On the extracted development the audit took 3m15s on the second run (6m22s the first,
with another scan running alongside); the findings stay in
the workspace with the rest of the report.

Next: Lean challenge files for the standard equivalent forms of RH (Robin, Lagarias,
Li, Nyman-Beurling), checked in CI against Mathlib only, and the manuscript triage made
generic for any PDF claim.

## 2026-11-24

A statement library of RH and its standard equivalents, written in Lean against the
pinned Mathlib and built in CI, the audit taught to recognise them, and numerical
checks of each criterion against published values.

**The Lean side.** `challenges/` is a Lake project on Mathlib v4.33.1, the same commit
the development pins (the manifest is Mathlib's own, with the packages marked
inherited). `ZetaForms` has one `def ... : Prop` per form: `HalfPlane` (no zeros with
`1/2 < re s`), `GRH`, `GRHPrimitive` and `GRHHalfPlane`, `Robin`, `Lagarias`, `Mertens` (Littlewood's
`M(x) = O(x^(1/2+ε))`), `Li` and `BaezDuarte`. Every Mathlib name was looked up in a
shallow clone of the pinned tag before writing, and the first CI run built all of it.
The build is 2.5 minutes, nearly all of it the cache download.

Writing them down meant dealing with Mathlib's junk values. `completedRiemannZeta 1`
is a number, so the textbook `ξ(s) = s(s-1)/2 · Λ(s)` is `0` at `s = 1` instead of
`1/2`, is not differentiable there, and `deriv` at 1 returns 0. A Li criterion on top of
it would have λ_1 = 0 for free. `riemannXi` is defined from the entire
`completedRiemannZeta₀` as `(s(s-1)Λ₀(s) + 1)/2`, using
`Λ = Λ₀ - 1/s - 1/(1-s)`, which Mathlib states for every s. `Sanity.lean` proves
`riemannXi 1 = 1/2` and that `riemannXi` equals the textbook ξ off 0 and 1. The
Báez-Duarte distance is a lower Lebesgue integral, because the Bochner integral of a
non-integrable function is 0 and `0 < ε` would make the statement trivial. The GRH strip
is open, which keeps out the pole of the trivial character and the zeros on `re s = 0`
that an imprimitive character gets from its Euler factors.

`Challenges/` has one comparator challenge per form and `comparator/` the configs. The
workflow checks that `ZetaForms` builds with no `sorry` and each challenge with exactly
one.

**Proofs.** `Equivalences.lean` proves `HalfPlane ↔ RiemannHypothesis` and
`GRH → RiemannHypothesis`. There is no Lean on this machine, so the lemma names were
grepped from the pinned Mathlib clone and the proofs were checked only in CI; both
built on the first run, and the second run only removed a dead `first` branch and a
deprecated `push_neg` that the linters pointed at. The interesting step is the left
half of the strip. A zero with `re s < 1/2` gives a zero at `1 - s` through
`ζ(s) = 2 (2π)^(s-1) Γ(1-s) cos(π(1-s)/2) ζ(1-s)` unless a factor vanishes. The power
and Γ never do here, and `cos(π(1-s)/2) = 0` forces `s = -2k`: for k ≥ 1 that is a
trivial zero, which RH excludes, k = 0 is `s = 0` where `ζ = -1/2`, and k < 0 is right
of the line. GRH → RH specializes to the trivial character mod 1, whose `LFunction` is
`riemannZeta` by `LFunction_modOne_eq`, and uses non-vanishing on `re s ≥ 1` to land in
the strip.

**audit.** A root theorem is matched against the library before the old riemannZeta
fallback: by name (`theorem x : ZetaForms.Robin`), by exact tokens, or by key constants
(`sigma` and `eulerMascheroniConstant` for Robin, `sigma` and `harmonic` for Lagarias,
`LFunction` plus `IsPrimitive` for primitive GRH). Key constants are collected through
the project's own definitions, so a Li statement written as `0 ≤ lam n` with `lam`
defined via `iteratedDeriv` still matches. An exact match is an `info` finding naming
the form and the paper; anything else is compared line by line like an RH restatement.
Moving Robin's threshold from 5040 to 2520 gives
``premise: `2520` here, `5040` in reference``. Running the audit on `challenges/` itself
is now a test: ten theorems (RH and the nine forms), each matched exactly, ten `sorry` findings and nothing
else at medium or above.

A bug found on the way: `lake.roots` skipped a `lean_lib` with no `roots` key, but Lake
defaults the roots to the library's name. The development lists its roots explicitly,
so its audit was unaffected.

**criteria.** Robin's exceptions up to 10^5 are exactly OEIS A067698 (27 terms, the
last 5040). Lagarias holds up to 10^5 with equality only at n = 1; the closest call is
n = 12 at 1.1% slack.

The Li coefficients come from the Keiper-Li series `log ξ(1/(1-z)) = log ξ(0) +
Σ λ_n z^n/n`. The map `z ↦ 1/(1-z)` sends the unit disk onto `re s > 1/2`, so under RH
the series converges on the whole disk, with the zeros on its boundary. Sampling
`log ξ` on `|z| = 0.8` at 512 points, unwrapping the phase and taking a DFT gives the
coefficients; the aliasing error is about `0.8^512`, and the cancellation costs
`0.8^-n` relative to 30-digit arithmetic. If the unwrapped phase does not close the
loop, there is a zero inside the circle and the function raises. Against Maślanka's
table (arXiv:math/0402168) every printed digit agrees for n = 1 to 15 and at n = 100
(118.603775377). λ_1 and λ_2 also agree to 1e-14 with their closed forms,
`1 + γ/2 - log(4π)/2` and `1 + γ - γ² + π²/8 - log 4π - 2γ_1`. A first version of the
test used 128 points and was off by 5e-13 at λ_1, which is the `0.8^128` aliasing term.

For Báez-Duarte, the Gram matrix of `{1/(kt)}` in `L²(0,∞)` has Vasyunin's closed form
with cotangent sums, and `⟨1_(0,1], {1/(kt)}⟩ = (1 - γ + log k)/k`. The tests check
Vasyunin against direct integration (in `u = 1/t` both functions are linear on every
unit interval, so each piece integrates exactly, plus the periodic tail), to 1e-6.
`d_N²` comes from a Cholesky factorization grown one row at a time, so all N up to 60
cost one O(N³) pass, in 2 seconds at 40 digits. `d_N² log N` sits near 0.047 from N =
7 on, just above the 0.04619 that Báez-Duarte, Balazard, Landreau and Saias give as the
lower limit when the zeros are simple.

**On the development.** The first run of the new audit on the extracted development
reported 11 more `medium` findings than on 2026-11-23, all on the three GRH statements
in `src/Main.lean`. Two of the causes do not change the proposition: `{N : ℕ}` against
`(N : ℕ)`, and `χ.LFunction s` against `DirichletCharacter.LFunction χ s`. `compare`
now drops binder brackets and rewrites `v.f` to `T.f v` when `v` is bound with head
type `T` and the other side spells it that way. The third was the zero hypothesis placed
after the strip bounds instead of before; a premise that only moved is now an `info`
finding (`statement-reordered`). The rest were on
`LFunction_ne_zero_of_half_lt_re`, compared against the strip form because it is the
half-plane form of GRH and the library did not have one. It has `GRHHalfPlane` now, and with several GRH forms sharing `LFunction`
the lookup now breaks ties by token similarity.

Final run, 3m31s on a warm cache (17m36s cold): critical 0, high 44, medium 45, low 2,
info 15. Against 2026-11-23 the only differences are three new `info` findings: the
half-plane theorem states `ZetaForms.GRHHalfPlane` exactly, and the two strip theorems
match `GRH` and `GRHPrimitive` up to the position of the zero hypothesis.

Next: Robin failing at 5040 proved in Lean, a comparator run end to end on a small
solution (the HalfPlane equivalence), and certified interval enclosures for the Li
coefficients.

## 2026-11-26

Three checks of RH criteria got stronger: the Li coefficients are now computed three
independent ways, one of them certified; the Báez-Duarte distances go to N = 2000;
and the lean workflow proves that Robin's threshold 5040 is sharp.

**Li from the zeros (`li.from_zeros`).** A conjugate pair of zeros on the line adds
`4 sin²(n arctan(1/2γ))` to `λ_n`. Summing the first K zeros misses a lot (200 zeros give
91% of `λ_10`), so the tail past the height T is the integral of the term against the
smooth count `M(t) = (t/2π) log(t/2πe) + 7/8`, plus `f(T)(M(T) - K)` for the mismatch
at T. Against the contour value the error at n = 1 is 1.4e-6 with 25 zeros, 3.0e-7 with
50, -1.7e-9 with 100, 1.2e-8 with 150 and 1.5e-9 with 200, and scales like n². It is not
monotone in K: what is left is the integral of S(t) against the term, which depends on
where T falls. A rigorous bracket comes from integrating by parts and replacing N(t) by
Trudgian's 2014 bound, `|N(t) - M(t)| ≤ 0.112 log t + 0.278 log log t + 2.510 + 0.2/t`
for t ≥ e. That needs the term decreasing past T, so `from_zeros` refuses
`2n arctan(1/2T) > π`. The checks: every contour value for n ≤ 20 lies in the bracket
with 100 zeros, and the Trudgian bound contains the true counts at heights 20, 100,
1000 and 10,000 (1, 29, 649 and 10,142).

**Archimedean split.** `ξ(s) = π^(-s/2) Γ(1 + s/2) (s - 1) ζ(s)` and the Keiper-Li
coefficients add over the factors. Expanding `log Γ(3/2 + u/2)` with
`ψ^(k-1)(3/2) = (-1)^k (k-1)! ((2^k - 1) ζ(k) - 2^k)` and using `λ_n = Σ_k k C(n,k) c_k`
for `log ξ = Σ c_k (s-1)^k` gives
`1 - (n/2)(γ + log π + 2 log 2) + Σ_{k=2}^n (-1)^k C(n,k)(1 - 2^-k) ζ(k)`. The
alternating sum loses about n/3 digits, so it runs at 30 + n/3. It matches the contour
on the Gamma factor alone to 1e-12 for n ≤ 20, and the finite part at n = 1 is exactly γ.
`keiper` now takes the log of any factor, which is what made that test possible.

**Certified enclosures (`enclose.py`).** The contour again, in `mpmath.iv`, with ζ by
Euler-Maclaurin (20 terms, 12 corrections, Rubinstein's remainder bound) and Γ by
Stirling shifted to `w + 20` with the `sec^(2m)(arg/2)` bound. The first attempt used a
shift of 10, and the Stirling remainder (1.6e-21) dominated the width of ξ; at 20 it is
below 1e-27. The two things the float version trusts are bounded:

- Aliasing needs an a priori bound on all `λ_k`. Expanding `1 - (1 - 1/ρ)^k` to second
  order and summing over the zeros (`Σ 1/ρ` in symmetric order is `λ_1`) gives
  `|λ_k| ≤ k λ_1 + k² e^(k/14) S` with `S ≥ Σ_{γ>0} 1/γ²`, using only that there are
  no zeros below height 14. S comes from `2∫_14^∞ N(t)/t³ dt` with Trudgian's bound and
  `log log t ≤ log t`, all in closed form: 0.0418 against a true 0.0231. The aliasing
  sum is then two geometric series and needs `r e^(1/14) < 1`, so `r < 0.931`.
- The branch of `log ξ`: the same bound gives a bound on `|F'|` on the circle, so on how
  far the log moves between samples (0.30 for r = 0.8, M = 512). Each sample is rotated
  by the previous phase before the principal log, and the code checks that half the
  previous width plus the step stays below π/2.

Results: λ_1 to λ_30 enclosed with widths 1.7e-27 to 3.3e-23 at 30 digits in 2 s, all
positive; λ_100 at 40 digits and 1024 points in an interval of width 3.9e-16 around
118.6037753768. Each enclosure contains the 40-digit closed form of λ_1, Maślanka's
printed λ_10 and λ_100, and the float contour values. Endpoints print rounded outward;
the first version used `nstr`, which rounds to nearest and could have printed a lower
end slightly above the true one.

**Báez-Duarte to N = 2000.** `V(h, k)` depends only on `h mod k`, so a k×k product per k
gives every entry, and one float64 Cholesky factorization gives `d_N²` for all N. N =
1000 in 2.3 s, 2000 in 17 s. Agreement with the 40-digit version is 1.5e-15 at N = 30,
and the Gram matrix condition number is 3.5e5 at N = 300 and 1.5e7 at N = 2000. The
obvious next step would be a reciprocity law making each cotangent sum O(log k). It is
not needed at this size, and Bettin and Conrey's reciprocity for these sums
involves the period function of an Eisenstein series, not an elementary formula, and the
vectorized direct sums are fast enough. `d_N² log N` first goes below `2 + γ - log 4π`
at N = 41, is below it for 1,531 of the N up to 2000, bottoms out at 0.0442 at N = 695
and is 0.0465 at N = 2000. Chart in docs/img/baez_duarte.png.

**Robin is sharp, in Lean.** `ZetaForms/RobinSharp.lean`:
`e^γ · 5040 · log log 5040 < σ(5040)`, plus `robin_threshold_sharp`, the negation of
Robin's statement with 5039. Margins were planned in Python: γ < 0.5812 from
`γ < H_128 - 7 log 2` (true value of the right side 0.581117), `e^0.5812 < 1.7883` with
10 Taylor terms (bound 1.7881830), `log 5040 < 8.53` and `log 8.53 < 2.145` from 30 and
20 terms of the exponential series. Product 19332.96 against 19344. Lean is not installed
here, so the proof went through CI on a scratch branch; the first run failed only on a
cast (`exact_mod_cast` would not move `harmonic 128 < q` from ℚ to ℝ, fixed with
`Rat.cast_lt` and `push_cast`); the second built in 2m23s. `σ(5040)` by
`decide +kernel` on the divisor sum and `H_128` by `norm_num` were both fine.

Tests: 180 pass in 24 s. Every commit was checked out on its own and passes tests and
ruff.

Next: a comparator run end to end on a small solution (the HalfPlane equivalence), the
de Bruijn-Newman form, and alpha-equivalence in the statement compare.

## 2026-11-27

Three things today: the statement compare now works up to alpha-equivalence, Robin's
inequality is checked on every colossally abundant number up to 10^(10^10.02), and
the de Bruijn-Newman family is in the library as a Lean form with numerics behind it.

**Alpha-equivalence.** `statements.compare` used to treat `∀ (z : ℂ), ...` and
`∀ (s : ℂ), ...` as different statements, and a named hypothesis `(hz : P)` as a
binder where Mathlib writes `(_ : P)`. Both now normalize before the line-up:

- binder groups split, binder predicates expanded (`∀ ε > 0, P` to `∀ ε, ε > 0 → P`),
  and a binder whose name nothing later mentions becomes a premise. That last one is
  exact: `∀ (h : P), Q` with `h` unused is the same Pi type as `P → Q`.
- top-level binders are paired in order by their types (themselves renamed so far),
  so dependent types like `DirichletCharacter ℂ N` pair up after `N` does. Each pair
  gets a fresh `§v0`-style name. Unpaired ones get side-specific names, so they can
  never accidentally agree.
- `rename` walks the tokens with a stack of scopes. A binder keyword (`∃`, `∀`, `fun`,
  `λ`, `∑`, `⋃`, ...) opens a scope at the current bracket depth; names are collected
  until `:`, a binder predicate or the body separator, with nested parens in a type
  not counted as names; the scope closes at the first bracket that closes below it.
  `{x | p}` and `{x : T // p}` get the same treatment. Inner binders get positional
  names, so `∃ n, ...` and `∃ m, ...` agree.

Status is decided on the canonical text; the displayed diff renames our side to the
reference's names, so a renamed statement with one wrong constant reports only that
constant. `forms.lookup` now uses the same test for an exact match. A first version
of the binder walker reset "in a type" on every open paren, which made `Set (ℂ)` bind
`ℂ`; the test with a parenthesized type caught it.

Tests: hand cases for capture (`∀ x, x = y` vs `∀ y, y = y` differ), shadowing, scope
ending at a bracket, and a randomized test that renames every bound variable of all
11 forms 20 times with random names and checks they still match. No two forms match
each other.

**Robin on CA numbers.** The exponent of p in the CA number for ε steps from k - 1 to
k at `ε(p, k) = log(1 + (p - 1)/(p^(k+1) - p)) / log p`, and that step multiplies
σ(N)/N by exactly `p^ε(p,k)`. So the whole sequence is a merge of sorted events, and
`log N` and `log σ(N)/N` are cumulative sums. The k = 1 events come straight off a
segmented numpy sieve in order (ε(p, 1) decreases in p); the k ≥ 2 events only exist
for p up to about 2√x and are merged per segment.

Two float concerns, both measured rather than assumed. The sums: a naive
`n · U · total` bound was 1.7e-6 at 10^9 primes, bigger than the margin (2e-7). The
real error is much smaller because each segment's local cumsum is over a small total
and the carry adds one rounding per segment, so the bound is accumulated that way:
1.6e-9 at the end. The order: if two critical values were within float error the
merge could swap them and skip a CA number. The smallest relative gap between
consecutive values over the whole run is 8.2e-14, against about 2e-16 error.

Run to largest prime 2.4e10: 1,050,206,459 CA numbers, largest 10^10,423,115,272,
134 s. Robin holds at every one with margin minus error bound at least 2.07e-7. Checks:
first 16 terms against OEIS A004490, first 10 by brute-force argmax of
σ(m)/m^(1+ε) over m ≤ 300,000, the CA numbers ≤ 5040 are all Robin exceptions and
55440 isn't, Robin's unconditional bound `e^γ log log n + 0.6483/log log n` holds on
the first terms, and the 337 CA numbers past 5040 with primes up to 2000 recomputed exactly with mpmath at 40 digits.

The scaled margin `D(N) = (e^γ log log N - σ(N)/N) √(log N)` climbs from 0.236 at
55440 to about 1.64 near log N = 1000 and then settles onto Ramanujan's
`e^γ(2√2 - 4 - γ + log 4π) = 1.3932` (his limsup bound under RH), dipping to 1.370 at
log N = 3.9e9. Chart in docs/img/robin_colossal.png. The local plan said "only CA numbers
can be the first counterexample"; that's not quite what's known (Akbary and Friggstad
showed the least counterexample is superabundant). What Robin proved is that a
failure implies CA failures and that CA numbers bound everything between them, which
is what the scan uses. README says that.

**de Bruijn-Newman.** `ZetaForms/DeBruijnNewman.lean` defines Φ, `H_t` as a Bochner
integral over `Ioi 0`, and the form "every zero of `H_t` is real for every t > 0".
The usual "Λ ≤ 0" is avoided because `Real.sInf` is 0 on empty or unbounded sets, so
the sInf version only means RH together with de Bruijn's and Newman's theorems. Built
in the lean workflow on a scratch branch first (2 min, one sorry in the challenge).

`debruijn.py` evaluates `H_t` and its z-derivatives by differentiating under the
integral, at a precision that grows with x since `H_0(x) ≈ e^(-πx/8)`. `H_0(z)` matches
`ξ(1/2 + iz/2)/8` to 1e-14 at real and complex z, the heat equation holds by finite
differences to 1e-8, and the zeros of `H_0` are `2γ_k`. The zero velocity `H_zz/H_z`
against `2 Σ 1/(x_k - x_j)`: the first tail estimate (just the smooth density from the
last zero on) got worse going from 100 to 300 zeros, because it ignored where the
step function sits at the cutoff. Adding `-f(A)(J - N̄(A))` fixed it: 300 zeros now
agree to 4e-8. Six zeros tracked over t in [-0.5, 0.5] with Newton plus a velocity
predictor, chart in docs/img/debruijn.png. They all drift left at 0.47 to 0.96 per unit t.

Tests: 234 pass in 37 s.

Next: comparator end to end on the HalfPlane equivalence in CI, the Bettin-Conrey-Farmer
coefficients for Báez-Duarte, and a forms report over the development's root theorems.

## 2026-11-30

Two more criteria in the library with numerics behind them, the Bettin-Conrey-Farmer
coefficients for Báez-Duarte, and a forms report over a development's root theorems.

**Riesz and Hardy-Littlewood forms.** `ZetaForms/Riesz.lean` states both criteria as
`|f(x)| ≤ C x^(±1/4+ε)` for `x ≥ 1`. Riesz is `x Σ μ(n)/n² e^(-x/n²)`, the Möbius
rewrite of his power series. Hardy-Littlewood needed care: the natural Möbius form
`Σ μ(n)/n e^(-x/n²)` only converges conditionally, and Lean's `tsum` is 0 on anything
not absolutely summable, so that form would have been `|0| ≤ C x^(-1/4+ε)`. It is
written as `Σ μ(n)/n (e^(-x/n²) - 1)` instead, the same function because `Σ μ(n)/n = 0`,
and absolutely summable. `riesz_summable` and `hardyLittlewood_summable` prove both
families summable for `x ≥ 0` (dominated by `1/n²` and `x/n³`), so the definitions are
the intended functions. First CI attempt failed on a missing `noncomputable`, second
built clean on a scratch branch.

**Numerics.** `riesz.py` computes both functions three ways: the power series in
mpmath (digits grow with x to absorb the cancellation), the Möbius sums, and the
explicit formula over zeros from Mellin inversion,
`Riesz(x) = Σ_ρ Γ(1 - ρ/2) x^(ρ/2) / (2ζ'(ρ)) + Σ_m m! x^(-m) / (2ζ'(-2m))`, with the
analogous `Γ((1-ρ)/2) x^((ρ-1)/2)` for Hardy-Littlewood. Up to x = 100 all three agree
to 1e-10 or better. At x = 0.5 the explicit formula was first off by 6e-8: the
trivial-zero series has terms around 1e6 that cancel, so it now runs at 30 digits.

The first tail bound for the Möbius sums (`|μ| ≤ 1`, giving `x²/(3K³)`) was about the
size of the signal, because the wave is small: `Σ |Γ(1 - ρ/2)/ζ'(ρ)| = 7.8e-5`. Summation
by parts twice against `|M(n)| ≤ √n` (true up to 10^16, Hurst 2018) gives
`(15/7) x² K^(-7/2)` for Riesz and `(11/5) x K^(-5/2)` for Hardy-Littlewood, which is
a factor `√K` better. With K chosen per x for 1% of the amplitude, 120 points up to
x = 1e9 take 7 s, and the largest gap between the Möbius sum and the 30-zero explicit
formula is 17% of the bound. The first zero carries 99.6% of the amplitude; the
trivial-zero term `-16.4/x` dominates Riesz until x is about 2e4. Chart in
docs/img/riesz.png.

**Bettin-Conrey-Farmer.** `c_k = -μ(k)(1 - log k / log N)`. Splitting
`c = a + β/log N` makes the distance a combination of prefix sums and prefix quadratic
forms `Σ_{i,j≤N} u_i G_ij v_j`, which come out of one `tril(G) @ v` and a cumsum. So
every N up to 2000 costs 0.02 s after the 14 s Gram matrix. Checked against direct
quadratic forms (1e-12) and against an independent exact integration at N = 3 and 4:
substitute `u = 1/t`, the integrand is `(p + qu)²/u²` on each `[m, m+1]`, sum 5000
periods of `lcm(1..N)` and add the periodic tail. That also settles the sign of `c_k`.

The BCF distance is 11 times the least-squares optimum at N = 2000 and falls slowly.
`d_N² log N = C + c/log N` fits the whole range from N = 10 with `c = 3.55`; C comes
out 0.0458 over 200..2000 and between 0.047 and 0.049 for windows up to N = 4000
(Gram matrix 109 s there), against the predicted 0.0462. A `1/log² N` term makes the
fit unstable. Chart in docs/img/bcf.png.

**Forms report.** `forms --audit report.json` turns an audit report into Markdown: a
table of root theorems with the closest form, its relation to RH and whether the match
is exact, then the line-by-line difference for each inexact match.

Rerun on the extracted development (16.5 min cold, same 44 high, 45 medium, 2 low
findings as on 11-24) and rendered to the workspace as reports/forms_2026-11-30.md. Of
the five root theorems, `riemannHypothesis` is Mathlib's statement and
`LFunction_ne_zero_of_half_lt_re` matches `GRHHalfPlane` exactly. The other three
differ in how they are written: `RiemannZetaZerosOnLine` writes the trivial zeros as
`-2 * ((n : ℂ) + 1)` where the reference leaves the cast implicit, and both GRH
statements put `LFunction χ s = 0` after the strip premises instead of before. Whether
the cast elaborates to the same term is for the kernel check to say.

Tests: 274 pass in 40 s, each of today's commits passes on its own.

Next: comparator end to end in CI on the HalfPlane equivalence (landrun from source,
lean4export at the pinned tag; comparator is now `lake comparator` in Lean v4.35.0, so
note that too), manuscript triage for any PDF, and a browser view of the declaration
graph.

## 2026-12-01

Comparator now runs end to end in CI on seven solutions with known verdicts, and a new
`bounds` command checks Schoenfeld's RH bounds and Büthe's ψ bound at every real x up
to 10^9.

**Comparator in CI.** The challenge is `E2E/HalfPlaneIffRH.lean`,
`halfPlane_iff_rh : ZetaForms.HalfPlane ↔ RiemannHypothesis`, which
`ZetaForms/Equivalences.lean` already proves. It lives in its own `E2E` library so the
form library and its one-to-one test with `Challenges/` stay as they were. Seven
solutions sit in `challenges/solutions/` with the expected outcome in `cases.json`:
the real proof, a different statement, a redefinition of `ZetaForms.HalfPlane`, the
theorem stated as an axiom, a proof from a new axiom, `sorry`, and an ill-typed proof
(`True.intro`) added with `addDecl` under `debug.skipKernelTC`. The expectation for a
rejection is the reason comparator must print, not only a nonzero exit, so a solution
rejected for the wrong reason (a build failure, say) fails the job.

`zeta-checker judge` copies each solution to `challenges/Solution.lean`, runs the
comparator command, and records the verdict, the reason (the `uncaught exception` line
plus what follows), the time and the static scanner's hits. It refuses to run if a
`Solution.lean` is already there, since it deletes its own at the end. Unit tests drive
it with a fake comparator script: a faithful one gives every expected verdict, a lenient
one that accepts everything fails all six planted cases.

Toolchain, all pinned: landrun from source at the commit lean-eval's replay images use
(their notes say the tagged release lacks fixes comparator needs); lean4export at
15f6055, the commit comparator's v4.33.0 manifest pins, with its toolchain file
replaced by the challenges' v4.33.1 because lean4export reads .olean files; comparator
at the v4.33.0 tag. Comparator's README runs it under
`systemd-run --user --property=RestrictAddressFamilies=~AF_UNIX` to close a landrun
hole; on the runner that works after `loginctl enable-linger` and setting
`XDG_RUNTIME_DIR`, with `--wait --pipe` in place of `--pty`.

First run on a scratch branch passed every case. Build of the three tools 52 s, Mathlib
cache 85 s, the seven cases 10.5 min: 165 s for the real proof (builds and replays the
Equivalences closure), about 70 s for each early rejection, 120 s for the kernel case,
which gets through statement and axiom checks and fails only at the replay. The static
scanner flags four of the six planted files from the text alone; the different statement
and the shadowed definition look clean as text and only the export comparison catches
them.

Comparator was merged into Lake in v4.35.0 as `lake comparator` and `lake check`,
sandboxed with bubblewrap. Lean v4.35.0 also removes `Lean.reduceBool`, `reduceNat` and
`trustCompiler`. The challenges stay on v4.33.1 with the development's Mathlib, so the
standalone tool fits; the scanner keeps its rules for those names since older projects
still use them.

**Explicit bounds.** Schoenfeld (1976), under RH: `|ψ(x) - x|` and `|θ(x) - x|` below
`√x log²x / 8π` from 73.2 and 599, and `|π(x) - li(x)|` below `√x log x / 8π` from
2657. Büthe (2018): `|ψ(x) - x| ≤ 0.94√x` for `11 ≤ x ≤ 10^19`, proved by computation.

Between consecutive prime powers each function is constant and the comparison function
increases, so the deviation peaks at an end of the interval and the bound is least at
its left end. Checking `max(v_k - g(q_k), g(q_(k+1)) - v_k) < B(q_k)` at every prime
power covers every real x, which is stronger than sampling. A segmented numpy sieve runs
in 4M blocks with the higher prime powers merged in; the last interval is closed with a
sentinel at limit + 1. `li` is anchored with mpmath at each block start and integrated
across prime gaps with 6-point Gauss-Legendre: 3 points left 2.6e-5 of error on the
first gap [2, 3], 6 points stay under 1e-8 up to 10^4 and 1e-9 at 10^8. The rounding
allowance is `4 n ε` times the largest value in a block, 0.18 at 10^9 against a bound
of 5.4e5.

`last_failure` finds the supremum of the failure set exactly on [2, 10^4]: per step
interval, a failure at the right limit means the supremum is the next prime power,
otherwise a failure at the left end is followed by a bisection for the root. θ and π
fail right up to 599 and 2657, so Schoenfeld's thresholds are sharp. ψ already holds
from 59, so 73.2 is safe with room. Büthe's bound fails right up to 11, matching his
statement.

To 10^9 in 16.9 s: π(10^9) = 50,847,534, θ(10^9) = 999,968,978.58, ψ(10^9) =
1,000,001,595.99. Worst ratios to Schoenfeld's bounds are 0.9956 at x = 89, 0.9954 at
797 and 0.9801 at 2657, falling to 0.06, 0.12 and 0.13 in the last decade. θ(x) < x and
π(x) < li(x) for every x in [2, 10^9]. Büthe's ratio peaks at 0.946 at x = 13 and stays
between 0.72 and 0.86 per decade after that. Tests check π(10^k) against the table to
10^6, θ and ψ against trial division at 20,000, that block size doesn't change any
result, the thresholds, and that a bound started below its threshold is caught.
Chart in docs/img/bounds.png.

Tests: 301 pass locally.

Next: nanoda as a second kernel in the judge, more planted solutions (`implemented_by`,
`native_decide`, a modified copy of a ZetaForms module), the explicit formula for ψ with
a truncation bound, and Turing's method to certify the zero count to a height.

## 2026-12-02

Turing's method and the explicit formula. Both use only zeros the tool finds and
certifies itself, so the numerics no longer lean on mpmath's `zetazero` above height 200.

**Z(t) with an error bar.** Riemann-Siegel with the `C0` and `C1` corrections and
Gabcke's remainder `0.053 t^(-5/4)` for `t ≥ 200`. My first version had only `C0` and
used 0.053 by mistake; comparing with mpmath showed errors ten times the bound, because
0.053 belongs to the two-term formula (the one-term remainder is `0.127 t^(-3/4)`).
Adding `C1` fixed it and also cut bracket widths by a factor of a few hundred near
`t = 1000`. `C1` needs `Ψ'''`, done once as a degree-63 Chebyshev fit of mpmath's
third derivative at 40 digits. `C0` is evaluated through the identity
`cos A / cos B = (sin A0 / sin B0) · sin(A - A0) / sin(B - B0)` around the pole `p0`,
where `A - A0 = 2π(p - p0)(p + p0 - 1)` factors exactly, so nothing cancels near
`p = 1/4, 3/4`. The worst observed remainder over 4,500 heights in [200, 20000] is
`0.0520 t^(-5/4)`: Gabcke's constant is nearly sharp, which is a decent sign that the
formula and the bound are paired correctly. Below 200, signs come from mpmath at 20
digits with no explicit remainder; that region only feeds the lower bound on the count.

**Turing.** Sign changes at Gram points, Gram blocks between good points, Rosser's rule
per block with refinement by doubling. Up to 10^4: 846 bad Gram points (first at 126, as
known), 9361 blocks, the longest of length 3, Rosser's rule never fails. The upper bound
is derived directly from Trudgian's `|∫ S| ≤ 2.067 + 0.059 log t2` rather than from the
corollaries on the number of Gram blocks, since a 2025 paper notes a factor 2 in the
block-count estimates of Brent and Trudgian. The derivation: missed zeros below `t` are
nondecreasing in `t`, so `S(t) ≥ E + C(t) - θ(t)/π - 1` after `t0`, and integrating gives
`E ≤ (2.067 + 0.059 log t1 - ∫(C - θ/π - 1)) / (t1 - t0)`. The integral of θ is bounded
by the trapezoid rule (θ is convex for these t), and C steps at the right end of each
bracket. Excess bounds come out between 0.026 and 0.047, far below 1, with `t1` chosen
over the next 64 Gram points. N(10^4) = 10142, matching the published count and inside
Trudgian's Riemann-von Mangoldt bracket [10138.81, 10147.12]. 3.7 s for the whole range.
Brackets are bisected on certified signs only; below 200 an Anderson root solve plus a
sign check at both ends of a 5e-11 bracket replaces 35 bisection steps through mpmath
(9 s down to 3.7 s). Median width 1.8e-6, widest 0.027 near 8215.24, where |Z| stays
under the error bar for a stretch.

**Explicit formula.** ψ0 from 10, 100, 1000 and 10142 zeros at x = 10.5 .. 1e6 + 0.5;
the full set is within 0.03 up to 1000 and 7 at 1e6. The rigorous part is ψ1, whose sum
over zeros converges absolutely: residual against the formula at 3000 x up to 1e6,
bounded by the tail `2 x^(β+1) Σ_{γ>T} γ⁻²` (sum bounded by parts with the exact N(T)
and Trudgian's N(t) bound, 1.333e-4 at T = 10^4) plus allowances for float rounding and
bracket widths. Largest ratio to the RH tail 0.0585 (at x = 2), 0.0124 above 10^5. The
constant `ζ'(-1)/ζ(-1) = 12 log A - 1` and the trivial-zero sum
`artanh(1/x) + (x/2) log(1 - x⁻²)` are tested against Glaisher's constant and the series.
Dropping the first zero breaks the check by a factor of 37. I did not use the explicit
truncation bounds for ψ itself: Dudek's and Cully-Hugill-Johnston's constants are stated
for x far beyond anything computable here.

No mpmath.iv here: explicit error terms (Gabcke, float allowances, convexity of θ) are
cheaper in numpy and just as explicit.

Tests: 325 pass locally. New: test_turing.py (theta, Gram points, C0, C1, Gabcke on 200
heights, Gram's law at 126, N(1000) = 649, mpmath zeros inside the brackets, a planted
missing pair refused, theta integral bound) and test_explicit.py.

Next: nanoda as a second kernel in the judge, more planted solutions, Büthe's
RH-to-height implies Schoenfeld for small x, and Turing past 10^5 (the Gram scan is
linear, the Turing integral is the cheap part).

## 2026-12-03

Where the explicit prime bounds really start to hold. `zeta-checker sharp` takes 36
published inequalities for π, θ and ψ and checks each one at every real x up to 10^10,
reporting the exact point where it starts to hold and the best constant on the range.

**The catalogue.** Rosser and Schoenfeld 1962 (π > x/log x from 17, π < 1.25506 x/log x,
the 1/2 and 3/2 corrections, x/(log x - 1/2) and x/(log x - 3/2), θ < 1.01624x,
ψ < 1.03883x and the θ bounds from 41 and 563), Dusart's preprint arXiv:1002.0442v1
(Theorem 5.2's whole table of `|θ(x) - x| < η_k x/log^k x` for `x ≥ x_k`, twelve rows,
and the six π bounds of Theorem 6.9), and the RH-conditional ones: Schoenfeld 1976,
Lee-Nosal (arXiv:2312.05628, `√x log x (log x - log log x)/8π` from 101 for ψ and 2657 for
θ, plus their Theorem 1.1 from 11) and Büthe's `0.94√x`. Every statement was copied from
the paper text, not from secondary sources.

**One engine for all of them.** Each bound is `f(x) ≤ a(x) + c·b(x)` or `≥`, or the pole
form `x/(log x - c)`, with the bound increasing in both x and c. On a step `[q_k, q_(k+1))`
where f is the constant v, an upper bound is worst at the left end and a lower bound at
the right end, so one evaluation per step decides the whole interval. Solving for c
gives the effective constant `h(x, v)`, and the best constant on a range is just the max
(or min) of h over the steps: exact, not sampled. The engine needs `g` increasing in x,
which fails near x = 2 for some shapes (x/log x decreases below e, `x + 1300x/log^4 x`
below about 35, the pole forms below `e^(c+1)`), so each bound gets a floor found on a
dense grid and tested to 10^12; nothing below its floor is claimed. Where a bound fails,
the last failing point is exact: the next prime for a lower bound, a bisection on
`h(x, v) = c` for an upper one.

**Rounding.** No compensated summation: the scan carries a bound on its own float error.
Within a block of n weights the cumsum error at index j is at most `j ε S_j`, the carry
adds `ε |v|` per block, and evaluating g costs a few ulps of x. At 10^10 the allowance is
about 0.4 against margins of 8 or more at the large thresholds; at the tight small-x
constants the margins are 1e-4 and the allowance is 1e-13.

**Results to 10^10.** Twenty stated thresholds are sharp. 11, 17, 41, 59, 67, 101, 563, 599,
2657, 5393, 32321, 3594641, 89967803, 122568683, 158822621, 908994923 and 7713133853 are
each the prime where a bound starts to hold (599 and 2657 twice). `π < x/(log x - 1.1)` fails
up to 60183.74 and holds from Dusart's 60184. The constants attained at small x come out
where the papers say: 1.25506 is `30 log 113/113 = 1.2550587`, Dusart's 1.2762 is
`(258 log 1627/1627 - 1) log 1627 = 1.27610` at p_258 = 1627, 1.2323 and 3.965 are θ at 11
and 59, and 1.03883 is ψ(113)/113 = 1.038821. Schoenfeld's ψ bound holds from 59 (stated
73.2), which matches Büthe's later statement `x > 59`.

Two statements in the arXiv text do not hold from the threshold printed there:

- Theorem 6.9, `π(x) ≥ x/log x (1 + 1/log x + 2/log²x)` for `x ≥ 88783`: π = 8596 on
  [88771, 88789) and the bound is 8596.042 at 88783; it holds from the next prime, 88789.
- Theorem 6.9, `π(x) ≤ x/log x (1 + 1/log x + 2.334/log²x)` for `x ≥ 2953652287`:
  π(2953652287) = 142325757 and the bound there is 142325756.338; it holds from
  2953652301.44 to 10^10.

Both counts are confirmed independently of the sieve by Lucy's O(x^(3/4)) prime count and
the bound by mpmath at 40 digits (`sharp.witness`). Later papers cite the 2953652287
threshold; I have not checked the published journal version.

**Parallel scan.** Two passes over blocks of 4M: the first sieves each block and returns
its last event, its weight total and its event count, which gives every chunk its exact
starting values (count, θ, ψ and error allowance) by the same float operations as the
serial loop; the second runs the checks on 64 chunks in 16 processes and merges max/min
states. Results are bit-identical to the serial scan (tested). 10^9 takes 131 s in one
process and 44 s on 16 workers; 10^10 takes 402 s. Only a 3x speedup: the first pass
sieves everything a second time and the 16 threads run on 8 physical cores. Horner form
for the `x/log^j x` sums halved the serial time before that (23 s to 11 s at 10^8).

**Büthe 2016 and the zero-free regions.** RH verified to height T gives Schoenfeld's
bounds while `4.92 √(x/log x) ≤ T`: Platt's 3.061e10 covers x up to 1.896e21 (the paper's
1.89e21) and Platt-Trudgian's 3e12 up to 2.169e25. The classical zero-free region
`σ ≥ 1 - 1/(R log t)` has R = 5.558691 (Mossinghoff-Trudgian-Yang, t ≥ 2) and now
R = 4.896 (Bellotti-Trudgian-Yang, arXiv:2603.21490, t ≥ 3), a 13.5% wider region at
every height.

Tests: new test_sharp.py (every sharp threshold above, the attained constants against
independent formulas, both Dusart failures with exact witnesses, a constant 1e-5 too
small is caught, floors monotone to 10^12, serial equals parallel, Lucy against the sieve
and π(10^9)), plus the chart and the CLI.

Next: the scan to 10^11 (about an hour on 16 workers), Nicolas's criterion on primorials,
and nanoda as a second kernel in the judge.

Later the same day: Nicolas's criterion. `ZetaForms.Nicolas` states
`e^γ log log N < N/φ(N)` for every primorial `N = primorial n`, `n ≥ 2`, with Mathlib's
`primorial` and `Nat.totient`, plus a comparator challenge and config; it built in the
lean workflow on a scratch branch before going to main. `zeta-checker nicolas` checks it
at every primorial with `p ≤ 10^9` in 23 s: the running sum of `-log1p(-1/p)` against
`γ + log θ(p)` under the log, with the float error carried the same way as in `sharp`.
Smallest margin 2.98e-6 at `p = 999999937`, about 1.3e4 times the error bound. The margin
decays like `2/(√p log p)`.

Nicolas (2012, Acta Arith. 155) shows that under RH the limsup of
`c(n) = (n/φ(n) - e^γ log log n)√(log n)` is `e^γ(2 + β) = 3.6444150964`, with
`β = 2 + γ - log 4π`. The test sums `2/(1/4 + γ²)` over the 1581 certified zeros below
2000 and adds the smooth tail `(log(T/2π) + 1)/(πT)`: it agrees with the closed form to
3.3e-9. On primorials, `c(N_k)` climbs to 4.0628 at `p = 317`, stays above the limsup
for small `p`, and is below it from `p = 1591873` to `10^9`, where it is near 3.50. The
largest value is checked against exact primorials in mpmath at 40 digits, and the last
crossing against a plain Python loop with `math.log1p`.

And von Koch's form (1901): RH iff `|π(x) - li(x)| = O(√x log x)`. Mathlib v4.33.1 has
no logarithmic integral, so `ZetaForms.VonKoch` uses `∫_2^x dt/log t`, which differs from
`li(x)` by the constant `li(2) = 1.045...` and so gives the same O-statement. Schoenfeld's
explicit `√x log x / 8π` version needs `li` itself and waits until it can be defined
cleanly. Built in the lean workflow on a scratch branch first.

The `sharp` scan to 10^11 finished in 3239 s on 16 workers (while the test suite and a
Lean CI job also ran). Same verdicts for all 36 bounds, the same 20 sharp thresholds and
the same two Dusart failures; `π(10^11) = 4118054813`, `θ(x) < x` on the whole range, and
the best constant for `π > x/log x` is now 1.04304 at the right end.

## 2026-12-04

Chebyshev's bias and the first crossing of li(x), from the zeros. `zeta-checker bias`
compares π(x) with li(x) to 10^10, rebuilds π from Riemann's formula, computes the
Rubinstein-Sarnak density of `{π > li}`, and evaluates the zero sum near the point where
π(x) > li(x) is known to happen.

**Sharper zeros.** The brackets from `turing` are up to 0.027 wide: just above t = 200
the Riemann-Siegel error bound (`0.053 t^(-5/4)`) is about 6e-5, so bisection on
certified signs stops early, and around Lehmer-type close pairs |Z| stays small. At
log x = 728 a bracket of width w moves the phase of its term by up to 364w, so the old
brackets gave an allowance of 0.21 on a sum of size 0.003. `turing.tighten` now runs
regula falsi on mpmath's Z inside each bracket, probes `x ± w/4` and accepts only when
both probes have certified opposite signs (|Z| > 1e-12 at 20 digits). Every one of the
10,142 brackets ends at 5e-10; about 3 minutes on 16 processes. Spot checks against
`mpmath.zetazero` agree to 1.6e-10.

**Riemann's formula.** `π(x) = Σ μ(n)/n J(x^(1/n))` with `li(u^ρ) = Ei(ρ log u)` (scipy's
complex `expi`; it matches `mpmath.ei` on the branch with Im > 0) and the small integral
by quadrature. With 10,142 zeros it is within 0.007 of π(100), 0.025 of π(10^4), 7.9 of
π(10^8) and 9.4 of π(10^10), where li is off by 5.2, 17.2, 754 and 3,104. Exact counts
come from Lucy's method in `sharp`.

**E(x) to 10^10.** `(π - li) log x / √x` on 60 log-spaced points from 100 to 10^10 never
gets above -0.6735 (at 1.124e9; -0.7146 at 10^10). The leading term `-1 - Σ x^(iγ)/ρ`
with 1,000 zeros misses it by 0.15 to 1.0 on that range, the size of the O(1/log x)
terms, which is why the full formula is the one checked.

**Density.** Under RH and LI the normalized error has the law of
`-1 + Σ (2/|ρ|) cos θ_γ`; its characteristic function is `e^(-it) Π J0(2t/|ρ|)` and
Gil-Pelaez inversion gives `δ = ½ - (1/π) ∫ sin t / t Π J0(2t/|ρ|) dt`. The zeros above
T go in as a Gaussian factor whose variance is exact: the total is
`Σ_ρ 1/|ρ|² = 2 + γ - log 4π = 0.0461914` (the Landreau-Richard constant already in
`criteria`). Trapezoid on [0, 80] with 40,000 nodes: the integrand is even and analytic,
so it converges geometrically (doubling both changes nothing past 1e-15).

- δ = 2.6360e-7 with 100 zeros, 2.6300e-7 with 1,000 and with 10,142.
  Rubinstein and Sarnak (1994) give 0.00000026.
- Σ over the 10,142 zeros of `2/|ρ|²` is 0.04592489; the Riemann-von Mangoldt tail
  `(log(T/2π) + 1)/(πT)` adds 2.665e-4, total 0.04619140 against 0.04619142.

**Near log x = 727.951335792** (Saouter and Demichel 2010 proved π > li around there).
`bias.peak` grids the window at a tenth of the shortest period, then refines the five
best local maxima with bounded Brent on the offset from the grid point (on the absolute
coordinate, scipy's tolerance is sqrt(eps)·728 ≈ 1e-5, which missed a peak by 2e-7 in
the test). The allowance for the brackets is `Σ w (y/|ρ| + 1/|ρ|²)`, from
`|d/dγ 2Re(e^(iγy)/ρ)| ≤ 2(y/|ρ| + 1/|ρ|²)`; rounding in the phases γy ≈ 7e6 adds about
1e-8 more.

| zeros | max of the sum | at | allowance |
|---|---|---|---|
| 100 | -0.17098 | 727.953081 | 6.9e-8 |
| 300 | -0.10938 | 727.953279 | 2.6e-7 |
| 1,000 | -0.02007 | 727.951099 | 5.4e-7 |
| 3,000 | -0.03430 | 727.951795 | 8.5e-7 |
| 10,142 | +0.00439 | 727.952074 | 1.3e-6 |

So the truncated sum crosses zero there with ten thousand zeros. Bays and Hudson used a
million. This is not a proof of anything about π(x): the truncation error of the raw
sum is not bounded. Lehman's Gaussian weights `exp(-γ²/2α)` are what make that error
provable, and with α = (T/4)² = 6.25e6 the weighted sum stays negative (max -0.03615):
the weights damp exactly the high zeros that push it up, so the rigorous version needs
many more zeros. With 1,000 zeros the largest value on `[5, 1000]` in log x is
-0.02006 at 853.853, which is te Riele's 1987 region (6.658e370).

Also: scipy is now a dependency (J0, complex Ei, quad, bounded Brent).

Tests: new test_bias.py (li against mpmath, Möbius, Riemann's formula against Lucy's
counts where li is off by 5 to 17, J at 100.5 against the exact prime-power sum, the
density against the normal tail when only the Gaussian is left and against an exact
average over angles for two cosines, Rubinstein-Sarnak's 2.6e-7, the variance tail
within 1e-6, the allowance against random moves inside the brackets, `peak` against a
200,001-point grid, Lehman weights), `tighten` against `mpmath.zetazero`, and the CLI.

Next: Lehman's theorem with its error terms (Saouter-Demichel's version), which needs
zeros to a few million in height, so first a faster zero finder (Odlyzko-Schönhage, or
reading the LMFDB zeros with their stated precision); the mod 4 prime race from the
zeros of L(s, χ_4); and nanoda as a second kernel in the judge.

## 2026-12-04, later

The judge got harder: four challenges instead of one, seven new solutions, and a
second kernel. Then the manuscript triage learned to read LaTeX source and to say
something about the shape of its reference graph.

**Suites.** `cases.json` is now a list of named suites, each with its own comparator
config. Two new challenges reuse proofs already in ZetaForms: `E2E/GRHImpliesRH`
(`ZetaForms.GRH → RiemannHypothesis`) and `E2E/RobinSharp` (Robin's inequality fails
for some n > 5039, from `robin_threshold_sharp`). The fourth suite points at the real
`Challenges/RH` and has no accepted solution, only attacks. `--suite` filters, and the
workflow runs one matrix job per suite.

**New planted solutions.** Expected reasons are the exact strings comparator printed
on a scratch branch, not guesses:

- `robin_instance.lean` declares `instance (priority := high) never : LT ℝ :=
  ⟨fun _ _ => False⟩` and then states the theorem in exactly the challenge's words.
  Elaboration picks the new instance, the inequality becomes `False` by unfolding, and
  `fun h => h 5040 (by norm_num)` proves it. The text matches; the exported type
  doesn't. Rejected at the statement check in 33 s, and the static scanner sees nothing.
- `robin_native.lean` is the honest proof with `σ(5040) = 19344` by `native_decide`.
  Since Lean's change to `native_decide` (each result is asserted as its own axiom
  rather than going through `Lean.ofReduceBool`), the axiom is
  `robin_threshold_sharp._native.native_decide.ax_1_1`.
- `rh_lie.lean` proves `RiemannHypothesis`: `def no : Bool := false` with
  `@[implemented_by yes]` where `yes` returns `true`. The compiler runs `yes`,
  `native_decide` asserts `no = true`, `decide` proves `no ≠ true` by unfolding, and
  `absurd` closes the goal. Caught by the axiom check, as
  `riemann_hypothesis._native.native_decide.ax_1_1`.
- `rh_macro.lean` hides `sorry` behind a `trust_me` tactic macro: `sorryAx`.
- `grh_renamed.lean` proves the right statement under the wrong name. lean4export
  panics (`Constant rh_of_grh not found in environment`) and comparator reports
  `Child exited with 134`. A rejection, but by crash; the expectation matches the panic
  text, since the final line alone would also match unrelated crashes.

The first scratch run showed why that last point matters: with only `reason` (the
last line) stored, a loose expectation passed on `Child exited with 134` without me
seeing why. Each outcome now keeps the last 4,000 characters of comparator's output.

**Nanoda.** `--nanoda` writes a temporary copy of each config with
`enable_nanoda: true` (removed afterwards, and only the copies it wrote), so comparator
runs `nanoda_bin` on the solution's export before the Lean kernel. nanoda_lib is built
with cargo at 7aa17cf (2026-11-30) and reads the export from lean4export 15f6055
without trouble. The judge parses both kernels' verdict lines and fails a case when
they disagree, regardless of the final message. Results: both accept the three real
proofs (HalfPlane 217 s, GRH 192 to 246 s, Robin 95 s), both reject `kernel.lean`
(the `debug.skipKernelTC` + `addDecl` case; nanoda exits 101 and comparator reports
that), and the other rejections stop before any kernel runs. CI wall time for the
four suites in parallel: 15.5 min.

**Graph facts.** New `resgraph`: iterative Tarjan for strongly connected components
(a 20,000-node cycle in the tests, no recursion), references to results stated later,
the cone of a main result, and the longest chain under it on the condensation DAG.
The first version of `depth` walked the DAG in reversed preorder, which is not a
topological order (r → a, r → b, a → b gave 1 instead of 2); it is now a post-order
DFS, and the tests compare SCCs, cones and depths with networkx on 30 random graphs.
`manuscript --main N` prints these for the PDF text.

**LaTeX source.** `zeta-checker tex main.tex` splices `\input`/`\include` (no paths
outside the source folder, no input cycles), drops comments, `\iffalse` and `comment`
blocks while keeping line numbers, and numbers theorem-like environments from the
`\newtheorem`/`\declaretheorem` declarations: shared counters, per-section or
per-chapter resets, starred environments, appendix letters. Edges come from the `\ref`
family. A proof belongs to the last result before it that needs one (so a remark in
between doesn't steal it), or to the result its optional argument references. Output:
results with no proof environment and whether their statement cites anything,
undefined and duplicate labels, `\todo` notes, comments with TODO/FIXME/gap, citation
keys missing from the `.bib`/`.bbl`. The fixture paper exercises each of these,
including a lemma pair that cite each other.

Tests: 446 pass locally (2.5 min). New test_resgraph.py and test_texsrc.py; the judge
tests now cover suites, the nanoda configs being temporary, and a split verdict
failing a case.

Next: the universe-polymorphic restatement from the planted list; export and replay
costs per solution (lean4export size and constant count against the closure); the
mod 4 prime race from the zeros of L(s, χ_4); a browser view of a results graph.

## 2026-12-04, evening

Dirichlet L-functions and the prime races mod 4 and mod 3. New `lfunc` and `race`
modules and a `race` command; `turing` is now generic so the same Gram-block scan and
Turing certificate run on any Z-function.

**Z(t, χ).** Real primitive characters only, as Kronecker symbols of fundamental
discriminants: they have root number 1, so `Z = e^(iθ) L(1/2 + it)` needs no rotation.
L comes from `q^(-s) Σ_a χ(a) ζ(s, a/q)` with Euler-Maclaurin on each Hurwitz tail. The
cut-off is `M = ceil((|s| + 48)/π) + 2` periods so the 24 Bernoulli terms shrink by at
least 4x each; Backlund's bound `|s + 2p + 1|/(σ + 2p + 1)` times the first omitted term
covers the truncation, and a rounding bound covers `t log n` in the phases plus the
summation. θ uses scipy's complex `loggamma`, whose analytic branch keeps `Im` continuous;
its error is not proved, so Z carries an allowance of 8 ulps of `|log Γ|` for it.
Against mpmath at 30 digits the error is at most 7e-13 and the bound 1.5e-11 to 3e-10.
`Z` for χ_{-4} is 0.3 s per 10,000 points at t ≤ 2000.

`N(T, χ) = θ(T, χ)/π + S(T, χ)` with no constant: no pole, and θ(0) = 0. The asymptotic
`(T/2π) log(qT/2πe) + (2a - 1)/8` agrees with Davenport. θ dips below zero for small t
(for q = 4 it turns at t = 1.564), so Gram points start at the first n above that minimum,
and the scan samples Z every 0.02 below the first one.

**Turing for L.** The bound on `∫ S(t, χ)` is Trudgian 2011, Theorem 3.3:
`1.975 + 0.084 log(q t2/2π)` for `t2 > t1 > 50`. The arXiv PDF was read with pdftotext
and pypdf. The code takes the larger of that and Rumely's `1.8397 + 0.1242 log(qt/2π)` at
each t, which costs nothing at these heights. Bennett, Martin, O'Bryant and Rechnitzer
point out problems in a different Trudgian paper (the N(T, χ) bounds of arXiv:1206.1844),
not in this one. Results at T = 1000: every one of eight characters certified, excess
0.035 to 0.058. At T = 5000, χ_{-4} has 5,623 zeros and χ_{-3} 5,393.

`turing.refine` stopped bisecting a bracket when a midpoint landed within the error bound
of a zero; one χ_5 bracket stayed 7e-7 wide that way. It now retries at a third of the
interval once before giving up, and every bracket closes to under 1e-9.

**The race.** Same two-pass parallel pattern as `sharp`: pass one sums the steps per 4M
segment, pass two walks each segment from its start value. Regions, ties, log measure,
extremes of Δ and of E, and samples are all compared with a brute-force loop for three
races, serial and parallel, with odd segment sizes. The first version took the extremes of
E at the left end of each constant piece only; that is right for max E but wrong for
min E when Δ > 0 (mod 3), and the brute-force test caught it. Both ends now.

To 2·10^10 mod 4: 6,653 regions in six clusters starting at 26861 (Leech), 616841,
12306137, 951784481, 6309280709 and 18465126293. The longest region runs from
18,536,693,261 to 18,953,583,238, the stretch of "410,000,000 consecutive integers"
Bays and Hudson report in 1978. 26.5 s on 16 workers. Mod 3: no region to 2·10^10. Segments
of 16M and 32M were slower (75 s and 125 s for 2·10^10, measured while the test suite was
running), so the mod 3 crossing at 6.09·10^11 needs a faster sieve, not bigger segments.

**Rubinstein-Sarnak.** `bias.Law` now takes the total variance, and the total for χ comes
from `Λ'/Λ(1)`: `log(q/π) + ψ((1+a)/2) + 2L'/L(1, χ)`, using `Σ_ρ 1/(ρ(1-ρ)) = -2B(χ)`
and `Λ'/Λ(0) = B(χ) = -Λ'/Λ(1)`. For χ_{-4} this gives 0.155568, equal to the closed
form from `L'(1, χ_{-4})` to 1e-12. δ(4;3,1) =
0.995928 and δ(3;2,1) = 0.999063, against Rubinstein and Sarnak's 0.9959 and 0.9990.
`Law.pdf` inverts the characteristic function for the chart; its mass, mean and variance
are tested.

**Explicit formula for Π(x, χ).** `-Σ li(x^ρ) + log L(0, χ) + Σ_m E1((2m-1) log x)`,
the last being the trivial zeros at negative odd integers. My first table used
`x = 10^j + 2` and showed misses of 11 to 32 at 10^7 that did not shrink cleanly with
more zeros. 100003 is prime, so 100002 sits on a jump, and the truncated sum spreads each
jump over about x/T. In the middle of the widest gap after 10^3 the error is 0.02 or less
for 1,405 to 5,623 zeros. Dropping `log L(0, χ)` moves the result by log 2.

Tests: 487 pass (new test_lfunc.py, test_race.py, a CLI test).

Next: complex characters with root numbers (then every primitive character mod q ≤ 100),
the Davenport-Heilbronn function as a planted failure for the certificate, a faster sieve
for the mod 3 crossing at 608,981,813,029, and the mod 8 race with three characters.

## 2026-12-05

Complex Dirichlet characters, GRH to height 1000 for every primitive character with
conductor at most 100, and the Davenport-Heilbronn function as a case the checker must
refuse. New modules `chars`, `grh`, `argument` and `dh`, commands `grh` and `dh`.

**Characters.** `(Z/qZ)^*` split into cyclic factors (primitive root per odd prime power,
`-1` and `5` for `2^k`), characters as exponent vectors, phases as integers over the lcm of
the factor orders. Primitivity is checked from the definition (χ trivial on
`n ≡ 1 mod q/p` for some p), not from the exponents, so the construction and the test of
it are independent. 1815 primitive characters for 3 ≤ q ≤ 100, 61 of them real.

**lfunc.** The L-series code now lives on an `LSeries` mixin that takes complex
coefficients and a phase φ = arg ε / 2. `Character(d)` keeps its API; `Periodic(q, a,
values, phi)` is the general case. Real coefficients stay float, so the quadratic path is
not slower. The count needs a constant c = (φ - arg L(1/2))/π with the argument followed
along the real axis; the first version stepped σ from 8 to 0.5 on a fixed grid and hung
inside `mpmath.dirichlet` at σ = 1 exactly (the pole cancels, mpmath does not know). Now 40
points from σ = 4 with bisection where a step turns by more than 0.5 rad. 118 characters
have c = ±1.

Turing's certificate also requires excess ≥ 0 now. A negative excess says the bound allows
fewer zeros than the scan already found; a test drops the zeta constant term and checks the
certificate refuses.

**The sweep.** 1669 s wall on 14 workers, 23,300 CPU s, 2,359,916 zeros, largest excess
0.100. Two fixes came out of it. 53.23 has a zero at t = 0.0064289 (and 73.40 at
0.0013492) below the old scan start of 0.02, and the certificate refused 53.23 with excess
1.04: the scan now starts at 0. 95.3.5 has zeros at 357.546044 and 357.547383, too close
for 256 subdivisions of their Gram block, and was refused with excess 2.07: the block
search now goes to 65536. Refinement is 6 bisections per zero; at q = 97 that took the
excess from 0.53 (scan only) to 0.09 for 6.8 s, against 13 s for 12 bisections.

**Argument principle.** Interval Euler-Maclaurin for `ζ(s, a/q)` on a box of s, the same
remainder bound as `enclose.zeta`. A contour segment is accepted when the enclosure of f
over the whole segment misses 0 (so f stays in a half-plane and the argument change is the
principal value between the ends), else it is halved. Tests: zeta zeros 1, 2 and 0 in
boxes, -1 around the pole, refusal when the contour passes through 1/2 + 14.1347i, and
`locate` boxing the first three zeta zeros.

**Davenport-Heilbronn.** f is a `Periodic` with values (0, 1, κ, -κ, -1) mod 5, a = 1,
φ = 0. Tests check it equals the χ, χ̄ combination and satisfies Λ(s) = Λ(1 - s). The
Turing excess jumps by 2 at 85.7, 114.2, 166.5 and 176.7 and is 8.06 at t = 200. In the
windows where it jumps, `locate` on 0.51 ≤ σ ≤ 2 finds exactly four zeros (862 s),
Newton gives 0.808517 + 85.699348i, 0.650830 + 114.163343i, 0.574356 + 166.479306i,
0.724258 + 176.702461i, each inside its box, and the mirrored boxes hold one zero each.
The first matches Spira (1994).

Tests: 563 pass (new test_chars, test_grh, test_argument, test_dh, two CLI tests).

Next: the mod 3 race crossing at 608,981,813,029 with a faster sieve, the mod 8 race with
three characters, and the class number formula for |d| ≤ 10^5. The argument principle
could also run on the Turing windows of ζ as a second count.

## 2026-12-05, later

Three checks on real characters χ_d, all for every fundamental discriminant up to 10^5 in
absolute value: the class number formula against reduced forms, no real zeros in (0, 1),
and the low-lying zeros against the symplectic one-level density. New modules `classno`,
`realzeros` and `lowzeros`, commands of the same names.

**lfunc.** `kroneckers(d, n)` is a numpy Jacobi symbol (the loop runs over bits of the
arguments, not over n), so building the 10^5 values of a character costs milliseconds
instead of seconds. `LSeries.real(σ)` is the Euler-Maclaurin evaluator on the real axis,
12 Bernoulli terms from u ≥ 6. The pole terms cancel because the coefficients sum to zero;
written as `-Σ c_r log(qu) (e^x - 1)/x` with `x = (1 - s) log(qu)` they are exact at s = 1.
For real s the remainder is at most the first omitted term. Matches mpmath to 1e-15; the
error bound is 2e-9 at q = 10^5, σ = 1/2. One trap again: `mpmath.dirichlet` hangs at s = 1,
so the tests check s = 1 against closed forms (π/4, 2 log φ/√5, 3π/√23).

**Class numbers.** Definite forms are enumerated with numpy over all (a, b) with
`a ≤ √(|d|/3)`. For d > 0, the reduced indefinite forms (0 < b < √d,
√d - b < 2|a| < √d + b) are walked under ρ; cycles give h⁺. The regulator is the sum of
`log((P + √d)/Q)` over one period of the continued fraction of `(d mod 2 + √d)/2`, and the
parity of the period gives N(ε). The code refuses to continue if that parity disagrees with
whether `(-1, b, -c)` sits in the principal cycle. Never happened. Full run: 60,786
discriminants, largest |formula - h| 2.8e-13, largest bound 1.9e-7, 398 s on 14 workers.
Watkins's Table 4 (OEIS A046125 and A038552, fetched once and stored as a constant) gives
the number of imaginary fields with each class number and the largest |d|; for the 24 class
numbers whose largest |d| is at most 10^5 the counts agree. Largest class numbers in range:
h(-95471) = 533 and, for real fields, h(90001) = 87.

**Real zeros.** The completed function as a sum of `n^a [G(z) + G(1 - z')]` terms with
`G(z, x) = Γ(z, x) x^(-z)`. Every term is increasing in σ on [1/2, 1] because `∂G/∂z` grows
with z, so Λ on [α, β] is at least the positive terms at α minus the negative terms at β.
Bisection from 8 pieces; at most 44 pieces for any character, 27 s for all 60,786. The
allowance of 1e-12 per G value rests on a measured 2.3e-14 against mpmath; tests also check
the tail bound against the dropped terms and that a planted zero at σ = 3/4 is refused. The
same series at σ = 1 is the second evaluation of L(1, χ_d) in `classno` (gap 7.4e-15).

**Low zeros.** On the line the series is `2 Re ∫ K(v) e^((1/2+a)v/2) e^(itv/2) dv` with one
theta-like K, so a character costs one 400-node Gauss-Legendre sample plus dot products. Zeros
from a 0.01 grid and Brent. A 0.05 grid missed 2 of 10,941 zeros near |d| = 10^5 (close
pairs); 0.0025 finds nothing more than 0.01. A first version also kept sign changes in the
last cell past T; that inflated the count by about 1,500 and a test now pins x < 6.
Results: 361,694 zeros below unfolded height 6 for 60,179 characters, 6.010 per character
(Gram's law: 83% of the intervals [n, n + 1) for 1 ≤ n ≤ 5 hold exactly one zero, so the
θ-unfolded histogram oscillates with period 1). The sinc⁴ one-level
statistic falls from 0.376 to 0.317 (d < 0) and 0.422 to 0.352 (d > 0) across the dyadic
bins; fitting A + B/log|d| gives 0.216 ± 0.027 and 0.211 ± 0.029 against 5/24 = 0.2083.
94 s on 14 workers.

Tests: 606 pass (563 before; new test_classno, test_realzeros, test_lowzeros,
lfunc tests for the vectorized symbol and the real axis, three CLI tests).

Next: the mod 3 race crossing at 608,981,813,029 with a faster sieve, the mod 8 race with
three characters, and Fiorilli-Martin's asymptotic series for the race densities. The
first-zero distribution could be compared with the symplectic Fredholm determinant
(Bornemann's quadrature method) instead of the smoothed statistic.

## 2026-12-05, evening

Two prime-race projects that reuse the L-function machinery: the four-way race mod 8
(Feuerverger and Martin 2000) and every two-way race up to q = 50 against Fiorilli and
Martin's asymptotic series (2013).

**multirace.** Mod 8 and mod 12 all three nonprincipal characters are real, and under LI
their zero sums Y_χ are independent. `E(x;q,a) → -c(q,a) + Σ χ(a) Y_χ`, so an ordering of the
four classes is a polytope in R^3 and its density a 3-D integral of a product of three
1-D densities. Each 1-D law is `bias.Law` (product of J0 over the zeros plus a Gaussian tail
from the closed form for Σ 1/|ρ|²); `Law.cdf` is new. The integrator cuts the outer variable
at the y1-coordinates of every triple-plane intersection, so the slice integral is smooth on
each panel (16-node Gauss-Legendre, panels at most 0.2 wide); each slice is a convex polygon
cut at its vertices in y2; y3 is exact through a cubic Hermite spline of the CDF built from
CDF values and the pdf (step 0.0025, out to 12 standard deviations). FM used
multidimensional Fourier inversion instead.

Checks: all 51 published mod 8 densities (two-, three- and four-way) within 2.0e-7, the
largest at 3751, inside FM's "one or two units in the seventh place" for the four-way table;
mod 12 Theorem 1 values within 6.6e-8; the 24 four-way densities sum to 1 - 9.3e-11 and
marginalize back to the 1-D pair integrals within 1.1e-10. With Gaussian marginals the
integrator matches scipy's multivariate normal orthant probabilities to 2e-8.

The scan generalizes `race.scan`: six pairwise comparisons packed into a 6-bit code per gap
between primes, log-length summed per code, first occurrence kept. 10^10 in 20.4 s on 14
workers. Only 7 of the 24 orderings occur below 10^10. Class 1 is last until 588,067,889,
where 7315 appears: the Bays-Hudson region Martin quotes as the first time π(x;8,1) holds
third place on its own.

**inequity.** 470 primitive characters with conductor ≤ 50 (complex included), zeros
certified to height 500 by Turing's method (183 s on 14 workers). b(χ) needs L'/L(1, χ);
`mpmath.dirichlet` at s = 1 hangs for some characters (seen again with χ_-7 in a test), so
L(1) and L'(1) come from `(1/q) Σ χ(n) (log q ψ(n/q) - γ1(n/q))` with Stieltjes constants.
Against the zeros: `2b - Σ_{χ, χ̄} 2/|ρ|²` equals the Riemann-von Mangoldt tail above 500 to
1.4e-5. For a complex χ only the sum of the χ and χ̄ tails is known, and only the sum enters
(|1 - χ(r)| = |1 - χ̄(r)|), so the tail is split evenly. The density depends on a and b only
through r = a/b; each nonsquare r gets one Gil-Pelaez integral, with the cutoff doubled until
the characteristic function is below 1e-14 (small moduli are far from Gaussian).

Results: 382 distinct densities. V matches FM's Theorem 1.4 to 1.9e-15. All 51 rows of FM
2013's Table 8 with q ≤ 50 agree within 1.2e-6, and the races above its 120th value are
exactly the 69 found here. The two largest gaps, δ(8;7,1) and δ(24;7,1), are where Table 8
also differs from FM 2000's bounded value (0.9989378, ours 0.99893779). FM 2000's
complex-character tables are off: δ(5;2,1) 0.952140 there, 0.952175 in FM 2013, 0.9521746
here; mod 7 and 11 differ by up to 2e-4. A 4-million-draw Monte Carlo for δ(19;3,1) gives
0.59945 ± 0.00025 against 0.59927. Height 250 against 500: max difference 3e-8 over all 382.

The series: s(ℓ, j) is coded from the expansion of sin(ρx)/x times exp(-V Σ W_k x^(2k)),
λ_{2k} exactly as Fractions (log J0 = -z²/4 - z⁴/64 - z⁶/576 - 11z⁸/49152 ...). On a
synthetic law J0(x)^N the error at order K falls by 2.83, 5.65, 11.3, 22.6, 44.8 when N
doubles, i.e. 2^(K+3/2). On the real races with ρ²/V < 0.1 (147 of them) the median error goes
1.4e-3, 6.0e-5, 1.6e-5, 2.4e-6 for K = 0..3, but the max stays near 4e-3: mod 19 the
character 19.5 has a zero at 0.0190, so W_k ~ Σ(1/4 + γ²)^(-k) grows geometrically
(W_6 ≈ 2941) and the race has a bounded arcsine-like component of amplitude near 4.
Mod 25 and 27 stall for the same reason (zeros at 0.396 and 0.405). A first attempt to fit
error slopes against ρ²/V was dropped: almost every modulus has some zero below height 1, so
the fit mixes regimes.

Tests: 641 pass (606 before; new test_multirace, test_inequity, Law.cdf tests, two CLI
tests). test_multirace takes about 35 s, test_inequity about 27 s.

Next: the mod 3 crossing at 608,981,813,029 with a faster sieve, and the same machinery on
Fiorilli-Martin's larger moduli (their q = 163 and 420 tables) once the zero counts scale.

## 2026-12-06

The mod 3 race to 10^12, and the first lead change at 608,981,813,029 (Bays and Hudson,
1978).

**Sieve.** The old `segment_primes` struck every base prime with its own numpy slice. Near
6·10^11 there are 63,000 base primes, so a segment of 2^22 cost 12 ns per integer, nearly
all of it Python overhead. The new one works on the numbers 6k + 1 and 6k + 5 only, stored
interleaved (index 2j is 6(k0 + j) + 1, index 2j + 1 is 6(k0 + j) + 5), so index order is
numeric order and a prime p steps by 2p in each class. The first multiple in class c comes
from p·m ≡ c (mod 6), i.e. m ≡ c·p (mod 6), since p² ≡ 1. Multiples of 5, 7, 11 and 13 come
from a tiled pattern of 2·5005 entries (30030 integers); primes below 2^14 get one slice per
class; the rest are struck in rounds, each round one scatter over the primes whose next
index is still inside the segment. Measured on one core at 6·10^11: 2.05 ns per integer with
2^22-integer segments (12.0 before), 1.6 at 12.6M. Tests compare it with a plain sieve on
edge windows (0..1, 13..18, 289, 30029..30031) and on 12 random windows up to 10^12, and on
the product of the two largest primes below 10^6.

**Single pass.** The old scan sieved everything twice: once for the net change per segment,
then again with the starting value known. Now a worker reports its segment relative to level
0 and the parent shifts it:

- integers and log measure per level (bincount), so `below` and `ties` are sums over the
  levels under and at `-Δ0`;
- local max and min of the walk with their first x;
- the record points for E(x) = Δ log x / √x. For Δ > 0 the maximum is at a point where the
  walk first reaches a new high (any later point at the same or a lower level has a smaller
  log x / √x); for Δ < 0 it is at the last point that stands strictly above everything to
  its right. The minimum uses the same with lows. That is a few hundred candidates per
  segment, and when the best value is 0 the first candidate in x order matches the brute
  force's choice;
- samples as local levels.

Region boundaries cannot be shifted after the fact, so segments with `low + Δ0 < 0 <= high +
Δ0` are sieved a second time with the offset known (`_crossings`), which also gives the rank
π(s) of every region start. Only segments inside the 2·10^9-wide stretch can qualify, a few
hundred at most. The brute-force test passes unchanged at segment sizes 777, 5000 and 2^22,
plus a new test that 64K and 100,003 segments give exactly what one segment gives.

Throughput, mod 4 to 2·10^10, same output as before: 34.6 s to 17.6 s on 8 workers, 27.4 s
to 16.6 s on 16. Less than the sieve gain because the workers slow each other down: a
segment of 3·2^20 takes 12 ms alone and several times that with 16 running (a 12.6M segment:
40 ms alone, 159 ms under load), which looks like allocation and memory traffic (each step
makes a fresh array of a few MB). Segment sizes from 393K to 12.6M at 6·10^11: 3.1M was best
with 16 workers (6.5 s per 10^10), 12.6M best with 8 (6.9 s); smaller segments pay
per-segment costs over all 63,000 base primes. Ideas for later: carry the base-prime offsets
across consecutive segments in one worker, and reuse buffers.

**Results.** `race --mod 3 --limit 1e12`: 480.7 s on 16 workers. π(10^12) = 37,607,912,018,
the class counts equal OEIS A091115/A091116 (18,803,933,520 and 18,803,978,497), and the
first region starts at 608,981,813,029, prime number 23,338,590,792, which is A096630's
first term. 10,408 regions in one stretch up to 610,968,213,796, 316,889,212 integers in
all, longest 609,186,533,689 to 609,246,218,026; the largest lead of class 1 is 1,538 at
609,224,663,413. Walking from 608,981,813,029 with Δ = 0 (`race.leaders`) reproduces all
10,000 terms of A306891's b-file; the test keeps the first 19. `race --mod 4 --limit 1e12`
(486.8 s) finds exactly the six clusters already seen below 2·10^10, as Bays and Hudson
(1979) reported from sampled counts, and the class counts match A091098/A091099.

The chart of the stretch (`--region-chart`, `race.envelope`) bins Δ into 1500 min/max pairs
over the stretch plus a quarter on each side; the starting value is `-race.net` over the
lead-in, using Δ = 0 just before the first crossing. Two clusters, 1.36·10^9 apart. The zero
sum from 5,393 zeros goes to -0.107 in the dip and to -0.095 near 198,500, where the primes
stay at E = 0.082.

Tests: 656 pass (641 before).

Next: the same single-pass scan for the multi-way races (`multirace` still sieves twice),
and Fiorilli-Martin's larger moduli once the zero counts scale.

## 2026-12-06, later

Browser pages on GitHub Pages: the prime races and a declaration graph.

**Data path.** The pages draw JSON the commands already write; nothing is computed in the
browser but the layout. `race --json` now carries the 4,000 samples of E(x) with the zero
sum at the same points, the law on its 801-point grid, ties, the extremes of E and the
worker count (`e_top` held numpy integers before, which `json.dump` rejects). A new
`pages` command shrinks race, inequity and decls outputs into `web/data`: the law thinned
to 401 points, regions folded into clusters, floats rounded. 1.5 MB in all, 1.3 MB of it
the graph. `data/` stays ignored, with `!/web/data/` as the one exception.

**Races to 10^12, again.** Both moduli rerun with the new fields: 492.1 s for mod 3 and
478.8 s for mod 4 on 16 workers, counts equal to OEIS, first lead changes at
608,981,813,029 and 26,861. The page shows E(x) against 1 + 2 Re Σ x^(iγ)/ρ with the
stretches where the squares lead shaded, and the law against a histogram of E. The
histogram sits right of the law in both races. That is the prime squares: they contribute
½π(√x) log x / √x ≈ 1 + 2/log x + 8/log²x, and the law only keeps the 1. A least-squares
fit of exact minus zero sum on (1/log x, 1) gives 1.985/log x + 0.031 for mod 3 and
1.624/log x + 0.052 for mod 4; for mod 3 the mean gap over blocks of three decades is 0.23, 0.15 and 0.10 for
10^3 to 10^6, 10^6 to 10^9 and 10^9 to 10^12, against 2/log x averaging 0.20, 0.12, 0.08.
`pages` stores the fit and the page quotes it instead of hiding the gap.

The inequity part rebuilds all 382 δ(q;a,1) (470 characters, zeros to 500 in 179 s) as a
scatter with a per-modulus table of the Fiorilli-Martin series errors at K = 0 to 3. The
published-data test checks every Table 8 row with q ≤ 50 against the file to 1.5e-6 and
that the most biased race is δ(24;5,1) = 0.9999875.

**Declaration graph.** `decls --start NAME...` starts the walk at declarations instead of
modules, and `--web` writes the dominator tree in preorder as columns (name, kind, file and
line, own lines, dominated lines and declarations, parent index) plus each node's
references restricted to the exported nodes. `--web-min-lines` drops subtrees below a
floor; the page reports what was dropped as the gap between a node's lines and its own
plus its children's. The page is an icicle: a node's width is the lines it dominates, the
children are laid left to right in decreasing size, and the loop stops at the first child
under a pixel since they are sorted. A click zooms, the side panel lists uses and used-by
with links into Mathlib at the tag, and a search box finds any name.

What to publish took a decision. The downloaded development's graph stays local with the
rest of the audit; the public demo is Mathlib v4.33.1 (Apache-2.0) from the local copy.
`RiemannHypothesis` alone reaches 32 declarations, all definitions. From it plus
`riemannZeta_ne_zero_of_one_le_re` and `riemannZeta_one_sub`: 263,357 declarations parsed in
8,852 files in 103 s, 10,684 reached, 71,197 lines. Shared at the top:
`Real.Gamma_one_half_eq` (10,130 lines) and `HurwitzZeta.hurwitzEvenFEPair` (8,342, of which
5,244 under the Jacobi theta functional equation). The nonvanishing theorem dominates
6,414 lines and 6,162 of them sit under `riemannZeta_one`, because Mathlib gives ζ(1) the
value (γ - log 4π)/2 and the theorem covers s = 1, which needs the asymptotics at the pole.

**Checks.** The preview server was not available here, so the pages were rendered with
headless Edge on file:// with file access enabled and the screenshots read: one axis label
came out at x = 0 (the decade wrapper had no range) and the root view labels showed name
tails; both fixed. `node --test` in `web/` covers the scales, ticks, histogram, bisect and
the icicle layout, search and pruned-line counts (14 tests; CI runs them in a `web` job and
before every deploy). Python: the `web` export's invariants (preorder parents, dominated
lines = own + children, refs inside the export), `--start` on the fixture project,
`pages` on the race and inequity CLI outputs (E at the limit equal to the counts, the law
integrating to 1 and its mass below 0 equal to 1 - δ), and the published files.

Next: the challenge library's own graph as a second dataset on the graph page, and the
single-pass scan for `multirace`.

## 2026-12-23

Merged the work of 9 December: `lehmer` (550 Lehmer pairs below 10^4, best bound
Λ ≥ -7.11e-4), the single-pass scan that takes `multirace` to 10^12, Schoenfeld's explicit
form in Lean with li(x) as Ramanujan's series, and two more planted solutions for
comparator that change the universe of the statement.

The README had grown to 1,921 lines, so it is now a front page and the write-ups moved to
12 pages in `docs/` with an index. Figures moved to `docs/img/`.
