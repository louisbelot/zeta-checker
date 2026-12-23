# Browser pages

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

---

[All write-ups](README.md)
