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

namespace MacauLaw
/-- Law 17/2026, article 64. Calendar dates are valid YYYYMMDD integers.
    Only the express commencement clause is evaluated. -/
def privateEducation : Window := ⟨some 20270601, none⟩

theorem publicationBeforeCommencement :
    privateEducation.atDate 20261123 = .pending ∧
    privateEducation.atDate 20261212 = .pending ∧
    privateEducation.atDate 20270531 = .pending ∧
    privateEducation.atDate 20270601 = .active := by decide
end MacauLaw

namespace MacauLaw
/-- Closed date ranges printed in catalogue labels. Dates here are ordinal
    day numbers. Adding one converts an inclusive last day to an exclusive end.
    The comparison alone says nothing about the legal effect of an instrument. -/
def labelledPeriod (first last : Nat) : Window :=
  ⟨some first, some (last + 1)⟩

theorem inLabelledPeriod (first last d : Nat) :
    (labelledPeriod first last).atDate d = .active ↔ first ≤ d ∧ d ≤ last := by
  rw [labelledPeriod, activeRange]
  omega

theorem labelledPeriodBounds (first last : Nat) (h : first ≤ last) :
    (labelledPeriod first last).atDate first = .active ∧
    (labelledPeriod first last).atDate last = .active ∧
    (labelledPeriod first last).atDate (last + 1) = .ended := by
  rw [inLabelledPeriod, inLabelledPeriod]
  simp [Window.atDate, labelledPeriod]
  split <;> simp_all <;> omega

end MacauLaw
