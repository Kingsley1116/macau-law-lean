import MacauLaw.Transitions

namespace MacauLaw

/-- Compare two revisions of an article cited by a passage that was itself
    inserted and later removed. The inputs order the publications. This
    reconstruction does not determine commencement or transitional effects. -/
structure CitationHistory where
  firstPrint : Nat
  inserted : Nat
  removed : Nat
  revised : Nat
  earlierParagraph : Nat
  laterParagraph : Nat

namespace CitationHistory

/-- Location of the relevant words when reading publications through day d.
    An article-level citation need not itself specify a paragraph. -/
def paragraphAt (h : CitationHistory) (d : Nat) : Option Nat :=
  let span := Window.mk (some (max h.firstPrint h.inserted)) (some h.removed)
  if span.atDate d = .active then
    some (if h.revised ≤ d then h.laterParagraph else h.earlierParagraph)
  else none

/-- The later location is possible precisely when all three publications
    precede the removal, assuming the words move to a different paragraph. -/
theorem laterIff (h : CitationHistory) (diff : h.earlierParagraph ≠ h.laterParagraph) :
    (∃ d, h.paragraphAt d = some h.laterParagraph) ↔
      h.firstPrint < h.removed ∧ h.inserted < h.removed ∧ h.revised < h.removed := by
  have atDay (d : Nat) : h.paragraphAt d = some h.laterParagraph ↔
      max h.firstPrint h.inserted ≤ d ∧ d < h.removed ∧ h.revised ≤ d := by
    simp only [paragraphAt, activeRange]
    split
    · split <;> simp_all
    · simp_all <;> omega
  constructor
  · rintro ⟨d, hd⟩
    have := (atDay d).mp hd
    omega
  · intro dates
    refine ⟨max (max h.firstPrint h.inserted) h.revised, ?_⟩
    rw [atDay]
    omega

/-- Regulamento do Ensino Primário Luso-Chinês. Apply the edits in
    22/77/M, 41/78/M, 25/79/M and 34/81/M in publication order. The 1978
    version of article 136(2) cites article 143.
    The competition described as "ad hoc" appears in 143(1), then 143(3).
    The cited paragraph locations are a manual reading of the printed pages. -/
def primarySchool : CitationHistory :=
  ⟨19770625, 19781230, 19790908, 19810919, 1, 3⟩

theorem competitionInFirstParagraph (d : Nat) :
    primarySchool.paragraphAt d = some 1 ↔ 19781230 ≤ d ∧ d < 19790908 := by
  simp only [paragraphAt, primarySchool, activeRange]
  split
  · simp [show ¬ 19810919 ≤ d by omega]
    omega
  · simp <;> omega

theorem neverThirdParagraph : ¬ ∃ d, primarySchool.paragraphAt d = some 3 := by
  change ¬ ∃ d, primarySchool.paragraphAt d = some primarySchool.laterParagraph
  rw [laterIff primarySchool (by decide)]
  decide

#guard primarySchool.paragraphAt 19781229 == none
#guard primarySchool.paragraphAt 19781230 == some 1
#guard primarySchool.paragraphAt 19790908 == none
#guard primarySchool.paragraphAt 19810919 == none
-- The order matters. If the reference had instead survived one more year:
#guard ({ primarySchool with removed := 19820908 }).paragraphAt 19810919 == some 3

end CitationHistory
end MacauLaw
