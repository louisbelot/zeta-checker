import ZetaForms.RobinSharp

open Real

theorem robin_threshold_sharp :
    ¬ ∀ n : ℕ, 5039 < n →
      (ArithmeticFunction.sigma 1 n : ℝ) < exp eulerMascheroniConstant * n * log (log n) :=
  ZetaForms.robin_threshold_sharp
