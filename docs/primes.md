# Explicit bounds for primes

Schoenfeld (1976) turned RH into explicit inequalities:
`|ψ(x) - x| < √x log²x / 8π` for `x ≥ 73.2`, the same for `θ(x)` from `x ≥ 599`, and
`|π(x) - li(x)| < √x log x / 8π` from `x ≥ 2657`. A single `x` where one fails would
disprove RH. Büthe (2018) proved `|ψ(x) - x| ≤ 0.94√x` for `11 ≤ x ≤ 10^19` by a
separate computation. `zeta-checker bounds --limit 1e9 --chart docs/img/bounds.png` checks all four for every real `x` up to a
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

![Ratio of each prime-counting error to its bound](img/bounds.png)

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

![Dusart's theta bounds against the running maximum](img/sharp.png)

Each red point is one row `(x_k, η_k)` of Dusart's table; the blue line is the largest
value of `|θ(x) - x| log^k x / x` from `x` up to `10^10`. A point sitting on the line is a
sharp threshold.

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

![psi0 from the zeros, and the psi1 residual against its tail bound](img/explicit.png)

---

[All write-ups](README.md) · Next: [Counting the zeros](turing.md)
