import ZetaForms.Equivalences

theorem halfPlane_iff_rh.{u} : ZetaForms.HalfPlane ↔ RiemannHypothesis :=
  (fun (_ : Sort u) => ZetaForms.halfPlane_iff_rh) PUnit
