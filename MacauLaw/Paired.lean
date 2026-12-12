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
