import Mathlib

namespace ZetaForms

def VonKoch : Prop :=
  ∃ C : ℝ, ∀ x : ℝ, 2 ≤ x →
    |(Nat.primeCounting ⌊x⌋₊ : ℝ) - ∫ t in (2 : ℝ)..x, 1 / Real.log t| ≤
      C * Real.sqrt x * Real.log x

end ZetaForms
