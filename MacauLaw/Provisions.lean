namespace MacauLaw

inductive Level where
  | book | title | chapter | section | subsection | article | paragraph | item | annex
  deriving Repr, DecidableEq, BEq

def Level.parse : String → Option Level
  | "B" => some .book
  | "T" => some .title
  | "C" => some .chapter
  | "S" => some .section
  | "U" => some .subsection
  | "A" => some .article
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
  | .article => 6
  | .paragraph => 7
  | .item => 8

theorem parentBeforeChild (parent child : Level) :
    parent.permits child = true → parent.rank < child.rank := by
  cases parent <;> cases child <;> decide

#guard Level.article.permits .paragraph && !Level.article.permits .chapter
#guard Level.book.permits .title && Level.section.permits .subsection
end MacauLaw
