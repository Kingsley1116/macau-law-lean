import MacauLaw.Catalogue
namespace MacauLaw

/-- Compare multisets: order may differ across the two languages. -/
def sameTargets (a b : List Nat) := a.mergeSort == b.mergeSort

#guard sameTargets [71,18,18] [18,71,18]
#guard !sameTargets [71,18] [18,71,18]
#guard !sameTargets [71,17] [18,71]

/-- The scan uses sets. Source tokens are sorted and de-duplicated. -/
def exclusive (left right : List String) :=
  left.filter fun x => !(right.contains x)

theorem exclusiveIff (left right : List String) (v : String) :
    v ∈ exclusive left right ↔ v ∈ left ∧ v ∉ right := by
  simp [exclusive]

def comparable (left right : List String) :=
  !left.isEmpty && !right.isEmpty

def differences (left right : List String) : List String × List String :=
  if comparable left right then (exclusive left right, exclusive right left)
  else ([], [])

theorem incompleteHasNoFinding (left : List String) :
    differences left [] = ([], []) ∧ differences [] left = ([], []) := by
  simp [differences, comparable]

theorem swappingSides (left right : List String) :
    differences left right = (differences right left).swap := by
  unfold differences comparable
  rw [Bool.and_comm]
  split <;> rfl

#guard differences ["51","77"] ["77","81"] == (["51"], ["81"])
#guard differences [] ["51"] == ([],[])

end MacauLaw

namespace MacauLaw.Paired

/-- Cancel one occurrence at a time, allowing a change of order in translation. -/
def unmatched (xs ys : List String) : List String :=
  ys.foldl List.erase xs

def substitution (left right : List String) : Option (String × String) :=
  match unmatched left right, unmatched right left with
  | [a], [b] => if a = b then none else some (a,b)
  | _, _ => none

theorem oneOnly (left right : List String) (a b : String)
    (h : substitution left right = some (a,b)) :
    unmatched left right = [a] ∧ unmatched right left = [b] ∧ a ≠ b := by
  unfold substitution at h
  split at h
  · split at h
    · contradiction
    · simp at h
      obtain ⟨rfl, rfl⟩ := h
      exact ⟨by assumption, by assumption, by assumption⟩
  · contradiction

theorem sameObservations (xs : List String) : substitution xs xs = none := by
  unfold substitution
  cases unmatched xs xs with
  | nil => rfl
  | cons x t => cases t <;> simp

-- Air services agreement published by Aviso 2/2002, arts. 4(4) and 12(3).
-- These results describe the references, not a legal correction.
theorem designation : substitution ["2"] ["3"] = some ("2","3") := rfl
theorem airworthiness : substitution ["4"] ["6"] = some ("4","6") := rfl

#guard substitution ["12","2","2"] ["2","12","3"] == some ("2","3")
#guard substitution ["12","2","2"] ["2","12"] == none
#guard substitution ["2","3"] ["4","5"] == none
end MacauLaw.Paired

namespace MacauLaw.Paired

/-- A reference to an appendix as a whole and one to a numbered entry
    inside that appendix have different destinations. -/
inductive Destination where
  | main (number : Nat)
  | appendix (number : Nat)
  | withinAppendix (appendixNumber entryNumber : Nat)
  deriving Repr, DecidableEq

/-- Keep only the numerals, in their order of appearance in the two readings. -/
def printedNumbers : Destination → List Nat
  | .main n | .appendix n => [n]
  | .withinAppendix a n => [n, a]

def numerals (xs : List Destination) : List Nat := xs.flatMap printedNumbers

theorem scopeLost (n a : Nat) :
    let separate : List Destination := [.main n, .appendix a]
    let nested : List Destination := [.withinAppendix a n]
    numerals separate = numerals nested ∧ separate ≠ nested := by
  exact ⟨rfl, by simp⟩

/-- No decoder of a number list alone can recover both readings. -/
theorem noNumberOnlyDecoder (readBack : List Nat → List Destination) :
    ¬ (∀ xs, readBack (numerals xs) = xs) := by
  intro h
  obtain ⟨same, different⟩ := scopeLost 11 4
  apply different
  exact (h _).symm.trans ((congrArg readBack same).trans (h _))

/-- Despacho 115/GM/99, 9 (3) (a). See the two columns of evidence in
    REPORT.md and the source checks in tests/official.py. -/
theorem navigationPaths :
    let cn : List Destination := [.main 11, .appendix 4]
    let pt : List Destination := [.withinAppendix 4 11]
    numerals cn = [11, 4] ∧ numerals pt = [11, 4] ∧ cn ≠ pt := by
  exact ⟨rfl, rfl, (scopeLost 11 4).2⟩

end MacauLaw.Paired
