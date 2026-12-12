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

end MacauLaw
