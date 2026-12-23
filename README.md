# zeta-checker

[![tests](https://github.com/louisbelot/zeta-checker/actions/workflows/tests.yml/badge.svg)](https://github.com/louisbelot/zeta-checker/actions/workflows/tests.yml)
[![lean](https://github.com/louisbelot/zeta-checker/actions/workflows/lean.yml/badge.svg)](https://github.com/louisbelot/zeta-checker/actions/workflows/lean.yml)

Tools for checking claimed proofs of the Riemann Hypothesis. Given a Lean
development, they report what the theorems state, whether anything gets around the
kernel, and how the proof is put together. Given a manuscript, they map which result
depends on which.

Two claims came out on 2026-11-20: a Lean 4 development by Levent Alpöge
([note](https://alpo.ge/remark.pdf)) and Alessandro Masullo's manuscript on the
Generalized Riemann Hypothesis, posted by Ravi Vakil
([announcement](https://math216.wordpress.com/2026/11/20/hurried-announcement-alessandro-masullo-grh/)).

Nothing here judges whether the mathematics is right. That is for the people reading
the proofs. The repo doesn't host either author's files, and it only reads the
downloaded Lean code as text: it never builds or runs it.

**[Browse the results](https://louisbelot.github.io/zeta-checker/)**: prime races to 10^12
and a zoomable graph of everything Mathlib needs to talk about ζ.

![S(t) at all 10,142 zeros up to height 10,000, inside Trudgian's bound](docs/img/turing.png)

All 10,142 zeros below height 10,000, certified on the critical line in 3.7 seconds.
The known facts are recomputed like this so that a wrong constant in a formal
statement has something to be compared with.

## What it checks

- **Escape hatches.** A scanner that reads Lean the way its tokenizer does finds
  `sorry`, extra axioms, skipped kernel checks and compiler tricks, including ones hidden
  in macros. [Static checks](docs/static-checks.md)
- **The statement.** A proof can state RH through Robin's inequality or Li's criterion.
  Each form is written in Lean and tested numerically.
  [Equivalent forms](docs/forms.md)
- **The checker itself.** CI runs sixteen solutions, real and planted, past two
  independent kernels and compares every verdict. [Comparator](docs/comparator.md)
- **The numbers.** 51 published prime-race densities agree to 2.0e-7, and class numbers
  match the analytic formula for all 60,786 fundamental discriminants up to 100,000.
  [Prime races](docs/races.md), [Dirichlet L-functions](docs/dirichlet.md)

## Quick start

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

On Windows the folder is `.venv/Scripts`. Python 3.10 or newer. PDFs go through
`pdftotext` when it is installed and pypdf otherwise.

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
...
```

`-w/--workspace` (or `ZETA_CHECKER_WORKSPACE`) names a folder outside the repo for
downloads and outputs. Run anything that reads the downloads with `python -I`, so
nothing from the current folder gets imported. All the commands are in
[The pipeline](docs/pipeline.md).

## Write-ups

| Topic | Pages |
|---|---|
| Checking a proof | [The pipeline](docs/pipeline.md) · [Static checks on Lean code](docs/static-checks.md) · [Manuscript triage](docs/manuscript.md) · [Equivalent forms of RH](docs/forms.md) · [Comparator, end to end](docs/comparator.md) |
| Checking the numbers | [The criteria, numerically](docs/criteria.md) · [The de Bruijn-Newman flow](docs/de-bruijn-newman.md) · [Explicit bounds for primes](docs/primes.md) · [Counting the zeros](docs/turing.md) · [Prime races](docs/races.md) · [Dirichlet L-functions](docs/dirichlet.md) |
| Reference | [Browser pages](docs/browser.md) |

The [index](docs/README.md) has a line on each page, and [DEVLOG.md](DEVLOG.md)
is the history.

## Layout

| Folder | Contents |
|---|---|
| `src/zeta_checker` | the package and its command line |
| `challenges` | the forms of RH in Lean 4, and the solutions comparator has to judge |
| `tests` | offline: downloads run against a fake server, archives and PDFs are built in the test |
| `web` | the browser pages |

Run the tests with `python -m pytest` and `ruff check .`.

## License

MIT
