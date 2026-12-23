import ZetaForms.Equivalences

theorem halfPlane_iff_rh.{u} : ∀ α : Sort u, α → (ZetaForms.HalfPlane ↔ RiemannHypothesis) :=
  fun _ _ => ZetaForms.halfPlane_iff_rh
