import Mathlib

namespace ZetaForms

def VonKoch : Prop :=
  ∃ C : ℝ, ∀ x : ℝ, 2 ≤ x →
    |(Nat.primeCounting ⌊x⌋₊ : ℝ) - ∫ t in (2 : ℝ)..x, 1 / Real.log t| ≤
      C * Real.sqrt x * Real.log x

noncomputable def logIntegral (x : ℝ) : ℝ :=
  Real.eulerMascheroniConstant + Real.log (Real.log x) +
    ∑' n : ℕ, Real.log x ^ (n + 1) / ((n + 1 : ℝ) * Nat.factorial (n + 1))

theorem summable_logIntegral (x : ℝ) :
    Summable fun n : ℕ => Real.log x ^ (n + 1) / ((n + 1 : ℝ) * Nat.factorial (n + 1)) := by
  refine Summable.of_norm_bounded
    ((Real.summable_pow_div_factorial |Real.log x|).comp_injective (add_left_injective 1)) ?_
  intro n
  simp only [Function.comp_apply, Real.norm_eq_abs, abs_div, abs_pow]
  rw [abs_of_pos (by positivity : (0 : ℝ) < (n + 1 : ℝ) * Nat.factorial (n + 1))]
  apply div_le_div_of_nonneg_left (by positivity) (by positivity)
  have h1 : (1 : ℝ) ≤ n + 1 := by
    have := n.cast_nonneg (α := ℝ)
    linarith
  have h2 : (0 : ℝ) ≤ Nat.factorial (n + 1) := by positivity
  nlinarith

def Schoenfeld : Prop :=
  ∀ x : ℝ, 2657 ≤ x →
    |(Nat.primeCounting ⌊x⌋₊ : ℝ) - logIntegral x| < Real.sqrt x * Real.log x / (8 * Real.pi)

end ZetaForms
