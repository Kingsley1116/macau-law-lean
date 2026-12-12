import Std
namespace MacauLaw

/-- The rule records an implication in one direction. A failed premise gives
    no conclusion, never the opposite permission, right or duty. -/
inductive Mode where
  | status | duty | right | power | ban | permission
  deriving DecidableEq, Repr, BEq

structure Literal where
  key : String
  expected : Bool
  deriving Repr, BEq

structure Rule where
  article : Nat
  mode : Mode
  premises : List Literal
  effect : String
  deriving Repr

abbrev Facts := String → Option Bool
def Rule.applies (r : Rule) (f : Facts) : Bool :=
  r.premises.all fun p => f p.key == some p.expected

def Rule.infer (r : Rule) (f : Facts) : Option (Mode × String) :=
  if r.applies f then some (r.mode,r.effect) else none

def Rule.witness (r : Rule) : Facts :=
  fun key => (r.premises.find? (·.key == key)).map (·.expected)

def Rule.valid (r : Rule) : Bool :=
  !r.premises.isEmpty && !r.effect.isEmpty && r.applies r.witness &&
    r.premises.all fun x => !x.key.isEmpty &&
      !(r.applies fun k => if k == x.key then some (!x.expected) else r.witness k) &&
      !(r.applies fun k => if k == x.key then none else r.witness k)

theorem requiredFact (r : Rule) (f : Facts) (x : Literal) (hx : x ∈ r.premises)
    (h : r.applies f = true) : f x.key = some x.expected := by
  simpa using (List.all_eq_true.mp h x hx)

theorem noInferenceOnMissing (r : Rule) (f : Facts) (x : Literal) (hx : x ∈ r.premises)
    (h : f x.key = none) : r.infer f = none := by
  have hf : ¬r.applies f = true := by
    intro a
    have b := requiredFact r f x hx a
    simp [h] at b
  simp [Rule.infer,hf]

namespace Constitution

inductive Nationality where
  | chinese | portuguese | other
  deriving BEq, DecidableEq

/-- Completed years of continuous habitual residence, birth and parental
    classifications are external facts, not inferred from documents. -/
structure Person where
  nationality : Nationality
  age : Nat
  years : Nat
  bornHere : Bool
  domicile : Bool
  childOfChineseBornHere : Bool := false
  childAfterChineseParentPermanentByResidence : Bool := false
  childOfCategoryFive : Bool := false

def permanent24 (p : Person) : Bool :=
  let chinese := decide (p.nationality = .chinese)
  let portuguese := decide (p.nationality = .portuguese)
  let seven := decide (7 ≤ p.years)
  (chinese && (p.bornHere || (!p.bornHere && p.childOfChineseBornHere))) ||
  (chinese && (seven || (!p.bornHere && p.childAfterChineseParentPermanentByResidence))) ||
  (portuguese && p.domicile && (p.bornHere || seven)) ||
  (!chinese && !portuguese && p.domicile && seven) ||
  (p.childOfCategoryFive && p.bornHere && decide (p.age < 18))

def chinesePermanent (p : Person) := decide (p.nationality = .chinese) && permanent24 p
def chief46 (p : Person) := chinesePermanent p && decide (40 ≤ p.age ∧ 20 ≤ p.years)
def principal63 (p : Person) := chinesePermanent p && decide (15 ≤ p.years)
def chair72 := principal63
def council57 (members : Nat) := decide (7 ≤ members ∧ members ≤ 11)
def consecutive48 (priorConsecutiveTerms : Nat) := decide (priorConsecutiveTerms < 2)

theorem chiefMeetsPrincipal (p : Person) (h : chief46 p) : principal63 p := by
  simp [chief46,principal63] at *
  exact ⟨h.1, by omega⟩

theorem principalMeetsChair (p : Person) : principal63 p = chair72 p := rfl

theorem childExpiry (p : Person) (hn : p.nationality = .other)
    (hb : p.bornHere) (hc : p.childOfCategoryFive) (hd : ¬p.domicile) :
    permanent24 p = true ↔ p.age < 18 := by
  simp [permanent24,hn,hb,hc,hd]

theorem chineseByResidence (p : Person) (hc : p.nationality = .chinese)
    (hy : 7 ≤ p.years) : permanent24 p := by
  simp [permanent24,hc,hy]

theorem noThirdTerm (n : Nat) (h : n ≥ 2) : consecutive48 n = false := by
  simp [consecutive48,show ¬ n < 2 by omega]

/-- Invalid counts (including empty assemblies) fail closed. -/
def quorum77 (total present : Nat) : Bool :=
  decide (0 < total ∧ present ≤ total ∧ total ≤ 2 * present)
def passes77 (total present yes : Nat) : Bool :=
  quorum77 total present && decide (yes ≤ present ∧ total < 2 * yes)
def twoThirds (total yes : Nat) :=
  decide (0 < total ∧ yes ≤ total ∧ 2 * total ≤ 3 * yes)
def repassed51 (total present yes : Nat) :=
  quorum77 total present && decide (yes ≤ present) && twoThirds total yes

theorem repassedImpliesOrdinary (t p y : Nat) (h : repassed51 t p y) :
    passes77 t p y := by
  simp [repassed51,twoThirds,passes77,quorum77] at *
  omega

theorem quorumDoesNotSuffice (n : Nat) (h : 0 < n) :
    quorum77 (2*n) n = true ∧ passes77 (2*n) n n = false := by
  simp [quorum77,passes77]
  omega

def amendment144 (delegates dVotes members mVotes : Nat) (chiefAssent : Bool) :=
  twoThirds delegates dVotes && twoThirds members mVotes && chiefAssent

theorem chiefVeto (d a m b : Nat) : amendment144 d a m b false = false := by
  simp [amendment144]

def consult58 (important bill regulation dissolution personnel discipline emergency : Bool) :=
  (important || bill || regulation || dissolution) && !(personnel || discipline || emergency)

def dissolve52 (refusesRepassed budgetRejected vitalRejected talksFailed consulted already : Bool) :=
  (refusesRepassed || ((budgetRejected || vitalRejected) && talksFailed)) && consulted && !already

theorem onlyOnce52 (a b c d e : Bool) : dissolve52 a b c d e true = false := by
  simp [dissolve52]

theorem failedTalks52 (b c e : Bool) : dissolve52 false b c false e false = false := by
  simp [dissolve52]

def initiative75 (publicFinance politics operations policy consent : Bool) :=
  !(publicFinance || politics || operations) && (!policy || consent)

theorem policyConsent75 (a b c : Bool) : initiative75 a b c true false = false := by
  simp [initiative75]

def immunity80 (authorised inFlagrante : Bool) := !authorised && !inFlagrante
def renewal55 (days : Nat) := decide (days ≤ 120)
def election70 (days : Nat) := decide (days ≤ 90)

theorem electionWithinVacancyWindow (days : Nat) (h : election70 days) : renewal55 days := by
  simp [election70,renewal55] at *
  omega

def refer143 (central relations affects final : Bool) :=
  (central || relations) && affects && final

#guard quorum77 32 16 && !passes77 32 16 16
#guard passes77 33 17 17 && !repassed51 33 21 21 && repassed51 33 22 22
#guard !passes77 33 34 34 && !passes77 33 18 19
#guard !repassed51 0 0 0 && !quorum77 0 0
#guard !council57 6 && council57 7 && council57 11 && !council57 12
#guard !immunity80 false true && immunity80 false false
#guard !consult58 true false false false false false true
#guard refer143 false true true true && !refer143 true false false true
end Constitution
end MacauLaw
