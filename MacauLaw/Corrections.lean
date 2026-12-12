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

namespace MacauLaw.Corrections

/-- Article numbers shown and linked, in one language. -/
structure Citation where
  printed : Nat
  linked : Nat
  deriving Repr, DecidableEq

/-- A candidate navigation change only. Require independent agreement of the
    two visible labels and the paired link, and a Basic Law article in range. -/
def suggest (source other : Citation) : Option Nat :=
  if 1 ≤ source.printed ∧ source.printed ≤ 145 ∧ source.printed = other.printed ∧
     other.printed = other.linked ∧ source.printed ≠ source.linked then
    some source.printed
  else none

theorem evidenceRequired (a b : Citation) (n : Nat) (h : suggest a b = some n) :
    a.printed = n ∧ b.printed = n ∧ b.linked = n ∧ a.linked ≠ n ∧ 1 ≤ n ∧ n ≤ 145 := by
  unfold suggest at h
  split at h
  · simp at h
    omega
  · contradiction

theorem noChangeOnDisagreement (a b : Citation) (h : a.printed ≠ b.printed) :
    suggest a b = none := by simp [suggest,h]

theorem noRepeat (a b : Citation) :
    suggest {a with linked := a.printed} b = none := by simp [suggest]

/-- Despachos 231, 232, 234 and 235 of 2009, Gazette II, no. 26.
    The input observations are independently checked in tests/official.py. -/
theorem fourDispatches : suggest ⟨64,65⟩ ⟨64,64⟩ = some 64 := rfl

#guard suggest ⟨64,65⟩ ⟨65,65⟩ == none
#guard suggest ⟨64,65⟩ ⟨64,65⟩ == none
#guard suggest ⟨146,145⟩ ⟨146,146⟩ == none
end MacauLaw.Corrections
