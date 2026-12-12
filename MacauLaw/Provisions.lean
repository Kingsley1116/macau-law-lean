namespace MacauLaw

inductive Level where
  | book | chapter | section | article | paragraph | item | annex
  deriving Repr, DecidableEq, BEq

def Level.parse : String → Option Level
  | "B" => some .book
  | "C" => some .chapter
  | "S" => some .section
  | "A" => some .article
  | "P" => some .paragraph
  | "I" => some .item
  | "X" => some .annex
  | _ => none

def Level.permits (parent child : Level) : Bool :=
  match parent,child with
  | .annex, .book | .annex, .chapter | .annex, .section | .annex, .article
  | .book, .chapter | .book, .section | .book, .article
  | .chapter, .section | .chapter, .article | .section, .article
  | .article, .paragraph | .article, .item | .paragraph, .item => true
  | _,_ => false

#guard Level.article.permits .paragraph && !Level.article.permits .chapter
end MacauLaw
