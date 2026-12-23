# Dirichlet L-functions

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

![Turing excess for Davenport-Heilbronn and for L(s, χ) mod 5](img/dh.png)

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
zeta-checker classno --max 100000 --chart docs/img/classno.png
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

![h(d) against |d| and the distribution of L(1, χ_d)](img/classno.png)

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
zeta-checker lowzeros --chart docs/img/lowzeros.png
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

![Density of unfolded low zeros and the one-level density by |d|](img/lowzeros.png)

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

---

[All write-ups](README.md) · Next: [Browser pages](browser.md)
