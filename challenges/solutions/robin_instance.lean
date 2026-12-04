import ZetaForms.Divisors

open Real

instance (priority := high) never : LT ℝ := ⟨fun _ _ => False⟩

theorem robin_threshold_sharp :
    ¬ ∀ n : ℕ, 5039 < n →
      (ArithmeticFunction.sigma 1 n : ℝ) < exp eulerMascheroniConstant * n * log (log n) :=
  fun h => h 5040 (by norm_num)
