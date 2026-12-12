import MacauLaw.Catalogue
namespace MacauLaw

/-- Compare multisets: order may differ across the two languages. -/
def sameTargets (a b : List Nat) := a.mergeSort == b.mergeSort

#guard sameTargets [71,18,18] [18,71,18]
#guard !sameTargets [71,18] [18,71,18]
#guard !sameTargets [71,17] [18,71]

end MacauLaw
