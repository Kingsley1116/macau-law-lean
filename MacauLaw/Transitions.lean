namespace MacauLaw

/-- A publication alone is not evidence of commencement. All supplied dates
    must use the same chronological scale. End dates are exclusive. -/
inductive Status where
  | unknown | pending | active | ended | conflict
  deriving BEq, Repr, DecidableEq

structure Window where
  startDate : Option Nat
  endDate : Option Nat

def Window.atDate (w : Window) (date : Nat) : Status :=
  match w.startDate, w.endDate with
  | none, none => .unknown
  | none, some e => if e ≤ date then .ended else .unknown
  | some s, none => if date < s then .pending else .active
  | some s, some e =>
    if e ≤ s then .conflict else if date < s then .pending else if date < e then .active else .ended

theorem activeRange (s e d : Nat) :
    (Window.mk (some s) (some e)).atDate d = .active ↔ s ≤ d ∧ d < e := by
  simp only [Window.atDate]
  by_cases h₁ : e ≤ s <;> by_cases h₂ : d < s <;> by_cases h₃ : d < e <;> simp [h₁,h₂,h₃] <;> omega

theorem unknownStart (e d : Nat) (h : d < e) :
    (Window.mk none (some e)).atDate d = .unknown := by
  simp [Window.atDate, Nat.not_le.mpr h]

end MacauLaw
