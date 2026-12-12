import MacauLaw.Constitution
namespace MacauLaw.Annex

/-- Compare the text of Annex I (sections 2 and 4) with the text labelled
    amendment (2012), sections 1 and 2. No prediction about later amendments. -/
inductive Version where
  | original | amended2012
  deriving Repr, DecidableEq

def members : Version → Nat
  | .original => 100 + 80 + 80 + 40
  | .amended2012 => 120 + 115 + 115 + 50

def threshold : Version → Nat
  | .original => 50
  | .amended2012 => 66

/-- Assumes distinct valid nominators. This tests only the count requirement. -/
def reaches (v : Version) (n : Nat) :=
  decide (threshold v ≤ n ∧ n ≤ members v)

theorem higherCount : threshold .original < threshold .amended2012 := by decide
theorem lowerShare :
    threshold .amended2012 * members .original <
    threshold .original * members .amended2012 := by decide

/-- Each member may nominate only one person. The nominations are disjoint.
    A total satisfying the arithmetic need not constitute a valid election. -/
theorem maxSix (v : Version) (candidates : Nat) :
    candidates * threshold v ≤ members v ↔ candidates ≤ 6 := by
  cases v <;> simp [threshold,members] <;> omega

theorem remainingFour :
    members .amended2012 - 6 * threshold .amended2012 = 4 := rfl

theorem oneSixthFailsAsMinimum :
    reaches .amended2012 66 = true ∧ 6 * 66 < members .amended2012 := by decide

/-- Annex II section 1 and the amendment section 1. -/
def seats : Nat := 14 + 12 + 7

open MacauLaw.Constitution

theorem minimumAttendance (p : Nat) (h : p ≤ seats) :
    quorum77 seats p = true ↔ 17 ≤ p := by
  simp [quorum77,seats] at *
  omega

theorem noDissentAtBareQuorum (y : Nat) :
    passes77 seats 17 y = true ↔ y = 17 := by
  change decide (y ≤ 17 ∧ 33 < 2*y) = true ↔ y = 17
  simp
  omega

theorem repassThreshold (p y : Nat) (hp : p ≤ seats) (hy : y ≤ p) :
    repassed51 seats p y = true ↔ 22 ≤ y := by
  simp [repassed51,quorum77,twoThirds,seats] at *
  omega

#guard !reaches .original 49 && reaches .original 50 && !reaches .original 301
#guard !reaches .amended2012 65 && reaches .amended2012 66 && !reaches .amended2012 401
#guard members .original == 300 && members .amended2012 == 400
end MacauLaw.Annex
