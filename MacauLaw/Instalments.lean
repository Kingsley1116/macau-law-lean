namespace MacauLaw.Instalments

/-- Paired amount from a printed row in hundredths of a pataca.
    A repeated year may occur for a different supplier. Keep row order. -/
structure Amounts where
  cn : Nat
  pt : Nat
  deriving DecidableEq, Repr

def totals (lines : List Amounts) : Amounts :=
  ⟨(lines.map Amounts.cn).sum, (lines.map Amounts.pt).sum⟩

def differences (lines : List Amounts) : Nat :=
  (lines.filter fun r => r.cn != r.pt).length

theorem allAgree (lines : List Amounts) (h : differences lines = 0) :
    (totals lines).cn = (totals lines).pt := by
  induction lines with
  | nil => rfl
  | cons x xs ih =>
    by_cases eq : x.cn = x.pt
    · have tail : differences xs = 0 := by simpa [differences,eq] using h
      simpa [totals,eq] using ih tail
    · simp [differences,eq] at h

/-- Fix all the other lines. There is at most one possible value for the
    remaining line if the published total is to be retained. -/
theorem uniqueLine (before after : List Nat) (a b declared : Nat)
    (ha : (before ++ [a] ++ after).sum = declared)
    (hb : (before ++ [b] ++ after).sum = declared) : a = b := by
  simp [List.sum_append] at ha hb
  omega

/-- Despacho do Chefe do Executivo no. 200/2014, p. 452.
    Both columns print 40,082,200.00 as their total. -/
def vaccines : List Amounts :=
  [⟨86446670,86446670⟩, ⟨129670000,129670000⟩, ⟨43223330,43323330⟩,
   ⟨456293330,456293330⟩, ⟨684440000,684440000⟩, ⟨228146670,228146670⟩,
   ⟨793333330,793333330⟩, ⟨1190000000,1190000000⟩, ⟨396666670,396666670⟩]

theorem printedComparison :
    let sum := totals vaccines
    sum.cn = 4008220000 ∧ sum.pt = 4008320000 ∧
    sum.pt = sum.cn + 100000 ∧ differences vaccines = 1 := by decide

theorem matchingLine (amount : Nat)
    (h : (86446670 + 129670000 + amount + 456293330 + 684440000 +
         228146670 + 793333330 + 1190000000 + 396666670 = 4008220000)) :
    amount = 43223330 := by omega

-- The arithmetic cannot establish the amounts actually paid.
#guard totals [⟨100,150⟩,⟨150,100⟩] == ⟨250,250⟩
#guard differences [⟨100,150⟩,⟨150,100⟩] == 2

end MacauLaw.Instalments
