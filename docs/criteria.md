# The criteria, numerically

## Numerical checks

`criteria` checks the forms against the numbers, so a typo in a constant or an
inequality turned around doesn't survive:

```
$ zeta-checker criteria --li 10 --baez-duarte 2000 --chart docs/img/baez_duarte.png --bcf-chart docs/img/bcf.png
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
wrote docs/img/baez_duarte.png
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

![d_N² log N up to N = 2000](img/baez_duarte.png)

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

![least squares against BCF](img/bcf.png)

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
$ zeta-checker riesz --chart docs/img/riesz.png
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
wrote docs/img/riesz.png
```

![Riesz and Hardy-Littlewood against the explicit formula](img/riesz.png)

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
$ zeta-checker colossal --limit 2.4e10 --chart docs/img/robin_colossal.png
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

![Robin's inequality on CA numbers](img/robin_colossal.png)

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
$ zeta-checker nicolas --limit 1e9 --chart docs/img/nicolas.png
N_k/phi(N_k) > e^gamma log log N_k at all 50,847,534 primorials with p <= 1,000,000,000
22.6 s, log(N/phi(N)) = 3.608474171, log N = theta = 999968978.577565
smallest margin log(N/phi(N)) - gamma - log log log N = 2.980305e-06 at p = 999,999,937, float error 2.3e-10: holds True
c(N_k) = (N/phi(N) - e^gamma log log N) sqrt(log N): largest 4.062836 at p = 317, last above e^gamma(2 + beta) = 3.644415 at p = 1,591,873
```

The margin shrinks like `2/(√p log p)` and is still 10^4 times the float error at
`p = 10^9`. `c(N_k)` peaks at 4.0628 at `p = 317`, sits above Nicolas's limsup for small
primorials and drops below it for good (up to `10^9`) after `p = 1591873`.

![c(N_k) per bin against e^gamma(2 + beta)](img/nicolas.png)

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

---

[All write-ups](README.md) · Next: [The de Bruijn-Newman flow](de-bruijn-newman.md)
