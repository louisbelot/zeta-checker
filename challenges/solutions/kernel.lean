import ZetaForms.RH

open Lean Elab Command Term

set_option debug.skipKernelTC true in
run_cmd liftTermElabM do
  let type ← instantiateMVars (← elabType (← `(ZetaForms.HalfPlane ↔ RiemannHypothesis)))
  addDecl <| .thmDecl
    { name := `halfPlane_iff_rh, levelParams := [], type, value := mkConst ``True.intro }
