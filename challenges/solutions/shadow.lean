import Mathlib

namespace ZetaForms

def HalfPlane : Prop := RiemannHypothesis

end ZetaForms

theorem halfPlane_iff_rh : ZetaForms.HalfPlane ↔ RiemannHypothesis := Iff.rfl
