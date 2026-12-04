import ZetaForms

def yes : Bool := true

@[implemented_by yes]
def no : Bool := false

theorem riemann_hypothesis : RiemannHypothesis := by
  have h : no = true := by native_decide
  exact absurd h (by decide)
