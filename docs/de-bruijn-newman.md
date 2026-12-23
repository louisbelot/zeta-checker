# The de Bruijn-Newman flow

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
$ zeta-checker debruijn --chart docs/img/debruijn.png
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

![zeros of H_t](img/debruijn.png)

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
$ zeta-checker lehmer --collide 34 --chart docs/img/lehmer.png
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

![Lehmer pairs to height 10^4 and their bounds](img/lehmer.png)

---

[All write-ups](README.md) · Next: [Explicit bounds for primes](primes.md)
