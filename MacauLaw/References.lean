import MacauLaw.Provisions
import MacauLaw.Transitions
namespace MacauLaw

inductive Resolution where
  | outside | absent | ambiguous | inactive | found | uncertain
  deriving Repr, BEq, DecidableEq

def resolve (complete : Bool) (candidates : List Status) : Resolution :=
  match candidates with
  | [] => if complete then .absent else .outside
  | [.active] => .found
  | [.ended] | [.pending] => .inactive
  | [_] => .uncertain
  | _ => .ambiguous

theorem noInventedAbsence (cs : List Status) : resolve false cs ≠ .absent := by
  cases cs with
  | nil => decide
  | cons a t => cases t <;> cases a <;> simp [resolve]

theorem ambiguousTarget (a b : Status) (xs : List Status) :
    resolve true (a :: b :: xs) = .ambiguous := by cases a <;> rfl

/-- A printed label may name several positions. Keep every hit in source order. -/
abbrev AddressIndex := List (String × Nat)

def articlePositions (index : AddressIndex) (label : String) : List Nat :=
  index.filterMap fun (k, pos) => if k = label then some pos else none

/-- Structural address resolution deliberately makes no assertion of legal effect. -/
def pointsTo (key requested : String) : Bool :=
  if key.contains '.' then
    match RangeNote.parse? key, requested.toNat? with
    | some r, some n => r.covers n
    | _, _ => false
  else key == requested

def printedPositions (index : AddressIndex) (label : String) : List Nat :=
  index.filterMap fun (key,pos) => if pointsTo key label then some pos else none

theorem matchesRange (key label : String) (r : RangeNote) (n : Nat)
    (dot : key.contains '.' = true) (parsed : RangeNote.parse? key = some r)
    (query : label.toNat? = some n) :
    pointsTo key label = true ↔ r.first ≤ n ∧ n ≤ r.last := by
  simp [pointsTo, dot, parsed, query, RangeNote.covers, decide_eq_true_eq]

#guard printedPositions [("1",3),("2..5",7),("3",10)] "3" == [7,10]
#guard printedPositions [("2..5",7)] "3-A" == []

def structuralResolution (positions : List Nat) : Resolution :=
  resolve false (positions.map fun _ => .unknown)

theorem positionIff (index : AddressIndex) (label : String) (pos : Nat) :
    pos ∈ articlePositions index label ↔ (label, pos) ∈ index := by
  induction index with
  | nil => simp [articlePositions]
  | cons entry rest ih =>
    obtain ⟨k, n⟩ := entry
    unfold articlePositions at *
    by_cases h : k = label
    · subst k
      simp [ih]
    · simp [h, Ne.symm h, ih]

theorem uniqueIsNotEffect (positions : List Nat) :
    structuralResolution positions = .uncertain ↔ positions.length = 1 := by
  match positions with
  | [] => decide
  | [_] => simp [structuralResolution, resolve]
  | _ :: _ :: _ => simp [structuralResolution, resolve]

theorem multipleStayAmbiguous (p q : Nat) (rest : List Nat) :
    structuralResolution (p :: q :: rest) = .ambiguous := rfl

theorem noFalseAbsence (positions : List Nat) :
    structuralResolution positions ≠ .absent := noInventedAbsence _

#guard articlePositions [("1",3),("2-A",5),("1",7)] "1" == [3,7]
#guard articlePositions [("1",3)] "1-A" == []

end MacauLaw
