# Counting the zeros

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

![S(t) at every zero to height 10,000](img/turing.png)

---

[All write-ups](README.md) · Next: [Prime races](races.md)
