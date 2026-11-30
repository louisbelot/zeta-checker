import Mathlib

namespace ZetaForms

noncomputable def riesz (x : ℝ) : ℝ :=
  x * ∑' n : ℕ, (ArithmeticFunction.moebius n : ℝ) / (n : ℝ) ^ 2 * Real.exp (-x / (n : ℝ) ^ 2)

def Riesz : Prop :=
  ∀ ε : ℝ, 0 < ε → ∃ C : ℝ, ∀ x : ℝ, 1 ≤ x → |riesz x| ≤ C * x ^ ((1 : ℝ) / 4 + ε)

noncomputable def hardyLittlewood (x : ℝ) : ℝ :=
  ∑' n : ℕ, (ArithmeticFunction.moebius n : ℝ) / n * (Real.exp (-x / (n : ℝ) ^ 2) - 1)

def HardyLittlewood : Prop :=
  ∀ ε : ℝ, 0 < ε → ∃ C : ℝ, ∀ x : ℝ, 1 ≤ x →
    |hardyLittlewood x| ≤ C * x ^ (-(1 : ℝ) / 4 + ε)

theorem riesz_summable {x : ℝ} (hx : 0 ≤ x) :
    Summable fun n : ℕ =>
      (ArithmeticFunction.moebius n : ℝ) / (n : ℝ) ^ 2 * Real.exp (-x / (n : ℝ) ^ 2) := by
  refine Summable.of_norm_bounded (Real.summable_one_div_nat_pow.mpr one_lt_two) fun n => ?_
  have hm : |(ArithmeticFunction.moebius n : ℝ)| ≤ 1 := by
    exact_mod_cast ArithmeticFunction.abs_moebius_le_one
  have he : Real.exp (-x / (n : ℝ) ^ 2) ≤ 1 :=
    Real.exp_le_one_iff.mpr (div_nonpos_of_nonpos_of_nonneg (neg_nonpos.mpr hx) (by positivity))
  rw [Real.norm_eq_abs, abs_mul, abs_div, abs_of_nonneg (by positivity : (0 : ℝ) ≤ (n : ℝ) ^ 2),
    abs_of_pos (Real.exp_pos _)]
  calc |(ArithmeticFunction.moebius n : ℝ)| / (n : ℝ) ^ 2 * Real.exp (-x / (n : ℝ) ^ 2)
      ≤ 1 / (n : ℝ) ^ 2 * 1 := by gcongr
    _ = 1 / (n : ℝ) ^ 2 := mul_one _

theorem hardyLittlewood_summable {x : ℝ} (hx : 0 ≤ x) :
    Summable fun n : ℕ =>
      (ArithmeticFunction.moebius n : ℝ) / n * (Real.exp (-x / (n : ℝ) ^ 2) - 1) := by
  refine Summable.of_norm_bounded
    ((Real.summable_one_div_nat_pow.mpr (by norm_num : 1 < 3)).mul_left x) fun n => ?_
  have hu : 0 ≤ x / (n : ℝ) ^ 2 := by positivity
  have hm : |(ArithmeticFunction.moebius n : ℝ)| ≤ 1 := by
    exact_mod_cast ArithmeticFunction.abs_moebius_le_one
  have he : |Real.exp (-x / (n : ℝ) ^ 2) - 1| ≤ x / (n : ℝ) ^ 2 := by
    have h1 := Real.add_one_le_exp (-(x / (n : ℝ) ^ 2))
    have h2 := Real.exp_le_one_iff.mpr (neg_nonpos.mpr hu)
    rw [neg_div, abs_sub_comm, abs_of_nonneg (by linarith)]
    linarith
  rw [Real.norm_eq_abs, abs_mul, abs_div, Nat.abs_cast]
  calc |(ArithmeticFunction.moebius n : ℝ)| / n * |Real.exp (-x / (n : ℝ) ^ 2) - 1|
      ≤ 1 / n * (x / (n : ℝ) ^ 2) := by gcongr
    _ = x * (1 / (n : ℝ) ^ 3) := by ring

end ZetaForms
