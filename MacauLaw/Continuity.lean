import MacauLaw.Constitution
namespace MacauLaw.Continuity

/-- Article 17. Only the consequence of return is modelled. A filing alone
    does not decide whether commencement requirements have been satisfied. -/
inductive Effect where
  | unaffectedByFiling | prospectiveLoss | localRetroactivityRule
  deriving DecidableEq, Repr

def returned17 (_filed sentBack localException : Bool) :=
  if sentBack then if localException then Effect.localRetroactivityRule
    else .prospectiveLoss
  else .unaffectedByFiling

theorem filingNeutral (sentBack exception : Bool) :
    returned17 true sentBack exception = returned17 false sentBack exception := rfl

theorem noDefaultRetroactivity (filed : Bool) :
    returned17 filed true false = .prospectiveLoss := rfl

/-- Article 145. Separate rules for inherited documents and government
    contracts. A review flag does not entail that a contract is invalid. -/
def protectedDocument (previouslyEffective conflicts : Bool) :=
  previouslyEffective && !conflicts

def continues (previousGovernment validBeyondCutoff publicReviewNotice : Bool) :=
  previousGovernment && validBeyondCutoff && !publicReviewNotice

theorem flagBlocksInference (a b : Bool) : continues a b true = false := by
  simp [continues]

/-- Article 81(3). Counts and the classification of absences are supplied.
    Other grounds of loss of office are outside this predicate. -/
def absenceGround (consecutive intermittent : Nat) (consent justified : Bool) :=
  !consent && !justified && decide (5 ≤ consecutive ∨ 15 ≤ intermittent)

def lossByAbsence (consecutive intermittent : Nat) (consent justified decision : Bool) :=
  absenceGround consecutive intermittent consent justified && decision

theorem noAutomaticLoss (n m : Nat) (a b : Bool) :
    lossByAbsence n m a b false = false := by simp [lossByAbsence]

theorem thresholds (n m : Nat) :
    lossByAbsence n m false false true = false ↔ n < 5 ∧ m < 15 := by
  simp [lossByAbsence,absenceGround]

/-- Article 81(5), independently of the other four grounds. -/
def lossBySentence (days : Nat) (criminalConviction decision : Bool) :=
  criminalConviction && decision && decide (30 ≤ days)

theorem thirtyIncluded :
    lossBySentence 29 true true = false ∧ lossBySentence 30 true true = true := by decide

/-- Article 78, necessary conditions only. -/
def ready78 (adopted signed published : Bool) := adopted && signed && published

theorem publicationRequired (a s : Bool) : ready78 a s false = false := by
  simp [ready78]

end MacauLaw.Continuity
