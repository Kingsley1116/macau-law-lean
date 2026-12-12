namespace MacauLaw
structure Revision where
  before : String
  after : String
  authority : String

/-- Only apply a sourced correction to the version actually reviewed. -/
def Revision.apply (r : Revision) (current : String) : Option String :=
  if r.authority.isEmpty || r.before != current then none else some r.after

theorem staleCorrection (r : Revision) (s : String) (h : r.before ≠ s) :
    r.apply s = none := by simp [Revision.apply,h]

end MacauLaw
