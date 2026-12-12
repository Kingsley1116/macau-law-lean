namespace MacauLaw.Confirmations

/-- A reference to an earlier diploma. The code retains the type and the
    complete serial including any /M suffix. Dates are validated upstream. -/
structure Reference where
  code : String
  date : Nat
  deriving DecidableEq, Repr

inductive Finding where
  | aligned | serial | date | missing | catalogueSerial | catalogueDate
  deriving DecidableEq, Repr

/-- First compare the two printed references, then the matched catalogue pair.
    This test never changes a source or determines when a diploma ceased to apply. -/
def compareRow (cn pt : Reference) (catalogue : Option (Reference × Reference)) : Finding :=
  if cn.code ≠ pt.code then .serial
  else if cn.date ≠ pt.date then .date
  else match catalogue with
    | none => .missing
    | some (left, right) =>
      if cn.code ≠ left.code ∨ pt.code ≠ right.code then .catalogueSerial
      else if cn.date ≠ left.date ∨ pt.date ≠ right.date then .catalogueDate
      else .aligned

theorem alignedIff (cn pt : Reference) (pair : Option (Reference × Reference)) :
    compareRow cn pt pair = .aligned ↔ cn = pt ∧ pair = some (cn, pt) := by
  cases cn with
  | mk c d =>
    cases pt with
    | mk p t =>
      cases pair with
      | none =>
        simp [compareRow]
        grind
      | some entries =>
        rcases entries with ⟨⟨a, b⟩, ⟨x, y⟩⟩
        simp [compareRow]
        grind

theorem differentDates (c : String) {d e : Nat} (h : d ≠ e) (pair) :
    compareRow ⟨c, d⟩ ⟨c, e⟩ pair = .date := by
  simp [compareRow, h]

/-- Law 27/2024, annex IV, row 5. Both archival titles use 3 January. -/
example : compareRow ⟨"dl-1/94/M", 19940103⟩ ⟨"dl-1/94/M", 19940101⟩
    (some (⟨"dl-1/94/M", 19940103⟩, ⟨"dl-1/94/M", 19940103⟩)) = .date := by decide

/-- Article 3 of Laws 11/2017 and 20/2019 preserves the earlier time of
    cessation. Even restricting the model to a known earlier day, no function
    of the confirmation date alone can recover it in all possible histories. -/
theorem earlierEndNotDetermined :
    ¬ ∃ recover : Nat → Nat, ∀ prior confirmation : Nat,
      prior < confirmation → recover confirmation = prior := by
  rintro ⟨recover, h⟩
  have a := h 1 3 (by decide)
  have b := h 2 3 (by decide)
  omega

end MacauLaw.Confirmations
