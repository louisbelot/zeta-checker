import Mathlib

namespace ZetaForms

def Nicolas : Prop :=
  ∀ n : ℕ, 2 ≤ n →
    Real.exp Real.eulerMascheroniConstant * Real.log (Real.log (primorial n)) <
      (primorial n : ℝ) / (Nat.totient (primorial n))

end ZetaForms
