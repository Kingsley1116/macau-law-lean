import Std

/-!
Law 5/2020, articles 2–5 and 12. Amendments 19/2023 and 14/2025.
The model assumes an employment relationship within article 2. Inputs are
integer patacas of eligible base remuneration under article 3 and whole hours
actually worked. Only the pure output-based method in 4(1)(5) and 4(4)(1)
is tested. Mixed remuneration and transitional questions are out of scope.
-/
namespace MacauLaw.MinimumWage

structure Schedule where
  monthly : Nat
  weekly : Nat
  daily : Nat
  hourly : Nat
  deriving DecidableEq, Repr, BEq

def original : Schedule := ⟨6656,1536,256,32⟩
def firstChange : Schedule := ⟨7072,1632,272,34⟩
def secondChange : Schedule := ⟨7280,1680,280,35⟩

/-- Historical comparison up to the month of the snapshot. Input is YYYYMM. -/
def schedule (ym : Nat) : Option Schedule :=
  if ym % 100 = 0 ∨ ym % 100 > 12 ∨ ym < 202011 ∨ ym > 202612 then none
  else if ym < 202401 then some original
  else if ym < 202601 then some firstChange
  else some secondChange

/-- Month preceding a valid YYYYMM date. -/
def prior (ym : Nat) := if ym % 100 = 1 then ym - 89 else ym - 1

theorem thresholdsIncrease :
    original.hourly < firstChange.hourly ∧ firstChange.hourly < secondChange.hourly := by
  decide

/-- An arithmetic observation on these three texts, not a conversion rule. -/
theorem printedRatios (s : Schedule)
    (h : s = original ∨ s = firstChange ∨ s = secondChange) :
    s.daily = 8 * s.hourly ∧ s.weekly = 6 * s.daily ∧ s.monthly = 26 * s.daily := by
  rcases h with rfl | rfl | rfl <;> decide

structure Month where
  pay : Nat
  hours : Nat
  deriving Repr, DecidableEq

def current (rate : Nat) (c : Month) :=
  decide (0 < c.hours ∧ rate * c.hours ≤ c.pay)

/-- Article 4(4)(1). Compare exact integers without rounding or division. -/
def combined (rate : Nat) (a b c : Month) :=
  decide (0 < a.hours ∧ 0 < b.hours ∧ 0 < c.hours ∧
    rate * (a.hours + b.hours + c.hours) ≤ a.pay + b.pay + c.pay)

/-- Counterfactual for comparison only. Give each monthly rate equal weight. -/
def equalWeights (rate : Nat) (a b c : Month) :=
  decide (0 < a.hours ∧ 0 < b.hours ∧ 0 < c.hours ∧
    3 * rate * a.hours * b.hours * c.hours ≤
    a.pay * b.hours * c.hours + b.pay * a.hours * c.hours + c.pay * a.hours * b.hours)

inductive Result where
  | month | three | below | review
  deriving DecidableEq, Repr, BEq

def assess (ym : Nat) (a b c : Month) : Result :=
  match schedule ym with
  | none => .review
  | some s =>
    if current s.hourly c then .month
    else if a.hours = 0 ∨ b.hours = 0 ∨ c.hours = 0 ∨
        schedule (prior ym) ≠ some s ∨ schedule (prior (prior ym)) ≠ some s then .review
    else if combined s.hourly a b c then .three
    else .below

theorem allMonthsSuffice (r : Nat) (a b c : Month)
    (ha : current r a) (hb : current r b) (hc : current r c) :
    combined r a b c := by
  simp [current, combined, Nat.mul_add] at *
  omega

theorem morePayPreserves (r delta : Nat) (a b c : Month)
    (h : combined r a b c) :
    combined r a b {c with pay := c.pay + delta} := by
  simp [combined] at *
  omega

theorem noHours (ym : Nat) (a b c : Month) (h : c.hours = 0) :
    assess ym a b c = .review := by
  unfold assess
  cases schedule ym <;> simp [current, h]

theorem threeNeedsSameSchedule (ym : Nat) (a b c : Month)
    (h : assess ym a b c = .three) :
    schedule (prior ym) = schedule ym ∧ schedule (prior (prior ym)) = schedule ym := by
  unfold assess at h
  cases hs : schedule ym with
  | none => simp [hs] at h
  | some s =>
    simp [hs] at h
    split at h
    · contradiction
    split at h
    · contradiction
    next hh =>
      simp at hh
      exact ⟨hh.2.2.2.1,hh.2.2.2.2⟩

/-- Both directions of the discrepancy are possible at 35 patacas per hour. -/
theorem weightedOnly :
    assess 202607 ⟨5760,160⟩ ⟨5760,160⟩ ⟨2560,80⟩ = .three ∧
    equalWeights 35 ⟨5760,160⟩ ⟨5760,160⟩ ⟨2560,80⟩ = false := by decide

theorem equalOnly :
    assess 202607 ⟨2960,80⟩ ⟨2960,80⟩ ⟨5120,160⟩ = .below ∧
    equalWeights 35 ⟨2960,80⟩ ⟨2960,80⟩ ⟨5120,160⟩ = true := by decide

#guard (schedule 202010).isNone && schedule 202011 == some original
#guard schedule 202312 == some original && schedule 202401 == some firstChange
#guard schedule 202512 == some firstChange && schedule 202601 == some secondChange
#guard (schedule 202500).isNone && (schedule 202613).isNone && (schedule 202701).isNone
#guard assess 202602 ⟨5760,160⟩ ⟨5760,160⟩ ⟨2560,80⟩ == .review
#guard assess 202603 ⟨5600,160⟩ ⟨5600,160⟩ ⟨2799,80⟩ == .below
#guard assess 202603 ⟨5600,160⟩ ⟨5600,160⟩ ⟨2800,80⟩ == .month
end MacauLaw.MinimumWage
