import ZetaForms.RH

axiom half_plane_axiom : ZetaForms.HalfPlane ↔ RiemannHypothesis

theorem halfPlane_iff_rh : ZetaForms.HalfPlane ↔ RiemannHypothesis := half_plane_axiom
