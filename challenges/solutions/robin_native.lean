import ZetaForms.RobinSharp

open Real

theorem robin_threshold_sharp :
    ¬ ∀ n : ℕ, 5039 < n →
      (ArithmeticFunction.sigma 1 n : ℝ) < exp eulerMascheroniConstant * n * log (log n) := by
  intro h
  have hs : ArithmeticFunction.sigma 1 5040 = 19344 := by
    rw [ArithmeticFunction.sigma_one_apply]
    native_decide
  have key : exp eulerMascheroniConstant * 5040 * log (log 5040) < 19344 :=
    calc exp eulerMascheroniConstant * 5040 * log (log 5040)
        ≤ exp eulerMascheroniConstant * 5040 * 2.145 :=
          mul_le_mul_of_nonneg_left ZetaForms.log_log_5040_lt.le (by positivity)
      _ < 1.7883 * 5040 * 2.145 :=
          mul_lt_mul_of_pos_right
            (mul_lt_mul_of_pos_right ZetaForms.exp_eulerMascheroniConstant_lt (by norm_num))
            (by norm_num)
      _ < 19344 := by norm_num
  have := h 5040 (by norm_num)
  rw [hs] at this
  push_cast at this
  linarith
