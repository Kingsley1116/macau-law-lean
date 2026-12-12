namespace MacauLaw

inductive Language where
  | cn | pt
  deriving BEq, Repr, DecidableEq

def Language.parse : String → Option Language
  | "cn" => some .cn
  | "pt" => some .pt
  | _ => none

structure Edition where
  id : String
  lang : Language
  available : Bool
  bytes : Nat
  sha : String
  deriving Repr

def Edition.valid (e : Edition) : Bool :=
  !e.id.isEmpty && if e.available then
    e.bytes > 0 && e.sha.length == 64 && e.sha.toList.all (fun c =>
      c.isDigit || ('a' ≤ c && c ≤ 'f'))
  else e.bytes == 0 && e.sha.isEmpty

def Edition.pairs (a b : Edition) : Bool := a.id == b.id && decide (a.lang ≠ b.lang)

theorem differentLanguages (a b : Edition) (h : a.pairs b) : a.lang ≠ b.lang := by
  simp [Edition.pairs] at h
  exact h.2

theorem noSelfPair (a : Edition) : a.pairs a = false := by
  cases a with
  | mk id lang => cases lang <;> simp [Edition.pairs]

end MacauLaw
