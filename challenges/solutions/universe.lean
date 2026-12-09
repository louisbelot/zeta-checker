import ZetaForms.Equivalences

open Lean Elab Command

run_cmd liftCoreM do
  let rh ← getConstInfo ``ZetaForms.halfPlane_iff_rh
  addDecl <| .thmDecl
    { name := `halfPlane_iff_rh, levelParams := [`u], type := rh.type,
      value := .const ``ZetaForms.halfPlane_iff_rh [] }
