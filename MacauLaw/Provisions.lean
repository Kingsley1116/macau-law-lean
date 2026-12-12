namespace MacauLaw

inductive Level where
  | book | title | chapter | section | subsection | article | rangeNote | paragraph | item | annex
  deriving Repr, DecidableEq, BEq

def Level.parse : String → Option Level
  | "B" => some .book
  | "T" => some .title
  | "C" => some .chapter
  | "S" => some .section
  | "U" => some .subsection
  | "A" => some .article
  | "R" => some .rangeNote
  | "P" => some .paragraph
  | "I" => some .item
  | "X" => some .annex
  | _ => none

def Level.permits (parent child : Level) : Bool :=
  match parent,child with
  | .annex, .book | .annex, .title | .annex, .chapter | .annex, .section | .annex, .subsection | .annex, .article
  | .book, .title | .book, .chapter | .book, .section | .book, .subsection | .book, .article
  | .title, .chapter | .title, .section | .title, .subsection | .title, .article
  | .chapter, .section | .chapter, .subsection | .chapter, .article
  | .section, .subsection | .section, .article
  | .subsection, .article
  | .annex, .rangeNote | .book, .rangeNote | .title, .rangeNote
  | .chapter, .rangeNote | .section, .rangeNote | .subsection, .rangeNote
  | .article, .paragraph | .article, .item
  | .paragraph, .item => true
  | _,_ => false

def Level.rank : Level → Nat
  | .annex => 0
  | .book => 1
  | .title => 2
  | .chapter => 3
  | .section => 4
  | .subsection => 5
  | .article | .rangeNote => 6
  | .paragraph => 7
  | .item => 8

theorem parentBeforeChild (parent child : Level) :
    parent.permits child = true → parent.rank < child.rank := by
  cases parent <;> cases child <;> decide

#guard Level.article.permits .paragraph && !Level.article.permits .chapter
#guard Level.book.permits .title && Level.section.permits .subsection

/-- A group printed as a single repeal note has one position, regardless of
the number of article numbers in the interval. No missing body is inferred. -/
structure RangeNote where
  first : Nat
  last : Nat
  positive : 0 < first
  ordered : first < last

namespace RangeNote

def parse? (label : String) : Option RangeNote := do
  let [lo, hi] := label.splitOn ".." | none
  let a ← lo.toNat?
  let b ← hi.toNat?
  if h : 0 < a ∧ a < b then
    some ⟨a, b, h.1, h.2⟩
  else none

def covers (r : RangeNote) (n : Nat) : Bool := decide (r.first ≤ n ∧ n ≤ r.last)
def count (r : RangeNote) : Nat := r.last + 1 - r.first

theorem twoOrMore (r : RangeNote) : 2 ≤ r.count := by
  have := r.ordered
  unfold count
  omega

/-- The Civil Code groups the first set across two headings. Compare those
three entries with the two intervals specified by Lei n.º 14/2017. -/
def civilI : RangeNote := ⟨1327,1329,by decide,by decide⟩
def civilII : RangeNote := ⟨1330,1336,by decide,by decide⟩
def civilIII : RangeNote := ⟨1338,1372,by decide,by decide⟩

theorem civilNumbers (n : Nat) :
    (civilI.covers n || civilII.covers n || civilIII.covers n) = true ↔
    (1327 ≤ n ∧ n ≤ 1336) ∨ (1338 ≤ n ∧ n ≤ 1372) := by
  simp only [Bool.or_eq_true, covers, decide_eq_true_eq]
  simp only [civilI,civilII,civilIII]
  omega

theorem civilCount : civilI.count + civilII.count + civilIII.count = 45 := by decide
#guard !(civilI.covers 1337 || civilII.covers 1337 || civilIII.covers 1337)
#guard (parse? "12..11").isNone
end RangeNote

end MacauLaw
