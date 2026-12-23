# Prime races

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

![E(x) against Riemann's formula, and the zero sum near the crossing](img/bias.png)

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
zeta-checker race --mod 3 --height 5000 --limit 1e12 --chart docs/img/race3.png --region-chart docs/img/race3_region.png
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

![Δ(x) through the first region where primes 1 mod 3 lead](img/race3_region.png)

`race.envelope` draws it: it walks the window in segments and keeps the minimum and maximum
of Δ in each of 1500 bins, starting from Δ at the left end, which is `-race.net` over the
stretch before the first crossing (Δ is exactly 0 just before 608,981,813,029, since the
step there is -1 and Δ was not negative before). The stretch is two clusters of regions: one
ends at 609,340,824,641 and the next starts at 610,704,087,757, 1.36·10^9 later. The same
run's `--chart` ([docs/img/race3.png](img/race3.png)) is the mod 3 version of the chart at the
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

![The race mod 4 against the zero sum, and the Rubinstein-Sarnak law](img/race.png)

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
zeta-checker multirace --mod 8 --limit 1e12 --chart docs/img/multirace.png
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

![The 24 orderings mod 8: density, published value, and what the primes do up to 10^12](img/multirace.png)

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
zeta-checker inequity --qmax 50 --chart docs/img/inequity.png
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

![All 382 races with q ≤ 50, and the series error against ρ²/V](img/inequity.png)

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

---

[All write-ups](README.md) · Next: [Dirichlet L-functions](dirichlet.md)
